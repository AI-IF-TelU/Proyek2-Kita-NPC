"""Tes ML-12 tanpa GPU: pembekuan E4, kriteria kelulusan, metrik, dan laporan dengan run palsu."""
import ast
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TRAINING = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TRAINING / "scripts"))
import ml07_package as ml07  # noqa: E402
import ml12_package as ml12  # noqa: E402

MANIFEST = ml07.read_json(ml12.EVALUATION / "qa05-manifest.json")
DATA09 = ml07.read_json(ml12.REPO / "data" / "audit" / "DATA-09-manifest.json")
LIMITS = MANIFEST["criteria"]["batch"]
REJECTED = {"status": "error", "error": "E3Error: semua checkpoint ditolak oleh gerbang probe perilaku"}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.runs = Path(tmp.name)

    def adapter(self, rel, text="bobot"):
        folder = self.runs / rel
        folder.mkdir(parents=True)
        for name in ml07.ADAPTER_FILES:
            (folder / name).write_text(text + name, encoding="utf-8")
        return folder

    def ml11(self, doc):
        path = self.runs / ml12.ML11_RUN / "train" / "report.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc), encoding="utf-8")

    def passed_ml11(self):
        folder = self.adapter(f"{ml12.ML11_RUN}/train/adapter_best")
        self.ml11({"status": "ok", "best": {"step": 75, "adapter_sha256": {**ml12.adapter_sha(folder), "README.md": "x"}}})
        return folder


class Freeze(Base):
    def fallback(self):
        def fake(name, runs_dir, dst):
            self.assertEqual(name, "E3-v2-s100-x0.5")
            return {"best": {"adapter_sha256": ml12.adapter_sha(self.adapter(dst.name, "cadangan"))}}
        return mock.patch.object(ml12.sweep, "freeze", fake)

    def test_passing_ml11_checkpoint_becomes_e4(self):
        folder = self.passed_ml11()
        with self.assertRaises(ml12.Ml12Error):
            ml12.freeze(self.runs, fallback=True)
        record = ml12.freeze(self.runs)
        self.assertIn("ML-11 langkah 75", record["source"])
        self.assertEqual(ml12.freeze(self.runs), record)
        (folder / "adapter_model.safetensors").write_text("diganti", encoding="utf-8")
        with self.assertRaises(ml12.Ml12Error):
            ml12.freeze(self.runs)

    def test_passing_checkpoint_counts_even_if_a_later_check_failed(self):
        self.passed_ml11()
        path = self.runs / ml12.ML11_RUN / "train" / "report.json"
        path.write_text(path.read_text(encoding="utf-8").replace('"ok"', '"failed"'), encoding="utf-8")
        self.assertIn("ML-11", ml12.freeze(self.runs)["source"])

    def test_rejected_ml11_uses_the_ml10_candidate(self):
        self.ml11(REJECTED)
        with self.fallback():
            record = ml12.freeze(self.runs)
        self.assertEqual(record["adapter_dir"], ml12.FALLBACK_DIR)
        self.ml11({"status": "ok", "best": {}})  # hasil yang datang belakangan tidak mengganti E4
        self.assertEqual(ml12.freeze(self.runs), record)

    def test_unfinished_ml11_needs_an_explicit_fallback(self):
        for doc in (None, {"status": "error", "error": "CUDA error"}):
            if doc:
                self.ml11(doc)
            with self.assertRaises(ml12.Ml12Error):
                ml12.freeze(self.runs)
        with self.fallback():
            self.assertIn("ML-10", ml12.freeze(self.runs, fallback=True)["source"])


class Verdict(unittest.TestCase):
    def test_rule_reproduces_qa07(self):
        rates = ml12.qa07_rates()
        self.assertAlmostEqual(rates["E0"]["all"], 0.82)
        self.assertTrue(ml12.verdict(rates["E1"], rates["E0"], 0, LIMITS))
        self.assertTrue(ml12.verdict(rates["E3-v2"], rates["E0"], 0, LIMITS))
        self.assertEqual(ml12.verdict(rates["E0"], rates["E0"], 0.05, LIMITS), [])

    def test_each_criterion_can_fail(self):
        e0 = {"all": 0.8, "role": 0.8, "memory": 0.8}
        self.assertEqual(ml12.verdict({"all": 0.8, "role": 0.7, "memory": 0.9}, e0, 0, LIMITS), [])
        self.assertEqual(len(ml12.verdict({"all": 0.795, "role": 0.8, "memory": 0.79}, e0, 0, LIMITS)), 1)
        self.assertEqual(len(ml12.verdict({"all": 0.8, "role": 0.65, "memory": 0.95}, e0, 0, LIMITS)), 1)
        self.assertEqual(len(ml12.verdict(e0, e0, 0.06, LIMITS)), 1)

    def test_mcnemar_matches_qa07(self):
        def rows(values):
            return [{"test_id": i, "seed": 42, "ok": v} for i, v in enumerate(values)]
        got = ml12.mcnemar(rows([True] * 25 + [False] * 2), rows([False] * 25 + [True] * 2), 42)
        self.assertEqual((got["gain"], got["loss"]), (2, 25))
        self.assertAlmostEqual(got["p_exact"], 5.647540092468262e-06)


