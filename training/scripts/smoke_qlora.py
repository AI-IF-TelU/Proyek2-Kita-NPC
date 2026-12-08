"""ML-01: smoke run SFT QLoRA 4-bit (Unsloth + TRL) untuk membuktikan lingkungan GPU siap.

Langkah dan cek yang dicatat di <out>/report.json:
1. Lingkungan (OS, Python, GPU, driver, versi paket) dari env_report.py.
2. Snapshot model pada revisi terkunci; revisi yang dimuat harus sama dengan konfigurasi.
3. Fixture sintetis dibaca dan ditokenisasi dengan masking assistant (chat_data.py). Render dan token
   harus sama dengan chat template tokenizer HF.
4. Model dasar dimuat 4-bit, LoRA dipasang, lalu dilatih `max_steps` langkah. Loss per langkah,
   durasi, dan puncak VRAM dicatat.
5. Adapter disimpan, lalu dimuat ulang di atas base baru. Loss probe setelah muat ulang harus sama
   dengan loss probe model terlatih, dan berbeda dari loss probe base (E0).
6. Uji tekanan VRAM: satu forward+backward pada batch `vram_stress` sepanjang max_seq_len.

    python -I training/scripts/smoke_qlora.py --config training/configs/ml01_smoke.json --out training/runs/<id>
Override untuk konfigurasi lebih ringan bila OOM: --max-seq-len, --lora-r, --batch-size, --grad-accum,
--max-steps, --seed. Kode keluar: 0 lulus, 1 gagal/error, 3 OOM.
"""
from __future__ import annotations

import argparse
import dataclasses
import gc
import hashlib
import inspect
import json
import math
import re
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
TRAINING_DIR = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import chat_data as cd  # noqa: E402
import env_report  # noqa: E402

REQUIRED_KEYS = {"model": ("repo", "revision", "load_in_4bit"), "data": ("train", "probe_rows"),
                 "lora": ("r", "lora_alpha", "lora_dropout", "bias", "target_modules", "use_gradient_checkpointing"),
                 "train": ("seed", "max_steps", "per_device_train_batch_size", "gradient_accumulation_steps",
                           "learning_rate", "warmup_steps", "lr_scheduler_type", "weight_decay", "optim",
                           "logging_steps"),
                 "vram_stress": ("batch_size", "seq_len"), "checks": ("reload_abs_tol", "repeat_loss_abs_tol")}
OVERRIDES = {"max_seq_len": ("max_seq_len",), "lora_r": ("lora", "r"), "max_steps": ("train", "max_steps"),
             "seed": ("train", "seed"), "batch_size": ("train", "per_device_train_batch_size"),
             "grad_accum": ("train", "gradient_accumulation_steps")}


class ConfigError(ValueError):
    pass


def load_config(path: Path, overrides: dict | None = None) -> dict:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    for section, keys in REQUIRED_KEYS.items():
        missing = [k for k in keys if k not in cfg.get(section, {})]
        if missing:
            raise ConfigError(f"{path}: {section} kurang {missing}")
    if not re.fullmatch(r"[0-9a-f]{40}", str(cfg["model"]["revision"])):
        raise ConfigError("model.revision harus hash commit 40 karakter, bukan nama branch")
    if not isinstance(cfg.get("max_seq_len"), int) or cfg["max_seq_len"] <= 0:
        raise ConfigError("max_seq_len harus bilangan bulat positif")
    for name, value in (overrides or {}).items():
        if value is None:
            continue
        *parents, leaf = OVERRIDES[name]
        node = cfg
        for p in parents:
            node = node[p]
        node[leaf] = value
        if name == "lora_r":
            cfg["lora"]["lora_alpha"] = value  # alpha = r, sama dengan konfigurasi dasar
        if name == "max_seq_len":
            cfg["vram_stress"]["seq_len"] = value
    return cfg


def config_sha256(cfg: dict) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True).encode("utf-8")).hexdigest()


def resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else TRAINING_DIR / p


def filter_fields(cls, wanted: dict) -> tuple[dict, list[str]]:
    """Pisahkan argumen yang dikenal dataclass (mis. SFTConfig versi terpasang) dari yang tidak."""
    names = {f.name for f in dataclasses.fields(cls)}
    return {k: v for k, v in wanted.items() if k in names}, sorted(k for k in wanted if k not in names)


def write_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def make_collator(pad_id: int):
    import torch

    def collate(batch: list[dict]) -> dict:
        n = max(len(b["input_ids"]) for b in batch)
        pad = lambda seq, v: list(seq) + [v] * (n - len(seq))  # noqa: E731
        return {"input_ids": torch.tensor([pad(b["input_ids"], pad_id) for b in batch]),
                "labels": torch.tensor([pad(b["labels"], cd.IGNORE) for b in batch]),
                "attention_mask": torch.tensor([pad(b["attention_mask"], 0) for b in batch])}
    return collate


