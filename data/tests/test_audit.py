"""Tes detektor DATA-01 dengan fixture sintetis (tanpa data mentah, tanpa jaringan)."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_sources as a  # noqa: E402


def msg(role, content="halo"):
    return {"role": role, "content": content}


class MessageDefects(unittest.TestCase):
    def test_valid_conversation(self):
        self.assertEqual(a.message_defects([msg("user"), msg("assistant"), msg("user"), msg("assistant")]), [])

    def test_valid_with_system(self):
        self.assertEqual(a.message_defects([msg("system"), msg("user"), msg("assistant")]), [])

    def test_empty_message(self):
        self.assertIn("empty_message", a.message_defects([msg("user", "  "), msg("assistant")]))

    def test_zero_and_one_turn(self):
        self.assertIn("turns_0_1", a.message_defects([]))
        self.assertIn("turns_0_1", a.message_defects([msg("user")]))

    def test_bad_role(self):
        self.assertIn("bad_role", a.message_defects([msg("user"), msg("npc")]))

    def test_non_alternating(self):
        self.assertIn("non_alternating", a.message_defects([msg("user"), msg("user"), msg("assistant")]))

    def test_no_assistant_target(self):
        ds = a.message_defects([msg("user"), msg("system")])
        self.assertIn("no_assistant", ds)

    def test_ends_with_user(self):
        self.assertIn("no_final_assistant", a.message_defects([msg("user"), msg("assistant"), msg("user")]))

    def test_malformed(self):
        self.assertIn("malformed_message", a.message_defects([{"role": "user"}, msg("assistant")]))
        self.assertEqual(a.message_defects("bukan list"), ["not_a_list"])


class UtteranceDefects(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(a.utterance_defects(["a", "b"]), [])

    def test_short(self):
        self.assertEqual(a.utterance_defects([]), ["turns_0_1"])
        self.assertEqual(a.utterance_defects(["a"]), ["turns_0_1"])
        self.assertEqual(a.utterance_defects(None), ["turns_0_1"])

    def test_empty_and_odd(self):
        self.assertEqual(a.utterance_defects(["a", " ", "c"]), ["empty_message", "odd_length"])


class EmoteAndSpeaker(unittest.TestCase):
    def test_emote_patterns(self):
        # Fixture sintetis buatan sendiri, bukan kutipan LIGHT.
        self.assertEqual(a.emote_hits("*zxq-waves-lantern* halo"), ["asterisk"])
        self.assertIn("square_bracket", a.emote_hits("Baik. [zxq menyimpan buku]"))
        self.assertIn("parenthesis", a.emote_hits("(zxq mendesah) Baiklah."))
        self.assertIn("parlai_tag", a.emote_hits("_partner_act zxq buka gerbang"))
        self.assertIn("action_prefix", a.emote_hits("action: zxq buka gerbang"))
        self.assertEqual(a.emote_hits("Kalimat biasa saja."), [])

    def test_name_mention_parity(self):
        # Indeks mulai 0: ucapan 0 menyebut partner (Bravo), ucapan 1 menyebut self (Alfa).
        c = a.name_mention_parity(["Halo Bravo", "Hai Alfa", "Dah"], "Alfa", "Bravo")
        self.assertEqual(c["partner_named_even"], 1)
        self.assertEqual(c["self_named_odd"], 1)


class InfoMapping(unittest.TestCase):
    def test_exact_near_and_unmatched(self):
        p = "Enter roleplay mode. You are {}. Background: {}"
        prompts = [p.format("Alfa", "a" * 40), p.format("Bravo", "b" * 40), p.format("Coki", "c" * 40)]
        firsts = [prompts[0], p.format("Bravo", "b" * 39 + "x")]
        m = a.map_to_info(firsts, prompts)
        self.assertEqual((m["exact_matches"], m["near_matches"]), (1, 1))
        self.assertEqual(m["info_rows_unmatched"], 1)
        self.assertEqual(m["info_rows_matched_more_than_once"], 0)
        self.assertGreater(m["near_match_min_ratio"], 0.9)


class Hashing(unittest.TestCase):
    def test_git_blob_sha1_matches_git(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.txt"
            p.write_bytes(b"hello\n")
            # `git hash-object` untuk "hello\n"
            self.assertEqual(a.git_blob_sha1(p), "ce013625030ba8dba906f756967f9e9ca394464a")
            self.assertEqual(a.sha256_file(p), hashlib.sha256(b"hello\n").hexdigest())

    def test_text_hash_stable(self):
        self.assertEqual(a.text_hash([{"b": 1, "a": 2}]), a.text_hash([{"a": 2, "b": 1}]))


if __name__ == "__main__":
    unittest.main()
