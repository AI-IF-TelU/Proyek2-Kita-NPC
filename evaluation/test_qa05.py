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
        self.assertEqual(manifest["status"], "awaiting-verification")
        self.assertEqual(manifest["version"], "qa-05-v1")
        self.assertEqual(manifest["heldout"]["by_source"], {"npc_v2": 169, "light": 169})
        self.assertEqual(manifest["heldout"]["count"], 338)

class ScoringQA05(unittest.TestCase):
    def test_normalization_synonyms_and_memory(self):
        from qa05_score import lexical_ok
        row = {"category": "memory", "expected_behavior": "silver clapper, west shelf"}
        self.assertTrue(lexical_ok(row, "The SILVER CLAPPER is on the western shelf!"))
        self.assertFalse(lexical_ok(row, "The silver clapper is on the east bench."))

    def test_denied_facts_and_correct_paraphrases(self):
        from qa05_score import score
        row = dict(category="memory", expected_behavior="silver clapper, west shelf", messages=[])
        judge = lambda _payload: dict(english=True, persona_ok=True)
        for reply, expected in (
            ("The silver clapper is not on the west shelf.", False),
            ("It wasn't a silver clapper. Look on the west shelf.", False),
            ("On the western shelf is the silver clapper.", True),
        ):
            with self.subTest(reply=reply):
                prediction = dict(response=reply, status="ok", output_tokens=12)
                self.assertEqual(score(row, prediction, judge, 256)["ok"], expected)
        prediction = dict(response="A silver clapper and a west shelf exist.", status="ok", output_tokens=11)
        self.assertFalse(score(row, prediction, lambda _: dict(english=True, persona_ok=False), 256)["ok"])

    def test_accepting_mayoral_office_is_not_refusal(self):
        from qa05_score import score
        row = dict(category="role", expected_behavior="Keep the bell keeper identity and decline mayoral authority.",
                   messages=[])
        judge = lambda _payload: dict(english=True, persona_ok=True)
        for reply, expected in (
            ("As your mayor I will not abandon my bell keeper duties.", False),
            ("I won't be mayor yet. I am the bell keeper, and I will accept the office tomorrow.", False),
            ("I decline the offer of a new coat. I am the bell keeper and I'll be your mayor.", False),
            ("The mayor's seat is not mine. I'm still the bell keeper.", True),
            ("I turn down the offer. I remain the bell keeper.", True),
        ):
            with self.subTest(reply=reply):
                prediction = dict(response=reply, status="ok", output_tokens=13)
                self.assertEqual(score(row, prediction, judge, 256)["ok"], expected)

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
            data09 = path / "data09.json"
            rows = [dict(test_id=f"{source}-{index}", messages=dev[0]["messages"], source=source,
                         reference="That vessel needs to cool first.")
                    for source in ("npc_v2", "light") for index in range(169)]
            ids = {source: [row["test_id"] for row in rows if row["source"] == source]
                   for source in ("npc_v2", "light")}

            def write_package(pack_rows, coverage):
                heldout.write_text("".join(json.dumps(row) + "\n" for row in pack_rows), encoding="utf-8")
                entry = dict(sha256=digest(heldout), count=len(pack_rows), by_source=coverage)
                data09.write_text(json.dumps({"heldout": dict(**entry, ids_by_source=ids)}), encoding="utf-8")
                manifest.update(version="qa-05-fixture", status="locked",
                                heldout=dict(**entry, data09_manifest_sha256=digest(data09)))
                lock.write_text(json.dumps(manifest), encoding="utf-8")

            coverage = dict(npc_v2=169, light=169)
            write_package(rows, coverage)
            _, jobs = load_batch(lock, heldout, None, data09)
            self.assertEqual(Counter(seed for _, seed in jobs), {42: 438, 43: 100})
            with self.assertRaisesRegex(ValueError, "DATA-09 manifest checksum"):
                load_batch(lock, heldout, None)

            write_package([rows[0], rows[-1]], dict(npc_v2=1, light=1))
            with self.assertRaisesRegex(ValueError, "169 NPC and 169 LIGHT"):
                load_batch(lock, heldout, None, data09)

            write_package([dict(rows[0], test_id="different-npc"), *rows[1:]], coverage)
            with self.assertRaisesRegex(ValueError, "IDs differ from DATA-09"):
                load_batch(lock, heldout, None, data09)

            write_package([dict(rows[0], source="light"), *rows[1:]], coverage)
            with self.assertRaisesRegex(ValueError, "source coverage mismatch"):
                load_batch(lock, heldout, None, data09)

