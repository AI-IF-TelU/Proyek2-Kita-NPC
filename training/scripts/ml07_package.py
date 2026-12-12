"""ML-07: rekonsiliasi batch E0/E1/E3-v2 keluaran evaluation/qa05_run.py.

    python -I training/scripts/ml07_package.py --runs-dir <Drive>/Kita-NPC/runs \
        --out <Drive>/Kita-NPC/runs/ml07-paket --audit <Drive>/Kita-NPC/runs/ml07-paket/ML-07-batch.json

Membaca <runs-dir>/ml07-{e0,e1,e3v2}/. Memeriksa: run lengkap, pasangan test_id x seed tepat sesuai manifest QA-05
dan DATA-09, versi sama antarmodel, adapter cocok dengan audit ML-06, dan penyebut loss sama.
Keluaran di --out: reconcile.json dan failures.csv. --audit hanya berisi angka dan checksum (tanpa teks data).
Kegagalan generasi dicatat tanpa menggagalkan paket. Kegagalan loss yang mengubah penyebut menggagalkannya.
Kode keluar: 0 lulus, 1 gagal.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = {"E0": "ml07-e0", "E1": "ml07-e1", "E3-v2": "ml07-e3v2"}
AUDITS = {"E1": "ML-06-E1-run.json", "E3-v2": "ML-06-E3v2-run.json"}
ADAPTER_FILES = ("adapter_config.json", "adapter_model.safetensors")
SAME_META = ("base", "revision", "dtype", "decoding", "manifest_sha256", "torch", "transformers")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def expected_pairs(manifest: dict, data09: dict) -> set[tuple[str, int]]:
    pairs = {(row["test_id"], seed) for row in manifest["cases"] for seed in manifest["custom_seeds"]}
    for ids in data09["heldout"]["ids_by_source"].values():
        pairs |= {(test_id, seed) for test_id in ids for seed in manifest["heldout_seeds"]}
    return pairs


def load_run(folder: Path) -> dict:
    with open(folder / "predictions.jsonl", encoding="utf-8") as f:
        predictions = [json.loads(line) for line in f if line.strip()]
    with open(folder / "test_loss_results.csv", encoding="utf-8", newline="") as f:
        loss = {r["source"]: r for r in csv.DictReader(f)}
    return {"meta": read_json(folder / "run.json"), "predictions": predictions, "loss": loss,
            "sha256": {n: sha256(folder / n) for n in ("run.json", "predictions.jsonl", "test_loss_results.csv")}}


def reconcile(runs: dict[str, dict], pairs: set, manifest_sha: str, adapters: dict[str, dict]) -> dict:
    checks, failures, per_run = {}, [], {}
    for exp, run in runs.items():
        preds, meta = run["predictions"], run["meta"]
        got = [(p["test_id"], p["seed"]) for p in preds]
        for p in preds:
            if p["status"] != "ok" or p.get("loss_error"):
                failures.append({"experiment_id": exp, "test_id": p["test_id"], "seed": p["seed"],
                                 "status": p["status"], "error_code": p.get("error_code") or "",
                                 "loss_error": p.get("loss_error") or ""})
        checks[f"{exp}_complete"] = meta.get("complete") is True
        checks[f"{exp}_ids_consistent"] = meta.get("experiment_id") == exp and all(
            p["experiment_id"] == exp and p["run_id"] == meta.get("run_id") for p in preds)
        checks[f"{exp}_row_count"] = len(preds) == len(pairs) == meta.get("expected_rows")
        checks[f"{exp}_no_duplicates"] = len(got) == len(set(got))
        checks[f"{exp}_pairs_match"] = set(got) == pairs
        checks[f"{exp}_manifest"] = meta.get("manifest_sha256") == manifest_sha
        used = meta.get("adapter") or {}
        checks[f"{exp}_adapter"] = (not used if exp == "E0" else
                                    all(used.get(n) == adapters[exp][n] for n in ADAPTER_FILES))
        per_run[exp] = {"run_id": meta.get("run_id"), "rows": len(preds),
                        "status": dict(Counter(p["status"] for p in preds)),
                        "truncated": sum(bool(p.get("truncated")) for p in preds),
                        "generation_failures": meta.get("generation_failures"),
                        "loss_failures": meta.get("loss_failures"), "adapter": used,
                        "loss": {s: {k: r[k] for k in ("nll_sum", "target_tokens", "mean_nll", "perplexity",
                                                       "failed_samples")} for s, r in run["loss"].items()},
                        "files_sha256": run["sha256"]}
    metas = [run["meta"] for run in runs.values()]
    for key in SAME_META:
        checks[f"same_{key}"] = all(m.get(key) is not None and m.get(key) == metas[0].get(key) for m in metas)
    denominators = [{s: r["target_tokens"] for s, r in run["loss"].items()} for run in runs.values()]
    checks["same_loss_denominators"] = all(d and d == denominators[0] for d in denominators)
    return {"expected_outputs": len(pairs) * len(runs),
            "actual_outputs": sum(r["rows"] for r in per_run.values()), "runs": per_run,
            "same_meta": {k: metas[0].get(k) for k in SAME_META}, "checks": checks,
            "failures": failures, "status": "ok" if all(checks.values()) else "failed"}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--audit", type=Path, help="ringkasan tanpa teks untuk di-commit")
    args = ap.parse_args(argv)

    if args.out.exists():
        print(f"Folder keluaran sudah ada: {args.out}; gunakan folder baru.", file=sys.stderr)
        return 1
    manifest_path = ROOT / "evaluation" / "qa05-manifest.json"
    data09_path = ROOT / "data" / "audit" / "DATA-09-manifest.json"
    manifest = read_json(manifest_path)
    if sha256(data09_path) != manifest["heldout"]["data09_manifest_sha256"]:
        print("Manifest DATA-09 tidak cocok dengan kunci QA-05.", file=sys.stderr)
        return 1
    adapters = {exp: read_json(ROOT / "training" / "audit" / name)["best"]["adapter_sha256"]
                for exp, name in AUDITS.items()}
    runs = {exp: load_run(args.runs_dir / folder) for exp, folder in RUNS.items()}
    result = reconcile(runs, expected_pairs(manifest, read_json(data09_path)), sha256(manifest_path), adapters)

    args.out.mkdir(parents=True)
    with open(args.out / "failures.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["experiment_id", "test_id", "seed", "status", "error_code", "loss_error"])
        w.writeheader()
        w.writerows(result["failures"])
    (args.out / "reconcile.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if args.audit:
        args.audit.parent.mkdir(parents=True, exist_ok=True)
        args.audit.write_text(json.dumps({"task": "ML-07", **result}, indent=2) + "\n", encoding="utf-8")

    for name, ok in result["checks"].items():
        print(f"{'lulus' if ok else 'GAGAL'}  {name}")
    print(f"Keluaran {result['actual_outputs']}/{result['expected_outputs']}, kegagalan {len(result['failures'])}")
    print(("LULUS" if result["status"] == "ok" else "GAGAL") + f": rekonsiliasi ML-07, hasil di {args.out}")
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
