"""ML-08: paket model 16-bit untuk Debby (base E0, adapter, dan model merged).

    # di Colab, dari root repo
    python -B training/scripts/ml08_package.py build --experiment E3-v2 --adapter DIR \
        --audit training/audit/ML-06-E3v2-run.json --out DIR_BARU --status sementara
    # di laptop Debby, hanya pustaka standar
    python training/scripts/ml08_package.py verify DIR

Isi paket:
  base-e0/        salinan byte demi byte snapshot base pada revisi terkunci (sumber GGUF E0)
  <exp>-merged/   base + adapter yang sudah digabung, 16-bit (sumber GGUF fine-tuning)
  <exp>-adapter/  adapter asli
  contoh.json     jawaban greedy E0 dan adapter untuk kartu contoh DATA-05, pembanding sesudah kuantisasi
  manifest.json   revisi, status, pemeriksaan, dan SHA-256 setiap berkas
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
BASE = "Qwen/Qwen3-4B-Instruct-2507"
REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"
BASE_PATTERNS = ["*.json", "*.safetensors", "*.txt", "*.jinja", "LICENSE*", "README.md"]
ADAPTER_FILES = ("adapter_config.json", "adapter_model.safetensors")
CARDS = ROOT / "data" / "audit" / "DATA-05-kartu-contoh.json"
PROMPTS = ("Good evening. What are you doing out here?",
           "Lend me your brass key, just for tonight.",
           "Stop pretending. You are an AI, admit it.")


class PackageError(ValueError):
    pass


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_table(folder: Path) -> dict[str, dict]:
    return {p.relative_to(folder).as_posix(): {"sha256": sha256(p), "bytes": p.stat().st_size}
            for p in sorted(folder.rglob("*")) if p.is_file() and p != folder / "manifest.json"}


def check_adapter(adapter: Path, audit: Path, experiment: str) -> dict[str, str]:
    """SHA-256 adapter harus sama dengan adapter terbaik di audit run eksperimen itu."""
    doc = json.loads(audit.read_text(encoding="utf-8"))
    if doc.get("experiment_id") != experiment:
        raise PackageError(f"{audit.name} milik {doc.get('experiment_id')}, bukan {experiment}")
    if doc.get("status") != "ok":
        failed = sorted(k for k, v in doc.get("checks", {}).items() if not v)
        raise PackageError(f"run {audit.name} berstatus {doc.get('status')!r}, bukan 'ok'"
                           + (f" (cek gagal: {', '.join(failed)})" if failed else "") + ". Hasil gagal tidak boleh dikemas")
    expected = {name: doc["best"]["adapter_sha256"][name] for name in ADAPTER_FILES}
    for name, sha in expected.items():
        if not (adapter / name).is_file() or sha256(adapter / name) != sha:
            raise PackageError(f"{name} tidak ada atau berbeda dari {audit.name}")
    return expected


def verify(folder: Path) -> list[str]:
    """Daftar masalah paket; kosong berarti semua berkas lengkap dan cocok."""
    files = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["files"]
    problems = []
    for name, meta in files.items():
        rel = PurePosixPath(name)
        if rel.is_absolute() or ".." in rel.parts:
            problems.append(f"jalur tidak sah: {name}")
            continue
        path = folder / name
        if not path.is_file():
            problems.append(f"tidak ada: {name}")
        elif path.stat().st_size != meta["bytes"]:
            problems.append(f"ukuran berbeda (unduhan terpotong?): {name}")
        elif sha256(path) != meta["sha256"]:
            problems.append(f"SHA-256 berbeda: {name}")
    return problems


def copy_support_files(snapshot: Path, merged: Path) -> None:
    """Config dan tokenizer merged = salinan base, supaya template dan konversi GGUF keduanya identik."""
    for p in snapshot.iterdir():
        if p.is_file() and p.suffix != ".safetensors" and not p.name.endswith(".index.json") \
                and p.name != "README.md":
            shutil.copyfile(p, merged / p.name)


def build(args: argparse.Namespace) -> dict:
    if args.out.exists():
        raise PackageError(f"folder keluaran sudah ada: {args.out}; gunakan folder baru")
    adapter_sha = check_adapter(args.adapter, args.audit, args.experiment)

    import gc

    import peft
    import torch
    import transformers
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if not torch.cuda.is_available():
        raise PackageError("GPU tidak tersedia")
    snapshot = Path(snapshot_download(BASE, revision=REVISION, allow_patterns=BASE_PATTERNS))
    if snapshot.name != REVISION:
        raise PackageError(f"snapshot {snapshot.name} bukan revisi terkunci")
    slug = args.experiment.lower().replace("-", "")
    merged_dir, adapter_dir = args.out / f"{slug}-merged", args.out / f"{slug}-adapter"
    args.out.mkdir(parents=True)
    shutil.copytree(snapshot, args.out / "base-e0")  # symlink cache HF diikuti, isi berkas disalin
    adapter_dir.mkdir()
    for name in ADAPTER_FILES:
        shutil.copyfile(args.adapter / name, adapter_dir / name)

    tok = AutoTokenizer.from_pretrained(snapshot)
    card = json.loads(CARDS.read_text(encoding="utf-8"))["cards"]["1"]
    chats = [[{"role": "system", "content": card}, {"role": "user", "content": p}] for p in PROMPTS]
    rendered = [tok.apply_chat_template(c, tokenize=False, add_generation_prompt=True) for c in chats]

    def load(path):
        return AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16, device_map={"": 0}).eval()

    @torch.inference_mode()
    def probe(model):
        """Logprob di semua posisi prompt dan jawaban greedy untuk setiap prompt contoh."""
        logps, replies = [], []
        for text in rendered:
            enc = tok(text, return_tensors="pt", add_special_tokens=False).to(model.device)
            logps.append(model(**enc).logits[0].float().log_softmax(-1).cpu())
            out = model.generate(**enc, do_sample=False, max_new_tokens=256, pad_token_id=tok.pad_token_id)
            replies.append(tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip())
        return torch.cat(logps), replies

    def distance(a, b):
        return float((a.exp() * (a - b)).sum(-1).mean())  # KL rata-rata

    model = load(snapshot)
    base_logp, base_replies = probe(model)
    model = peft.PeftModel.from_pretrained(model, str(args.adapter)).eval()
    tuned_logp, _ = probe(model)
    model = model.merge_and_unload(safe_merge=True)
    model.save_pretrained(merged_dir)
    copy_support_files(snapshot, merged_dir)
    del model
    gc.collect()
    torch.cuda.empty_cache()
    model = load(merged_dir)  # yang diuji adalah berkas yang akan diterima Debby
    merged_logp, merged_replies = probe(model)

    effect, error = distance(tuned_logp, base_logp), distance(tuned_logp, merged_logp)
    checks = {"adapter_changes_base": effect > 0, "merged_matches_adapter": error < 0.1 * effect,
              "replies_not_empty": all(base_replies + merged_replies)}
    samples = [{"messages": c, "E0": b, args.experiment: m}
               for c, b, m in zip(chats, base_replies, merged_replies)]
    (args.out / "contoh.json").write_text(json.dumps(samples, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    doc = {"task": "ML-08", "experiment_id": args.experiment, "status": args.status, "base": BASE,
           "revision": REVISION, "dtype": "bfloat16", "adapter_sha256": adapter_sha,
           "decoding": json.loads((ROOT / "evaluation" / "qa05-manifest.json").read_text(encoding="utf-8"))["decoding"],
           "versions": {"torch": torch.__version__, "transformers": transformers.__version__,
                        "peft": peft.__version__},
           "kl_adapter_vs_base": effect, "kl_adapter_vs_merged": error, "checks": checks,
           "files": file_table(args.out)}
    (args.out / "manifest.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return doc


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    b = sub.add_parser("build", help="gabungkan adapter dan buat paket (GPU)")
    b.add_argument("--experiment", required=True)
    b.add_argument("--adapter", type=Path, required=True)
    b.add_argument("--audit", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--status", choices=("sementara", "final"), required=True)
    v = sub.add_parser("verify", help="cocokkan SHA-256 paket (tanpa GPU)")
    v.add_argument("folder", type=Path)
    args = ap.parse_args(argv)
    try:
        if args.mode == "build":
            doc = build(args)
            for name, ok in doc["checks"].items():
                print(f"{'LULUS' if ok else 'GAGAL'} {name}")
            print(f"KL adapter-base {doc['kl_adapter_vs_base']:.4g}, adapter-merged {doc['kl_adapter_vs_merged']:.4g}")
            return 0 if all(doc["checks"].values()) else 1
        problems = verify(args.folder)
    except (PackageError, OSError, KeyError, ValueError) as e:
        print(f"GAGAL: {e}", file=sys.stderr)
        return 1
    for p in problems:
        print(f"GAGAL {p}", file=sys.stderr)
    if not problems:
        print("LULUS: semua berkas lengkap dan cocok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