def probe_loss(model, examples: list[dict]) -> float:
    """Rerata NLL per token target, dibobot jumlah token (satu contoh per forward, tanpa padding)."""
    import torch

    was_training = model.training
    model.eval()
    total, count = 0.0, 0
    with torch.no_grad():
        for e in examples:
            ids = torch.tensor([e["input_ids"]], device=model.device)
            labels = torch.tensor([e["labels"]], device=model.device)
            n = sum(1 for x in e["labels"][1:] if x != cd.IGNORE)  # label digeser satu posisi oleh model
            out = model(input_ids=ids, attention_mask=torch.ones_like(ids), labels=labels)
            total += float(out.loss) * n
            count += n
    if was_training:
        model.train()
    return total / count


def load_adapter_weights(model, adapter_dir: Path) -> None:
    """Muat bobot adapter tersimpan ke model hasil FastLanguageModel.get_peft_model.

    Reload harus lewat jalur kernel yang sama dengan saat probe diukur (LoRA fused Unsloth). Base polos +
    PeftModel standar memberi selisih bf16 ~0.005 loss walau bobotnya identik (diukur di RTX 5060 Ti).
    """
    from peft import set_peft_model_state_dict
    from safetensors.torch import load_file

    res = set_peft_model_state_dict(model, load_file(str(adapter_dir / "adapter_model.safetensors")))
    if res.unexpected_keys:
        raise RuntimeError(f"kunci adapter tidak cocok dengan model: {res.unexpected_keys[:5]}")


def file_hashes(folder: Path) -> dict:
    return {p.name: cd.sha256_file(p) for p in sorted(folder.iterdir()) if p.is_file()}


