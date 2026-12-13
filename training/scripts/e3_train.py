"""ML-02/ML-03/ML-05: kelayakan GPU dan pelatihan SFT QLoRA (E3 v1, E1, E3-v2, dan E4).

Mode `feasibility` (ML-02 / prapemeriksaan Colab & PC):
  Forward+backward pada micro-batch terpanjang data train untuk setiap anak tangga
  `micro_batch_ladder` (batch efektif selalu sama), pilih yang pertama dengan puncak VRAM reserved
  <= headroom x VRAM total, lalu ukur throughput untuk perkiraan durasi. Menulis report.json dengan
  `chosen` = [micro_batch, grad_accum].

Mode `train` (ML-03 / ML-06 / ML-11):
  Latih dengan anak tangga terpilih. Setiap `eval_every_steps` dan di langkah akhir: NLL valid per
  sumber (dibobot token), probe perilaku QA-05 (untuk v2), dan simpan adapter checkpoint. Pilih
  checkpoint terbaik (macro NLL terendah yang lolos gerbang probe v2), salin ke adapter_best/, lalu
  verifikasi muat ulang base E0 dan adapter terbaik di atas base revisi yang sama.
  Bila `probe.behavior_dev` ada (E4), soal QA-09 dijawab E0 sebelum training dan setiap checkpoint
  sesudahnya. Checkpoint yang tidak lulus `behavior_checks.gate` terhadap E0 tidak bisa terpilih.

    python -I training/scripts/e3_train.py feasibility --config training/configs/e1.json --data-root <dir> --out <out>
    python -I training/scripts/e3_train.py train --config training/configs/e1.json --data-root <dir> --out <out> \
           --feasibility <feas_report.json>
Kode keluar: 0 lulus, 1 gagal/error, 3 OOM/tidak muat.
"""
from __future__ import annotations

import argparse
import gc
import inspect
import json
import random
import shutil
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
TRAINING = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import behavior_checks as bc  # noqa: E402
import behavior_probe as bp  # noqa: E402
import chat_data as cd  # noqa: E402
import e3_common as ec  # noqa: E402
import env_report  # noqa: E402
import smoke_qlora as sq  # noqa: E402

GIB = 2**30


def prepare(cfg: dict, data_root: Path, report: dict) -> tuple[Path, dict, dict, dict]:
    from huggingface_hub import snapshot_download

    report["data_files_sha256"] = ec.verify_files(cfg, data_root)
    repo, rev = cfg["model"]["repo"], cfg["model"]["revision"]
    model_dir = Path(snapshot_download(repo, revision=rev))
    report["model"] = {"repo": repo, "revision": rev, "snapshot_dir_name": model_dir.name}
    report["checks"]["model_revision_pinned"] = model_dir.name == rev
    encode_fn = cd.load_encode_fn(model_dir / "tokenizer.json")
    rows = {split: ec.load_split(cfg, data_root, split) for split in ec.SPLITS}
    ex = {split: ec.encode_split(rows[split], encode_fn, cfg["max_seq_len"]) for split in ec.SPLITS}
    report["tokens"] = {split: {src: cd.summarize(e) for src, e in by.items()} for split, by in ex.items()}
    report["checks"]["no_truncation"] = all(s["truncated_rows"] == 0 for by in report["tokens"].values()
                                            for s in by.values())
    if ec.is_v2(cfg):  # porsi per sumber selalu dicatat; batasnya hanya berlaku bila `caps` ada
        report["v2_caps"] = ec.check_v2_caps(cfg, rows["train"], ex["train"])
    return model_dir, rows, ex["train"], ex["valid"]


