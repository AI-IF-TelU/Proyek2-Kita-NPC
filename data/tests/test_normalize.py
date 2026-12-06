"""Tes normalisasi DATA-02 dengan input mentah sintetis (tanpa data asli, tanpa jaringan)."""
import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atomic  # noqa: E402
import normalize as n  # noqa: E402
import validate as v  # noqa: E402

PERSONA = "Enter roleplay mode. You are Zarvo, penjaga lentera sintetis."


def npc_raw(contents):
    """Baris mentah gaya NPC v2: user persona, lalu assistant/user berselang-seling."""
    msgs = [{"role": "user", "content": PERSONA}]
    for i, c in enumerate(contents):
        msgs.append({"role": "assistant" if i % 2 == 0 else "user", "content": c})
    return {"messages": msgs}


class NpcNormalize(unittest.TestCase):
    def test_persona_moves_to_system(self):
        rec, reason = n.normalize_npc_row(7, npc_raw(["Halo!", "Hai", "Mau apa?"]))
        self.assertIsNone(reason)
        self.assertEqual([m["role"] for m in rec["messages"]], ["system", "assistant", "user", "assistant"])
        self.assertEqual(rec["messages"][0]["content"], PERSONA)
        self.assertEqual(rec["example_id"], "npc_v2:00007")
        self.assertEqual(rec["conversation_id"], "npc_v2:00007")
        self.assertEqual(rec["split"], "unassigned")
        self.assertEqual(rec["provenance"]["row_index"], 7)
        self.assertEqual(rec["provenance"]["transforms"], ["first_user_to_system"])
        self.assertEqual(v.row_errors(rec), [])

    def test_truncate_before_first_empty_user(self):
        raw = npc_raw(["a1", "u1", "a2", "  ", "a3", "", "a4"])
        rec, _ = n.normalize_npc_row(0, raw)
        self.assertEqual([m["content"] for m in rec["messages"][1:]], ["a1", "u1", "a2"])
        self.assertIn("truncated_before_empty_message", rec["provenance"]["transforms"])
        self.assertEqual(v.row_errors(rec), [])

    def test_drop_when_nothing_left(self):
        self.assertEqual(n.normalize_npc_row(0, npc_raw(["   ", "u"]))[1], "no_assistant_after_truncation")
        self.assertEqual(n.normalize_npc_row(0, {"messages": [{"role": "user", "content": "x"}]})[1],
                         "first_message_not_persona")

    def test_batch_stats_and_stable_ids(self):
        raws = [npc_raw(["a", "u", "b"]), npc_raw(["a", "", "b"]), {"messages": []}]
        recs, stats = n.normalize_npc(raws)
        self.assertEqual((stats["rows_in"], stats["rows_out"]), (3, 2))
        self.assertEqual(stats["dropped"], {"first_message_not_persona": 1})
        self.assertEqual(stats["truncated"], [{"row_index": 1, "messages_before": 4, "messages_after": 2}])
        self.assertEqual(recs, n.normalize_npc(raws)[0])
        self.assertEqual(v.validate_rows(recs), [])

    def test_content_hash_tracks_raw_row(self):
        r1, _ = n.normalize_npc_row(0, npc_raw(["a", "u", "b"]))
        r2, _ = n.normalize_npc_row(0, npc_raw(["a", "u", "c"]))
        self.assertNotEqual(r1["provenance"]["content_sha256"], r2["provenance"]["content_sha256"])


def light_raw(dialogue, self_name="qorin", partner_name="vesk"):
    """Baris mentah gaya LIGHT dengan teks sintetis buatan sendiri."""
    return {"task": "speech",
            "setting": {"name": "Zxq Hall", "description": "A sintetis hall of blue stone."},
            "characters": {"self_name": self_name, "partner_name": partner_name,
                           "self_persona": "I keep the zxq lamps lit."},
            "dialogue": dialogue}


