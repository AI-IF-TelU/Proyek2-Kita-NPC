"""ML-04: rekonsiliasi batch evaluasi E0/E3 dan salinan penilaian buta untuk Yasser.

    python -I training/scripts/ml04_package.py --e0 training/runs/qa-e0-s42 --e3 training/runs/qa-e3-s42 \
        --cases evaluation/cases.jsonl --heldout <clone data>/data/packages/test_heldout.jsonl \
        --out training/runs/ml04-paket --audit training/audit/ML-04-batch.json

Memeriksa: setiap run lengkap dan berstatus ok/gagal tercatat, pasangan test_id x model x seed lengkap tanpa ganda
terhadap kasus QA-02, versi (base, revisi, template, manifest, decoding, seed) sama, dan penyebut loss E0 = E3.
Keluaran di --out (diabaikan Git): reconcile.json, failures.csv, blind/blind_responses.jsonl (untuk Yasser:
test_id, posisi A/B, teks), dan key/blind_key.json (kunci posisi -> model; jangan dibagikan sampai skor dibekukan).
--audit hanya berisi angka dan checksum (tanpa teks data) untuk di-commit. Kode keluar: 0 lulus, 1 gagal.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
from pathlib import Path

SAME_META = ("base", "revision", "dtype", "decoding", "template_sha256", "manifest", "seed", "torch", "transformers")
EXPERIMENTS = ("E0", "E3")


def load_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_run(folder: Path) -> dict:
    with open(folder / "test_loss_results.csv", encoding="utf-8", newline="") as f:
        loss = {r["source"]: r for r in csv.DictReader(f)}
    return {"meta": json.loads((folder / "run.json").read_text(encoding="utf-8")),
            "predictions": load_jsonl(folder / "predictions.jsonl"), "loss": loss,
            "sha256": {n: sha256(folder / n) for n in ("run.json", "predictions.jsonl", "test_loss_results.csv")}}


def reconcile(runs: dict[str, dict], expected_ids: list[str]) -> dict:
    checks, failures, per_run = {}, [], {}
    expected = set(expected_ids)
    for exp, run in runs.items():
        preds, meta = run["predictions"], run["meta"]
        ids = [p["test_id"] for p in preds]
        status = {}
        for p in preds:
            status[p["status"]] = status.get(p["status"], 0) + 1
            if p["status"] != "ok" or p.get("loss_error"):
                failures.append({"experiment_id": exp, "test_id": p["test_id"], "status": p["status"],
                                 "error_code": p.get("error_code") or "", "loss_error": p.get("loss_error") or ""})
        per_run[exp] = {"run_id": meta.get("run_id"), "rows": len(preds), "unique_test_ids": len(set(ids)),
                        "status": status, "truncated_at_max_new_tokens": sum(
                            1 for p in preds if p.get("output_tokens", 0) >= meta["decoding"]["max_new_tokens"]),
                        "generation_failures": meta.get("generation_failures"),
                        "loss_failures": meta.get("loss_failures"), "adapter": meta.get("adapter"),
                        "loss": {s: {k: r[k] for k in ("nll_sum", "target_tokens", "mean_nll", "perplexity",
                                                       "failed_samples")} for s, r in run["loss"].items()},
                        "files_sha256": run["sha256"]}
        checks[f"{exp}_experiment_id"] = meta.get("experiment_id") == exp and all(
            p["experiment_id"] == exp for p in preds)
        checks[f"{exp}_complete"] = meta.get("complete") is True
        checks[f"{exp}_no_duplicates"] = len(ids) == len(set(ids))
        checks[f"{exp}_covers_all_cases"] = set(ids) == expected
        checks[f"{exp}_seed_consistent"] = all(p["seed"] == meta["seed"] for p in preds)
        checks[f"{exp}_run_id_consistent"] = all(p["run_id"] == meta["run_id"] for p in preds)
    e0, e3 = runs["E0"], runs["E3"]
    checks["same_versions"] = all(e0["meta"].get(k) == e3["meta"].get(k) for k in SAME_META)
    checks["E0_has_no_adapter"] = not e0["meta"].get("adapter")
    checks["E3_has_adapter"] = bool(e3["meta"].get("adapter"))
    checks["same_loss_sources"] = set(e0["loss"]) == set(e3["loss"])
    checks["same_loss_denominators"] = checks["same_loss_sources"] and all(
        e0["loss"][s]["target_tokens"] == e3["loss"][s]["target_tokens"] for s in e0["loss"])
    return {"expected_cases": len(expected), "expected_outputs": len(expected) * len(runs),
            "actual_outputs": sum(r["rows"] for r in per_run.values()), "runs": per_run,
            "same_meta": {k: e0["meta"].get(k) for k in SAME_META}, "checks": checks,
            "failures": failures, "status": "ok" if all(checks.values()) else "failed"}


def blind_copy(runs: dict[str, dict], rng: random.Random) -> tuple[list[dict], dict]:
    """Posisi A/B diacak independen per test_id. Salinan hanya memuat test_id, posisi, dan teks."""
    by_exp = {exp: {p["test_id"]: p for p in run["predictions"]} for exp, run in runs.items()}
    rows, key = [], {}
    for tid in sorted(by_exp["E0"]):
        order = list(EXPERIMENTS)
        rng.shuffle(order)
        key[tid] = {"A": order[0], "B": order[1]}
        rows.append({"test_id": tid, "A": by_exp[order[0]][tid]["response"], "B": by_exp[order[1]][tid]["response"]})
    return rows, key


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--e0", type=Path, required=True)
    ap.add_argument("--e3", type=Path, required=True)
    ap.add_argument("--cases", type=Path, required=True, help="evaluation/cases.jsonl (kasus khusus QA-01)")
    ap.add_argument("--heldout", type=Path, required=True, help="test_heldout.jsonl dari clone data-v1.0")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--audit", type=Path, help="ringkasan tanpa teks untuk di-commit")
    args = ap.parse_args(argv)

    if args.out.exists():
        print(f"Folder keluaran sudah ada: {args.out}; gunakan folder baru.", file=sys.stderr)
        return 1
    expected = [r["test_id"] for r in load_jsonl(args.cases)] + [r["test_id"] for r in load_jsonl(args.heldout)]
    runs = {"E0": load_run(args.e0), "E3": load_run(args.e3)}
    result = reconcile(runs, expected)
    result["inputs"] = {"cases_sha256": sha256(args.cases), "heldout_sha256": sha256(args.heldout)}

    args.out.mkdir(parents=True)
    with open(args.out / "failures.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["experiment_id", "test_id", "status", "error_code", "loss_error"])
        w.writeheader()
        w.writerows(result["failures"])
    if result["status"] == "ok":
        rows, key = blind_copy(runs, random.SystemRandom())  # tidak dapat ditebak ulang dari seed
        write_jsonl(args.out / "blind" / "blind_responses.jsonl", rows)
        (args.out / "key").mkdir()
        (args.out / "key" / "blind_key.json").write_text(json.dumps(key, indent=1) + "\n", encoding="utf-8")
        result["blind"] = {"rows": len(rows), "A_is_E3": sum(1 for k in key.values() if k["A"] == "E3"),
                           "blind_sha256": sha256(args.out / "blind" / "blind_responses.jsonl"),
                           "key_sha256": sha256(args.out / "key" / "blind_key.json")}
    (args.out / "reconcile.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if args.audit:
        args.audit.parent.mkdir(parents=True, exist_ok=True)
        args.audit.write_text(json.dumps({"task": "ML-04", **result}, indent=2) + "\n", encoding="utf-8")

    for name, ok in result["checks"].items():
        print(f"{'lulus' if ok else 'GAGAL'}  {name}")
    print(f"Keluaran {result['actual_outputs']}/{result['expected_outputs']}, kegagalan {len(result['failures'])}")
    print(("LULUS" if result["status"] == "ok" else "GAGAL") + f": rekonsiliasi ML-04, hasil di {args.out}")
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
