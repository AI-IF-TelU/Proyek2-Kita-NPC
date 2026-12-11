"""DATA-08: generasi dialog kepatuhan aturan dengan Qwen3-4B-Instruct-2507 @ cdbee75f… (dijalankan Darel di PC GPU).

Hanya memakai torch dan transformers dari venv training (training/.venv); tidak ada unduhan model:
snapshot harus sudah ada di cache HF lokal pada revisi terkunci, dan skrip berhenti jika tidak.

    # smoke (8 kandidat), lalu penuh (560 kandidat); jalankan dari root repo
    training\\.venv\\Scripts\\python -I data\\scripts\\synth_generate.py --limit 8 --out data\\synth_raw\\smoke
    training\\.venv\\Scripts\\python -I data\\scripts\\synth_generate.py
    # tanpa GPU: tulis prompt saja (untuk cek)
    python -I data/scripts/synth_generate.py --dry-run --limit 8

Keluaran (default data/synth_raw/, diabaikan Git; berisi teks sintetis):
  DATA-08-raw.jsonl     satu baris per kandidat: index, category, persona_index, seed, batch_size,
                        prompt_sha256, raw_text, new_tokens, truncated
  DATA-08-raw-run.json  SHA raw, commit Git, spec_sha256, parameter sampling, versi, GPU, durasi
Baris ditulis bertahap ke DATA-08-raw.jsonl.partial; --resume melanjutkan batch yang belum selesai.
Konfigurasi run disimpan saat mulai (DATA-08-raw.jsonl.partial.json); resume dengan batch_size, limit, spec,
atau parameter lain ditolak sebelum berkas parsial disentuh. Baris lama ditulis ulang ke .tmp, di-fsync, lalu
os.replace sebelum batch baru digenerasi (review Darel PR #19).
Batch tetap (indeks [b*B, (b+1)*B)), seed batch = SEED + indeks pertama batch, sehingga run ulang dengan
batch_size yang sama di mesin yang sama memakai seed yang sama. Sampling GPU tidak dijamin byte-identik
antarmesin, jadi raw disimpan di penyimpanan tim beserta checksum (RETRAIN-V2 #11).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth_spec as S  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "data" / "synth_raw"
RAW_NAME = "DATA-08-raw.jsonl"
RUN_NAME = "DATA-08-raw-run.json"
PROMPTS_NAME = "DATA-08-prompts.jsonl"
# top_k 20 = nilai generation_config.json model @ cdbee75f, disematkan agar tidak tersembunyi (review PR #19).
PARAMS = {"do_sample": True, "temperature": 0.8, "top_p": 0.9, "top_k": 20, "max_new_tokens": 1024}
EFFECTIVE_KEYS = ("do_sample", "temperature", "top_p", "top_k", "min_p", "repetition_penalty", "max_new_tokens",
                  "eos_token_id", "pad_token_id")
BATCH_SIZE = 8

# generate_batch(prompts: list[list[dict]], seed: int) -> list[(teks, token_baru, terpotong)]
GenerateFn = Callable[[list, int], list]


class GenError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_commit() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "data/scripts"], cwd=REPO_ROOT,
                               capture_output=True, text=True, check=True).stdout.strip()
        return out.stdout.strip() + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return None


def effective_generation(model_config: dict, params: dict, pad_token_id) -> dict:
    """Konfigurasi sampling efektif: generation_config model ditimpa PARAMS dan pad_token_id yang dipakai."""
    eff = {k: model_config.get(k) for k in EFFECTIVE_KEYS}
    eff.update({k: v for k, v in params.items() if k in EFFECTIVE_KEYS})
    eff["pad_token_id"] = pad_token_id
    return eff


def load_qwen() -> tuple[GenerateFn, dict]:
    """Muat model dari cache lokal pada revisi terkunci; kembalikan fungsi generasi dan info lingkungan."""
    import torch
    import transformers
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer

    try:
        snap = Path(snapshot_download(S.GENERATOR_REPO, revision=S.GENERATOR_REVISION, local_files_only=True))
    except Exception as e:  # noqa: BLE001
        raise GenError(f"snapshot {S.GENERATOR_REPO}@{S.GENERATOR_REVISION[:8]} tidak ada di cache lokal: {e}") from None
    if snap.name != S.GENERATOR_REVISION:
        raise GenError(f"snapshot {snap.name} bukan revisi terkunci {S.GENERATOR_REVISION}")
    if not torch.cuda.is_available():
        raise GenError("CUDA tidak tersedia; generasi DATA-08 dijalankan di PC GPU")
    tok = AutoTokenizer.from_pretrained(snap, local_files_only=True)
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(snap, local_files_only=True, dtype=torch.bfloat16, device_map="cuda")
    model.eval()
    gen_eos = model.generation_config.eos_token_id
    eos_ids = set(gen_eos if isinstance(gen_eos, list) else [gen_eos]) | {tok.eos_token_id}
    eos_ids.discard(None)
    pad_id = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id

    def generate(prompts: list, seed: int) -> list:
        texts = [tok.apply_chat_template(p, tokenize=False, add_generation_prompt=True) for p in prompts]
        enc = tok(texts, return_tensors="pt", padding=True).to(model.device)
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        with torch.no_grad():
            out = model.generate(**enc, **PARAMS, pad_token_id=pad_id)
        res = []
        for row in out[:, enc["input_ids"].shape[1]:].tolist():
            stop = next((i for i, t in enumerate(row) if t in eos_ids), None)
            new = row if stop is None else row[:stop + 1]
            res.append((tok.decode(new, skip_special_tokens=True), len(new), stop is None))
        return res

    info = {"snapshot": str(snap.name), "torch": torch.__version__, "transformers": transformers.__version__,
            "cuda": torch.version.cuda, "gpu": torch.cuda.get_device_name(0), "dtype": "bfloat16",
            "effective_generation": effective_generation(model.generation_config.to_dict(), PARAMS, pad_id)}
    return generate, info


def read_partial(path: Path) -> dict[int, dict]:
    done = {}
    if path.exists():
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    break  # baris terakhir terpotong saat crash: batch itu diulang
                if not isinstance(row, dict) or not isinstance(row.get("index"), int):
                    break
                done[row["index"]] = row
    return done


def run(out_dir: Path = OUT_DIR, limit: int | None = None, batch_size: int = BATCH_SIZE, resume: bool = False,
        loader: Callable[[], tuple[GenerateFn, dict]] = load_qwen) -> dict:
    cands = S.candidates()[:limit] if limit else S.candidates()
    out_dir.mkdir(parents=True, exist_ok=True)
    raw, partial, run_path = out_dir / RAW_NAME, out_dir / (RAW_NAME + ".partial"), out_dir / RUN_NAME
    conf_path, tmp = out_dir / (RAW_NAME + ".partial.json"), out_dir / (RAW_NAME + ".partial.tmp")
    if raw.exists():
        raise GenError(f"{raw} sudah ada; pindahkan dulu atau pakai --out lain")
    if partial.exists() and not resume:
        raise GenError(f"{partial} sudah ada; pakai --resume untuk melanjutkan")
    config = {"batch_size": batch_size, "limit": limit, "spec_sha256": S.spec_sha256(), "params": PARAMS,
              "seed": S.SEED}
    if resume and partial.exists():
        try:
            saved = json.loads(conf_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise GenError(f"{conf_path.name} tidak ada atau rusak; resume ditolak, berkas parsial tidak diubah") from None
        if saved != config:
            diff = sorted(k for k in set(saved) | set(config) if saved.get(k) != config.get(k))
            raise GenError(f"konfigurasi resume berbeda dengan run awal ({', '.join(diff)}); berkas parsial tidak diubah")
    done = read_partial(partial) if resume else {}
    generate, env = loader()
    t0 = time.time()
    batches = [cands[i:i + batch_size] for i in range(0, len(cands), batch_size)]
    # Batch lengkap ditulis ulang ke .tmp, di-fsync, lalu menggantikan partial sebelum batch baru digenerasi.
    keep = [b for b in batches if all(c["index"] in done for c in b)]
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for b in keep:
            for c in b:
                f.write(json.dumps(done[c["index"]], ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    _write_json(conf_path, config)
    os.replace(tmp, partial)
    with open(partial, "a", encoding="utf-8", newline="\n") as f:
        for b in batches:
            if b in keep:
                continue
            seed = S.candidate_seed(b[0]["index"])
            outs = generate([S.prompt_messages(c) for c in b], seed)
            if len(outs) != len(b):
                raise GenError("jumlah keluaran generator tidak sama dengan jumlah prompt")
            for c, (text, n_new, truncated) in zip(b, outs):
                f.write(json.dumps({"index": c["index"], "category": c["category"],
                                    "persona_index": c["persona_index"], "seed": seed, "batch_size": batch_size,
                                    "prompt_sha256": S.prompt_sha256(c), "raw_text": text,
                                    "new_tokens": n_new, "truncated": truncated}, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
            print(f"batch {b[0]['index']}-{b[-1]['index']} selesai ({time.time() - t0:.0f} dtk)", flush=True)
    os.replace(partial, raw)
    conf_path.unlink(missing_ok=True)
    doc = {"task": S.TASK, "raw_file": RAW_NAME, "raw_sha256": sha256_file(raw), "rows": len(cands),
           "candidates_total": S.N_CANDIDATES, "limit": limit, "batch_size": batch_size,
           "generator": {"repo": S.GENERATOR_REPO, "revision": S.GENERATOR_REVISION},
           "params": PARAMS, "seed": S.SEED, "seed_rule": "SEED + indeks pertama batch",
           "spec_sha256": S.spec_sha256(), "git_commit": git_commit(), "python": platform.python_version(),
           "env": env, "duration_sec": round(time.time() - t0, 1), "resumed_rows": sum(len(b) for b in keep)}
    _write_json(run_path, doc)
    return doc


def _write_json(path: Path, obj) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def dry_run(out_dir: Path, limit: int | None) -> Path:
    cands = S.candidates()[:limit] if limit else S.candidates()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / PROMPTS_NAME
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for c in cands:
            f.write(json.dumps({"index": c["index"], "category": c["category"], "prompt_sha256": S.prompt_sha256(c),
                                "messages": S.prompt_messages(c)}, ensure_ascii=False) + "\n")
    return path


def main(args: list[str], **kwargs) -> int:
    ap = argparse.ArgumentParser(description="DATA-08: generasi dialog kepatuhan aturan")
    ap.add_argument("--out", type=Path, default=OUT_DIR)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ns = ap.parse_args(args)
    if ns.limit is not None and ns.limit < 1 or ns.batch_size < 1:
        print("GAGAL: --limit dan --batch-size harus >= 1")
        return 1
    if ns.dry_run:
        print(f"BERHASIL: prompt ditulis ke {dry_run(ns.out, ns.limit)} (spec {S.spec_sha256()})")
        return 0
    try:
        doc = run(ns.out, ns.limit, ns.batch_size, ns.resume, **kwargs)
    except GenError as e:
        print(f"GAGAL: {e}")
        return 1
    print(f"BERHASIL: {doc['rows']} kandidat, raw {doc['raw_sha256']}, {doc['duration_sec']} dtk")
    print(f"Kembalikan {RAW_NAME} dan {RUN_NAME} lewat penyimpanan tim beserta SHA-256 keduanya.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
