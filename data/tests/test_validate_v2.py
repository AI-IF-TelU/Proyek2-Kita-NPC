"""Tes DATA-05: validator skema v2 (validate_v2.py). Fixture sintetis saja."""
import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import card_v2 as C  # noqa: E402
import validate_v2 as V  # noqa: E402


def good_row(eid="npc_v2:00001", variant=2):
    card = C.render_card({"who": "Qorvan, a salt trader", "partner": "the traveler"}, variant)
    return {"example_id": eid, "source": "npc_v2", "conversation_id": eid, "split": "unassigned", "language": "en",
            "messages": [{"role": "system", "content": card},
                         {"role": "assistant", "content": "Welcome in.", "loss": False},
                         {"role": "user", "content": "Which salt is best for zq fish?"},
                         {"role": "assistant", "content": "*taps crate* Salt, and plenty of it.", "loss": True}],
            "provenance": {"repo": "r", "revision": "v", "file": "f", "row_index": 1, "content_sha256": "0" * 64,
                           "transforms": ["card_v2"], "template_variant": variant,
                           "card_source": {"file": "Generated_info.jsonl", "row_index": 3,
                                           "content_sha256": "1" * 64}}}


def errors(mutate):
    row = good_row()
    mutate(row)
    return V.row_errors(row)


class RowRules(unittest.TestCase):
    def test_good_row_passes(self):
        self.assertEqual(V.validate_rows([good_row(), good_row("npc_v2:00002", 1)]), [])

    def test_loss_only_on_assistant(self):
        self.assertIn("loss_on_user", errors(lambda r: r["messages"][2].update(loss=True)))
        self.assertIn("loss_on_system", errors(lambda r: r["messages"][0].update(loss=False)))

    def test_assistant_loss_must_be_bool_when_present(self):
        for bad in ("true", 1, None):
            self.assertIn("loss_not_bool", errors(lambda r, b=bad: r["messages"][3].update(loss=b)))

    def test_row_needs_a_loss_target(self):
        self.assertIn("no_loss_target", errors(lambda r: r["messages"][3].update(loss=False)))

    def test_language_must_be_en(self):
        self.assertIn("bad_language", errors(lambda r: r.update(language="id")))
        self.assertIn("bad_language", errors(lambda r: r.update(language=["en"])))
        self.assertIn("missing_field:language", errors(lambda r: r.pop("language")))

    def test_system_must_be_card_v2(self):
        self.assertIn("system_not_card_v2", errors(lambda r: r["messages"][0].update(
            content="Enter roleplay mode. You are Qorvan. Background: salt.")))
        self.assertIn("template_variant_mismatch", errors(lambda r: r["provenance"].update(template_variant=1)))

    def test_bad_provenance(self):
        for mut in (lambda r: r["provenance"].pop("card_source"),
                    lambda r: r["provenance"].update(template_variant=4),
                    lambda r: r["provenance"].update(template_variant=True),
                    lambda r: r["provenance"]["card_source"].update(row_index=-1),
                    lambda r: r.update(provenance="x")):
            self.assertIn("bad_provenance", errors(mut))

    def test_wrong_types_do_not_crash(self):
        for row in (None, [], "x", 5):
            self.assertEqual(V.row_errors(row), ["not_an_object"])
        self.assertIn("messages_not_a_list", errors(lambda r: r.update(messages="hi")))
        self.assertIn("malformed_message", errors(lambda r: r["messages"].append(["user", "x"])))
        self.assertIn("malformed_message", errors(lambda r: r["messages"][2].update(extra=1)))
        self.assertIn("bad_split", errors(lambda r: r.update(split=None)))

    def test_v1_structure_checks_still_apply(self):
        self.assertIn("non_alternating", errors(lambda r: r["messages"].insert(3, copy.deepcopy(r["messages"][2]))))
        self.assertIn("empty_message", errors(lambda r: r["messages"][2].update(content=" ")))
        self.assertIn("no_final_assistant", errors(lambda r: r["messages"].append({"role": "user", "content": "x"})))

    def test_duplicate_example_id(self):
        bad = V.validate_rows([good_row(), good_row()])
        self.assertEqual(bad, [(2, ["duplicate_example_id"])])


