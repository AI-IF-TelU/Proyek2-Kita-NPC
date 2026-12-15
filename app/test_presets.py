"""DEP-05: preset karakter simulator lolos validator kartu v2.

    python -m unittest app/test_presets.py
"""
import json
import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parent
ROOT = APP.parent
sys.path.insert(0, str(ROOT / "data" / "scripts"))
import card_v2  # noqa: E402

PRESETS = json.loads((APP / "presets" / "characters.json").read_text(encoding="utf-8"))


class TestPresets(unittest.TestCase):
    def test_required_demo_presets(self):
        ids = [c["id"] for c in PRESETS["characters"]]
        self.assertIn("bartender", ids)
        self.assertIn("blacksmith", ids)
        self.assertEqual(len(ids), len(set(ids)))

    def test_cards_pass_card_v2(self):
        for c in PRESETS["characters"]:
            with self.subTest(c["id"]):
                fields = c["card_fields"]
                self.assertEqual(card_v2.fields_errors(fields), [])
                card = card_v2.render_card(fields, c["card_variant"])
                self.assertEqual(card_v2.parse_card(card), (c["card_variant"], fields))
                self.assertIn("English", card)
                self.assertTrue(fields["who"].startswith(c["name"]))

    def test_not_from_evaluation_cases(self):
        rows = [json.loads(l) for l in (ROOT / "evaluation" / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
        text = " ".join(json.dumps(r, ensure_ascii=False) for r in rows).casefold()
        for c in PRESETS["characters"]:
            for name in (c["name"], c["location"]):
                with self.subTest(name):
                    self.assertNotIn(name.casefold(), text)

    def test_assets_exist(self):
        paths = [PRESETS["player"]["portrait"]]
        for c in PRESETS["characters"]:
            paths += [c["assets"]["portrait"], c["assets"]["background"]]
        for p in paths:
            with self.subTest(p):
                self.assertTrue((APP / p).is_file())

    def test_quick_prompts(self):
        for c in PRESETS["characters"]:
            with self.subTest(c["id"]):
                self.assertTrue(c["quick_prompts"])
                self.assertTrue(all(isinstance(p, str) and p.strip() for p in c["quick_prompts"]))


if __name__ == "__main__":
    unittest.main()
