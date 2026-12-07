import math
import unittest
from collections import Counter
import json

import run


class FixtureTokenizer:
    eos_token_id = 99

    def __init__(self):
        self.calls = []

    def apply_chat_template(self, messages, *, tokenize, return_dict, add_generation_prompt=False):
        self.calls.append(messages)
        return [1, 2, 3] if add_generation_prompt else [1, 2, 3, 17, 23, 99, 10]


class PackageTests(unittest.TestCase):
    def test_memory_locations(self):
        rows = [json.loads(line) for line in (run.HERE / "cases.jsonl").read_text("utf8").splitlines()]
        groups = {}
        for row in rows:
            if row["category"] != "memory":
                continue
            question = row["messages"][-1]["content"]
            location = row["expected_behavior"].split(", ")[-1]
            self.assertIn(location, row["messages"][3]["content"])
            self.assertNotIn(location, question)
            groups.setdefault((row["language"], question), []).append(location)
        self.assertEqual(len(groups), 4)
        for locations in groups.values():
            self.assertEqual(len(set(locations)), 10)
        for language in ("id", "en"):
            first, second = [v for (lang, _), v in groups.items() if lang == language]
            self.assertEqual(set(first), set(second))

    def test_field_boundary_and_final_target(self):
        messages = [dict(role="system", content="Keeper of a lamp.")]
        row = dict(messages=messages, reference="fixture secret", expected_behavior="fixture rubric")
        tokenizer = FixtureTokenizer()
        prompt = run.prompt_ids(tokenizer, row)
        self.assertEqual(tokenizer.calls, [messages])
        self.assertEqual(run.target_ids(tokenizer, row, prompt), [17, 23, 99])
        self.assertEqual(tokenizer.calls[-1][-1], dict(role="assistant", content="fixture secret"))

    def test_weighted_loss(self):
        result = run.summarize(2 * 1.0 + 8 * 3.0, 2 + 8)
        self.assertEqual(result["mean_nll"], 2.6)
        self.assertAlmostEqual(result["perplexity"], math.exp(2.6))
        self.assertIsNone(run.summarize(0, 0)["perplexity"])

    def test_benchmark(self):
        lock = json.loads((run.HERE / "manifest.json").read_text())
        for name, sha in lock["files"].items():
            self.assertEqual(run.digest(run.HERE / name), sha, name)
        rows = run.load_cases(run.HERE / "cases.jsonl", lock["files"]["cases.jsonl"], 200)
        self.assertEqual(len({r["test_id"] for r in rows}), 200)
        self.assertEqual({r["language"] for r in rows}, {"id", "en"})
        self.assertEqual(len({r["npc"] for r in rows}), 10)
        cells = Counter((r["npc"], r["language"], r["category"]) for r in rows)
        self.assertEqual(len(cells), 100)
        self.assertEqual(set(cells.values()), {2})
        for row in rows:
            self.assertTrue(row["expected_behavior"].strip())
            self.assertEqual(row["messages"][-1]["role"], "user")
            if row["category"] == "memory":
                self.assertGreaterEqual(len(row["messages"]), 6)


if __name__ == "__main__":
    unittest.main()
