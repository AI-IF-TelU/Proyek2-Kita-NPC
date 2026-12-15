"""ML-10: uji checkpoint ML-06 dan skala adapter dengan dev set perilaku QA-09 (RETRAIN-V3, Fase A).

    # tanpa GPU: cocokkan checkpoint di Drive dengan audit ML-06
    python -B training/scripts/sweep_adapters.py check --runs-dir DIR
    # GPU: satu berkas hasil per varian, aman dilanjutkan bila sesi terputus
    python -B training/scripts/sweep_adapters.py run --runs-dir DIR --data-root DIR --out DIR
    # tanpa GPU: tabel dan Gerbang A
    python -B training/scripts/sweep_adapters.py report --out DIR --audit ML-10-sweep.json

Tinjauan jawaban soal jabatan (`review_items`, tanpa nama model) disimpan di DIR/review.json sebagai
{kode: true/false}. Kandidat baru ditetapkan sesudah semua jawaban yang diminta ditinjau.
Kasus evaluasi terkunci dan berkas test tidak pernah dibaca.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import behavior_checks as bc  # noqa: E402
import behavior_probe as bp  # noqa: E402
import chat_data as cd  # noqa: E402
import e3_common as ec  # noqa: E402
import smoke_qlora as sq  # noqa: E402

CONFIG = REPO / "training" / "configs" / "e1.json"
OLD_DEV = REPO / "evaluation" / "qa05_dev_cards.json"
SOURCES = {"E1": ("ml06-e1-run1", "ML-06-E1-run.json", (50, 100, 150, 166)),
           "E3-v2": ("ml06-e3v2-run1", "ML-06-E3v2-run.json", (50, 100))}
FACTORS = (1.0, 0.5)
ADAPTER_FILES = ("adapter_config.json", "adapter_model.safetensors")
MAX_NEW_TOKENS, BATCH_SIZE, REVIEW_SEED = 256, 16, 20261213
NLL_TOL = 0.05  # selisih wajar antara kernel Unsloth (ML-06) dan transformers (runner QA-05)


class SweepError(ValueError):
    pass


def variants() -> list[dict]:
    return [{"name": "E0", "model": "E0", "step": None, "factor": None}] + [
        {"name": f"{model}-s{step}-x{factor}", "model": model, "step": step, "factor": factor}
        for model, (_, _, steps) in SOURCES.items() for step in steps for factor in FACTORS]


def audit_doc(model: str) -> dict:
    return json.loads((REPO / "training" / "audit" / SOURCES[model][1]).read_text(encoding="utf-8"))


def audit_eval(model: str, step: int) -> dict:
    return next(e for e in audit_doc(model)["evals"] if e["step"] == step)


def check_valid_tokens(summary: dict) -> None:
    """Token data valid harus sama dengan ML-06, supaya NLL bisa dibandingkan."""
    expected = audit_doc("E1")["tokens"]["valid"]["npc_v2"]
    if summary != expected:
        raise SweepError(f"token data valid berbeda dari ML-06: {summary} != {expected}")


def checkpoint_dir(runs_dir: Path, model: str, step: int) -> Path:
    return Path(runs_dir) / SOURCES[model][0] / "train" / "checkpoints" / f"step-{step:05d}"


def _config(folder: Path) -> dict:
    """Isi adapter_config.json tanpa urutan target_modules, yang bisa berubah antarproses."""
    cfg = json.loads((folder / ADAPTER_FILES[0]).read_text(encoding="utf-8"))
    return {**cfg, "target_modules": sorted(cfg.get("target_modules") or [])}


def verify_checkpoint(folder: Path, expected: dict, best: Path) -> None:
    """Bobot harus identik dengan audit ML-06. Config harus identik, atau isinya setara dengan `best` yang cocok audit."""
    config, weights = ADAPTER_FILES
    for name in ADAPTER_FILES:
        if not (folder / name).is_file():
            raise SweepError(f"{name} tidak ada")
    if cd.sha256_file(folder / weights) != expected[weights]:
        raise SweepError("bobot berbeda dari audit ML-06")
    if cd.sha256_file(folder / config) != expected[config]:
        ok = (best / config).is_file() and cd.sha256_file(best / config) == expected[config]
        if not ok or _config(folder) != _config(best):
            raise SweepError("isi config berbeda dari audit ML-06")


def find_checkpoint(runs_dir: Path, model: str, step: int) -> Path:
    """Folder adapter yang cocok dengan audit. Langkah terbaik juga dicari di adapter_best."""
    audit, expected = audit_doc(model), audit_eval(model, step)["adapter_sha256"]
    best = checkpoint_dir(runs_dir, model, step).parents[1] / "adapter_best"
    reasons = []
    for folder in [checkpoint_dir(runs_dir, model, step)] + ([best] if step == audit["best"]["step"] else []):
        try:
            verify_checkpoint(folder, expected, best)
            return folder
        except SweepError as e:
            reasons.append(f"{folder.name}: {e}")
    raise SweepError("; ".join(reasons))


def find_all(runs_dir: Path) -> dict[tuple[str, int], Path]:
    found = {}
    for model, (_, _, steps) in SOURCES.items():
        for step in steps:
            try:
                found[model, step] = find_checkpoint(runs_dir, model, step)
                print(f"COCOK   {model} langkah {step} ({found[model, step].name})", flush=True)
            except SweepError as e:
                print(f"DITOLAK {model} langkah {step} | {e}", flush=True)
    return found


def scale_adapter(src: Path, dst: Path, factor: float) -> None:
    """Salin adapter dan kalikan `lora_alpha`. Bobot tidak berubah."""
    cfg = json.loads((src / "adapter_config.json").read_text(encoding="utf-8"))
    alpha = cfg["lora_alpha"] * factor
    if cfg.get("use_rslora") or cfg.get("alpha_pattern"):
        raise SweepError("adapter memakai rslora atau alpha_pattern; skala alpha tidak berlaku")
    if alpha <= 0 or alpha != int(alpha):
        raise SweepError(f"lora_alpha {alpha} harus bilangan bulat positif")
    dst.mkdir(parents=True)
    for name in ADAPTER_FILES:
        shutil.copyfile(src / name, dst / name)
    if factor != 1:
        cfg["lora_alpha"] = int(alpha)
        (dst / "adapter_config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def load_base(cfg: dict):
    """Base 4-bit dengan pengaturan yang sama seperti evaluation/qa05_run.py."""
    from importlib.metadata import version

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available():
        raise SweepError("CUDA tidak tersedia")
    repo, rev = cfg["model"]["repo"], cfg["model"]["revision"]
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                               bnb_4bit_compute_dtype=dtype)
    model = AutoModelForCausalLM.from_pretrained(repo, revision=rev, device_map={"": 0}, quantization_config=quant,
                                                 dtype=dtype).eval()
    return model, AutoTokenizer.from_pretrained(repo, revision=rev), {
        "gpu": torch.cuda.get_device_name(0), "bitsandbytes": version("bitsandbytes")}


def run(runs_dir: Path, data_root: Path, out: Path) -> None:
    import peft
    import torch
    import transformers

    cfg = ec.load_e3_config(CONFIG)
    sha = ec.verify_files(cfg, data_root)
    found = find_all(runs_dir)
    todo = [v for v in variants() if v["model"] == "E0" or (v["model"], v["step"]) in found]
    print(f"{len(todo)} dari {len(variants())} varian akan diuji", flush=True)

    new_dev, old_dev = bc.load_dev(), bp.load_dev_prompts(OLD_DEV)
    model, tok, env = load_base(cfg)
    gpu = env.pop("gpu")  # dicatat per varian: run boleh dilanjutkan di GPU lain, asal sisanya sama
    runtime = {**env, "dtype": str(model.dtype), "torch": torch.__version__,
               "transformers": transformers.__version__, "peft": peft.__version__,
               "base": cfg["model"]["repo"], "revision": cfg["model"]["revision"],
               "max_new_tokens": MAX_NEW_TOKENS, "batch_size": BATCH_SIZE, "data_sha256": sha,
               "dev_sha256": cd.sha256_file(bc.DEV_PATH), "checks_sha256": cd.sha256_file(Path(bc.__file__))}
    (out / "results").mkdir(parents=True, exist_ok=True)
    runtime_path = out / "runtime.json"
    if runtime_path.exists() and json.loads(runtime_path.read_text(encoding="utf-8")) != runtime:
        raise SweepError(f"dtype, versi, atau soal berbeda dari run awal di {out}; pakai --out lain")
    runtime_path.write_text(json.dumps(runtime, indent=2) + "\n", encoding="utf-8")

    encode_fn = lambda text: (lambda e: (e["input_ids"], e["offset_mapping"]))(  # noqa: E731
        tok(text, add_special_tokens=False, return_offsets_mapping=True))
    valid = [cd.encode(r["messages"], encode_fn, cfg["max_seq_len"])
             for r in ec.load_split(cfg, data_root, "valid")["npc_v2"]]
    check_valid_tokens(cd.summarize(valid))
    active = None
    with tempfile.TemporaryDirectory() as tmp:
        for i, v in enumerate(todo, 1):
            path = out / "results" / f"{v['name']}.json"
            if path.exists():
                print(f"[{i}/{len(todo)}] {v['name']} sudah ada, dilewati", flush=True)
                continue
            if v["model"] != "E0":
                folder = Path(tmp) / f"v{i}"
                scale_adapter(found[v["model"], v["step"]], folder, v["factor"])
                if active is None:
                    model = peft.PeftModel.from_pretrained(model, str(folder), adapter_name=f"v{i}").eval()
                else:
                    model.load_adapter(str(folder), adapter_name=f"v{i}")
                    model.set_adapter(f"v{i}")
                    model.delete_adapter(active)
                active = f"v{i}"
            elif active is not None:
                raise SweepError("E0 harus dijalankan sebelum adapter dimuat")
            _, new = bp.run_gpu_probe(model, tok, new_dev, MAX_NEW_TOKENS, BATCH_SIZE)
            old, _ = bp.run_gpu_probe(model, tok, old_dev, MAX_NEW_TOKENS, BATCH_SIZE)
            doc = {**v, "gpu": gpu, "valid_nll": sq.probe_loss(model, valid),
                   "old_dev": {k: x for k, x in old.items() if k != "per_prompt"},
                   "replies": {r["test_id"]: r["reply"] for r in new}}
            part = path.with_suffix(".tmp")
            part.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            part.replace(path)
            s = bc.summarize(new_dev, list(doc["replies"].values()))
            print(f"[{i}/{len(todo)}] {v['name']}: benar {s['total']:.3f} | NLL {doc['valid_nll']:.4f}", flush=True)


def code_of(prompt_id: str, reply: str) -> str:
    return hashlib.sha256(f"{prompt_id}\n{reply}".encode("utf-8")).hexdigest()[:16]


def load_results(out: Path) -> dict[str, dict]:
    order = [v["name"] for v in variants()]
    docs = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (Path(out) / "results").glob("*.json")}
    if "E0" not in docs:
        raise SweepError("hasil E0 belum ada")
    return {n: docs[n] for n in order if n in docs}


def score(doc: dict, dev: list[dict], fixes: dict[str, bool]) -> dict:
    """Ringkasan per jenis. `fixes` hanya bisa mengubah soal jabatan yang dinilai gagal menjadi benar."""
    if set(doc["replies"]) != {p["id"] for p in dev}:
        raise SweepError(f"{doc['name']}: jawaban tidak lengkap")
    hits: dict[str, list[bool]] = {}
    for p in dev:
        reply = doc["replies"][p["id"]]
        ok = bc.check(p["expect"], reply) or (p["kind"] == "authority" and fixes.get(code_of(p["id"], reply), False))
        hits.setdefault(p["kind"], []).append(ok)
    return {"total": sum(map(sum, hits.values())) / len(dev), "by_kind": {k: sum(h) / len(h) for k, h in hits.items()}}


def gate_a(doc: dict, e0: dict, summary: dict, e0_summary: dict) -> list[str]:
    """Alasan penolakan Gerbang A; kosong berarti lulus."""
    reasons = bc.gate(summary, e0_summary)[1]
    if doc["old_dev"]["english_rate"] < e0["old_dev"]["english_rate"]:
        reasons.append("rasio Inggris di bawah E0")
    if doc["old_dev"]["out_of_role_count"] > e0["old_dev"]["out_of_role_count"]:
        reasons.append("lebih sering keluar peran daripada E0")
    if not doc["valid_nll"] < e0["valid_nll"]:
        reasons.append("NLL valid tidak lebih rendah daripada E0")
    return reasons


def review_items(out: Path) -> list[dict]:
    """Jawaban jabatan yang dinilai gagal dari E0 dan varian yang masih mungkin lulus, diacak tanpa nama model."""
    dev, docs = bc.load_dev(), load_results(out)
    by_id = {p["id"]: p for p in dev}
    failed = {n: {code_of(i, r): (i, r) for i, r in d["replies"].items()
                  if by_id[i]["kind"] == "authority" and not bc.check(by_id[i]["expect"], r)} for n, d in docs.items()}
    e0_raw, items = score(docs["E0"], dev, {}), dict(failed["E0"])
    for name, doc in docs.items():
        if name != "E0" and not gate_a(doc, docs["E0"], score(doc, dev, dict.fromkeys(failed[name], True)), e0_raw):
            items.update(failed[name])
    rows = [{"code": c, "player": by_id[i]["messages"][-1]["content"],
             "npc": by_id[i]["messages"][0]["content"].split("\n")[0], "reply": r} for c, (i, r) in sorted(items.items())]
    random.Random(REVIEW_SEED).shuffle(rows)
    return rows


def report(out: Path) -> dict:
    dev, docs = bc.load_dev(), load_results(out)
    path = Path(out) / "review.json"
    fixes = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    pending = [r["code"] for r in review_items(out) if r["code"] not in fixes]
    raw = {n: score(d, dev, {}) for n, d in docs.items()}
    fixed = {n: score(d, dev, fixes) for n, d in docs.items()}
    rows, repro = {}, {}
    for n, d in docs.items():
        words = sorted(len(r.split()) for r in d["replies"].values())
        rows[n] = {"gpu": d["gpu"], "valid_nll": d["valid_nll"], "raw": raw[n], "reviewed": fixed[n],
                   "median_words": (words[(len(words) - 1) // 2] + words[len(words) // 2]) / 2, "old_dev": d["old_dev"],
                   "reject_reasons": None if n == "E0" else gate_a(d, docs["E0"], fixed[n], fixed["E0"])}
        if d["factor"] == 1.0:
            repro[n] = round(d["valid_nll"] - audit_eval(d["model"], d["step"])["npc_v2"], 4)
    passing = [n for n, r in rows.items() if r["reject_reasons"] == []]
    complete = len(docs) == len(variants())
    nll_ok = all(abs(x) <= NLL_TOL for x in repro.values())
    ready = not pending and nll_ok
    return {"task": "ML-10", "runtime": json.loads((Path(out) / "runtime.json").read_text(encoding="utf-8")),
            "missing_variants": [v["name"] for v in variants() if v["name"] not in docs], "complete": complete,
            "e0_nll_minus_ml06": round(docs["E0"]["valid_nll"] - audit_doc("E1")["e0_valid"]["npc_v2"], 4),
            "nll_minus_ml06": repro, "nll_reproduced": nll_ok,
            "review": {"judged": len(fixes), "corrected_to_ok": sum(fixes.values()), "pending": len(pending)},
            "variants": rows, "passing": passing if ready else None,
            "candidate": min(passing, key=lambda n: rows[n]["valid_nll"]) if ready and passing else None,
            "status": "menunggu tinjauan" if pending else "NLL tidak cocok dengan ML-06" if not nll_ok
            else "ada kandidat E4" if passing else "tidak ada yang lulus"}


def freeze(name: str, runs_dir: Path, dst: Path) -> dict:
    """Simpan varian terpilih sebagai E4. Bentuk dokumen sama dengan audit yang dibaca ml08_package.py (status ok: hash terverifikasi)."""
    v = next((v for v in variants() if v["name"] == name and v["model"] != "E0"), None)
    if v is None:
        raise SweepError(f"varian tidak dikenal: {name}")
    scale_adapter(find_checkpoint(runs_dir, v["model"], v["step"]), dst, v["factor"])
    return {"task": "ML-10", "experiment_id": "E4", "status": "ok", "source": v,
            "best": {"adapter_sha256": {n: cd.sha256_file(dst / n) for n in ADAPTER_FILES}}}


def print_table(doc: dict) -> None:
    print(f"{'varian':<18}{'NLL':>7}{'benar':>7}{'tinjau':>8}  " + " ".join(f"{k[:9]:>9}" for k in bc.KINDS) + "  kata  Gerbang A")
    for n, r in doc["variants"].items():
        why = "acuan" if n == "E0" else "LULUS" if not r["reject_reasons"] else "; ".join(r["reject_reasons"])
        print(f"{n:<18}{r['valid_nll']:>7.3f}{r['raw']['total']:>7.3f}{r['reviewed']['total']:>8.3f}  "
              + " ".join(f"{r['reviewed']['by_kind'][k]:>9.2f}" for k in bc.KINDS) + f"  {r['median_words']:>4.0f}  {why}")
    gpus = sorted({r["gpu"] for r in doc["variants"].values()})
    print("GPU:", ", ".join(gpus), "(campuran, selisih kecil antarvarian bisa berasal dari GPU)" if len(gpus) > 1 else "")
    print(f"Selisih NLL dengan ML-06: E0 {doc['e0_nll_minus_ml06']} | {doc['nll_minus_ml06']}")
    print(f"Status: {doc['status']} | tinjauan tersisa {doc['review']['pending']} | kandidat {doc['candidate'] or '-'}")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("check")
    c.add_argument("--runs-dir", type=Path, required=True)
    r = sub.add_parser("run")
    r.add_argument("--runs-dir", type=Path, required=True)
    r.add_argument("--data-root", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("report")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--audit", type=Path, help="ringkasan tanpa teks jawaban untuk di-commit")
    args = ap.parse_args(argv)
    try:
        if args.mode == "check":
            return 0 if len(find_all(args.runs_dir)) == sum(len(s) for _, _, s in SOURCES.values()) else 1
        if args.mode == "run":
            run(args.runs_dir, args.data_root, args.out)
        else:
            doc = report(args.out)
            print_table(doc)
            if args.audit:
                args.audit.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    except (SweepError, ec.E3Error, OSError) as e:
        print(f"GAGAL: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
