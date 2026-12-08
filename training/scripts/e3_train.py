"""ML-02 (kelayakan GPU) dan ML-03 (latih E3 dan verifikasi artefak) dengan konfigurasi terkunci e3.json.

Mode `feasibility` (ML-02, bagian GPU):
  Forward+backward pada micro-batch terpanjang data train untuk setiap anak tangga
  `micro_batch_ladder` (batch efektif selalu sama), pilih yang pertama dengan puncak VRAM reserved
  <= headroom × VRAM total, lalu ukur throughput untuk perkiraan durasi. Menulis report.json dengan
  `chosen` = [micro_batch, grad_accum].

Mode `train` (ML-03):
  Latih E3 dengan anak tangga terpilih. Setiap `eval_every_steps` dan di langkah akhir: NLL valid per
  sumber (dibobot token) dan simpan adapter checkpoint. Pilih checkpoint dengan macro NLL terendah,
  salin ke adapter_best/, lalu verifikasi: base E0 dimuat sendiri (NLL valid sama dengan langkah 0) dan
  adapter terbaik dimuat ulang di atas base revisi yang sama (NLL valid sama dengan saat seleksi).

    python -I training/scripts/e3_train.py feasibility --data-root <clone> --out training/runs/<id>/ml02
    python -I training/scripts/e3_train.py train --data-root <clone> --out training/runs/<id>/ml03 \
           --feasibility training/runs/<id>/ml02/report.json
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
    return model_dir, rows, ex["train"], ex["valid"]


def load_model(cfg: dict, model_dir: Path, peft: bool):
    import torch
    from unsloth import FastLanguageModel

    # Driver Windows meluapkan VRAM ke RAM (sysmem fallback) alih-alih OOM, sehingga cache allocator yang
    # terfragmentasi oleh panjang batch berbeda tidak pernah dibersihkan dan latihan melambat ~4x lewat PCIe.
    # Dengan batas ini allocator membebaskan cache dan mencoba ulang sebelum melewati VRAM fisik.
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


def template_check(tok, rows: dict, ex: dict, n: int = 8) -> bool:
    ok = True
    for src in ec.SOURCES:
        for r, e in list(zip(rows["train"][src], ex[src]))[:n]:
            ok &= tok.apply_chat_template(r["messages"], tokenize=False) == cd.render_chat(r["messages"])
            ok &= tok(cd.render_chat(r["messages"]), add_special_tokens=False)["input_ids"] == e["input_ids"]
    return ok


def valid_nll(model, valid_ex: dict) -> dict:
    m = {src: sq.probe_loss(model, ex) for src, ex in valid_ex.items()}
    m["macro_valid_nll"] = ec.macro(m)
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
    model_dir, rows, train_ex, valid_ex = prepare(cfg, data_root, report)
    model, tok = load_model(cfg, model_dir, peft=True)
    checks["chat_template_and_ids_match"] = template_check(tok, rows, train_ex)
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
        raise MemoryError("tidak ada anak tangga micro-batch yang muat; konfigurasi E3 perlu ditinjau (ML-02)")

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
    steps = plan["optimizer_steps_by_ladder"][f"{chosen[0]}x{chosen[1]}"]
    n_evals = steps // cfg["selection"]["eval_every_steps"] + 2
    valid_tokens = sum(s["tokens_total"] for s in report["tokens"]["valid"].values())
    eta = plan["forward_tokens_budget"] / tps + n_evals * valid_tokens / (3 * tps)
    report["throughput"] = {"tokens_per_second": round(tps, 1), "micro_batches_measured": n,
                            "estimated_training_minutes": round(eta / 60, 1),
                            "note": "forward+backward tanpa langkah optimizer; perkiraan kasar"}
    report["budget"] = plan


def train(cfg: dict, data_root: Path, out: Path, report: dict, micro: int, accum: int) -> None:
    import torch
    from transformers import TrainerCallback, set_seed

    checks, seed, sel = report["checks"], cfg["train"]["seed"], cfg["selection"]
    if micro * accum != cfg["train"]["effective_batch_size"]:
        raise ec.E3Error(f"micro {micro} x accum {accum} != batch efektif {cfg['train']['effective_batch_size']}")
    model_dir, rows, train_ex, valid_ex = prepare(cfg, data_root, report)
    set_seed(seed)
    model, tok = load_model(cfg, model_dir, peft=True)
    checks["chat_template_and_ids_match"] = template_check(tok, rows, train_ex)
    e0 = valid_nll(model, valid_ex)  # LoRA B = 0 saat inisialisasi: sama dengan base E0
    report["e0_valid"] = e0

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
            m = valid_nll(model, valid_ex)
            folder = ckpt_dir / f"step-{step:05d}"
            m.update({"step": step, "adapter_sha256": save_adapter(model, folder, cfg)})
            evals.append(m)
            with open(out / "valid_evals.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(m) + "\n")
            print(f"[valid] langkah {step}: npc_v2 {m['npc_v2']:.4f} light {m['light']:.4f} "
                  f"macro {m['macro_valid_nll']:.4f}", flush=True)

    bf16 = torch.cuda.is_bf16_supported()
    t = cfg["train"]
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
    kept, dropped = sq.filter_fields(SFTConfig, wanted)
    checks["raw_loss_logging"] = kept.get("logging_nan_inf_filter") is False
    report["sft_config"] = {"applied": {k: v for k, v in kept.items() if k != "output_dir"}, "dropped": dropped,
                            "precision": "bf16" if bf16 else "fp16", "micro_batch": micro, "grad_accum": accum}
    # Urutan tetap; diacak sampler dengan seed. `src` dipakai collator penghitung token aktual.
    ds = Dataset.from_list([{"src": i, **{k: e[k] for k in ("input_ids", "labels", "attention_mask")}}
                            for i, src in enumerate(ec.SOURCES) for e in train_ex[src]])
    tok_arg = "processing_class" if "processing_class" in inspect.signature(SFTTrainer.__init__).parameters \
        else "tokenizer"
    seen: dict[str, int] = {}
    collate = ec.counting_collator(sq.make_collator(
        tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id), seen)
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
    expected = plan["optimizer_steps_by_ladder"][f"{micro}x{accum}"]
    report["train"] = {"seconds": round(time.perf_counter() - t0, 1), "global_step": trainer.state.global_step,
                       "expected_steps": expected, "epochs": cfg["sampling"]["epochs"],
                       "unique_samples": plan["unique_samples"], "times_each_sample_seen": plan["epochs"],
                       "target_tokens_actual": dict(seen),  # dihitung dari batch yang dikirim ke model
                       "target_tokens_budget": plan["target_tokens_by_source"],
                       "target_token_share": {s: round(v / max(sum(seen.values()), 1), 4) for s, v in seen.items()},
                       "log": [h for h in trainer.state.log_history if "loss" in h],
                       "peak_vram_allocated_bytes": torch.cuda.max_memory_allocated(),
                       "peak_vram_reserved_bytes": torch.cuda.max_memory_reserved()}
    deviations = []
    if trainer.state.global_step != expected:
        deviations.append(f"langkah optimizer {trainer.state.global_step}, perkiraan ML-02 {expected}")
    for s in ec.SOURCES:
        if seen.get(s, 0) != plan["target_tokens_by_source"][s]:
            deviations.append(f"token target {s} {seen.get(s, 0)}, anggaran ML-02 {plan['target_tokens_by_source'][s]}")
    report["deviations"] = deviations
    bad_loss = ec.nonfinite_losses(report["train"]["log"])
    report["train"]["nonfinite_loss_steps"] = bad_loss
    checks["loss_finite"] = bool(report["train"]["log"]) and not bad_loss
    checks["all_train_rows_seen"] = trainer.state.epoch is not None and trainer.state.epoch >= plan["epochs"] - 1e-6

    report["evals"] = evals
    bad_valid = ec.nonfinite_steps(evals)
    checks["valid_nll_finite"] = not bad_valid
    best = ec.select_best(evals)  # E3Error bila semua non-finite
    shutil.copytree(ckpt_dir / f"step-{best['step']:05d}", out / "adapter_best")
    report["best"] = {"step": best["step"], "metric": sel["metric"], "valid": {k: best[k] for k in
                      ("npc_v2", "light", "macro_valid_nll")}, "adapter_sha256": sq.file_hashes(out / "adapter_best"),
                      "rejected_nonfinite_steps": bad_valid}
    checks["e3_improves_macro_over_e0"] = best["macro_valid_nll"] < e0["macro_valid_nll"]

    del trainer, model
    gc.collect()
    torch.cuda.empty_cache()
    tol = cfg["checks"]["reload_abs_tol"]
    # Jalur kernel sama dengan saat e0/best diukur (lihat sq.load_adapter_weights).
    reloaded, _ = load_model(cfg, model_dir, peft=True)
    e0_reload = valid_nll(reloaded, valid_ex)  # LoRA B = 0: base baru
    sq.load_adapter_weights(reloaded, out / "adapter_best")
    e3_reload = valid_nll(reloaded, valid_ex)
    report["reload"] = {"e0_valid": e0_reload, "e3_valid": e3_reload}
    checks["e0_base_loads_alone"] = all(abs(e0_reload[s] - e0[s]) <= tol for s in ec.SOURCES)
    checks["e3_adapter_reloads_on_same_base"] = all(abs(e3_reload[s] - best[s]) <= tol for s in ec.SOURCES)


def summary(report: dict) -> str:
    lines = [f"# {report['task']} `{report['mode']}` · {report['status']}", ""]
    if report.get("ladder"):
        def tried(t: dict) -> str:
            peak = "OOM" if t.get("oom") else f"{t['peak_reserved_bytes'] / GIB:.2f} GiB"
            return f"{t['micro_batch']}x{t['grad_accum']} {peak}"
        lines.append(f"- Anak tangga terpilih: {report['ladder']['chosen']}; percobaan "
                     + "; ".join(tried(t) for t in report["ladder"]["tried"]))
    if report.get("throughput"):
        lines.append(f"- Throughput {report['throughput']['tokens_per_second']} token/s, perkiraan latih "
                     f"{report['throughput']['estimated_training_minutes']} menit")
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
    ap.add_argument("--plan", type=Path, help="rencana CPU ml02_plan run ini (wajib untuk feasibility)")
    ap.add_argument("--ml01", type=Path, help="folder run ML-01 yang lulus di mesin ini (wajib untuk feasibility)")
    args = ap.parse_args(argv)
    try:
        cfg = ec.load_e3_config(args.config)
    except (OSError, ValueError) as e:
        print(f"GAGAL: {e}")
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"task": "ML-02" if args.mode == "feasibility" else "ML-03", "mode": args.mode,
              "experiment_id": cfg["experiment_id"], "run_id": args.out.parent.name,
              "config_sha256": cd.sha256_file(args.config), "status": "running",
              "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "checks": {}}
    code = 1
    try:
        report["env"] = env_report.collect()
        try:  # gerbang antartahap diperiksa sebelum pekerjaan GPU apa pun
            gates = run_gates(args, report["config_sha256"], report["env"]["machine_id"])
        except ec.E3Error as e:
            report.update({"status": "blocked", "error": f"E3Error: {e}"})
            return code
        report["gates"] = {k: v for k, v in gates.items() if k != "chosen"}
        import unsloth  # noqa: F401 - harus diimpor sebelum transformers/trl
        if args.mode == "feasibility":
            feasibility(cfg, args.data_root, args.out, report)
        else:
            train(cfg, args.data_root, args.out, report, *gates["chosen"])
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


def run_gates(args, cfg_sha: str, machine: str) -> dict:
    """ML-02 GPU butuh rencana CPU lulus + ML-01 lulus di mesin ini; ML-03 butuh kelayakan ML-02 dari mesin ini."""
    if args.mode == "feasibility":
        if args.plan is None or args.ml01 is None:
            raise ec.E3Error("mode feasibility butuh --plan (rencana CPU run ini) dan --ml01 (run ML-01 lulus)")
        ec.require_plan_pass(ec._load(args.plan), cfg_sha)
        return {"plan": "ok", "ml01": ec.require_ml01_pass(args.ml01, machine)}
    if args.feasibility is None:
        raise ec.E3Error("mode train butuh --feasibility (laporan ML-02 lulus di mesin ini)")
    feas = ec._load(args.feasibility)
    chosen = ec.require_feasibility(feas, cfg_sha, machine)
    return {"feasibility_run": Path(args.feasibility).parent.parent.name, "ml01": feas["gates"]["ml01"],
            "chosen": chosen}


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
