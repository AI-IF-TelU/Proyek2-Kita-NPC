"""Tes ML-11 tanpa GPU: data-v2.1, sumber behavior, gerbang perilaku per checkpoint, dan notebook."""
import ast
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TRAINING = Path(__file__).resolve().parents[1]
REPO = TRAINING.parent
sys.path[:0] = [str(TRAINING / "scripts"), str(REPO / "data" / "scripts")]
import behavior_checks as bc  # noqa: E402
import behavior_generate as bg  # noqa: E402
import behavior_probe as bp  # noqa: E402
import e3_common as ec  # noqa: E402
import e3_train  # noqa: E402

E1, E4 = (json.loads((TRAINING / "configs" / f"{n}.json").read_text(encoding="utf-8")) for n in ("e1", "e4"))


def load(raw):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "c.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        return ec.load_e3_config(path)


class Config(unittest.TestCase):
    def test_e4_is_v2_and_uses_the_files_built_by_data11(self):
        cfg = load(E4)
        self.assertTrue(ec.is_v2(cfg))
        self.assertEqual(cfg["data"]["train"], {"npc_v2": bg.NPC_OUT, "synthetic": bg.SYNTHETIC, "behavior": bg.BEHAVIOR_OUT})
        self.assertEqual(cfg["data"]["valid"], {"npc_v2": bg.NPC_VALID})
        self.assertTrue((REPO / cfg["probe"]["behavior_dev"]).is_file())
        for key in ("model", "lora", "loss", "max_seq_len"):  # perbandingan dengan E1 tetap setara
            self.assertEqual(E4[key], E1[key])

    def test_unsafe_configs_are_rejected(self):
        def changed(raw, value, *keys):
            c = copy.deepcopy(raw)
            node = c
            for k in keys[:-1]:
                node = node[k]
            node[keys[-1]] = value
            return c

        for bad in (changed(E1, "data/x.jsonl", "data", "train", "behavior"),
                    changed(E4, "data/x_test.jsonl", "data", "train", "behavior"),
                    changed(E4, "data/x.jsonl", "data", "valid", "behavior"),
                    changed(E4, "evaluation/cases.jsonl", "probe", "behavior_dev"),
                    changed(E4, "data-v2.2", "data", "version")):
            with self.assertRaises(ec.E3Error):
                load(bad)


class BehaviorGate(unittest.TestCase):
    """Model palsu: menjawab semua soal dengan jawaban QA-09 yang sudah dinilai benar atau salah."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.behavior = bc.load_dev()
        self.old = bp.load_dev_prompts(REPO / E4["probe"]["dev_cards"])
        self.wrong: set[str] = set()
        self.enterContext(mock.patch.object(bp, "run_gpu_probe", self.fake_probe))
        self.enterContext(mock.patch.object(bc, "check", lambda expect, reply: reply.startswith("Right")))

    def fake_probe(self, model, tok, prompts, max_new_tokens=160, batch_size=8):
        replies = [("Wrong" if p.get("kind") in self.wrong else "Right") + " answer" + " and more words" * 8
                   for p in prompts]
        return bp.evaluate_replies(prompts, replies), [{"test_id": p["test_id"], "reply": r}
                                                       for p, r in zip(prompts, replies)]

    def checkpoint(self, step, e0):
        return e3_train.probe_checkpoint(None, None, step, E4["probe"], self.old, 57.0, self.behavior, e0, self.out)

    def test_lower_nll_that_fails_the_gate_is_not_selected(self):
        e0 = e3_train.run_behavior(None, None, E4["probe"], self.behavior, self.out / "behavior-step-00000.jsonl")
        self.assertEqual(e0["total"], 1.0)
        good = self.checkpoint(25, e0)
        self.wrong = {"memory"}
        bad = self.checkpoint(50, e0)
        self.assertTrue(good["passed"], good["reject_reasons"])
        self.assertFalse(bad["passed"])
        self.assertTrue(any("memory" in r for r in bad["reject_reasons"]))
        self.assertEqual(len((self.out / "behavior-step-00050.jsonl").read_text(encoding="utf-8").splitlines()), 120)
        evals = [{"step": 25, "npc_v2": 1.9, "macro_valid_nll": 1.9, "probe": good},
                 {"step": 50, "npc_v2": 1.7, "macro_valid_nll": 1.7, "probe": bad}]
        self.assertEqual(ec.select_best(evals, sources=("npc_v2",), require_probe_ok=True)["step"], 25)
        with self.assertRaises(ec.E3Error):
            ec.select_best(evals[1:], sources=("npc_v2",), require_probe_ok=True)

    def test_e1_probe_without_behavior_is_unchanged(self):
        summary = e3_train.probe_checkpoint(None, None, 50, E1["probe"], self.old, 40.0, [], None, self.out)
        self.assertTrue(summary["passed"])
        self.assertNotIn("behavior", summary)


class Notebook(unittest.TestCase):
    def test_notebook_is_valid_and_has_no_token(self):
        cells = json.loads((TRAINING / "notebooks" / "colab_ml11.ipynb").read_text(encoding="utf-8"))["cells"]
        code = ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]
        for c in code:
            ast.parse(c)
        text = "\n".join(code)
        for needed in ("training/configs/e4.json", "feasibility", "data-v2.1.lock.json"):
            self.assertIn(needed, text)
        self.assertNotRegex(text, r"ghp_|github_pat_")

    @staticmethod
    def failure_cell():
        cells = json.loads((TRAINING / "notebooks" / "colab_ml11.ipynb").read_text(encoding="utf-8"))["cells"]
        return next("".join(c["source"]) for c in cells if "def run_failure" in "".join(c["source"]))

    def run_failure(self):
        """Ambil run_failure dari sel notebook, tanpa menjalankan sel (butuh Colab)."""
        node = next(n for n in ast.parse(self.failure_cell()).body if isinstance(n, ast.FunctionDef) and n.name == "run_failure")
        scope = {}
        exec(compile(ast.Module([node], []), "colab_ml11", "exec"), scope)  # noqa: S102
        return scope["run_failure"]

    def test_failure_after_selected_checkpoint_is_reported(self):
        failure = self.run_failure()(
            {"status": "failed", "best": {"step": 121}, "checks": {"adapter_reloads_on_same_base": False, "loss_finite": True}}, 1)
        self.assertIn("GAGAL", failure)
        self.assertIn("121", failure)
        self.assertIn("adapter_reloads_on_same_base", failure)
        self.assertIn("jangan ulangi training", failure.lower())

    def test_failed_report_is_reported_even_when_training_was_skipped(self):
        self.assertTrue(self.run_failure()({"status": "failed", "best": {"step": 121}}, 0))

    def test_missing_report_is_a_failure(self):
        self.assertTrue(self.run_failure()({}, 1))

    def test_passing_and_gate_b_runs_are_accepted(self):
        run_failure = self.run_failure()
        self.assertIsNone(run_failure({"status": "ok", "best": {"step": 121}, "checks": {"loss_finite": True}}, 0))
        self.assertIsNone(run_failure({"status": "failed", "error": "NonFiniteLoss: semua checkpoint ditolak"}, 1))

    def test_failure_is_raised_before_the_done_message(self):
        text = self.failure_cell()
        self.assertLess(text.index("raise RuntimeError(failure)"), text.index('print("Selesai.'))


if __name__ == "__main__":
    unittest.main()
