"""Tes DATA-04 (test_pack.py) dengan fixture sintetis, tanpa data asli dan tanpa jaringan."""
import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atomic  # noqa: E402
import test_pack as T  # noqa: E402
from audit_sources import sha256_file  # noqa: E402


def words(tag, n=6):
    return " ".join(f"{tag}x{i}" for i in range(n))


def make_row(src, split, i, turns=3, opening=False):
    """Baris sintetis yang lolos validate.py: system, lalu assistant/user bergantian, diakhiri assistant."""
    eid = f"npc_v2:{i:05d}" if src == "npc_v2" else f"light:{split}:{i:05d}"
    n = 1 if opening else turns
    msgs = [{"role": "system", "content": words(f"s{src}{split}{i}")}] + [
        {"role": "assistant" if j % 2 == 0 else "user", "content": words(f"m{src}{split}{i}t{j}")} for j in range(n)]
    offset = {"npc_v2": 0, "light": 5000}[src] + {"train": 0, "valid": 1000, "test": 2000}[split]
    return {"example_id": eid, "source": src, "conversation_id": eid, "split": split, "messages": msgs,
            "provenance": {"repo": "r", "revision": "v", "file": "f", "row_index": offset + i,
                           "content_sha256": f"{offset + i:064x}", "transforms": []}}


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write((r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)) + "\n")


SPLIT_ROWS = {  # (sumber, split): [(i, turns, opening)]
    ("npc_v2", "train"): [(0, 5, False), (1, 3, False)], ("npc_v2", "valid"): [(2, 3, False)],
    ("npc_v2", "test"): [(3, 5, False), (4, 3, False)],
    ("light", "train"): [(0, 3, False), (1, 1, True)], ("light", "valid"): [(0, 3, False)],
    ("light", "test"): [(0, 3, False), (1, 1, True), (2, 5, False)],
}


def split_rows():
    return {k: [make_row(k[0], k[1], i, t, o) for i, t, o in v] for k, v in SPLIT_ROWS.items()}