def load_model(cfg: dict, model_dir: Path, peft: bool):
    import torch
    from unsloth import FastLanguageModel

    # Batasi fraksi memori agar Windows/driver tidak meluapkan VRAM ke RAM (sysmem fallback) alih-alih OOM.
    torch.cuda.set_per_process_memory_fraction(cfg["feasibility"]["vram_headroom_fraction"])

    model, tok = FastLanguageModel.from_pretrained(model_name=str(model_dir), max_seq_length=cfg["max_seq_len"],
                                                   load_in_4bit=cfg["model"]["load_in_4bit"], dtype=None)
    if peft:
        lora = cfg["lora"]
        model = FastLanguageModel.get_peft_model(
            model, r=lora["r"], lora_alpha=lora["lora_alpha"], lora_dropout=lora["lora_dropout"], bias=lora["bias"],
            target_modules=lora["target_modules"], use_gradient_checkpointing=lora["use_gradient_checkpointing"],
            random_state=cfg["train"]["seed"])
    return model, tok


def template_check(tok, rows: dict, ex: dict, sources: tuple[str, ...] = ec.SOURCES, n: int = 8) -> bool:
    ok = True
    for src in sources:
        for r, e in list(zip(rows["train"][src], ex[src]))[:n]:
            ok &= tok.apply_chat_template(r["messages"], tokenize=False) == cd.render_chat(r["messages"])
            ok &= tok(cd.render_chat(r["messages"]), add_special_tokens=False)["input_ids"] == e["input_ids"]
    return ok


def valid_nll(model, valid_ex: dict, valid_srcs: tuple[str, ...] = ec.SOURCES) -> dict:
    m = {src: sq.probe_loss(model, valid_ex[src]) for src in valid_srcs}
    m["macro_valid_nll"] = ec.macro(m, sources=valid_srcs)
    return m


def save_adapter(model, folder: Path, cfg: dict) -> dict:
    model.save_pretrained(str(folder))
    p = folder / "adapter_config.json"
    acfg = json.loads(p.read_text(encoding="utf-8"))
    acfg.update({"base_model_name_or_path": cfg["model"]["repo"], "revision": cfg["model"]["revision"]})
    p.write_text(json.dumps(acfg, indent=2) + "\n", encoding="utf-8")
    return sq.file_hashes(folder)


def feasibility(cfg: dict, data_root: Path, out: Path, report: dict) -> None:
    import torch

    checks = report["checks"]
    t_srcs = ec.train_sources(cfg)
    model_dir, rows, train_ex, valid_ex = prepare(cfg, data_root, report)
    model, tok = load_model(cfg, model_dir, peft=True)
    checks["chat_template_and_ids_match"] = template_check(tok, rows, train_ex, sources=t_srcs)
    pad_id = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    collate = sq.make_collator(pad_id)
    total = torch.cuda.get_device_properties(0).total_memory
    limit = cfg["feasibility"]["vram_headroom_fraction"] * total
    longest = sorted((e for ex in train_ex.values() for e in ex), key=lambda e: -e["n_tokens"])
    model.train()
    tried, chosen = [], None
    for bs, acc in cfg["train"]["micro_batch_ladder"]:
        batch = {k: v.to(model.device) for k, v in collate(longest[:bs]).items()}
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        try:
            model(**batch).loss.backward()
            peak = torch.cuda.max_memory_reserved()
            tried.append({"micro_batch": bs, "grad_accum": acc, "seq_len": batch["input_ids"].shape[1],
                          "peak_reserved_bytes": peak, "fits": peak <= limit})
        except torch.OutOfMemoryError:
            tried.append({"micro_batch": bs, "grad_accum": acc, "seq_len": batch["input_ids"].shape[1], "oom": True,
                          "fits": False})
        model.zero_grad(set_to_none=True)
        del batch
        if tried[-1]["fits"]:
            chosen = [bs, acc]
            break
    report["ladder"] = {"vram_total_bytes": total, "limit_bytes": int(limit), "tried": tried, "chosen": chosen}
    checks["config_fits_vram"] = chosen is not None
    if chosen is None:
        raise MemoryError("tidak ada anak tangga micro-batch yang muat; konfigurasi perlu ditinjau")

    rng = random.Random(cfg["train"]["seed"])
    pool = [e for ex in train_ex.values() for e in ex]
    n = cfg["feasibility"]["throughput_micro_batches"]
    batches = [rng.sample(pool, chosen[0]) for _ in range(n + 1)]
    tokens, seconds = 0, 0.0
    for i, b in enumerate(batches):
        batch = {k: v.to(model.device) for k, v in collate(b).items()}
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        model(**batch).loss.backward()
        torch.cuda.synchronize()
        if i:  # batch pertama = pemanasan
            seconds += time.perf_counter() - t0
            tokens += int(batch["attention_mask"].sum())
        model.zero_grad(set_to_none=True)
    tps = tokens / seconds
    plan = ec.budget(cfg, train_ex)
    steps = cfg["train"].get("max_steps") or plan["optimizer_steps_by_ladder"][f"{chosen[0]}x{chosen[1]}"]
    n_evals = steps // cfg["selection"]["eval_every_steps"] + 2
    valid_tokens = sum(s["tokens_total"] for s in report["tokens"]["valid"].values())
    eta = plan["forward_tokens_budget"] / tps + n_evals * valid_tokens / (3 * tps)
    report["throughput"] = {"tokens_per_second": round(tps, 1), "micro_batches_measured": n,
                            "estimated_training_minutes": round(eta / 60, 1),
                            "note": "forward+backward tanpa langkah optimizer; perkiraan kasar"}
    report["budget"] = plan


