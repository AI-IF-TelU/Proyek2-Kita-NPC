"""ML-02: verifikasi data train/valid, ukur token target nyata, dan tulis anggaran E3 (CPU saja).

Hasil (`training/audit/ML-02-plan.json`) hanya berisi angka, hash, dan versi; teks data tidak disalin.

    python -I training/scripts/ml02_plan.py --data-root <clone data-v1.0>
           [--config training/configs/e3.json] [--tokenizer-json <tokenizer.json>] [--out <json>]
Tanpa --tokenizer-json, tokenizer.json diunduh dari HF pada revisi model terkunci. SHA-256 tokenizer
harus sama dengan lock data. Kode keluar 0 jika semua cek lulus.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chat_data as cd  # noqa: E402
import e3_common as ec  # noqa: E402

TRAINING = Path(__file__).resolve().parents[1]


def plan(cfg: dict, cfg_sha: str, data_root: Path, tokenizer_json: Path) -> dict:
    lock = json.loads((ec.REPO / cfg["data"]["lock"]).read_text(encoding="utf-8"))
    tok_sha = cd.sha256_file(tokenizer_json)
    files = ec.verify_files(cfg, data_root)
    encode_fn = cd.load_encode_fn(tokenizer_json)
    max_len = cfg["max_seq_len"]
    ex = {split: ec.encode_split(ec.load_split(cfg, data_root, split), encode_fn, max_len) for split in ec.SPLITS}
    stats = {split: {src: cd.summarize(e) for src, e in by.items()} for split, by in ex.items()}
    checks = {
        "tokenizer_sha256_matches_data_lock": tok_sha == lock["tokenizer"]["tokenizer_json_sha256"],
        "model_revision_matches_data_lock": cfg["model"]["revision"] == lock["tokenizer"]["revision"],
        "data_sha256_matches_lock": True,  # verify_files gagal keras bila tidak cocok
        "rows_match_lock_counts": all(stats[sp][src]["rows"] == lock["counts"][src][sp]
                                      for sp in ec.SPLITS for src in ec.SOURCES),
        "no_truncation": all(s["truncated_rows"] == 0 for by in stats.values() for s in by.values()),
        "no_boundary_tokens": all(s["boundary_tokens"] == 0 for by in stats.values() for s in by.values()),
    }
    return {"task": "ML-02", "experiment_id": cfg["experiment_id"], "config": "training/configs/e3.json",
            "config_sha256": cfg_sha, "data_version": cfg["data"]["version"], "data_files_sha256": files,
            "tokenizer": {"repo": cfg["model"]["repo"], "revision": cfg["model"]["revision"],
                          "tokenizer_json_sha256": tok_sha},
            "max_seq_len": max_len, "tokens": stats, "budget": ec.budget(cfg, ex["train"]),
            "valid_target_tokens": {src: stats["valid"][src]["target_tokens_total"] for src in ec.SOURCES},
            "checks": checks, "status": "ok" if all(checks.values()) else "failed"}


PLAN_KEYS = ("config_sha256", "data_version", "data_files_sha256", "tokenizer", "max_seq_len", "tokens", "budget",
             "valid_target_tokens")


def same_plan(a: dict, b: dict) -> bool:
    """Rencana di mesin ini identik dengan rencana yang sudah di-commit (data, tokenizer, token, anggaran)."""
    return all(a.get(k) == b.get(k) for k in PLAN_KEYS)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, default=TRAINING / "configs" / "e3.json")
    ap.add_argument("--data-root", type=Path, required=True)
    ap.add_argument("--tokenizer-json", type=Path)
    ap.add_argument("--out", type=Path, default=TRAINING / "audit" / "ML-02-plan.json")
    ap.add_argument("--expect", type=Path, help="rencana ter-commit yang harus sama persis (cek di mesin lain)")
    args = ap.parse_args(argv)
    try:
        cfg = ec.load_e3_config(args.config)
        tj = args.tokenizer_json
        if tj is None:
            from huggingface_hub import hf_hub_download
            tj = Path(hf_hub_download(cfg["model"]["repo"], "tokenizer.json", revision=cfg["model"]["revision"]))
        result = plan(cfg, cd.sha256_file(args.config), args.data_root, tj)
        if args.expect:
            result["checks"]["matches_committed_plan"] = same_plan(result, json.loads(
                args.expect.read_text(encoding="utf-8")))
            result["status"] = "ok" if all(result["checks"].values()) else "failed"
    except (OSError, ValueError, KeyError, ImportError) as e:
        print(f"GAGAL: {type(e).__name__}: {e}")
        args.out.parent.mkdir(parents=True, exist_ok=True)  # jejak gagal agar gerbang GPU tidak memakai rencana lama
        args.out.write_bytes((json.dumps({"task": "ML-02", "status": "error", "checks": {"completed": False},
                                          "error": f"{type(e).__name__}"}) + "\n").encode("utf-8"))
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes((json.dumps(result, indent=2) + "\n").encode("utf-8"))
    b = result["budget"]
    print(f"anggaran: {b['epochs']} epoch, {b['target_tokens_budget']:,} token target "
          f"{b['target_token_share']}, langkah {b['optimizer_steps_by_ladder']}")
    for k, v in result["checks"].items():
        print(f"  {k}: {'lulus' if v else 'GAGAL'}")
    print(f"{'LULUS' if result['status'] == 'ok' else 'GAGAL'}: rencana ML-02 ditulis ke {args.out}")
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