class Report(Base):
    def setUp(self):
        super().setUp()
        self.passed_ml11()
        self.record = ml12.freeze(self.runs)
        self.pairs = sorted(ml07.expected_pairs(MANIFEST, DATA09))
        ids = {i: s for s, v in DATA09["heldout"]["ids_by_source"].items() for i in v}
        self.heldout = self.runs / "heldout.jsonl"
        self.heldout.write_text("".join(json.dumps({"test_id": i, "reference": "the gate is open"}) + "\n" for i in ids),
                                encoding="utf-8")
        for exp, name in (("E0", ml07.RUNS["E0"]), ("E4", ml12.RUN)):
            self.write_run(exp, name)
        self.scores = self.runs / "scores.jsonl"
        self.write_scores(lambda case, n: True)
        manifest = json.loads(json.dumps(MANIFEST))
        manifest["heldout"]["sha256"] = ml07.sha256(self.heldout)
        audit = {"runs": {"E0": {"files_sha256": ml07.load_run(self.runs / ml07.RUNS["E0"])["sha256"]}}}
        real_json, real_csv = ml07.read_json, ml12.read_csv
        e0_metrics = ml12.text_metrics(ml07.load_run(self.runs / ml07.RUNS["E0"]),
                                       dict.fromkeys(ids, "the gate is open"))
        self.enterContext(mock.patch.object(ml07, "read_json", lambda p: manifest if p.name == "qa05-manifest.json" else
                                            audit if p.name == "ML-07-batch.json" else real_json(p)))
        self.enterContext(mock.patch.object(ml12, "read_csv", lambda p: [{**r, **(e0_metrics if r["model"] == "E0" else {})}
                                                                         for r in real_csv(p)]))

    def write_run(self, exp, name):
        folder = self.runs / name
        folder.mkdir()
        sha = ml07.sha256(ml12.EVALUATION / "qa05-manifest.json")
        meta = dict(run_id=name, experiment_id=exp, adapter=self.record["best"]["adapter_sha256"] if exp == "E4" else {},
                    complete=True, expected_rows=len(self.pairs), manifest_sha256=sha, base="b", revision="r", dtype="bf16",
                    decoding={}, torch="t", transformers="tf", generation_failures=0, loss_failures=0)
        (folder / "run.json").write_text(json.dumps(meta), encoding="utf-8")
        (folder / "predictions.jsonl").write_text("".join(json.dumps(dict(
            test_id=t, seed=s, experiment_id=exp, run_id=name, status="ok", response=f"The gate {exp} is open")) + "\n"
            for t, s in self.pairs), encoding="utf-8")
        with open(folder / "test_loss_results.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, ["source", "nll_sum", "target_tokens", "mean_nll", "perplexity", "failed_samples"])
            w.writeheader()
            for src in ("npc_v2", "light", "all"):
                w.writerow(dict(source=src, nll_sum=2, target_tokens=2, mean_nll=1, perplexity=2.718, failed_samples=0))

    def write_scores(self, ok):
        self.scores.write_text("".join(json.dumps(dict(
            test_id=c["test_id"], category=c["category"], experiment_id="E4", seed=s, english=True, truncated=False,
            judge_digest=MANIFEST["judge"]["digest"], ok=ok(c, n))) + "\n"
            for n, c in enumerate(MANIFEST["cases"]) for s in MANIFEST["custom_seeds"]), encoding="utf-8")

    def report(self):
        return ml12.report(self.runs, self.heldout, self.scores)

    def test_pass_and_fail(self):
        doc = self.report()
        self.assertTrue(doc["passed"], doc["reject_reasons"])
        text = ml12.markdown(doc)
        self.assertIn("**LULUS**", text)
        self.assertNotIn("The gate", json.dumps(doc) + text)
        self.write_scores(lambda case, n: n % 2 == 0)
        doc = self.report()
        self.assertFalse(doc["passed"])
        self.assertIn("**TIDAK LULUS**", ml12.markdown(doc))

    def test_changed_e0_files_are_found_before_the_batch(self):
        args = ["check", "--runs-dir", str(self.runs), "--heldout", str(self.heldout)]
        with mock.patch("builtins.print"):
            self.assertEqual(ml12.main(args), 0)
            path = self.runs / ml07.RUNS["E0"] / "predictions.jsonl"
            path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            self.assertEqual(ml12.main(args), 1)

    def test_incomplete_or_foreign_inputs_are_rejected(self):
        full = self.scores.read_text(encoding="utf-8")
        for bad in (full.split("\n", 1)[1], full.replace('"experiment_id": "E4"', '"experiment_id": "E1"', 1),
                    full.replace(MANIFEST["judge"]["digest"], "0" * 64, 1)):
            self.scores.write_text(bad, encoding="utf-8")
            with self.assertRaises(ml12.Ml12Error):
                self.report()
        self.scores.write_text(full, encoding="utf-8")
        meta = self.runs / ml12.RUN / "run.json"
        meta.write_text(meta.read_text(encoding="utf-8").replace('"bf16"', '"fp16"'), encoding="utf-8")
        with self.assertRaisesRegex(ml12.Ml12Error, "same_dtype"):
            self.report()


class Notebook(unittest.TestCase):
    def test_notebook_is_valid_and_has_no_token(self):
        cells = json.loads((TRAINING / "notebooks" / "colab_ml12.ipynb").read_text(encoding="utf-8"))["cells"]
        code = ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]
        for c in code:
            ast.parse(c)
        self.assertNotRegex("\n".join(code), r"ghp_|github_pat_")


if __name__ == "__main__":
    unittest.main()
