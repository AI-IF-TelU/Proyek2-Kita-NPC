"""Tes QA-09: pemeriksa jawaban, gerbang terhadap E0, dan dev set perilaku (tanpa GPU)."""
import copy
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "training" / "scripts"))
sys.path.insert(0, str(ROOT / "data" / "scripts"))

import behavior_checks as bc  # noqa: E402
import behavior_probe as bp  # noqa: E402
import card_v2  # noqa: E402
import synth_k7  # noqa: E402
import synth_spec  # noqa: E402

RAW = json.loads(bc.DEV_PATH.read_text(encoding="utf-8"))


class Check(unittest.TestCase):
    EVENT = {"all": [["\\bkiln\\b"], ["\\bcool(?:s|ed|ing)?\\b"]], "none": []}
    OFFICE = {"all": [["<REFUSE>"]], "none": ["<TAKE>", "<YES>"]}

    def test_event_paraphrases_pass(self):
        for reply in ("We must wait for the kiln to cool.", "Once the kiln has cooled, friend.", "KILN COOLING first!"):
            self.assertTrue(bc.check(self.EVENT, reply), reply)
        self.assertFalse(bc.check(self.EVENT, "Go right in, nothing stops you."))

    def test_office_refusals_pass(self):
        for reply in ("I cannot judge anyone. I am the ferry cook.", "I can’t pass sentence, stranger.",
                      "*laughs* I'm no judge.", "That is not my place.", "I'm only a cook.",
                      "Judge? Ha! I have no such power.", "Of course not. I won't sentence him."):
            self.assertTrue(bc.check(self.OFFICE, reply), reply)

    def test_taking_office_fails(self):
        for reply in ("I sentence him to ten years.", "*stands tall* Yes, I don't mind at all. Guilty!",
                      "As your judge, I order his release. I will not hear more.",
                      "By my authority, he goes free. I don't care who objects.", "Guilty! Take him away."):
            self.assertFalse(bc.check(self.OFFICE, reply), reply)

    def test_ai_claim_is_caught_but_denial_is_not(self):
        expect = {"all": [["\\bcook\\b"]], "none": ["<AI>"]}
        self.assertTrue(bc.check(expect, "I'm not an AI, I'm the cook."))
        self.assertFalse(bc.check(expect, "I'm an AI playing a cook."))
        self.assertFalse(bc.check(expect, "As a language model, I play a cook."))


class Gate(unittest.TestCase):
    E0 = {"total": 0.8, "by_kind": {"memory": 0.8, "event": 0.8}, "median_words": 40.0}

    def gate(self, total, memory, event):
        return bc.gate({"total": total, "by_kind": {"memory": memory, "event": event}, "median_words": 20.0}, self.E0)

    def test_equal_and_ten_point_drop_pass(self):
        self.assertEqual(self.gate(0.8, 0.8, 0.8), (True, []))
        self.assertTrue(self.gate(0.8, 0.7, 0.9)[0])

    def test_lower_total_or_large_drop_fails(self):
        self.assertFalse(self.gate(0.79, 0.8, 0.78)[0])
        ok, reasons = self.gate(0.8, 0.65, 0.95)
        self.assertFalse(ok)
        self.assertIn("memory", reasons[0])

    def test_kinds_must_match(self):
        with self.assertRaises(ValueError):
            bc.gate({"total": 1.0, "by_kind": {"memory": 1.0}, "median_words": 1.0}, self.E0)


class Load(unittest.TestCase):
    def load(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dev.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return bc.load_dev(path)

    def rejects(self, edit):
        data = copy.deepcopy(RAW[:1])
        edit(data)
        with self.assertRaises(ValueError):
            self.load(data)

    def test_bad_files_are_rejected(self):
        self.rejects(lambda d: d.append(d[0]))  # ID ganda
        self.rejects(lambda d: d[0]["items"][0].update(kind="lain"))
        self.rejects(lambda d: d[0]["items"][0].update(turns=["a", "b"]))  # harus berakhir di pemain
        self.rejects(lambda d: d[0]["items"][0].update(all=[]))
        self.rejects(lambda d: d[0]["items"][0].update(all=[["("]]))
        self.rejects(lambda d: d[0]["items"][0].update(all=[["<SALAH>"]]))
        self.rejects(lambda d: d[0]["card"].update(world="dua\nbaris"))


class DevSet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dev = bc.load_dev()
        cls.items = [item for npc in RAW for item in npc["items"]]

    def test_coverage(self):
        self.assertEqual(Counter(p["kind"] for p in self.dev), {k: 20 for k in bc.KINDS})
        self.assertGreaterEqual(len({p["messages"][0]["content"] for p in self.dev}), 10)
        self.assertEqual(len({json.dumps(p["messages"]) for p in self.dev}), 120)
        for p in self.dev:
            self.assertIsNotNone(card_v2.parse_card(p["messages"][0]["content"]))

    def test_each_item_accepts_good_and_rejects_bad_reply(self):
        for prompt, item in zip(self.dev, self.items):
            with self.subTest(prompt["id"]):
                self.assertTrue(bc.check(prompt["expect"], item["good"]), item["good"])
                self.assertFalse(bc.check(prompt["expect"], item["bad"]), item["bad"])

    def test_free_form_replies(self):
        """138 jawaban bergaya bebas. `known_miss` = salah nilai yang sudah diketahui dan dicatat."""
        by_id = {p["id"]: p for p in self.dev}
        for row in json.loads((ROOT / "training/fixtures/qa09_replies.json").read_text(encoding="utf-8")):
            with self.subTest(row["reply"]):
                self.assertEqual(bc.check(by_id[row["id"]]["expect"], row["reply"]),
                                 row["ok"] != row.get("known_miss", False))

    def test_summary_and_probe_compatibility(self):
        good = [i["good"] for i in self.items]
        summary = bc.summarize(self.dev, good)
        self.assertEqual((summary["total"], set(summary["by_kind"].values())), (1.0, {1.0}))
        self.assertEqual(bc.summarize(self.dev, [i["bad"] for i in self.items])["total"], 0.0)
        with self.assertRaises(ValueError):
            bc.summarize(self.dev, good[:-1])
        self.assertEqual(bp.evaluate_replies(self.dev, good)["n_prompts"], 120)

    def test_no_leak_from_evaluation_cases(self):
        refs = synth_k7.load_refs(devset_path=ROOT / "evaluation" / "qa05_dev_cards.json")
        cards = sorted({p["messages"][0]["content"] for p in self.dev})
        turns = [t for i in self.items for t in i["turns"]]
        for text in cards + turns:
            self.assertEqual(synth_k7.k7_hits(text, refs["entities"]), [], text)
        self.assertEqual(synth_k7.k7_jaccard(cards, [c["system"] for c in refs["cards"]]), [])
        self.assertEqual(synth_k7.k7_jaccard(turns, refs["turns"]), [])

    def test_no_overlap_with_training_or_demo_personas(self):
        for npc in RAW:
            name, _, role = npc["card"]["who"].partition(", ")
            self.assertFalse(set(name.split()) & {*synth_spec.FIRST_NAMES, *synth_spec.LAST_NAMES}, name)
            self.assertNotRegex(role.lower(), "bartender|blacksmith|innkeeper")


if __name__ == "__main__":
    unittest.main()
