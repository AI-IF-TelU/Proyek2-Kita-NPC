"""Tes rekonsiliasi ML-07 dengan tiga run sintetis (tanpa GPU)."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import ml07_package as ml07  # noqa: E402

MANIFEST = {"cases": [{"test_id": "c1"}], "custom_seeds": [42, 43], "heldout_seeds": [42]}
DATA09 = {"heldout": {"ids_by_source": {"npc_v2": ["n1"], "light": ["l1"]}}}
ADAPTERS = {exp: {"adapter_config.json": "cfg-" + exp, "adapter_model.safetensors": "w-" + exp}
            for exp in ("E1", "E3-v2")}
PAIRS = ml07.expected_pairs(MANIFEST, DATA09)


def fake_run(exp):
    meta = dict(run_id=ml07.RUNS[exp], experiment_id=exp, adapter=ADAPTERS.get(exp, {}), complete=True,
                expected_rows=len(PAIRS), manifest_sha256="m", base="b", revision="r", dtype="bf16",
                decoding={"max_new_tokens": 256}, torch="t", transformers="tf")
    preds = [dict(test_id=t, seed=s, experiment_id=exp, run_id=ml07.RUNS[exp], status="ok")
             for t, s in sorted(PAIRS)]
    loss = {src: dict(nll_sum="1", target_tokens="2", mean_nll="0.5", perplexity="1.6", failed_samples="0")
            for src in ("npc_v2", "light", "all")}
    return dict(meta=meta, predictions=preds, loss=loss, sha256={})


class Reconcile(unittest.TestCase):
    def setUp(self):
        self.runs = {exp: copy.deepcopy(fake_run(exp)) for exp in ml07.RUNS}

    def failed(self):
        result = ml07.reconcile(self.runs, PAIRS, "m", ADAPTERS)
        return {name for name, ok in result["checks"].items() if not ok}

    def test_complete_batch_passes(self):
        result = ml07.reconcile(self.runs, PAIRS, "m", ADAPTERS)
        self.assertEqual(result["status"], "ok")
        self.assertEqual((result["actual_outputs"], result["expected_outputs"]), (12, 12))

    def test_missing_pair(self):
        self.runs["E1"]["predictions"].pop()
        self.assertEqual(self.failed(), {"E1_row_count", "E1_pairs_match"})

    def test_duplicate_pair(self):
        preds = self.runs["E0"]["predictions"]
        preds[1] = dict(preds[0])
        self.assertEqual(self.failed(), {"E0_no_duplicates", "E0_pairs_match"})

    def test_version_adapter_and_denominator_mismatch(self):
        self.runs["E3-v2"]["meta"]["dtype"] = "fp16"
        self.runs["E1"]["meta"]["adapter"] = ADAPTERS["E3-v2"]
        self.runs["E0"]["loss"]["light"]["target_tokens"] = "3"
        self.assertEqual(self.failed(), {"same_dtype", "E1_adapter", "same_loss_denominators"})

    def test_failures_are_recorded_not_fatal(self):
        self.runs["E0"]["predictions"][0]["status"] = "error"
        result = ml07.reconcile(self.runs, PAIRS, "m", ADAPTERS)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(len(result["failures"]), 1)


if __name__ == "__main__":
    unittest.main()
