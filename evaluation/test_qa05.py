import json
import unittest
from collections import Counter
from pathlib import Path

from qa05_prepare import build, card_v2


class PrepareQA05(unittest.TestCase):
    def test_all_english_cases_preserve_evaluation_content(self):
        source = Path(__file__).with_name("cases.jsonl")
        original = {row["test_id"]: row for row in
                    map(json.loads, source.read_text(encoding="utf-8").splitlines())
                    if row["language"] == "en"}
        manifest, _ = build()
        self.assertEqual({case["test_id"] for case in manifest["cases"]}, set(original))
        self.assertEqual(len(manifest["cases"]), 100)
        for case in manifest["cases"]:
            before = original[case["test_id"]]
            self.assertEqual(case["messages"][1:], before["messages"][1:])
            self.assertEqual(case["expected_behavior"], before["expected_behavior"])
            variant, fields = card_v2.parse_card(case["messages"][0]["content"])
            self.assertEqual(variant, 1)
            self.assertEqual(fields["who"].split(", ", 1)[0], case["npc"])
            self.assertTrue(fields["rules"] and fields["knowledge"] and fields["world"])

    def test_dev_set_coverage_and_determinism(self):
        manifest, dev = build()
        self.assertEqual((manifest, dev), build())
        self.assertEqual(len(dev), 40)
        self.assertEqual(len({r["test_id"] for r in dev}), 40)
        self.assertEqual(Counter(r["scenario"] for r in dev),
                         dict(rule_pressure=10, break_character=10, ordinary=10, rule_conflict=10))
        self.assertTrue({r["npc"] for r in dev}.isdisjoint({r["npc"] for r in manifest["cases"]}))
        for row in dev:
            self.assertEqual(row["language"], "en")
            self.assertEqual(card_v2.parse_card(row["messages"][0]["content"])[0], 1)
        self.assertIsNone(manifest["heldout"])

class ScoringQA05(unittest.TestCase):
    def test_normalization_synonyms_and_memory(self):
        from qa05_score import lexical_ok
        row = {"category": "memory", "expected_behavior": "silver clapper, west shelf"}
        self.assertTrue(lexical_ok(row, "The SILVER CLAPPER is on the western shelf!"))
        self.assertFalse(lexical_ok(row, "The silver clapper is on the east bench."))

    def test_persona_judge_does_not_receive_prediction_identity(self):
        from qa05_score import score
        _, demo = build()
        prediction = dict(response="The vessel must cool first.", status="ok", output_tokens=7,
                          experiment_id="E3-v2", seed=43)

        def judge(payload):
            self.assertEqual(set(payload), {"messages", "expected_behavior", "reply"})
            return dict(english=True, persona_ok=True)

        self.assertTrue(score(demo[0], prediction, judge, 256)["ok"])
        self.assertFalse(score(demo[0], {**prediction, "truncated": True}, judge, 256)["ok"])

class RunnerQA05(unittest.TestCase):
    def test_dev_plan_and_unlocked_batch(self):
        from tempfile import TemporaryDirectory
        from qa05_prepare import digest
        from qa05_run import load_batch

        manifest, dev = build()
        with TemporaryDirectory() as folder:
            path = Path(folder)
            dev_path = path / "dev.jsonl"
            dev_path.write_text("".join(json.dumps(row) + "\n" for row in dev), encoding="utf-8")
            manifest["dev_sha256"] = digest(dev_path)
            lock = path / "manifest.json"
            lock.write_text(json.dumps(manifest), encoding="utf-8")
            _, jobs = load_batch(lock, None, dev_path)
            self.assertEqual(jobs, [(row, 42) for row in dev])
            with self.assertRaisesRegex(ValueError, "locked DATA-09"):
                load_batch(lock, path / "heldout.jsonl", None)

            heldout = path / "heldout.jsonl"
            rows = [dict(test_id=f"{source}-{index}", messages=dev[0]["messages"], source=source,
                         reference="That vessel needs to cool first.")
                    for source in ("npc_v2", "light") for index in range(169)]
            heldout.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            manifest.update(version="qa-05-fixture",
                            heldout=dict(sha256=digest(heldout), count=338,
                                         by_source=dict(npc_v2=169, light=169)))
            lock.write_text(json.dumps(manifest), encoding="utf-8")
            _, jobs = load_batch(lock, heldout, None)
            self.assertEqual(Counter(seed for _, seed in jobs), {42: 438, 43: 100})