class LightNormalize(unittest.TestCase):
    def test_parity_system_and_final_assistant(self):
        rec, reason = n.normalize_light_row("valid", 3, light_raw(["s0", "p1", "s2", "p3"]))
        self.assertIsNone(reason)
        self.assertEqual([m["role"] for m in rec["messages"]], ["system", "assistant", "user", "assistant"])
        self.assertEqual([m["content"] for m in rec["messages"][1:]], ["s0", "p1", "s2"])
        self.assertEqual(rec["messages"][0]["content"],
                         "Character: qorin.\nI keep the zxq lamps lit.\n"
                         "Setting: Zxq Hall. A sintetis hall of blue stone.\nTalking to: vesk.")
        self.assertEqual((rec["example_id"], rec["split"]), ("light:valid:00003", "valid"))
        self.assertEqual(rec["provenance"]["file"], "data/valid-00000-of-00001.parquet")
        self.assertIn("dropped_final_partner_turn", rec["provenance"]["transforms"])
        self.assertEqual(v.row_errors(rec), [])

    def test_two_utterances_keep_one_assistant(self):
        rec, _ = n.normalize_light_row("train", 0, light_raw(["s0", "p1"]))
        self.assertEqual([m["role"] for m in rec["messages"]], ["system", "assistant"])

    def test_emotes_kept_and_whitespace_stripped(self):
        rec, _ = n.normalize_light_row("train", 0, light_raw(["  *waves zxq* hi ", "(nods) [sits", "ok"]))
        self.assertEqual([m["content"] for m in rec["messages"][1:]], ["*waves zxq* hi", "(nods) [sits", "ok"])
        self.assertIn("stripped_whitespace", rec["provenance"]["transforms"])
        self.assertNotIn("dropped_final_partner_turn", rec["provenance"]["transforms"])

    def test_drop_reasons(self):
        cases = {"fewer_than_2_utterances": [[], ["s0"], None],
                 "empty_utterance": [["s0", "  "]],
                 "parlai_tag": [["s0", "_partner_act get zxq"], ["_self_emote smile", "p1"]]}
        for reason, dialogues in cases.items():
            for d in dialogues:
                self.assertEqual(n.normalize_light_row("test", 0, light_raw(d))[1], reason, d)

    def test_batch_counts_and_stable_ids(self):
        rows = {"train": [light_raw(["a", "b"]), light_raw([])], "valid": [light_raw(["a", "b", "c", "d"])],
                "test": [light_raw(["a", "_partner_say b"])]}
        recs, stats = n.normalize_light(rows)
        self.assertEqual(stats["rows_in"], {"train": 2, "valid": 1, "test": 1})
        self.assertEqual(stats["rows_out"], {"train": 1, "valid": 1, "test": 0})
        self.assertEqual(stats["dropped"]["test"], {"parlai_tag": 1})
        self.assertEqual([r["example_id"] for r in recs], ["light:train:00000", "light:valid:00000"])
        self.assertEqual(recs, n.normalize_light(rows)[0])
        self.assertEqual(v.validate_rows(recs), [])

    def test_two_perspective_pairs(self):
        d = ["s0", "p1", "s2", "p3"]
        rows = [light_raw(d), light_raw(d[-1:] + d[:-1], "vesk", "qorin"),
                light_raw(["s0", "p1"]), light_raw(list(reversed(d)), "lain", "qorin")]
        self.assertEqual(n.two_perspective_pairs("train", rows),
                         [{"split": "train", "row_indices": [0, 1],
                           "example_ids": ["light:train:00000", "light:train:00001"],
                           "second_is_first_rotated_by_one": True}])

    def test_rotated_second_row_dropped(self):
        d = ["s0", "p1", "s2", "p3"]
        rows = {"train": [light_raw(d), light_raw(d[-1:] + d[:-1], "vesk", "qorin"), light_raw(["a", "b"])]}
        recs, stats = n.normalize_light(rows)
        self.assertEqual([r["example_id"] for r in recs], ["light:train:00000", "light:train:00002"])
        self.assertEqual(stats["dropped"]["train"], {"rotated_perspective_duplicate": 1})
        self.assertEqual(stats["rows_out"]["train"], 2)
        self.assertEqual(len(stats["two_perspective_pairs"]), 1)


