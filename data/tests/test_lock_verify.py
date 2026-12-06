"""Tes DATA-04 (lock_data.py dan verify_data.py) dengan repo sintetis, tanpa data asli dan tanpa jaringan."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402
import lock_data as L  # noqa: E402
import test_pack as T  # noqa: E402
import verify_data as V  # noqa: E402
from audit_sources import sha256_file  # noqa: E402
from test_test_pack import split_rows, write_jsonl, write_manifest  # noqa: E402

TARGETS = {"npc_v2": {"train": 2, "valid": 1, "test": 2}, "light": {"train": 2, "valid": 1, "test": 3}}
BASE = "f" * 40
AUDIT = ["data/audit/source_inventory.json", "data/audit/DATA-02-stats.json",
         "data/audit/DATA-03-manifest.json", "data/audit/DATA-03-stats.json"]
# Daftar wajib versi fixture: berkas sama dengan verify_data.REQUIRED, jumlahnya mengikuti fixture.
FIXTURE_REQUIRED = {
    "darel": {"data/splits/npc_v2_train.jsonl": {"npc_v2": 2}, "data/splits/light_train.jsonl": {"light": 2},
              "data/splits/npc_v2_valid.jsonl": {"npc_v2": 1}, "data/splits/light_valid.jsonl": {"light": 1}},
    "yasser": {"data/splits/npc_v2_test.jsonl": {"npc_v2": 2}, "data/splits/light_test.jsonl": {"light": 3},
               "data/packages/test_heldout.jsonl": {"npc_v2": 2, "light": 3}},
    "shared_audit": {rel: None for rel in AUDIT},
    "regenerate_only": {"data/processed/npc_v2.jsonl": {"npc_v2": 5}, "data/processed/light.jsonl": {"light": 6}},
}


def quiet(fn, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()) as buf:
        code = fn(*args, **kwargs)
    return code, buf.getvalue()


class RepoFixture(unittest.TestCase):
    """Repo sintetis: data/{processed,splits,packages,audit,scripts} yang saling konsisten."""

    def setUp(self):
        # create=True: tes regresi ini juga dapat dijalankan pada verify_data lama (tanpa REQUIRED).
        patcher = mock.patch.object(V, "REQUIRED", FIXTURE_REQUIRED, create=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.data = self.repo / "data"
        rows = split_rows()
        for (src, sp), rs in rows.items():
            write_jsonl(self.data / "splits" / f"{src}_{sp}.jsonl", rs)
        processed = {src: [dict(r, split="unassigned" if src == "npc_v2" else r["split"])
                           for (s, _), rs in rows.items() if s == src for r in rs] for src in ("npc_v2", "light")}
        audit = self.data / "audit"
        for src, rs in processed.items():
            write_jsonl(self.data / "processed" / f"{src}.jsonl", rs)
        write_manifest(audit / "DATA-03-manifest.json", self.data / "splits", rows)
        stats02 = {src: {"output": {"sha256": sha256_file(self.data / "processed" / f"{src}.jsonl")}}
                   for src in processed}
        (audit / "DATA-02-stats.json").write_text(json.dumps(stats02), encoding="utf-8", newline="\n")
        (audit / "source_inventory.json").write_text("{}\n", encoding="utf-8", newline="\n")
        stats03 = {"audit": {"method": "uji", "checks": {"K1": 0}, "failed": [],
                             "reported_only": {"K5_dialog_near_pairs_within_split_ids": []}}}
        (audit / "DATA-03-stats.json").write_text(json.dumps(stats03), encoding="utf-8", newline="\n")
        scripts = self.data / "scripts"
        scripts.mkdir()
        (scripts / "a.py").write_bytes(b"print('a')\r\nprint('b')\r\n")  # CRLF: blob dihitung setelah ke LF
        (scripts / "b.py").write_bytes(b"x = 1\n")
        code, out = quiet(T.build, splits_dir=self.data / "splits", manifest_path=audit / "DATA-03-manifest.json",
                          pack_path=self.repo / L.TEST_PACK)
        self.assertEqual(code, 0, out)
        self.lock = self.repo / L.LOCK_REL

    def tearDown(self):
        self._tmp.cleanup()

    def make_lock(self):
        return quiet(L.run, repo_dir=self.repo, base_commit=BASE, targets=TARGETS)

    def verify_main(self, *args):
        with mock.patch.object(V, "REPO_DIR", self.repo):
            return quiet(V.main, ["--lock", str(self.lock), *args])

    def edit_lock(self, fn):
        lock = json.loads(self.lock.read_text(encoding="utf-8"))
        fn(lock)
        self.lock.write_text(json.dumps(lock), encoding="utf-8")


class LockContent(RepoFixture):
    def test_lock_written_and_complete(self):
        code, out = self.make_lock()
        self.assertEqual(code, 0, out)
        lock = json.loads(self.lock.read_text(encoding="utf-8"))
        self.assertEqual(lock["version"], "data-v1.0")
        self.assertEqual(lock["code"]["base_commit"], BASE)
        self.assertEqual(lock["schema_versions"]["test_pack"], "test-pack/1")
        self.assertEqual(lock["counts"], TARGETS)
        self.assertEqual(lock["seeds"]["split_DATA-03"], 7)
        self.assertEqual(lock["tokenizer"]["revision"], "r")
        self.assertEqual(set(lock["artifacts"]), {*L.PROCESSED.values(), *L.SPLIT_FILES.values(), L.TEST_PACK,
                                                 *L.AUDIT_FILES})
        pack = lock["artifacts"][L.TEST_PACK]
        self.assertEqual((pack["rows"], pack["rows_by_source"]), (5, {"npc_v2": 2, "light": 3}))
        self.assertEqual(set(lock["packages"]["darel"]),
                         {f"data/splits/{s}_{sp}.jsonl" for s in TARGETS for sp in ("train", "valid")})
        self.assertIn(L.TEST_PACK, lock["packages"]["yasser"])
        self.assertFalse(any("_test" in p for p in lock["packages"]["darel"]))
        lf_blob = subprocess.run(["git", "hash-object", "--stdin"], input=b"print('a')\nprint('b')\n",
                                 capture_output=True).stdout.decode().strip()
        self.assertEqual(lock["code"]["scripts_git_blob_sha1"]["data/scripts/a.py"], lf_blob)

    def test_lock_deterministic(self):
        self.make_lock()
        first = self.lock.read_bytes()
        self.make_lock()
        self.assertEqual(self.lock.read_bytes(), first)


class VerifyBase(RepoFixture):
    """Repo sintetis dengan lock yang sah; tanpa tes sendiri."""

    def setUp(self):
        super().setUp()
        code, out = self.make_lock()
        self.assertEqual(code, 0, out)

    def expect_fail(self, fragment, *args):
        code, out = self.verify_main(*args)
        self.assertEqual(code, 1, out)
        self.assertIn(fragment, out)
        self.assertIn("GAGAL", out)
        self.assertNotIn("Traceback", out)


class Verify(VerifyBase):
    def test_all_scopes_pass(self):
        for scope in ("all", "darel", "yasser"):
            code, out = self.verify_main("--scope", scope)
            self.assertEqual(code, 0, out)
            self.assertIn(f"LULUS: versi data-v1.0 lingkup {scope}", out)

    def test_one_byte_changed(self):
        p = self.data / "splits" / "npc_v2_train.jsonl"
        p.write_bytes(p.read_bytes().replace(b"x0", b"x9", 1))
        self.expect_fail("SHA-256 TIDAK COCOK data/splits/npc_v2_train.jsonl")
        self.expect_fail("SHA-256 TIDAK COCOK", "--scope", "darel")
        code, out = self.verify_main("--scope", "yasser")  # train bukan paket Yasser
        self.assertEqual(code, 0, out)

    def test_crlf_changes_checksum(self):
        p = self.data / "audit" / "DATA-03-manifest.json"
        p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
        self.expect_fail("SHA-256 TIDAK COCOK data/audit/DATA-03-manifest.json", "--scope", "yasser")

    def test_missing_file(self):
        (self.repo / L.TEST_PACK).unlink()
        self.expect_fail("HILANG data/packages/test_heldout.jsonl", "--scope", "yasser")

    def test_row_count_mismatch(self):
        self.edit_lock(lambda lk: lk["artifacts"]["data/splits/light_test.jsonl"].update(rows=169))
        self.expect_fail("JUMLAH TIDAK COCOK data/splits/light_test.jsonl: dihitung 3")

    def test_counts_mismatch(self):
        self.edit_lock(lambda lk: lk["counts"]["light"].update(valid=169))
        self.expect_fail("counts lock light/valid = 169", "--scope", "darel")

    def test_script_changed(self):
        (self.data / "scripts" / "b.py").write_bytes(b"x = 2\n")
        self.expect_fail("SKRIP BERBEDA data/scripts/b.py")

    def test_script_line_endings_ignored(self):
        (self.data / "scripts" / "b.py").write_bytes(b"x = 1\r\n")
        code, out = self.verify_main()
        self.assertEqual(code, 0, out)

    def test_bad_lock(self):
        self.lock.write_text("{rusak", encoding="utf-8")
        self.expect_fail("bukan JSON yang sah")
        self.lock.write_text(json.dumps({"version": "data-v1.0"}), encoding="utf-8")
        self.expect_fail("tidak memuat version/artifacts/counts/packages/code")
        self.lock.unlink()
        self.expect_fail("tidak ada")

    def test_usage(self):
        code, _ = self.verify_main("--scope", "debby")
        self.assertEqual(code, 2)


class RequiredList(VerifyBase):
    """Review Darel di PR #5: daftar berkas wajib ditulis tetap di verify_data.py, bukan diambil dari lock."""

    def drop(self, group, rel):
        self.edit_lock(lambda lk: lk["packages"][group].remove(rel))

    # --- regresi: gagal di verify_data lama (daftar diambil dari lock) ---
    def test_empty_darel_list(self):
        self.edit_lock(lambda lk: lk["packages"].update(darel=[]))
        self.expect_fail("DAFTAR LOCK TIDAK SESUAI packages.darel", "--scope", "darel")

    def test_empty_yasser_list(self):
        self.edit_lock(lambda lk: lk["packages"].update(yasser=[]))
        self.expect_fail("DAFTAR LOCK TIDAK SESUAI packages.yasser", "--scope", "yasser")

    def test_list_missing_one_file(self):
        self.drop("darel", "data/splits/light_valid.jsonl")
        self.expect_fail("kurang ['data/splits/light_valid.jsonl']", "--scope", "darel")

    def test_required_file_deleted_and_unlisted(self):
        (self.data / "splits" / "light_valid.jsonl").unlink()
        self.drop("darel", "data/splits/light_valid.jsonl")
        self.expect_fail("HILANG data/splits/light_valid.jsonl", "--scope", "darel")

    def test_empty_audit_and_processed_lists(self):
        self.edit_lock(lambda lk: lk["packages"].update(shared_audit=[], regenerate_only=[]))
        self.expect_fail("DAFTAR LOCK TIDAK SESUAI packages.regenerate_only")
        self.expect_fail("DAFTAR LOCK TIDAK SESUAI packages.shared_audit", "--scope", "darel")

    # --- penjaga ---
    def test_required_file_deleted(self):
        (self.data / "splits" / "npc_v2_train.jsonl").unlink()
        self.expect_fail("HILANG data/splits/npc_v2_train.jsonl", "--scope", "darel")

    def test_list_with_extra_or_duplicate(self):
        self.edit_lock(lambda lk: lk["packages"]["yasser"].extend(["data/splits/light_train.jsonl",
                                                                    "data/splits/light_test.jsonl"]))
        out = self.verify_main("--scope", "yasser")[1]
        self.assertIn("berlebih ['data/splits/light_train.jsonl']", out)
        self.assertIn("duplikat ['data/splits/light_test.jsonl']", out)
        self.expect_fail("DAFTAR LOCK TIDAK SESUAI packages.yasser", "--scope", "yasser")

    def test_list_not_strings(self):
        self.edit_lock(lambda lk: lk["packages"].update(darel=[{"x": 1}]))
        self.expect_fail("tidak memuat version/artifacts/counts/packages/code", "--scope", "darel")

    def test_required_artifact_entry_missing(self):
        self.edit_lock(lambda lk: lk["artifacts"].pop("data/packages/test_heldout.jsonl"))
        self.expect_fail("LOCK TIDAK LENGKAP data/packages/test_heldout.jsonl", "--scope", "yasser")

    def test_extra_artifact_in_lock(self):
        self.edit_lock(lambda lk: lk["artifacts"].update({"data/splits/lain.jsonl": {"sha256": "0"}}))
        self.expect_fail("ARTIFACTS LOCK TIDAK SESUAI: berlebih ['data/splits/lain.jsonl']")

    def test_count_differs_from_required(self):
        required = {**FIXTURE_REQUIRED, "darel": {**FIXTURE_REQUIRED["darel"],
                                                  "data/splits/npc_v2_train.jsonl": {"npc_v2": 1350}}}
        with mock.patch.object(V, "REQUIRED", required):
            self.expect_fail("JUMLAH WAJIB TIDAK COCOK data/splits/npc_v2_train.jsonl", "--scope", "darel")


