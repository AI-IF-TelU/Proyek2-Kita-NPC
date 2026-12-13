"""Audit a local ML-07 handoff without copying predictions into Git."""
import argparse
import csv
import math
import sys
from collections import Counter
from pathlib import Path

from qa05_lock import DATA09, HERE, verify_handoff
from qa05_run import load_batch

sys.path.insert(0, str(HERE.parent / "training/scripts"))
import ml07_package as ml


def check(ok, label):
    if not ok:
        raise ValueError(label)


def check_loss(loss):
    check(set(loss) == {"npc_v2", "light", "all"}, "loss sources")
    for source, row in loss.items():
        nll, tokens = float(row["nll_sum"]), int(row["target_tokens"])
        check(math.isfinite(nll) and nll >= 0 and tokens > 0 and int(row["failed_samples"]) == 0,
              f"{source}: loss totals")
        mean = nll / tokens
        check(math.isclose(mean, float(row["mean_nll"])) and
              math.isclose(math.exp(mean), float(row["perplexity"])), f"{source}: NLL/PPL")
    for key in ("nll_sum", "target_tokens"):
        total = sum(float(loss[s][key]) for s in ("npc_v2", "light"))
        check(math.isclose(total, float(loss["all"][key])), f"aggregate {key}")


def audit(root, data):
    manifest = HERE / "qa05-manifest.json"
    heldout = data / "test_heldout_v2.jsonl"
    config, jobs = load_batch(manifest, heldout, None, DATA09)
    check(config["version"] == "qa-05-v1" and config["heldout"] == verify_handoff(data, heldout),
          "QA-05 / DATA-09 lock")
    expected = {(row["test_id"], seed): row.get("source", "custom") for row, seed in jobs}
    check(len(expected) == len(jobs) == 538 and config["models"] == list(ml.RUNS), "coverage")
    records = HERE.parent / "training/audit"
    adapters = {model: ml.read_json(records / file)["best"]["adapter_sha256"]
                for model, file in ml.AUDITS.items()}
    runs = {model: ml.load_run(root / folder) for model, folder in ml.RUNS.items()}
    result = ml.reconcile(runs, set(expected), ml.sha256(manifest), adapters)
    for model, run in runs.items():
        meta, rows = run["meta"], run["predictions"]
        check(meta["run_id"] == ml.RUNS[model] and all(meta[k] == config[k]
              for k in ("base", "revision", "decoding")), f"{model}: metadata")
        counts = Counter((p["test_id"], p["seed"]) for p in rows)
        check(counts == Counter(expected.keys()), f"{model}: missing, extra or duplicate ID/seed")
        for p in rows:
            pair = p["test_id"], p["seed"]
            check(p["source"] == expected[pair] and p["status"] == "ok" and
                  not p["error_code"] and not p.get("loss_error") and p["response"].strip()
                  and 0 < p["output_tokens"] <= config["decoding"]["max_new_tokens"],
                  f"{model}: invalid prediction {pair}")
            if p["truncated"]:
                print("Truncated:", model, *pair, p["source"], p["output_tokens"])
        check(meta["generation_failures"] == meta["loss_failures"] == 0, f"{model}: failures")
        check_loss(run["loss"])
        print(model, len(rows), Counter((p["source"], p["seed"]) for p in rows))
    check(result["status"] == "ok" and not result["failures"], "ML-07 reconciliation")
    package = root / "ml07-paket"
    for path in (records / "ML-07-batch.json", package / "ML-07-batch.json"):
        check(ml.read_json(path) == {"task": "ML-07", **result}, f"batch mismatch: {path}")
    check(ml.read_json(package / "reconcile.json") == result, "reconcile.json mismatch")
    with (package / "failures.csv").open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        check(reader.fieldnames == ["experiment_id", "test_id", "seed", "status", "error_code",
                                    "loss_error"] and not list(reader), "failures.csv mismatch")
    print("PASS", result["actual_outputs"], "outputs,", len(result["checks"]), "checks, 0 reruns")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    args = parser.parse_args()
    audit(args.runs, args.data)
