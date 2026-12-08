"""Tes ML-04 tanpa GPU: rekonsiliasi batch E0/E3 dan salinan penilaian buta."""
import copy
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ml04_package as mp  # noqa: E402

IDS = ["qa-en-a-1", "light:test:1", "npc_v2:1"]
META = {"base": "Qwen", "revision": "r", "dtype": "bf16", "decoding": {"max_new_tokens": 256},
        "template_sha256": "t", "manifest": "m", "seed": 42, "torch": "x", "transformers": "y", "complete": True,
        "generation_failures": 0, "loss_failures": 0}


def run(exp, ids=IDS, tokens="10"):
    meta = {**META, "run_id": f"qa-{exp}", "experiment_id": exp, "adapter": {"a": "h"} if exp == "E3" else {}}
    preds = [{"run_id": meta["run_id"], "test_id": t, "experiment_id": exp, "seed": 42, "response": f"{exp}:{t}",
              "output_tokens": 5, "status": "ok", "error_code": None} for t in ids]
    loss = {s: {"source": s, "nll_sum": "1", "target_tokens": tokens, "mean_nll": "1", "perplexity": "2",
                "failed_samples": "0"} for s in ("light", "npc_v2", "all")}
    return {"meta": meta, "predictions": preds, "loss": loss, "sha256": {}}


class Reconcile(unittest.TestCase):
    def test_complete_pair_passes(self):
        r = mp.reconcile({"E0": run("E0"), "E3": run("E3")}, IDS)
        self.assertEqual(r["status"], "ok", r["checks"])
        self.assertEqual((r["expected_outputs"], r["actual_outputs"]), (6, 6))

    def test_missing_duplicate_and_failed_rows(self):
        e3 = run("E3", ids=IDS[:2] + IDS[:1])
        e3["predictions"][1].update(status="failed", error_code="input_too_long")
        r = mp.reconcile({"E0": run("E0"), "E3": e3}, IDS)
        self.assertFalse(r["checks"]["E3_covers_all_cases"])
        self.assertFalse(r["checks"]["E3_no_duplicates"])
        self.assertEqual([f["error_code"] for f in r["failures"]], ["input_too_long"])
        self.assertEqual(r["status"], "failed")

    def test_loss_denominator_and_version_mismatch(self):
        e3 = run("E3", tokens="11")
        e3["meta"]["revision"] = "lain"
        r = mp.reconcile({"E0": run("E0"), "E3": e3}, IDS)
        self.assertFalse(r["checks"]["same_loss_denominators"])
        self.assertFalse(r["checks"]["same_versions"])

    def test_e0_with_adapter_fails(self):
        e0 = copy.deepcopy(run("E0"))
        e0["meta"]["adapter"] = {"a": "h"}
        self.assertFalse(mp.reconcile({"E0": e0, "E3": run("E3")}, IDS)["checks"]["E0_has_no_adapter"])


class Blind(unittest.TestCase):
    def test_blind_copy_hides_model_and_key_maps_back(self):
        runs = {"E0": run("E0"), "E3": run("E3")}
        rows, key = mp.blind_copy(runs, random.Random(1))
        self.assertEqual(sorted(r["test_id"] for r in rows), sorted(IDS))
        for r in rows:
            self.assertEqual(set(r), {"test_id", "A", "B"})
            self.assertEqual(r["A"], f"{key[r['test_id']]['A']}:{r['test_id']}")
            self.assertEqual({key[r["test_id"]]["A"], key[r["test_id"]]["B"]}, {"E0", "E3"})

    def test_positions_vary(self):
        ids = [f"t{i}" for i in range(40)]
        _, key = mp.blind_copy({"E0": run("E0", ids), "E3": run("E3", ids)}, random.Random(0))
        self.assertTrue(0 < sum(k["A"] == "E3" for k in key.values()) < 40)


if __name__ == "__main__":
    unittest.main()