def write_manifest(path, splits_dir, rows_by_split):
    """Manifest gaya DATA-03 yang dihitung dari berkas split di disk."""
    outputs, counts, opening = {}, {}, {}
    for (src, sp), rows in rows_by_split.items():
        f = splits_dir / f"{src}_{sp}.jsonl"
        outputs[f"{src}_{sp}"] = {"path": f"data/splits/{f.name}", "rows": len(rows), "sha256": sha256_file(f)}
        counts.setdefault(src, {})[sp] = {"target": len(rows), "actual": len(rows)}
        opening.setdefault(src, {})[sp] = [r["example_id"] for r in rows
                                           if isinstance(r, dict) and len(r["messages"]) == 2]
    manifest = {"task": "DATA-03", "seed": 7, "outputs": outputs, "counts": counts, "opening_only_ids": opening,
                "tokenizer": {"repo": "q", "revision": "r", "tokenizer_json_sha256": "a",
                              "tokenizer_config_json_sha256": "b"}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return manifest


class PackFixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.splits = self.dir / "splits"
        self.manifest = self.dir / "manifest.json"
        self.pack = self.dir / "packages" / "test_heldout.jsonl"
        self.rows = split_rows()
        self.write_inputs()

    def tearDown(self):
        self._tmp.cleanup()

    def write_inputs(self):
        for (src, sp), rows in self.rows.items():
            write_jsonl(self.splits / f"{src}_{sp}.jsonl", rows)
        write_manifest(self.manifest, self.splits, self.rows)

    def call(self, fn):
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            code = fn(splits_dir=self.splits, manifest_path=self.manifest, pack_path=self.pack)
        return code, buf.getvalue()

    def pack_rows(self):
        return [json.loads(line) for line in self.pack.read_text(encoding="utf-8").splitlines()]

    def originals_expect(self):
        expect = T.manifest_expectations(json.loads(self.manifest.read_text(encoding="utf-8")))
        return T.load_test_rows(self.splits, expect), expect


class Build(PackFixture):
    def test_build_fields_roundtrip_and_flags(self):
        code, out = self.call(T.build)
        self.assertEqual(code, 0, out)
        rows = self.pack_rows()
        originals = {r["example_id"]: r for k, v in self.rows.items() if k[1] == "test" for r in v}
        self.assertEqual([r["test_id"] for r in rows], sorted(originals))
        for r in rows:
            self.assertEqual(tuple(r), T.PACK_FIELDS)
            orig = originals[r["test_id"]]
            self.assertEqual(r["messages"] + [{"role": "assistant", "content": r["reference"]}], orig["messages"])
            self.assertEqual(r["source"], orig["source"])
            self.assertNotEqual(r["messages"][-1]["role"], "assistant")
            self.assertEqual(r["opening_only"], len(orig["messages"]) == 2)
        opening = [r for r in rows if r["opening_only"]]
        self.assertEqual([r["test_id"] for r in opening], ["light:test:00001"])
        self.assertEqual([m["role"] for m in opening[0]["messages"]], ["system"])

    def test_split_files_unchanged(self):
        before = {p.name: p.read_bytes() for p in self.splits.iterdir()}
        self.call(T.build)
        self.assertEqual({p.name: p.read_bytes() for p in self.splits.iterdir()}, before)

    def test_deterministic(self):
        self.call(T.build)
        first = self.pack.read_bytes()
        self.call(T.build)
        self.assertEqual(self.pack.read_bytes(), first)
        self.assertNotIn(b"\r\n", first)

    def test_check_passes_after_build(self):
        self.call(T.build)
        code, out = self.call(T.check)
        self.assertEqual(code, 0, out)
        self.assertIn("LULUS", out)

    def test_main_usage(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(T.main(["--salah"]), 2)


class LeakRule(unittest.TestCase):
    def msgs(self, *contents):
        return [{"role": "user", "content": c} for c in contents]

    def test_exact_match_any_length(self):
        self.assertTrue(T.leaks("Ya.", self.msgs("halo", "  Ya. ")))

    def test_short_reference_as_substring_is_not_leak(self):
        # kasus light:test:00655: referensi 1 kata yang kebetulan muncul di dalam pesan lain
        self.assertFalse(T.leaks("Ya.", self.msgs("Ya. Aku ikut ke pasar.")))
        self.assertFalse(T.leaks("aku ikut ke", self.msgs("Ya, aku ikut ke pasar.")))

    def test_long_reference_as_substring_is_leak(self):
        self.assertTrue(T.leaks("aku ikut ke pasar", self.msgs("Ya, aku ikut ke pasar besok.")))


class Validator(PackFixture):
    def setUp(self):
        super().setUp()
        self.call(T.build)
        self.good = self.pack_rows()
        self.originals, self.expect = self.originals_expect()

    def errors(self, rows, originals=None):
        return "\n".join(T.pack_errors(rows, originals or self.originals, self.expect))

    def row(self, tid):
        return next(r for r in self.good if r["test_id"] == tid)

    def test_good_pack_has_no_errors(self):
        self.assertEqual(self.errors(self.good), "")

    def test_reference_changed(self):
        rows = copy.deepcopy(self.good)
        rows[0]["reference"] += " tambahan"
        self.assertIn("messages_plus_reference_beda_dari_baris_asli", self.errors(rows))

    def test_messages_changed(self):
        rows = copy.deepcopy(self.good)
        rows[0]["messages"] = rows[0]["messages"][:-1]
        self.assertIn("messages_plus_reference_beda_dari_baris_asli", self.errors(rows))

    def test_reference_leaked_into_messages(self):
        tid = "npc_v2:00003"
        originals = copy.deepcopy(self.originals)
        msgs = originals[tid]["messages"]
        msgs[2]["content"] = "pemain mengutip " + msgs[-1]["content"]  # referensi 6 kata sebagai substring
        rows = copy.deepcopy(self.good)
        r = next(x for x in rows if x["test_id"] == tid)
        r["messages"] = msgs[:-1]
        self.assertIn("reference_bocor_ke_messages", self.errors(rows, originals))

    def test_messages_ending_with_assistant(self):
        tid = "npc_v2:00004"
        originals = copy.deepcopy(self.originals)
        originals[tid]["messages"].append({"role": "assistant", "content": words("ekstra")})
        rows = copy.deepcopy(self.good)
        r = next(x for x in rows if x["test_id"] == tid)
        r["messages"], r["reference"] = originals[tid]["messages"][:-1], words("ekstra")
        self.assertIn("messages_diakhiri_assistant", self.errors(rows, originals))

    def test_opening_only_flag_on_multi_turn_row(self):
        rows = copy.deepcopy(self.good)
        next(r for r in rows if r["test_id"] == "light:test:00000")["opening_only"] = True
        out = self.errors(rows)
        self.assertIn("opening_only_tidak_sesuai_manifest", out)
        self.assertIn("opening_only_harus_hanya_system", out)

    def test_opening_only_flag_missing(self):
        rows = copy.deepcopy(self.good)
        next(r for r in rows if r["test_id"] == "light:test:00001")["opening_only"] = False
        out = self.errors(rows)
        self.assertIn("opening_only_tidak_sesuai_manifest", out)
        self.assertIn("bukan_opening_only_harus_diakhiri_user", out)

    def test_opening_only_wrong_type(self):
        rows = copy.deepcopy(self.good)
        rows[0]["opening_only"] = "false"
        self.assertIn("opening_only_tidak_sesuai_manifest", self.errors(rows))

    def test_duplicate_test_id(self):
        rows = copy.deepcopy(self.good) + [copy.deepcopy(self.good[0])]
        out = self.errors(rows)
        self.assertIn("test_id_duplikat", out)
        self.assertIn("jumlah light = 4, seharusnya 3", out)

    def test_missing_test_id(self):
        rows = [r for r in self.good if r["test_id"] != "npc_v2:00003"]
        out = self.errors(rows)
        self.assertIn("1 test_id hilang, misalnya npc_v2:00003", out)
        self.assertIn("jumlah npc_v2 = 1, seharusnya 2", out)

    def test_unknown_test_id(self):
        rows = copy.deepcopy(self.good)
        rows[0]["test_id"] = "light:train:00000"  # baris train tidak boleh masuk paket test
        self.assertIn("test_id_tidak_ada_di_split_test", self.errors(rows))

    def test_empty_reference(self):
        rows = copy.deepcopy(self.good)
        rows[0]["reference"] = "   "
        self.assertIn("reference_kosong", self.errors(rows))

    def test_wrong_source(self):
        rows = copy.deepcopy(self.good)
        rows[0]["source"] = "npc_v2"
        self.assertIn("source_tidak_sesuai", self.errors(rows))

    def test_extra_missing_or_reordered_fields(self):
        for mutate in (lambda r: r.update(expected_behavior="x"), lambda r: r.pop("reference"),
                       lambda r: r.update(source=r.pop("source"))):
            rows = copy.deepcopy(self.good)
            mutate(rows[0])
            self.assertIn("field_harus_test_id/source/messages/reference/opening_only", self.errors(rows))

    def test_wrong_types(self):
        rows = copy.deepcopy(self.good)
        rows[0]["messages"] = "bukan daftar"
        rows[1] = ["bukan", "objek"]
        rows[2]["test_id"] = 5
        out = self.errors(rows)
        self.assertIn("messages_plus_reference_beda_dari_baris_asli", out)
        self.assertIn("bukan_objek_json", out)
        self.assertIn("test_id_tidak_ada_di_split_test", out)

    def test_check_reports_tampered_pack(self):
        rows = copy.deepcopy(self.good)
        rows[0]["reference"] = "lain"
        write_jsonl(self.pack, rows)
        code, out = self.call(T.check)
        self.assertEqual(code, 1)
        self.assertIn("tidak lolos", out)
        self.assertNotIn("Traceback", out)


class BadInputAndAtomic(PackFixture):
    OLD = b'{"lama": true}\n'

    def setUp(self):
        super().setUp()
        self.pack.parent.mkdir(parents=True, exist_ok=True)
        self.pack.write_bytes(self.OLD)

    def expect_fail(self, fragment, fn=T.build):
        code, out = self.call(fn)
        self.assertEqual(code, 1, out)
        self.assertIn(fragment, out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(self.pack.read_bytes(), self.OLD)
        self.assertEqual([p.name for p in self.pack.parent.iterdir()], [self.pack.name])  # tanpa .tmp/.bak
        return out

    def test_missing_manifest(self):
        self.manifest.unlink()
        self.expect_fail("manifest")

    def test_manifest_not_json(self):
        self.manifest.write_text("{rusak", encoding="utf-8")
        self.expect_fail("bukan JSON yang sah")

    def test_manifest_missing_keys(self):
        m = json.loads(self.manifest.read_text(encoding="utf-8"))
        del m["opening_only_ids"]
        self.manifest.write_text(json.dumps(m), encoding="utf-8")
        self.expect_fail("opening_only_ids")

    def test_missing_split(self):
        (self.splits / "light_test.jsonl").unlink()
        self.expect_fail("light_test.jsonl tidak ada")

    def test_split_sha_mismatch(self):
        with open(self.splits / "npc_v2_test.jsonl", "a", encoding="utf-8") as f:
            f.write("\n")
        self.expect_fail("tidak cocok dengan manifest DATA-03")

    def test_split_corrupt_json(self):
        self.rows[("npc_v2", "test")] = self.rows[("npc_v2", "test")][:1] + ["{rusak"]
        self.write_inputs()
        self.expect_fail("baris 2: bukan JSON yang sah")

    def test_split_row_rejected_by_validator(self):
        self.rows[("light", "test")][0]["messages"][1]["role"] = "narrator"
        self.write_inputs()
        self.expect_fail("ditolak validator")

    def test_split_row_count_differs_from_manifest(self):
        m = json.loads(self.manifest.read_text(encoding="utf-8"))
        m["outputs"]["light_test"]["rows"] = 4
        self.manifest.write_text(json.dumps(m), encoding="utf-8")
        self.expect_fail("manifest mencatat 4")

    def test_staged_pack_fails_validation(self):
        with mock.patch.object(T, "pack_errors", lambda *a: ["baris 1 (x): reference_bocor_ke_messages"]):
            self.expect_fail("tidak lolos validasi")

    def test_replace_fails(self):
        def boom(src, dst):
            raise PermissionError("berkas terkunci")
        with mock.patch.object(atomic.os, "replace", boom):
            self.expect_fail("PermissionError")

    def test_check_missing_or_corrupt_pack(self):
        self.pack.write_text("{rusak\n", encoding="utf-8")
        code, out = self.call(T.check)
        self.assertEqual(code, 1)
        self.assertIn("bukan JSON yang sah", out)
        self.pack.unlink()
        code, out = self.call(T.check)
        self.assertEqual(code, 1)
        self.assertIn("tidak ada", out)
        self.assertNotIn("Traceback", out)


if __name__ == "__main__":
    unittest.main()