class LossContractReviewDarel(unittest.TestCase):
    """Revisi Darel DATA-05: loss opsional (default true), sapaan pembuka wajib loss:false, tipe metadata."""

    def test_missing_loss_is_target(self):
        self.assertEqual(errors(lambda r: r["messages"][3].pop("loss")), [])
        self.assertTrue(V.is_target({"role": "assistant", "content": "x"}))
        self.assertFalse(V.is_target({"role": "assistant", "content": "x", "loss": False}))
        self.assertFalse(V.is_target({"role": "user", "content": "x"}))
        self.assertFalse(V.is_target(None))

    def test_no_effective_target_rejected(self):
        def all_false(r):
            r["messages"][3]["loss"] = False
        self.assertIn("no_loss_target", errors(all_false))

    def test_npc_greeting_must_be_explicit_false(self):
        self.assertIn("greeting_not_loss_false", errors(lambda r: r["messages"][1].pop("loss")))
        self.assertIn("greeting_not_loss_false", errors(lambda r: r["messages"][1].update(loss=True)))

    def light_first(self, transforms=("card_v2",)):
        row = good_row("light:valid:00001")
        row.update(source="light", split="valid")
        row["messages"][1]["loss"] = True
        row["provenance"]["transforms"] = list(transforms)
        return row

    def test_light_greeting_only_checked_for_data06(self):
        self.assertEqual(V.validate_rows([self.light_first()]), [])
        self.assertEqual(V.validate_rows([self.light_first()], V.GREETING_SOURCES_D06),
                         [(1, ["greeting_not_loss_false"])])
        heldout = self.light_first(("card_v2", "loss_kept_heldout"))
        self.assertEqual(V.validate_rows([heldout], V.GREETING_SOURCES_D06), [])

    def test_template_variant_must_be_int(self):
        for bad in (2.0, 1.0, "2", False):
            self.assertIn("bad_provenance", errors(lambda r, b=bad: r["provenance"].update(template_variant=b)))

    def test_prompt_sha256_must_be_hex(self):
        for bad in ("g" * 64, "A" * 64, " " * 64, "a" * 63 + "\n"):
            row = synth_row()
            row["provenance"]["generation"]["prompt_sha256"] = bad
            self.assertIn("bad_provenance", V.row_errors(row), repr(bad))

    def test_cli_light_d06_flag(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.jsonl"
            p.write_text(json.dumps(self.light_first()) + "\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(V.main([str(p)]), 0)
                self.assertEqual(V.main(["--light-d06", str(p)]), 1)


def synth_row():
    row = good_row("synthetic:00001")
    row.update(source="synthetic", split="train")
    row["provenance"]["generation"] = {"prompt_sha256": "a" * 64, "seed": 20261212, "category": "rule_bait"}
    return row


class SyntheticRules(unittest.TestCase):
    """DATA-08: sumber synthetic wajib provenance.generation; sumber lain tidak boleh punya."""

    def test_synthetic_row_passes(self):
        self.assertEqual(V.row_errors(synth_row()), [])

    def test_synthetic_needs_generation(self):
        row = synth_row()
        row["provenance"].pop("generation")
        self.assertIn("bad_provenance", V.row_errors(row))

    def test_generation_types_checked(self):
        for key, bad in (("prompt_sha256", "short"), ("prompt_sha256", None), ("seed", True), ("seed", -1),
                         ("seed", "1"), ("category", "other")):
            row = synth_row()
            row["provenance"]["generation"][key] = bad
            self.assertIn("bad_provenance", V.row_errors(row), (key, bad))
        for bad in (["rule_bait"], {"x": 1}):  # review PR #19: tipe tak-hashable tidak boleh TypeError
            row = synth_row()
            row["provenance"]["generation"]["category"] = bad
            self.assertIn("bad_provenance", V.row_errors(row))
        row = synth_row()
        row["provenance"]["generation"]["extra"] = 1
        self.assertIn("bad_provenance", V.row_errors(row))

    def test_other_sources_reject_generation(self):
        row = good_row()
        row["provenance"]["generation"] = synth_row()["provenance"]["generation"]
        self.assertIn("bad_provenance", V.row_errors(row))

    def test_unknown_source_still_rejected(self):
        self.assertIn("bad_source", errors(lambda r: r.update(source="synthetic_v2")))


class Cli(unittest.TestCase):
    def run_cli(self, paths):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = V.main([str(p) for p in paths])
        self.assertNotIn("Traceback", out.getvalue())
        return code, out.getvalue()

    def test_good_file_exit_0(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.jsonl"
            p.write_text(json.dumps(good_row()) + "\n", encoding="utf-8")
            self.assertEqual(self.run_cli([p])[0], 0)

    def test_bad_inputs_exit_1_without_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            empty, broken, latin, missing = (Path(d) / n for n in ("e.jsonl", "b.jsonl", "l.jsonl", "nope.jsonl"))
            empty.write_text("", encoding="utf-8")
            broken.write_text("{not json\n", encoding="utf-8")
            latin.write_bytes(b"\xff\xfe\x00bad")
            for p in (empty, broken, latin, missing):
                code, out = self.run_cli([p])
                self.assertEqual(code, 1, out)

    def test_no_args_is_usage(self):
        self.assertEqual(self.run_cli([])[0], 2)


if __name__ == "__main__":
    unittest.main()
