"""Tes DATA-09: grafik_data.py dengan statistik fixture (angka saja). Di-skip bila matplotlib tidak terpasang."""
import contextlib
import csv
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import grafik_data as G  # noqa: E402

HIST = [["1-5", 1], ["6-10", 4], ["11-15", 2], ["151+", 0]]


def write_fixture(d: Path) -> None:
    split = {"train": {"target_words_histogram": HIST, "target_words": {"p10": 6, "median": 9, "p90": 14}}}
    row = {"cum_light_target_tokens": 50, "cum_light_turns": 5, "k": 2}
    d9 = {"per_source_split": {s: split for s in ("npc_v2", "light", "synthetic")},
          "e3v2_portion": {"k_max_within_caps": 2, "npc_v2_train": {"loss_true_turns": 20, "target_tokens": 400},
                           "synthetic_train": {"loss_true_turns": 2, "target_tokens": 30},
                           "at_k_max": row, "at_k_all": row},
          "k7": {"train_dropped": [{"example_id": "x"}]}, "audit_k1_k6": {"train_dropped": []}}
    reasons = {"greeting": 3, "short": 2, "punct_or_greeting": 1, "duplicate": 0}
    d6 = {"light": {sp: {"loss_false_data06_rows_in": reasons} for sp in ("train", "valid", "test")},
          "train_dropped_lt_min_targets": 4}
    order = ["bad_format", "not_english", "out_of_character", "rule_not_kept", "rule_violated", "turn_length",
             "action_nonconforming", "k7_leak"]
    d8 = {"filter": {"order": order, "dropped_by_first_reason": {r: i for i, r in enumerate(order)},
                     "passed_by_category": {"a": 10}, "action_repeat": {"dropped_broken_sentence": [1]}},
          "selection": {"selected": 8}}
    for name, doc in (("DATA-09-stats.json", d9), ("DATA-06-stats.json", d6), ("DATA-08-stats.json", d8)):
        (d / name).write_text(json.dumps(doc), encoding="utf-8")
    with open(d / "DATA-09-porsi.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["k", "light_share_turns", "light_share_target_tokens", "synthetic_share_turns"])
        for k, a, b, c in ((0, 0, 0, 0.09), (1, 0.1, 0.05, 0.08), (2, 0.2, 0.1, 0.07)):
            w.writerow([k, a, b, c])


@unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib tidak terpasang (requirements-grafik.txt)")
class TestGrafik(unittest.TestCase):
    def test_render_twice_byte_identical(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            write_fixture(d)
            first = {k: p.read_bytes() for k, p in G.render_all(d).items()}
            self.assertEqual(set(first), {Path(n).stem for n in G.NAMES.values()})
            self.assertTrue(all(b.startswith(b"\x89PNG") for b in first.values()))
            second = {k: p.read_bytes() for k, p in G.render_all(d).items()}
            self.assertEqual(first, second)
            self.assertFalse([p for p in d.iterdir() if p.suffix in (".tmp", ".bak")])

    def test_missing_input_fails_cleanly(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(G.GrafikError):
                G.render_all(Path(d))
            self.assertEqual(list(Path(d).iterdir()), [])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(G.main(["x"]), 1)


if __name__ == "__main__":
    unittest.main()