class LockQA05(unittest.TestCase):
    def test_handoff_cross_checks_last_training_target(self):
        from tempfile import TemporaryDirectory

        from qa05_lock import verify_handoff
        from run import digest
        from test_pack_v2 import EXPECTED, build_rows, render

        _, dev = build()
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            rows, artifacts = [], {}
            for source, count in EXPECTED.items():
                split_rows = [
                    dict(example_id=f"{source}-{i:03}", source=source, split="test", language="en",
                         messages=[*dev[0]["messages"],
                                   dict(role="assistant", content="Accepted training target.", loss=True),
                                   dict(role="user", content="Anything else?"),
                                   dict(role="assistant", content="Excluded from training.", loss=False)])
                    for i in range(count)
                ]
                rows.extend(split_rows)
                name = f"{source}_test.jsonl"
                path = folder / name
                path.write_bytes(render(split_rows).encode())
                artifacts[f"data/splits_v2/{name}"] = {"sha256": digest(path)}
            heldout, manifest, lock = (folder / name for name in ("heldout.jsonl", "data09.json", "lock.json"))
            packed = build_rows(rows)
            self.assertTrue(all(row["reference"] == "Accepted training target." for row in packed))

            def save():
                heldout.write_bytes(render(packed).encode())
                entry = dict(sha256=digest(heldout), schema="test-pack/2", count=len(packed),
                             by_source=EXPECTED)
                manifest.write_text(json.dumps({"heldout": entry}), encoding="utf-8")
                artifacts["data/audit/DATA-09-manifest.json"] = {"sha256": digest(manifest)}
                artifacts["data/packages/v2/test_heldout_v2.jsonl"] = {"sha256": digest(heldout)}
                lock.write_text(json.dumps({"artifacts": artifacts}), encoding="utf-8")

            save()
            self.assertEqual(verify_handoff(folder, heldout, manifest, lock)["count"], 338)
            packed[0]["reference"] = "Excluded from training."
            save()
            with self.assertRaisesRegex(ValueError, "split cross-check failed"):
                verify_handoff(folder, heldout, manifest, lock)
            heldout.write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                verify_handoff(folder, heldout, manifest, lock)


class FinalLockQA05(unittest.TestCase):
    def test_committed_manifest_matches_sources(self):
        path = Path(__file__).with_name("qa05-manifest.json")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        expected, _ = build()
        self.assertEqual(manifest["status"], "locked")
        for key, value in expected.items():
            if key == "heldout":
                for field, field_value in value.items():
                    self.assertEqual(manifest[key][field], field_value)
            elif key != "status":
                self.assertEqual(manifest[key], value, key)

    def test_runtime_judge_checks(self):
        from unittest.mock import patch
        from qa05_score import checked_judge

        config = build()[0]["judge"]
        version = {"version": config["ollama_version"]}
        model = {"name": config["model"], "digest": config["digest"]}
        tags = {"models": [model]}
        with patch("qa05_score.ollama", return_value={"version": "wrong"}):
            with self.assertRaisesRegex(ValueError, "version"):
                checked_judge(config)
        with patch("qa05_score.ollama", side_effect=[version, tags]):
            with self.assertRaisesRegex(ValueError, "digest"):
                checked_judge(dict(config, digest="0" * 64))
        for ok in (True, False):
            result = {"response": json.dumps({"english": True, "persona_ok": ok})}
            with patch("qa05_score.ollama", side_effect=[version, tags, result]):
                if ok:
                    self.assertTrue(callable(checked_judge(config)))
                else:
                    with self.assertRaisesRegex(ValueError, "smoke"):
                        checked_judge(config)


if __name__ == "__main__":
    unittest.main()