def run(cfg: dict, out: Path, report: dict) -> None:
    checks = report["checks"]
    report["env"] = env_report.collect()
    import torch

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA tidak tersedia untuk torch; periksa driver dan build torch (setup_env.ps1)")
    from huggingface_hub import snapshot_download

    repo, rev, max_len = cfg["model"]["repo"], cfg["model"]["revision"], cfg["max_seq_len"]
    model_dir = Path(snapshot_download(repo, revision=rev))
    report["model"] = {"repo": repo, "revision": rev, "snapshot_dir_name": model_dir.name}
    checks["model_revision_pinned"] = model_dir.name == rev

    encode_fn = cd.load_encode_fn(model_dir / "tokenizer.json")
    files, rows = [], []
    for p in cfg["data"]["train"]:
        path = resolve(p)
        part = cd.load_jsonl(path)
        files.append({"path": p, "sha256": cd.sha256_file(path), "rows": len(part)})
        rows += part
    examples = [cd.encode(r["messages"], encode_fn, max_len) for r in rows]
    report["data"] = {"files": files, **cd.summarize(examples)}
    checks["no_boundary_tokens"] = report["data"]["boundary_tokens"] == 0
    checks["no_truncation"] = report["data"]["truncated_rows"] == 0

    import unsloth  # noqa: F401 - harus diimpor sebelum transformers/trl agar patch Unsloth aktif
    from unsloth import FastLanguageModel
    from transformers import set_seed

    seed = cfg["train"]["seed"]
    set_seed(seed)
    model, tok = FastLanguageModel.from_pretrained(model_name=str(model_dir), max_seq_length=max_len,
                                                   load_in_4bit=cfg["model"]["load_in_4bit"], dtype=None)
    checks["chat_template_matches_render"] = all(
        tok.apply_chat_template(r["messages"], tokenize=False) == cd.render_chat(r["messages"]) for r in rows)
    checks["tokenizer_ids_match"] = all(
        tok(cd.render_chat(r["messages"]), add_special_tokens=False)["input_ids"] == e["input_ids"]
        for r, e in zip(rows, examples) if not e["truncated"])
    pad_id = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id

    lora = cfg["lora"]
    model = FastLanguageModel.get_peft_model(
        model, r=lora["r"], lora_alpha=lora["lora_alpha"], lora_dropout=lora["lora_dropout"], bias=lora["bias"],
        target_modules=lora["target_modules"], use_gradient_checkpointing=lora["use_gradient_checkpointing"],
        random_state=seed)
    probe = examples[:cfg["data"]["probe_rows"]]
    base_probe = probe_loss(model, probe)  # LoRA B = 0 saat inisialisasi, jadi sama dengan base (E0)

    from datasets import Dataset
    from trl import SFTConfig, SFTTrainer

    bf16 = torch.cuda.is_bf16_supported()
    t = cfg["train"]
    wanted = {"output_dir": str(out / "trainer"), "max_steps": t["max_steps"],
              "per_device_train_batch_size": t["per_device_train_batch_size"],
              "gradient_accumulation_steps": t["gradient_accumulation_steps"], "learning_rate": t["learning_rate"],
              "warmup_steps": t["warmup_steps"], "lr_scheduler_type": t["lr_scheduler_type"],
              "weight_decay": t["weight_decay"], "optim": t["optim"], "logging_steps": t["logging_steps"],
              "seed": seed, "data_seed": seed, "bf16": bf16, "fp16": not bf16, "save_strategy": "no",
              "report_to": "none", "dataloader_num_workers": 0, "dataset_num_proc": 1,
              "remove_unused_columns": False, "dataset_kwargs": {"skip_prepare_dataset": True},
              "max_length": max_len, "packing": False,
              # Default Trainer mengganti loss NaN/Inf dengan rerata sebelumnya di log; matikan agar log mentah.
              "logging_nan_inf_filter": False}
    kept, dropped = filter_fields(SFTConfig, wanted)
    checks["raw_loss_logging"] = kept.get("logging_nan_inf_filter") is False
    report["sft_config"] = {"applied": {k: v for k, v in kept.items() if k != "output_dir"}, "dropped": dropped,
                            "precision": "bf16" if bf16 else "fp16"}
    ds = Dataset.from_list([{k: e[k] for k in ("input_ids", "labels", "attention_mask")} for e in examples])
    tok_arg = "processing_class" if "processing_class" in inspect.signature(SFTTrainer.__init__).parameters \
        else "tokenizer"
    trainer = SFTTrainer(model=model, train_dataset=ds, data_collator=make_collator(pad_id),
                         args=SFTConfig(**kept), **{tok_arg: tok})

    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    trainer.train()
    seconds = time.perf_counter() - t0
    losses = [h["loss"] for h in trainer.state.log_history if "loss" in h]
    tokens_seen = (sum(e["n_tokens"] for e in examples) / len(examples)) * t["per_device_train_batch_size"] \
        * t["gradient_accumulation_steps"] * t["max_steps"]
    report["train"] = {"losses": losses, "steps": trainer.state.global_step, "seconds": round(seconds, 2),
                       "approx_tokens_per_second": round(tokens_seen / seconds, 1),
                       "peak_vram_allocated_bytes": torch.cuda.max_memory_allocated(),
                       "peak_vram_reserved_bytes": torch.cuda.max_memory_reserved()}
    checks["loss_finite"] = bool(losses) and all(math.isfinite(x) for x in losses)
    checks["loss_decreased"] = bool(losses) and losses[-1] < losses[0]
    trained_probe = probe_loss(model, probe)

    adapter_dir = out / "adapter"
    model.save_pretrained(str(adapter_dir))
    cfg_path = adapter_dir / "adapter_config.json"
    acfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    acfg.update({"base_model_name_or_path": repo, "revision": rev})  # bukan path lokal, agar portabel
    cfg_path.write_text(json.dumps(acfg, indent=2) + "\n", encoding="utf-8")
    report["adapter"] = {"dir": "adapter", "sha256": file_hashes(adapter_dir)}

    stress = cfg["vram_stress"]
    model.train()
    g = torch.Generator().manual_seed(seed)
    x = torch.randint(0, tok.vocab_size, (stress["batch_size"], stress["seq_len"]), generator=g).to(model.device)
    torch.cuda.reset_peak_memory_stats()
    try:
        model(input_ids=x, attention_mask=torch.ones_like(x), labels=x).loss.backward()
        report["vram_stress"] = {**stress, "status": "ok", "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
                                 "peak_reserved_bytes": torch.cuda.max_memory_reserved()}
    except torch.OutOfMemoryError as e:
        report["vram_stress"] = {**stress, "status": "oom", "error": str(e)[:500]}
    model.zero_grad(set_to_none=True)
    checks["vram_stress_fits"] = report["vram_stress"]["status"] == "ok"

    del trainer, model, x
    gc.collect()
    torch.cuda.empty_cache()
    set_seed(seed)
    base, _ = FastLanguageModel.from_pretrained(model_name=str(model_dir), max_seq_length=max_len,
                                                load_in_4bit=cfg["model"]["load_in_4bit"], dtype=None)
    reloaded = FastLanguageModel.get_peft_model(
        base, r=lora["r"], lora_alpha=lora["lora_alpha"], lora_dropout=lora["lora_dropout"], bias=lora["bias"],
        target_modules=lora["target_modules"], use_gradient_checkpointing=lora["use_gradient_checkpointing"],
        random_state=seed)
    base_reloaded = probe_loss(reloaded, probe)  # LoRA B = 0: base baru, jalur kernel sama dengan base_probe
    load_adapter_weights(reloaded, adapter_dir)
    reloaded_probe = probe_loss(reloaded, probe)
    tol = cfg["checks"]["reload_abs_tol"]
    report["probe"] = {"rows": len(probe), "base": base_probe, "trained": trained_probe,
                       "base_reloaded": base_reloaded, "adapter_reloaded": reloaded_probe}
    checks["base_reload_matches"] = abs(base_reloaded - base_probe) <= tol
    checks["adapter_reload_matches"] = abs(reloaded_probe - trained_probe) <= tol
    checks["adapter_changes_model"] = abs(trained_probe - base_probe) > tol

    prompt = rows[0]["messages"][:-1]  # sampai pesan user terakhir
    ids = tok.apply_chat_template(prompt, add_generation_prompt=True, return_tensors="pt").to(reloaded.device)
    with torch.no_grad():
        gen = reloaded.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=48,
                                do_sample=False)
    report["sample_generation"] = {"example_id": rows[0]["example_id"],
                                   "text": tok.decode(gen[0][ids.shape[1]:], skip_special_tokens=True)}


