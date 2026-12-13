"""ML-12: bekukan adapter E4, lalu laporkan evaluasi akhirnya terhadap E0 (RETRAIN-V3).

    # sebelum batch: pilih E4 menurut Gerbang B dan catat SHA-256. Catatan yang sudah ada tidak pernah diganti.
    python -B training/scripts/ml12_package.py freeze --runs-dir DIR [--fallback]
    # sebelum batch: pastikan data dan keluaran E0 di Drive cocok dengan QA-05, ML-07, dan QA-07
    python -B training/scripts/ml12_package.py check --runs-dir DIR --heldout FILE
    # sesudah batch qa05_run.py dan judge qa05_score.py
    python -B training/scripts/ml12_package.py report --runs-dir DIR --heldout FILE --scores FILE --out DIR \
           [--e0-scores FILE]

E0 tidak dijalankan atau dinilai ulang: keluaran dari ML-07 dan rasio OK dari QA-07 dipakai lagi. Laporan hanya
memuat angka dan checksum.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ml07_package as ml07  # noqa: E402
import sweep_adapters as sweep  # noqa: E402

ML11_RUN, FALLBACK = "ml11-e4-run1", "E3-v2-s100-x0.5"
FALLBACK_DIR, RECORD, RUN = "e4-cadangan", "E4.json", "ml12-e4"
EVALUATION, AUDIT = REPO / "evaluation", REPO / "training" / "audit"
MODELS = ("E0", "E1", "E3-v2", "E4")


class Ml12Error(ValueError):
    pass


def need(ok: bool, message: str) -> None:
    if not ok:
        raise Ml12Error(message)


def adapter_sha(folder: Path) -> dict[str, str]:
    return {name: ml07.sha256(folder / name) for name in ml07.ADAPTER_FILES}


def freeze(runs_dir: Path, fallback: bool = False) -> dict:
    """Gerbang B: hasil ML-11 yang lolos menjadi E4; bila semua checkpoint ditolak, kandidat ML-10."""
    path = runs_dir / RECORD
    if path.exists():
        record = ml07.read_json(path)
    else:
        report_path = runs_dir / ML11_RUN / "train" / "report.json"
        report = ml07.read_json(report_path) if report_path.exists() else {}
        if report.get("best"):  # hanya terisi bila ada checkpoint yang lolos gerbang, apa pun hasil cek sesudahnya
            need(not fallback, "ML-11 punya checkpoint yang lolos, jadi cadangan tidak boleh dipakai")
            record = {"source": f"ML-11 langkah {report['best']['step']}", "adapter_dir": f"{ML11_RUN}/train/adapter_best",
                      "best": {"adapter_sha256": {n: report["best"]["adapter_sha256"][n] for n in ml07.ADAPTER_FILES}}}
        else:
            need(fallback or "semua checkpoint ditolak" in report.get("error", ""),
                 "ML-11 belum selesai. Selesaikan dulu, atau pakai cadangan bila sudah lewat 15 Desember")
            need(not (runs_dir / FALLBACK_DIR).exists(), f"{FALLBACK_DIR} sudah ada tanpa catatan {RECORD}; pindahkan dulu")
            done = sweep.freeze(FALLBACK, runs_dir, runs_dir / FALLBACK_DIR)
            record = {"source": f"ML-10 {FALLBACK}", "adapter_dir": FALLBACK_DIR, "best": done["best"]}
        record = {"task": "ML-12", "experiment_id": "E4",
                  "frozen_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), **record}
    need(adapter_sha(runs_dir / record["adapter_dir"]) == record["best"]["adapter_sha256"],
         "berkas adapter E4 berbeda dari catatan")
    if not path.exists():
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return record


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]


def check_scores(rows: list[dict], manifest: dict, experiment: str) -> None:
    cases = {c["test_id"]: c["category"] for c in manifest["cases"]}
    want = Counter((i, s) for i in cases for s in manifest["custom_seeds"])
    need(Counter((r["test_id"], r["seed"]) for r in rows) == want, f"skor {experiment} tidak lengkap")
    need(all(r["experiment_id"] == experiment and r["judge_digest"] == manifest["judge"]["digest"]
             and r["category"] == cases[r["test_id"]] and type(r["ok"]) is bool for r in rows),
         f"skor {experiment} bukan dari judge terkunci")


def ok_rates(rows: list[dict]) -> dict[str, float]:
    groups: dict[str, list[bool]] = {"all": [r["ok"] for r in rows]}
    for r in rows:
        groups.setdefault(r["category"], []).append(r["ok"])
    return {k: mean(v) for k, v in groups.items()}


def qa07_rates() -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    for r in read_csv(EVALUATION / "QA-07-categories.csv"):
        if r["seed"] == "all":
            out.setdefault(r["model"], {})[r["category"]] = float(r["ok"])
    return out


def verdict(e4: dict[str, float], e0: dict[str, float], truncated: float, limits: dict) -> list[str]:
    """Alasan tidak lulus kriteria QA-05; kosong berarti lulus. Aturannya sama dengan `eligible` di QA-07."""
    need(set(e4) == set(e0), "kategori E4 dan E0 berbeda")
    reasons = []
    if e4["all"] - e0["all"] < limits["min_ok_delta_vs_e0"] - 1e-12:
        reasons.append(f"OK {e4['all']:.1%} di bawah E0 {e0['all']:.1%}")
    reasons += [f"{c} turun {100 * (e0[c] - e4[c]):.1f} poin" for c in sorted(e0)
                if c != "all" and e0[c] - e4[c] > limits["max_category_drop"] + 1e-12]
    if truncated > limits["max_truncated_rate"]:
        reasons.append(f"terpotong {truncated:.1%}")
    return reasons


def mcnemar(e0: list[dict], e4: list[dict], seed: int) -> dict:
    """Eksak dua sisi, rumus sama dengan QA-07."""
    a, b = ({r["test_id"]: r["ok"] for r in rows if r["seed"] == seed} for rows in (e0, e4))
    gain, loss = sum(b[i] and not a[i] for i in a), sum(a[i] and not b[i] for i in a)
    n = gain + loss
    p = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(gain, loss) + 1)) / 2**n)
    return {"seed": seed, "gain": gain, "loss": loss, "p_exact": p}


def tokens(text: str) -> list[str]:
    return re.findall(r"\w+", text.casefold())


def rouge_l(a: list[str], b: list[str]) -> float:
    dp = [0] * (len(b) + 1)
    for x in a:
        prev = 0
        for j, y in enumerate(b, 1):
            old = dp[j]
            dp[j] = prev + 1 if x == y else max(old, dp[j - 1])
            prev = old
    return 2 * dp[-1] / max(1, len(a) + len(b))


def distinct(lines: list[list[str]], n: int) -> float:
    grams = [tuple(t[i:i + n]) for t in lines for i in range(len(t) - n + 1)]
    return len(set(grams)) / max(1, len(grams))


def text_metrics(run: dict, references: dict[str, str]) -> dict:
    """Metrik tanpa judge, rumus sama dengan QA-07."""
    lines = [tokens(p["response"]) for p in run["predictions"]]
    rouge = [rouge_l(t, tokens(references[p["test_id"]])) for t, p in zip(lines, run["predictions"])
             if p["test_id"] in references]
    return {"ppl_npc_v2": float(run["loss"]["npc_v2"]["perplexity"]), "ppl_light": float(run["loss"]["light"]["perplexity"]),
            "ppl_all": float(run["loss"]["all"]["perplexity"]), "rougeL_all": mean(rouge),
            "distinct1": distinct(lines, 1), "distinct2": distinct(lines, 2), "words": mean(map(len, lines))}


def load_e0(runs_dir: Path, heldout: Path) -> tuple[dict, dict, dict[str, str]]:
    """Kunci QA-05, keluaran E0 dari ML-07, dan referensi held-out. Gagal bila salah satunya berubah."""
    manifest_path = EVALUATION / "qa05-manifest.json"
    manifest, data09_path = ml07.read_json(manifest_path), REPO / "data" / "audit" / "DATA-09-manifest.json"
    need(ml07.sha256(data09_path) == manifest["heldout"]["data09_manifest_sha256"], "manifest DATA-09 berbeda dari kunci QA-05")
    need(ml07.sha256(heldout) == manifest["heldout"]["sha256"], "held-out berbeda dari kunci QA-05")
    e0 = ml07.load_run(runs_dir / ml07.RUNS["E0"])
    need(e0["sha256"] == ml07.read_json(AUDIT / "ML-07-batch.json")["runs"]["E0"]["files_sha256"],
         "keluaran E0 berbeda dari audit ML-07")
    references = {r["test_id"]: r["reference"] for r in read_jsonl(heldout)}
    old = qa07_metrics()["E0"]
    need(all(math.isclose(v, old[k], rel_tol=1e-9) for k, v in text_metrics(e0, references).items()),
         "metrik E0 tidak sama dengan QA-07")
    return manifest, e0, references


def qa07_metrics() -> dict[str, dict[str, float]]:
    return {r["model"]: {k: float(v) for k, v in r.items() if k != "model"}
            for r in read_csv(EVALUATION / "QA-07-metrics.csv")}


def report(runs_dir: Path, heldout: Path, scores: Path, e0_scores: Path | None = None) -> dict:
    record = freeze(runs_dir)
    manifest, e0, references = load_e0(runs_dir, heldout)
    runs = {"E0": e0, "E4": ml07.load_run(runs_dir / RUN)}
    pairs = ml07.expected_pairs(manifest, ml07.read_json(REPO / "data" / "audit" / "DATA-09-manifest.json"))
    batch = ml07.reconcile(runs, pairs, ml07.sha256(EVALUATION / "qa05-manifest.json"),
                           {"E4": record["best"]["adapter_sha256"]})
    need(batch["status"] == "ok", f"rekonsiliasi gagal: {[k for k, ok in batch['checks'].items() if not ok]}")

    rows, rates = read_jsonl(scores), qa07_rates()
    check_scores(rows, manifest, "E4")
    rates["E4"] = ok_rates(rows)
    truncated = mean(bool(r["truncated"]) for r in rows)
    reasons = verdict(rates["E4"], rates["E0"], truncated, manifest["criteria"]["batch"])

    metrics = qa07_metrics()
    metrics["E4"] = text_metrics(runs["E4"], references)

    tests = None
    if e0_scores and e0_scores.exists():
        old = read_jsonl(e0_scores)
        check_scores(old, manifest, "E0")
        need(all(math.isclose(v, rates["E0"][k]) for k, v in ok_rates(old).items()), "skor E0 berbeda dari QA-07")
        tests = [mcnemar(old, rows, seed) for seed in manifest["custom_seeds"]]
    return {"task": "ML-12", "e4": record, "passed": not reasons, "reject_reasons": reasons, "ok": rates,
            "truncated_rate": truncated, "english_rate": mean(bool(r["english"]) for r in rows),
            "metrics": {m: {k: metrics[m][k] for k in metrics["E4"]} for m in MODELS}, "mcnemar_vs_e0": tests,
            "scores_sha256": ml07.sha256(scores), "batch": batch}


def markdown(doc: dict) -> str:
    def table(head: list[str], rows: list[list]) -> list[str]:
        return ["| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head), *rows]] + [""]

    lines = ["# ML-12 · Evaluasi akhir E4", "",
             f"**{'LULUS' if doc['passed'] else 'TIDAK LULUS'}** kriteria QA-05 terhadap E0."
             + ("" if doc["passed"] else " Alasan: " + "; ".join(doc["reject_reasons"]) + "."), "",
             f"E4 berasal dari {doc['e4']['source']} dan dibekukan {doc['e4']['frozen_utc']}, sebelum batch dijalankan.", "",
             "## Respons OK menurut judge terkunci (200 per model)", ""]
    cats = ["all"] + sorted(c for c in doc["ok"]["E0"] if c != "all")
    lines += table(["Kategori", *MODELS], [[c, *[f"{doc['ok'][m][c]:.1%}" for m in MODELS]] for c in cats])
    keys = list(doc["metrics"]["E0"])
    lines += ["## Metrik tanpa judge", ""]
    lines += table(["Model", *keys], [[m, *[f"{doc['metrics'][m][k]:.4f}" for k in keys]] for m in MODELS])
    if doc["mcnemar_vs_e0"]:
        lines += ["## McNemar eksak terhadap E0", ""]
        lines += table(["Seed", "Gagal jadi OK", "OK jadi gagal", "p"],
                       [[t["seed"], t["gain"], t["loss"], f"{t['p_exact']:.4g}"] for t in doc["mcnemar_vs_e0"]])
    return "\n".join(lines + [
        "E4 dirancang setelah kegagalan E1 dan E3-v2 pada 100 kasus ini dibaca, jadi evaluasinya tidak sepenuhnya buta. "
        "Tes frasa QA-05 juga menolak sebagian parafrasa yang benar, untuk semua model."]) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    f = sub.add_parser("freeze")
    f.add_argument("--fallback", action="store_true", help="pakai kandidat ML-10 karena ML-11 tidak selesai sampai batas waktu")
    c = sub.add_parser("check")
    r = sub.add_parser("report")
    r.add_argument("--scores", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--e0-scores", type=Path)
    for p in (c, r):
        p.add_argument("--heldout", type=Path, required=True)
    for p in (f, c, r):
        p.add_argument("--runs-dir", type=Path, required=True)
    args = ap.parse_args(argv)
    try:
        if args.mode == "freeze":
            print(json.dumps(freeze(args.runs_dir, args.fallback), indent=1))
            return 0
        if args.mode == "check":
            load_e0(args.runs_dir, args.heldout)
            print("Keluaran E0, held-out, dan metrik QA-07 cocok.")
            return 0
        doc = report(args.runs_dir, args.heldout, args.scores, args.e0_scores)
    except (Ml12Error, sweep.SweepError, OSError, KeyError) as e:
        print(f"GAGAL: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "ML-12-evaluasi.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    (args.out / "ML-12-laporan.md").write_text(markdown(doc), encoding="utf-8")
    print(markdown(doc))
    print("LAPORAN_JSON " + json.dumps(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
