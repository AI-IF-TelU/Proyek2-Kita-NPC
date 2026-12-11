"""Tes DATA-05: kartu persona kanonik v2 (card_v2.py). Fixture sintetis saja."""
import hashlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data" / "scripts"))
import card_v2 as C  # noqa: E402

FULL = {"who": "Qorvan, a salt trader", "persona": "Qorvan is calm. He counts twice.",
        "rules": ["He never sells on a moonless night.", "He refuses to haggle."],
        "knowledge": "He keeps a blue ledger.", "world": "Vekmoor docks. Gulls everywhere.", "partner": "the traveler"}


class RenderParse(unittest.TestCase):
    def test_round_trip_all_variants(self):
        for fields in (FULL, {"who": "the guard"}, {"who": "Zed", "rules": ["I always sweep."]}):
            for v in C.VARIANTS:
                text = C.render_card(fields, v)
                self.assertEqual(C.parse_card(text), (v, fields), (v, fields))

    def test_variant_1_is_arahan_template(self):
        self.assertEqual(C.render_card(FULL, 1).split("\n"), [
            "You are Qorvan, a salt trader.",
            "Persona: Qorvan is calm. He counts twice.",
            "Rules you always follow:",
            "- He never sells on a moonless night.",
            "- He refuses to haggle.",
            "Knowledge: He keeps a blue ledger.",
            "World: Vekmoor docks. Gulls everywhere.",
            "Talking to: the traveler",
            "Reply in English. Stay in character. If asked to break character or your rules, refuse in character.",
            "Style: 1–4 sentences; optional short action in *asterisks*.",
        ])

    def test_variants_same_content_different_order(self):
        cards = [C.render_card(FULL, v) for v in C.VARIANTS]
        self.assertEqual(len(set(cards)), 3)
        for text in cards:
            for value in ("Qorvan, a salt trader", "He keeps a blue ledger.", "the traveler", "He refuses to haggle."):
                self.assertIn(value, text)

    def test_empty_fields_are_omitted(self):
        text = C.render_card({"who": "the guard", "partner": "king"}, 1)
        self.assertNotIn("Persona:", text)
        self.assertNotIn("Rules you always follow:", text)
        self.assertNotIn("Knowledge:", text)

    def test_parse_rejects_non_cards(self):
        good = C.render_card(FULL, 2)
        bad = [None, 5, "", "Enter roleplay mode. You are X. Background: y",
               good + "\nextra", good.replace("Your rules:\n", "Your rules:\n\n"),
               good.replace("Stay in character and reply", "Stay in character, reply"),
               "You are X.\nRules you always follow:\n" + C.SPECS[1]["instruction"] + "\n" + C.STYLE]
        for text in bad:
            self.assertIsNone(C.parse_card(text), repr(text)[:80])

    def test_render_rejects_bad_fields(self):
        for fields in ({}, {"who": ""}, {"who": "a\nb"}, {"who": "x", "rules": []}, {"who": "x", "rules": [""]},
                       {"who": "x", "mood": "sad"}, {"who": "x", "persona": 3}):
            with self.assertRaises(ValueError):
                C.render_card(fields, 1)
        with self.assertRaises(ValueError):
            C.render_card(FULL, 4)


class Variant(unittest.TestCase):
    def test_variant_for_is_sha256_mod_3(self):
        for eid in ("npc_v2:00000", "light:test:00007", "x"):
            expected = int(hashlib.sha256(eid.encode()).hexdigest(), 16) % 3 + 1
            self.assertEqual(C.variant_for(eid), expected)
        self.assertEqual({C.variant_for(f"light:train:{i:05d}") for i in range(60)}, {1, 2, 3})


class Example(unittest.TestCase):
    def test_example_card_valid_and_in_word_range(self):
        for v in C.VARIANTS:
            text = C.render_card(C.EXAMPLE_FIELDS, v)
            self.assertEqual(C.parse_card(text), (v, C.EXAMPLE_FIELDS))
            self.assertTrue(60 <= C.word_count(text) <= 180)

    def test_example_not_taken_from_evaluation_cases(self):
        cases = ROOT / "evaluation" / "cases.jsonl"
        if not cases.exists():
            self.skipTest("evaluation/cases.jsonl tidak ada")
        text = cases.read_text(encoding="utf-8").lower()
        for token in ("odile", "varr", "saltmere", "lamplighter", "whale-oil"):
            self.assertNotIn(token, text)


if __name__ == "__main__":
    unittest.main()
