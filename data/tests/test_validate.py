"""Tes validator DATA-02 dengan fixture sintetis (bukan kutipan data sumber)."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import validate as v  # noqa: E402

FIXTURE = HERE / "fixtures" / "valid_rows.jsonl"


def load():
    return [json.loads(line) for line in FIXTURE.read_text(encoding="utf-8").splitlines() if line]


class Accepts(unittest.TestCase):
    def test_valid_rows_from_both_sources(self):
        rows = load()
        self.assertEqual({r["source"] for r in rows}, {"npc_v2", "light"})
        self.assertEqual(v.validate_rows(rows), [])

    def test_cli_exit_zero(self):
        self.assertEqual(v.main([str(FIXTURE)]), 0)


class Rejects(unittest.TestCase):
    def setUp(self):
        self.npc, self.light = load()

    def errs(self, row):
        return v.row_errors(row)

    def test_bad_role(self):
        r = copy.deepcopy(self.npc)
        r["messages"][2]["role"] = "npc"
        self.assertIn("bad_role", self.errs(r))

    def test_duplicate_example_id(self):
        r = copy.deepcopy(self.light)
        r["example_id"] = self.npc["example_id"]
        bad = v.validate_rows([self.npc, r])
        self.assertEqual(bad, [(2, ["duplicate_example_id"])])

    def test_empty_and_whitespace_message(self):
        for content in ("", "   \n"):
            r = copy.deepcopy(self.npc)
            r["messages"][2]["content"] = content
            self.assertIn("empty_message", self.errs(r))

    def test_no_assistant_target(self):
        r = copy.deepcopy(self.npc)
        r["messages"] = r["messages"][:1] + [{"role": "user", "content": "halo"}]
        self.assertIn("no_assistant", self.errs(r))

    def test_ends_with_user(self):
        r = copy.deepcopy(self.npc)
        r["messages"] = r["messages"][:3]
        self.assertIn("no_final_assistant", self.errs(r))

    def test_system_position(self):
        r = copy.deepcopy(self.npc)
        r["messages"] = r["messages"][1:]
        self.assertIn("system_not_single_first", self.errs(r))
        r = copy.deepcopy(self.npc)
        r["messages"].insert(2, {"role": "system", "content": "lagi"})
        self.assertIn("system_not_single_first", self.errs(r))

    def test_non_alternating(self):
        r = copy.deepcopy(self.npc)
        r["messages"][2]["role"] = "assistant"
        self.assertIn("non_alternating", self.errs(r))

    def test_missing_unknown_and_bad_fields(self):
        r = copy.deepcopy(self.npc)
        del r["conversation_id"]
        r["extra"] = 1
        r["split"] = "validation"
        r["source"] = "lain"
        errs = self.errs(r)
        for e in ("missing_field:conversation_id", "unknown_field:extra", "bad_split", "bad_source"):
            self.assertIn(e, errs)

    def test_bad_provenance_and_message_keys(self):
        r = copy.deepcopy(self.npc)
        del r["provenance"]["row_index"]
        r["messages"][1]["name"] = "Zarvo"
        errs = self.errs(r)
        self.assertIn("bad_provenance", errs)
        self.assertIn("malformed_message", errs)

    def test_non_object_and_cli_exit_one(self):
        self.assertEqual(v.row_errors(None), ["not_an_object"])
        self.assertEqual(v.validate_rows([None]), [(1, ["not_an_object"])])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "dup.jsonl"
            p.write_text(FIXTURE.read_text(encoding="utf-8") * 2, encoding="utf-8")
            self.assertEqual(v.main([str(p)]), 1)


if __name__ == "__main__":
    unittest.main()