class RealRequired(unittest.TestCase):
    def test_required_matches_targets(self):
        import split as S
        for src in S.SOURCES:
            for sp in S.SPLITS:
                group = "yasser" if sp == "test" else "darel"
                self.assertEqual(V.REQUIRED[group][f"data/splits/{src}_{sp}.jsonl"], {src: S.TARGETS[src][sp]})
        self.assertEqual(V.REQUIRED["yasser"]["data/packages/test_heldout.jsonl"],
                         {src: S.TARGETS[src]["test"] for src in S.SOURCES})
        self.assertEqual(set(V.REQUIRED["shared_audit"]), set(L.AUDIT_FILES))
        self.assertEqual(set(V.REQUIRED["regenerate_only"]), set(L.PROCESSED.values()))


class LockFailures(RepoFixture):
    OLD = b'{"lama": true}\n'

    def setUp(self):
        super().setUp()
        self.lock.write_bytes(self.OLD)

    def expect_fail(self, fragment, **kwargs):
        code, out = quiet(L.run, repo_dir=self.repo, base_commit=BASE, targets=kwargs.get("targets", TARGETS))
        self.assertEqual(code, 1, out)
        self.assertIn(fragment, out)
        self.assertIn("Tidak ada berkas yang diubah", out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(self.lock.read_bytes(), self.OLD)
        self.assertEqual(sorted(p.name for p in self.lock.parent.iterdir() if p.name.startswith("data-v1.0")),
                         [self.lock.name])

    def change_byte(self, rel):
        p = self.data / rel
        p.write_bytes(p.read_bytes().replace(b"x0", b"x9", 1))  # JSON tetap sah, SHA berubah

    def test_processed_differs_from_data02(self):
        self.change_byte("processed/light.jsonl")
        self.expect_fail("tidak cocok dengan DATA-02-stats.json")

    def test_split_differs_from_manifest(self):
        self.change_byte("splits/light_valid.jsonl")
        self.expect_fail("tidak cocok dengan DATA-03-manifest.json")

    def test_corrupt_jsonl(self):
        with open(self.data / "splits" / "light_valid.jsonl", "a", encoding="utf-8") as f:
            f.write("{rusak\n")
        self.expect_fail("light_valid.jsonl baris 2: bukan JSON yang sah")

    def test_count_differs_from_target(self):
        targets = {**TARGETS, "light": {**TARGETS["light"], "train": 2700}}
        self.expect_fail("target light/train = 2700", targets=targets)

    def test_missing_artifact(self):
        (self.data / "processed" / "npc_v2.jsonl").unlink()
        self.expect_fail("data/processed/npc_v2.jsonl tidak ada")

    def test_invalid_test_pack(self):
        p = self.repo / L.TEST_PACK
        rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
        rows[0]["reference"] = "lain"
        write_jsonl(p, rows)
        self.expect_fail("paket test tidak lolos validator")

    def test_verify_of_new_lock_fails(self):
        with mock.patch.object(L, "verify", lambda *a: [(False, "SHA-256 TIDAK COCOK x")]):
            self.expect_fail("lock baru tidak lolos verify_data")

    def test_replace_fails(self):
        def boom(src, dst):
            raise PermissionError("berkas terkunci")
        with mock.patch.object(atomic.os, "replace", boom):
            self.expect_fail("PermissionError")

    def test_required_differs_from_targets(self):
        required = {**FIXTURE_REQUIRED, "yasser": {**FIXTURE_REQUIRED["yasser"],
                                                   "data/splits/light_test.jsonl": {"light": 169}}}
        with mock.patch.object(V, "REQUIRED", required):
            self.expect_fail("verify_data.REQUIRED[yasser][data/splits/light_test.jsonl]")

    def test_required_without_artifact(self):
        required = {**FIXTURE_REQUIRED, "darel": {**FIXTURE_REQUIRED["darel"], "data/splits/lain.jsonl": {"light": 1}}}
        with mock.patch.object(V, "REQUIRED", required):
            self.expect_fail("REQUIRED tanpa artefak ['data/splits/lain.jsonl']")

    def test_generators_differ_from_head(self):
        fake = subprocess.CompletedProcess([], 0, stdout="data/scripts/split.py\n", stderr="")
        with mock.patch.object(L, "git", lambda *a: fake):
            with self.assertRaises(L.LockError) as cm:
                L.head_commit(self.repo)
        self.assertIn("berbeda dari HEAD: data/scripts/split.py", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