def run_behavior(model, tok, probe_cfg: dict, prompts: list[dict], path: Path) -> dict:
    """Jawab soal QA-09 dan ringkas skornya. Teks jawaban hanya disimpan di folder run."""
    _, records = bp.run_gpu_probe(model, tok, prompts, probe_cfg["max_new_tokens"], probe_cfg["batch_size"])
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    return bc.summarize(prompts, [r["reply"] for r in records])


def probe_checkpoint(model, tok, step: int, probe_cfg: dict, dev_prompts: list[dict], valid_ref_med: float,
                     behavior: list[dict], e0_behavior: dict | None, out: Path) -> dict:
    """Probe QA-05 dan, bila ada, gerbang perilaku QA-09 untuk satu checkpoint."""
    psummary, precords = bp.run_gpu_probe(
        model, tok, dev_prompts,
        max_new_tokens=probe_cfg.get("max_new_tokens", 160),
        batch_size=probe_cfg.get("batch_size", 8),
    )
    passed, reasons = bp.probe_passes(
        psummary, valid_ref_med,
        min_length_ratio=probe_cfg.get("min_length_ratio", 0.5),
        min_english_rate=probe_cfg.get("min_english_rate", 1.0),
    )
    (out / f"probe-step-{step:05d}.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in precords), encoding="utf-8")
    compact = {k: v for k, v in psummary.items() if k != "per_prompt"}
    if behavior:
        compact["behavior"] = run_behavior(model, tok, probe_cfg, behavior, out / f"behavior-step-{step:05d}.jsonl")
        ok, why = bc.gate(compact["behavior"], e0_behavior)
        passed, reasons = passed and ok, reasons + why
    compact.update({"passed": passed, "reject_reasons": reasons})
    return compact


def train(cfg: dict, data_root: Path, out: Path, report: dict, micro: int, accum: int,
          no_probe: bool = False) -> None:
    import torch
    from transformers import TrainerCallback, set_seed

    checks, seed, sel = report["checks"], cfg["train"]["seed"], cfg["selection"]
    t_srcs, v_srcs = ec.train_sources(cfg), ec.valid_sources(cfg)
    if micro * accum != cfg["train"]["effective_batch_size"]:
        raise ec.E3Error(f"micro {micro} x accum {accum} != batch efektif {cfg['train']['effective_batch_size']}")
    model_dir, rows, train_ex, valid_ex = prepare(cfg, data_root, report)
    set_seed(seed)
    model, tok = load_model(cfg, model_dir, peft=True)
    checks["chat_template_and_ids_match"] = template_check(tok, rows, train_ex, sources=t_srcs)
    e0 = valid_nll(model, valid_ex, valid_srcs=v_srcs)  # LoRA B = 0 saat inisialisasi: sama dengan base E0
    report["e0_valid"] = e0

    probe_cfg = cfg.get("probe") if (ec.is_v2(cfg) and not no_probe) else None
    dev_prompts: list[dict] = []
    behavior: list[dict] = []
    valid_ref_med = 0.0
    if probe_cfg:
        dev_prompts = bp.load_dev_prompts(ec.REPO / probe_cfg["dev_cards"])
        valid_ref_med = ec.valid_reference_median_words(rows["valid"])
        report["probe_config"] = {**probe_cfg, "n_prompts": len(dev_prompts), "valid_ref_median_words": valid_ref_med}
        if "behavior_dev" in probe_cfg:
            behavior = bc.load_dev(ec.REPO / probe_cfg["behavior_dev"])
            report["e0_behavior"] = run_behavior(model, tok, probe_cfg, behavior, out / "behavior-step-00000.jsonl")
            print(f"[perilaku] E0: benar {report['e0_behavior']['total']:.3f}", flush=True)

    from datasets import Dataset
    from trl import SFTConfig, SFTTrainer

    ckpt_dir = out / "checkpoints"
    evals: list[dict] = []

    class ValidEval(TrainerCallback):
        def on_step_end(self, args, state, control, model=None, **kwargs):
            step = state.global_step
            if step % sel["eval_every_steps"] and step != state.max_steps:
                return
            if evals and evals[-1]["step"] == step:
                return
            m = valid_nll(model, valid_ex, valid_srcs=v_srcs)
            folder = ckpt_dir / f"step-{step:05d}"
            m.update({"step": step, "adapter_sha256": save_adapter(model, folder, cfg)})
            if probe_cfg:
                m["probe"] = probe_checkpoint(model, tok, step, probe_cfg, dev_prompts, valid_ref_med,
                                              behavior, report.get("e0_behavior"), out)
            evals.append(m)
            with open(out / "valid_evals.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(m) + "\n")
            src_str = " ".join(f"{s} {m[s]:.4f}" for s in v_srcs)
            probe_str = (f" | probe ok={m['probe']['passed']} med={m['probe']['median_words']:.1f}w "
                         f"en={m['probe']['english_rate']:.2f}") if probe_cfg else ""
            if behavior:
                probe_str += f" benar={m['probe']['behavior']['total']:.3f} {m['probe']['reject_reasons'] or ''}"
            print(f"[valid] langkah {step}: {src_str} macro {m['macro_valid_nll']:.4f}{probe_str}", flush=True)

    bf16 = torch.cuda.is_bf16_supported()
    t = cfg["train"]
    max_steps = t.get("max_steps")
    wanted = {"output_dir": str(out / "trainer"), "num_train_epochs": cfg["sampling"]["epochs"],
              "per_device_train_batch_size": micro, "gradient_accumulation_steps": accum,
              "learning_rate": t["learning_rate"], "lr_scheduler_type": t["lr_scheduler_type"],
              "warmup_ratio": t["warmup_ratio"], "weight_decay": t["weight_decay"], "optim": t["optim"],
              "max_grad_norm": t["max_grad_norm"], "logging_steps": t["logging_steps"], "seed": seed,
              "data_seed": seed, "bf16": bf16, "fp16": not bf16, "save_strategy": "no", "report_to": "none",
              "dataloader_num_workers": 0, "dataset_num_proc": 1, "remove_unused_columns": False,
              "dataset_kwargs": {"skip_prepare_dataset": True}, "max_length": cfg["max_seq_len"], "packing": False,
              # Default Trainer mengganti loss NaN/Inf dengan rerata sebelumnya di log; matikan agar log mentah.
              "logging_nan_inf_filter": False}
    if max_steps is not None:
        wanted["max_steps"] = max_steps
    kept, dropped = sq.filter_fields(SFTConfig, wanted)
    checks["raw_loss_logging"] = kept.get("logging_nan_inf_filter") is False
    report["sft_config"] = {"applied": {k: v for k, v in kept.items() if k != "output_dir"}, "dropped": dropped,
                            "precision": "bf16" if bf16 else "fp16", "micro_batch": micro, "grad_accum": accum}
    # Urutan tetap; diacak sampler dengan seed. `src` dipakai collator penghitung token aktual.
    ds = Dataset.from_list([{"src": i, **{k: e[k] for k in ("input_ids", "labels", "attention_mask")}}
                            for i, src in enumerate(t_srcs) for e in train_ex[src]])
    tok_arg = "processing_class" if "processing_class" in inspect.signature(SFTTrainer.__init__).parameters \
        else "tokenizer"
    seen: dict[str, int] = {}
    collate = ec.counting_collator(sq.make_collator(
        tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id), seen, sources=t_srcs)
    # Loss mentah setiap micro-batch dicek di compute_loss; NaN/Inf pertama menghentikan run sebelum backward.
    trainer = ec.guard_nonfinite_loss(SFTTrainer)(model=model, train_dataset=ds, data_collator=collate,
                                                  args=SFTConfig(**kept), callbacks=[ValidEval()], **{tok_arg: tok})
    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    try:
        trainer.train()
    except ec.NonFiniteLoss as e:
        checks["loss_finite"] = False
        report["evals"] = evals
        report["train"] = {"stopped": e.info, "seconds": round(time.perf_counter() - t0, 1),
                           "global_step": trainer.state.global_step,
                           "log": [h for h in trainer.state.log_history if "loss" in h]}
        raise
    checks["loss_guard_active"] = trainer.loss_guard_calls > 0
    plan = ec.budget(cfg, train_ex)
    expected = max_steps if max_steps is not None else plan["optimizer_steps_by_ladder"][f"{micro}x{accum}"]
    report["train"] = {"seconds": round(time.perf_counter() - t0, 1), "global_step": trainer.state.global_step,
                       "expected_steps": expected, "epochs": cfg["sampling"]["epochs"],
                       "max_steps": max_steps,
                       "unique_samples": plan["unique_samples"],
                       "times_each_sample_seen": None if max_steps is not None else plan["epochs"],
                       "target_tokens_actual": dict(seen),  # dihitung dari batch yang dikirim ke model
                       "target_tokens_budget": plan["target_tokens_by_source"],
                       "target_token_share": {s: round(v / max(sum(seen.values()), 1), 4) for s, v in seen.items()},
                       "log": [h for h in trainer.state.log_history if "loss" in h],
                       "peak_vram_allocated_bytes": torch.cuda.max_memory_allocated(),
                       "peak_vram_reserved_bytes": torch.cuda.max_memory_reserved()}
    deviations = []
    if trainer.state.global_step != expected:
        deviations.append(f"langkah optimizer {trainer.state.global_step}, perkiraan {expected}")
    if max_steps is None:
        for s in t_srcs:
            if seen.get(s, 0) != plan["target_tokens_by_source"][s]:
                deviations.append(f"token target {s} {seen.get(s, 0)}, anggaran {plan['target_tokens_by_source'][s]}")
    report["deviations"] = deviations
    bad_loss = ec.nonfinite_losses(report["train"]["log"])
    report["train"]["nonfinite_loss_steps"] = bad_loss
    checks["loss_finite"] = bool(report["train"]["log"]) and not bad_loss
    if max_steps is not None:
        checks["all_train_rows_seen"] = trainer.state.global_step == expected
    else:
        checks["all_train_rows_seen"] = trainer.state.epoch is not None and trainer.state.epoch >= plan["epochs"] - 1e-6

    report["evals"] = evals
    bad_valid = ec.nonfinite_steps(evals, sources=v_srcs)
    checks["valid_nll_finite"] = not bad_valid
    rejected_probe = [e["step"] for e in evals if probe_cfg and not e.get("probe", {}).get("passed")]
    best = ec.select_best(evals, sources=v_srcs, require_probe_ok=bool(probe_cfg))
    shutil.copytree(ckpt_dir / f"step-{best['step']:05d}", out / "adapter_best")
    valid_summary = {k: best[k] for k in (*v_srcs, "macro_valid_nll")}
    report["best"] = {"step": best["step"], "metric": sel["metric"], "valid": valid_summary,
                      "probe": best.get("probe"),
                      "adapter_sha256": sq.file_hashes(out / "adapter_best"),
                      "rejected_nonfinite_steps": bad_valid,
                      "rejected_probe_steps": rejected_probe}
    checks["model_improves_macro_over_e0"] = best["macro_valid_nll"] < e0["macro_valid_nll"]
    if not ec.is_v2(cfg):
        checks["e3_improves_macro_over_e0"] = checks["model_improves_macro_over_e0"]

    del trainer, model
    gc.collect()
    torch.cuda.empty_cache()
    tol = cfg["checks"]["reload_abs_tol"]
    # Jalur kernel sama dengan saat e0/best diukur (lihat sq.load_adapter_weights).
    reloaded, _ = load_model(cfg, model_dir, peft=True)
    e0_reload = valid_nll(reloaded, valid_ex, valid_srcs=v_srcs)  # LoRA B = 0: base baru
    sq.load_adapter_weights(reloaded, out / "adapter_best")
    adapter_reload = valid_nll(reloaded, valid_ex, valid_srcs=v_srcs)
    report["reload"] = {"e0_valid": e0_reload, "adapter_valid": adapter_reload}
    if not ec.is_v2(cfg):
        report["reload"]["e3_valid"] = adapter_reload
    checks["e0_base_loads_alone"] = all(abs(e0_reload[s] - e0[s]) <= tol for s in v_srcs)
    reload_ok = all(abs(adapter_reload[s] - best[s]) <= tol for s in v_srcs)
    checks["adapter_reloads_on_same_base"] = reload_ok
    if not ec.is_v2(cfg):
        checks["e3_adapter_reloads_on_same_base"] = reload_ok


def summary(report: dict) -> str:
    lines = [f"# {report['task']} `{report['mode']}` ({report.get('experiment_id', 'E3')}) · {report['status']}", ""]
    if report.get("ladder"):
        def tried(t: dict) -> str:
            peak = "OOM" if t.get("oom") else f"{t['peak_reserved_bytes'] / GIB:.2f} GiB"
            return f"{t['micro_batch']}x{t['grad_accum']} {peak}"
        lines.append(f"- Anak tangga terpilih: {report['ladder']['chosen']}; percobaan "
                     + "; ".join(tried(t) for t in report["ladder"]["tried"]))
    if report.get("throughput"):
        lines.append(f"- Throughput {report['throughput']['tokens_per_second']} token/s, perkiraan latih "
                     f"{report['throughput']['estimated_training_minutes']} menit")
    if report.get("v2_caps"):
        c = report["v2_caps"]
        lines.append(f"- Porsi v2: LIGHT giliran {c['light_share_turns']:.4f}, LIGHT token "
                     f"{c['light_share_tokens']:.4f}, synthetic giliran {c['synthetic_share_turns']:.4f}")
    if report.get("best"):
        b = report["best"]
        lines.append(f"- Checkpoint terbaik langkah {b['step']}: {b['valid']}; E0 {report.get('e0_valid')}")
    lines += ["", "| Cek | Hasil |", "| --- | --- |"]
    lines += [f"| {k} | {'lulus' if v else 'GAGAL'} |" for k, v in report["checks"].items()]
    if report.get("error"):
        lines += ["", "```text", report["error"], "```"]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("feasibility", "train"))
    ap.add_argument("--config", type=Path, default=TRAINING / "configs" / "e3.json")
    ap.add_argument("--data-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--feasibility", type=Path, help="report.json mode feasibility (wajib untuk train)")
    ap.add_argument("--plan", type=Path, help="rencana CPU ml02_plan run ini (wajib untuk v1 feasibility)")
    ap.add_argument("--ml01", type=Path, help="folder run ML-01 yang lulus di mesin ini (wajib untuk v1 feasibility)")
    ap.add_argument("--light-max-rank", type=int, help="potongan rank LIGHT (override data.light_max_rank)")
    ap.add_argument("--max-steps", type=int, help="batas langkah pilot (override train.max_steps)")
    ap.add_argument("--lr", type=float, help="learning rate pilot (override train.learning_rate)")
    ap.add_argument("--no-probe", action="store_true", help="nonaktifkan probe perilaku QA-05 saat train")
    args = ap.parse_args(argv)
    overrides = {"light_max_rank": args.light_max_rank, "max_steps": args.max_steps, "learning_rate": args.lr}
    has_overrides = any(v is not None for v in overrides.values())
    try:
        cfg = ec.load_e3_config(args.config, overrides=overrides)
        cfg_sha = ec.config_sha256(cfg) if has_overrides else cd.sha256_file(args.config)
    except (OSError, ValueError) as e:
        print(f"GAGAL: {e}")
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    task = cfg.get("task", "ML-02") if args.mode == "feasibility" else (
        "ML-11" if cfg["experiment_id"] == "E4" else "ML-06" if ec.is_v2(cfg) else "ML-03"
    )
    report = {"task": task, "mode": args.mode, "experiment_id": cfg["experiment_id"],
              "run_id": args.out.parent.name, "config_sha256": cfg_sha,
              "overrides": {k: v for k, v in overrides.items() if v is not None},
              "status": "running", "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "checks": {}}
    code = 1
    try:
        report["env"] = env_report.collect()
        try:  # gerbang antartahap diperiksa sebelum pekerjaan GPU apa pun
            gates = run_gates(args, report["config_sha256"], report["env"]["machine_id"], cfg=cfg)
        except ec.E3Error as e:
            report.update({"status": "blocked", "error": f"E3Error: {e}"})
            return code
        report["gates"] = {k: v for k, v in gates.items() if k != "chosen"}
        import unsloth  # noqa: F401 - harus diimpor sebelum transformers/trl
        if args.mode == "feasibility":
            feasibility(cfg, args.data_root, args.out, report)
        else:
            train(cfg, args.data_root, args.out, report, *gates["chosen"], no_probe=args.no_probe)
        report["status"] = "ok" if report["checks"] and all(report["checks"].values()) else "failed"
        code = 0 if report["status"] == "ok" else 1
    except ec.NonFiniteLoss as e:  # dihentikan penjaga loss: hasil gagal yang diketahui, bukan crash
        report["status"] = "failed"
        report["error"] = f"NonFiniteLoss: {e}"
    except Exception as e:  # noqa: BLE001 - dicatat di laporan
        oom = type(e).__name__ in ("OutOfMemoryError", "MemoryError")
        report["status"] = "oom" if oom else "error"
        report["error"] = "".join(traceback.format_exception(e))[-4000:]
        code = 3 if oom else 1
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        sq.write_json(args.out / "report.json", report)
        (args.out / "summary.md").write_text(summary(report), encoding="utf-8")
        print(summary(report))
    return code


def run_gates(args, cfg_sha: str, machine: str, cfg: dict | None = None) -> dict:
    """Gerbang antartahap. Untuk v1 wajib rencana CPU + ML-01; untuk v2 cukup feasibility sesi ini -> train."""
    v2 = cfg is not None and ec.is_v2(cfg)
    if args.mode == "feasibility":
        if v2:
            out: dict = {"session": "v2"}
            if args.plan is not None:
                ec.require_plan_pass(ec._load(args.plan), cfg_sha)
                out["plan"] = "ok"
            if args.ml01 is not None:
                out["ml01"] = ec.require_ml01_pass(args.ml01, machine)
            return out
        if args.plan is None or args.ml01 is None:
            raise ec.E3Error("mode feasibility butuh --plan (rencana CPU run ini) dan --ml01 (run ML-01 lulus)")
        ec.require_plan_pass(ec._load(args.plan), cfg_sha)
        return {"plan": "ok", "ml01": ec.require_ml01_pass(args.ml01, machine)}
    if args.feasibility is None:
        raise ec.E3Error("mode train butuh --feasibility (laporan feasibility lulus di mesin ini)")
    feas = ec._load(args.feasibility)
    chosen = ec.require_feasibility(feas, cfg_sha, machine, require_ml01=not v2)
    out = {"feasibility_run": Path(args.feasibility).parent.parent.name, "chosen": chosen}
    if "ml01" in feas.get("gates", {}):
        out["ml01"] = feas["gates"]["ml01"]
    return out


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