def summary_md(report: dict) -> str:
    gib = lambda b: f"{b / 2**30:.2f} GiB" if isinstance(b, (int, float)) else "-"  # noqa: E731
    env, tr, st = report.get("env", {}), report.get("train", {}), report.get("vram_stress", {})
    gpu = (env.get("nvidia_smi", {}).get("gpus") or [{}])[0]
    lines = [f"# ML-01 smoke run `{report['run_id']}`", "",
             f"- Status: **{report['status']}**",
             f"- OS / Python: {env.get('os', '-')} / {env.get('python', '-')}",
             f"- GPU / driver / CUDA driver: {gpu.get('name', '-')} / {gpu.get('driver_version', '-')} / "
             f"{env.get('nvidia_smi', {}).get('driver_cuda_version', '-')}",
             f"- Paket: " + ", ".join(f"{k} {v}" for k, v in env.get("packages", {}).items()),
             f"- Model: {report.get('model', {}).get('repo', '-')} @ {report.get('model', {}).get('revision', '-')}",
             f"- Presisi: {report.get('sft_config', {}).get('precision', '-')}, config sha256 "
             f"`{report['config_sha256'][:12]}…`",
             f"- Loss awal → akhir: {tr.get('losses', ['-'])[0]} → {tr.get('losses', ['-'])[-1]} "
             f"({tr.get('steps', '-')} langkah, {tr.get('seconds', '-')} s)",
             f"- Puncak VRAM latih (allocated/reserved): {gib(tr.get('peak_vram_allocated_bytes'))} / "
             f"{gib(tr.get('peak_vram_reserved_bytes'))}",
             f"- Uji tekanan {st.get('batch_size', '-')}×{st.get('seq_len', '-')}: {st.get('status', '-')}, "
             f"reserved {gib(st.get('peak_reserved_bytes'))}",
             "", "| Cek | Hasil |", "| --- | --- |"]
    lines += [f"| {k} | {'lulus' if v else 'GAGAL'} |" for k, v in report["checks"].items()]
    if report.get("error"):
        lines += ["", "```text", report["error"], "```"]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(TRAINING_DIR / "configs" / "ml01_smoke.json"))
    ap.add_argument("--out", required=True)
    for name in OVERRIDES:
        ap.add_argument(f"--{name.replace('_', '-')}", type=int, dest=name)
    args = ap.parse_args(argv)
    try:
        cfg = load_config(Path(args.config), {k: getattr(args, k) for k in OVERRIDES})
    except (OSError, ValueError) as e:
        print(f"GAGAL: konfigurasi: {e}")
        return 1
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report = {"task": "ML-01", "run_id": out.name, "status": "running",
              "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "config": cfg, "config_sha256": config_sha256(cfg), "checks": {}}
    code = 1
    try:
        run(cfg, out, report)
        report["status"] = "ok" if report["checks"] and all(report["checks"].values()) else "failed"
        code = 0 if report["status"] == "ok" else 1
    except Exception as e:  # noqa: BLE001 - semua kegagalan dicatat di laporan
        oom = type(e).__name__ == "OutOfMemoryError"
        report["status"] = "oom" if oom else "error"
        report["error"] = "".join(traceback.format_exception(e))[-4000:]
        if oom:
            report["hint"] = "Ulangi dengan konfigurasi lebih ringan, mis. --batch-size 1 --grad-accum 4 atau " \
                             "--max-seq-len 1024, lalu catat perubahannya di progres ML-01."
        code = 3 if oom else 1
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        write_json(out / "report.json", report)
        (out / "summary.md").write_text(summary_md(report), encoding="utf-8")
    print(summary_md(report))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