class AtomicWrite(unittest.TestCase):
    """Review Darel PR #3: keluaran lama tidak boleh tertimpa hasil yang gagal validasi."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.good, _ = n.normalize_npc_row(0, npc_raw(["a", "u", "b"]))

    def tearDown(self):
        self.tmp.cleanup()

    def test_invalid_records_keep_old_file(self):
        out = self.dir / "npc_v2.jsonl"
        out.write_bytes(b"isi lama\n")
        bad = copy.deepcopy(self.good)
        bad["messages"][2]["content"] = "  "
        for records in ([bad], []):
            tmp, sha, rejected = atomic.stage_jsonl(out, records)
            self.assertIsNone(tmp)
            self.assertIsNone(sha)
            self.assertGreater(rejected, 0)
            self.assertEqual(out.read_bytes(), b"isi lama\n")
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["npc_v2.jsonl"])

    def test_valid_records_replace_file(self):
        out = self.dir / "npc_v2.jsonl"
        out.write_bytes(b"isi lama\n")
        tmp, sha, rejected = atomic.stage_jsonl(out, [self.good])
        self.assertEqual(out.read_bytes(), b"isi lama\n")  # belum diganti sebelum commit_all
        atomic.commit_all([(tmp, out)])
        self.assertEqual((sha, rejected), (n.a.sha256_file(out), 0))
        self.assertEqual(json.loads(out.read_text(encoding="utf-8")), self.good)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["npc_v2.jsonl"])

    def test_extra_check_rejects(self):
        out = self.dir / "x.jsonl"
        tmp, sha, rejected = atomic.stage_jsonl(out, [self.good], extra_check=lambda rows: 3)
        self.assertEqual((tmp, sha, rejected), (None, None, 3))
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_main_failure_does_not_write_stats(self):
        stats = self.dir / "stats.json"
        failing = {"npc_v2": lambda: None}
        with mock.patch.object(n, "STATS_PATH", stats), mock.patch.object(n, "RUNNERS", failing):
            self.assertEqual(n.main(["npc_v2"]), 1)
            self.assertFalse(stats.exists())
            stats.write_text('{"lama": 1}\n', encoding="utf-8")
            self.assertEqual(n.main(["npc_v2"]), 1)
            self.assertEqual(stats.read_text(encoding="utf-8"), '{"lama": 1}\n')


class MultiSourceAtomic(unittest.TestCase):
    """Review akhir Darel PR #3: normalize.py tanpa argumen harus atomik untuk semua sumber.

    Data mentah sintetis ditulis ke tempdir; check_raw, raw_path, OUT_DIR, dan STATS_PATH di-patch.
    """

    def setUp(self):
        import pyarrow as pa
        import pyarrow.parquet as pq

        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.raw = self.dir / "raw"
        self.raw.mkdir()
        self.out = self.dir / "processed"
        self.out.mkdir()
        self.stats = self.dir / "stats.json"
        self.pa, self.pq = pa, pq
        self.write_npc(ok=True)
        self.write_light(ok=True)
        # Keluaran "lama" yang harus tetap utuh jika ada kegagalan.
        self.old = {self.out / "npc_v2.jsonl": b"npc lama\n", self.out / "light.jsonl": b"light lama\n",
                    self.stats: b'{"lama": 1}\n'}
        for p, b in self.old.items():
            p.write_bytes(b)

    def tearDown(self):
        self.tmp.cleanup()

    def write_npc(self, ok):
        rows = [npc_raw(["a", "u", "b"]), npc_raw(["c", "v", "d"])] if ok else [{"messages": []}]
        with open(self.raw / n.NPC_FILE, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")

    def write_light(self, ok):
        dialogue = ["s0", "p1", "s2", "p3"] if ok else []
        for split, file in n.LIGHT_FILES.items():
            path = self.raw / file
            path.parent.mkdir(parents=True, exist_ok=True)
            self.pq.write_table(self.pa.Table.from_pylist([light_raw(dialogue)]), path)

    def run_main(self, args=()):
        import contextlib
        import io

        buf = io.StringIO()
        with mock.patch.object(n, "check_raw", lambda key, files: True), \
                mock.patch.object(n, "raw_path", lambda key, file: self.raw / file), \
                mock.patch.object(n, "OUT_DIR", self.out), mock.patch.object(n, "STATS_PATH", self.stats), \
                contextlib.redirect_stdout(buf):
            code = n.main(list(args))
        return code, buf.getvalue()

    def assert_unchanged(self):
        for p, b in self.old.items():
            self.assertEqual(p.read_bytes(), b, p.name)
        leftovers = [p.name for p in self.dir.rglob("*") if p.suffix in (".tmp", ".bak")]
        self.assertEqual(leftovers, [])

    def test_npc_ok_light_fails(self):
        self.write_light(ok=False)
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assert_unchanged()
        self.assertIn("tidak ada berkas yang diubah", out)
        self.assertIn("light", out.split("GAGAL")[-1])

    def test_npc_fails_light_ok(self):
        self.write_npc(ok=False)
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assert_unchanged()
        self.assertIn("tidak ada berkas yang diubah", out)
        self.assertIn("npc_v2", out.split("GAGAL")[-1])

    def test_both_ok_stats_match_files(self):
        code, _ = self.run_main()
        self.assertEqual(code, 0)
        stats = json.loads(self.stats.read_text(encoding="utf-8"))
        for name in ("npc_v2", "light"):
            path = self.out / f"{name}.jsonl"
            self.assertEqual(stats[name]["output"]["sha256"], n.a.sha256_file(path))
            self.assertEqual(v.validate_rows(list(v.read_jsonl([path]))), [])
        self.assertEqual(stats["lama"], 1)  # statistik sumber lain digabung, bukan dibuang
        self.assertEqual([p.name for p in self.dir.rglob("*") if p.suffix in (".tmp", ".bak")], [])

    def test_raw_checksum_fails_for_one_source(self):
        real_check = lambda key, files: key != n.LIGHT_KEY  # noqa: E731
        with mock.patch.object(n, "check_raw", real_check), \
                mock.patch.object(n, "raw_path", lambda key, file: self.raw / file), \
                mock.patch.object(n, "OUT_DIR", self.out), mock.patch.object(n, "STATS_PATH", self.stats):
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(n.main([]), 1)
        self.assert_unchanged()

    def test_replace_failure_rolls_back(self):
        real_replace = os.replace

        def flaky(src, dst):
            if str(src).endswith(".tmp") and str(dst).endswith("light.jsonl"):
                raise PermissionError("berkas terkunci (simulasi)")
            return real_replace(src, dst)

        with mock.patch("os.replace", flaky):
            try:
                code, out = self.run_main()
            except PermissionError:
                code, out = None, ""
        self.assertEqual(code, 1)
        self.assert_unchanged()
        self.assertIn("tidak ada berkas yang diubah", out)


if __name__ == "__main__":
    unittest.main()
