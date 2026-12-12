"""Tes DATA-09: lock_data_v2.py dan verify_data_v2.py dengan repo sementara dari fixture test_split_v2."""
import contextlib
import copy
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lock_data_v2 as L  # noqa: E402
import split_v2 as S  # noqa: E402
import verify_data_v2 as V  # noqa: E402
from test_split_v2 import Env  # noqa: E402

REAL_REPO = Path(__file__).resolve().parents[2]


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class Repo:
    """Repo sementara: keluaran split_v2 fixture dalam tata letak data/ baku + masukan yang dikunci."""

    def __init__(self, root: Path):
        (root / "env").mkdir()
        self.env = Env(root / "env")
        self.dir = root / "repo"
        data = self.dir / "data"
        for sub in ("synth_raw", "audit", "processed_v2", "scripts"):
            (data / sub).mkdir(parents=True)
        (data / "synth_raw" / "DATA-08-raw.jsonl").write_text('{"raw": 1}\n', encoding="utf-8", newline="\n")
        (data / "synth_raw" / "DATA-08-raw-run.json").write_text("{}\n", encoding="utf-8", newline="\n")
        self.run_sha = sha_file(data / "synth_raw" / "DATA-08-raw-run.json")
        d8 = self.env.audit / "DATA-08-stats.json"
        doc = json.loads(d8.read_text(encoding="utf-8"))
        doc["inputs"]["raw"]["sha256"] = sha_file(data / "synth_raw" / "DATA-08-raw.jsonl")
        d8.write_text(json.dumps(doc), encoding="utf-8")
        self.inputs = {k: v for k, v in self.env.kwargs().items() if k not in ("out_dir", "pack_path")}
        S.run(out_dir=data / "splits_v2", pack_path=data / "packages" / "v2" / "test_heldout_v2.jsonl",
              doc_dir=data / "audit", **self.inputs)
        for p in self.env.audit.iterdir():
            shutil.copy(p, data / "audit" / p.name)
        for p in self.env.proc.iterdir():
            shutil.copy(p, data / "processed_v2" / p.name)
        (data / "audit" / "DATA-05-kartu-contoh.json").write_text("{}\n", encoding="utf-8")
        for name in ("card_v2.py", "validate_v2.py"):
            (data / "scripts" / name).write_text(f"# {name}\n", encoding="utf-8", newline="\n")
        (data / "scripts" / "sementara.py").write_text("# skrip sementara, tidak dilacak\n", encoding="utf-8",
                                                       newline="\n")
        self.git("init", "-q")
        self.git("add", "data/scripts/card_v2.py", "data/scripts/validate_v2.py")
        counts = json.loads((data / "audit" / "DATA-09-manifest.json").read_text(encoding="utf-8"))["counts"]
        self.required = req = copy.deepcopy(V.REQUIRED)
        for group in req.values():
            for rel in group:
                sp = V.split_of(rel)
                if sp:
                    group[rel] = {sp[0]: counts[sp[0]][sp[1]]}
        req["yasser"][S.PACK_REL] = {src: counts[src]["test"] for src in ("npc_v2", "light")}
        for src, name in S.INPUT_FILES.items():
            req["regenerate_only"][f"data/processed_v2/{name}"] = {src: len(self.env.rows[src])}
        self.lock = self.dir / L.LOCK_REL

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                              cwd=self.dir, check=True, capture_output=True, text=True)

    def lock_run(self, **kw) -> tuple[int, str]:
        args = {"repo_dir": self.dir, "base_commit": "c0ffee", "required": self.required,
                "rebuild": lambda r: L.default_rebuild(r, **self.inputs), "raw_run_sha": self.run_sha, **kw}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = L.run(**args)
        return code, buf.getvalue()

    def verify(self, scope="all"):
        return V.verify(self.lock, self.dir, scope, self.required)

    def edit_json(self, rel, fn):
        p = self.dir / rel
        doc = json.loads(p.read_text(encoding="utf-8"))
        fn(doc)
        p.write_text(json.dumps(doc), encoding="utf-8")


class TestLockVerify(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repo(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def assert_unchanged(self, before: bytes | None):
        self.assertEqual(self.repo.lock.read_bytes() if self.repo.lock.exists() else None, before)
        self.assertEqual([p.name for p in self.repo.lock.parent.iterdir() if p.suffix in (".tmp", ".bak")], [])

    def test_lock_then_verify_every_scope(self):
        code, out = self.repo.lock_run()
        self.assertEqual(code, 0, out)
        self.assertIn("Siap ditinjau", out)
        for scope in V.SCOPES:
            bad = [m for ok, m in self.repo.verify(scope) if not ok]
            self.assertEqual(bad, [], scope)
        lock = json.loads(self.repo.lock.read_text(encoding="utf-8"))
        self.assertEqual(lock["packages"], {g: list(r) for g, r in self.repo.required.items()})
        first = self.repo.lock.read_bytes()
        self.assertEqual(self.repo.lock_run()[0], 0)
        self.assertEqual(self.repo.lock.read_bytes(), first)  # deterministik

    def test_untracked_script_not_in_lock(self):
        self.assertEqual(self.repo.lock_run()[0], 0)
        lock = json.loads(self.repo.lock.read_text(encoding="utf-8"))
        self.assertEqual(sorted(lock["code"]["scripts_git_blob_sha1"]),
                         ["data/scripts/card_v2.py", "data/scripts/validate_v2.py"])
        self.assertTrue((self.repo.dir / "data/scripts/sementara.py").exists())
        self.assertEqual([m for ok, m in self.repo.verify("debby") if not ok], [])
        self.assertNotIn("sementara", self.repo.lock.read_text(encoding="utf-8"))

    def test_head_commit_checks_all_tracked_scripts(self):
        self.repo.git("commit", "-q", "-m", "x")
        self.assertEqual(len(L.head_commit(self.repo.dir, paths=[])), 40)  # yang tidak dilacak diabaikan
        (self.repo.dir / "data/scripts/validate_v2.py").write_text("# diubah\n", encoding="utf-8")
        with self.assertRaises(L.LockError) as cm:
            L.head_commit(self.repo.dir, paths=[])
        self.assertIn("validate_v2.py", str(cm.exception))

    def test_license_text_follows_decision_9(self):
        self.assertEqual(self.repo.lock_run()[0], 0)
        lic = json.loads(self.repo.lock.read_text(encoding="utf-8"))["sources"]["licenses"]["light"]
        self.assertIn("penyimpanan tim", lic)
        self.assertIn("tidak boleh di-commit", lic)
        self.assertNotIn("lokal saja", lic)

    def test_tampered_split_detected(self):
        self.assertEqual(self.repo.lock_run()[0], 0)
        p = self.repo.dir / "data/splits_v2/npc_v2_valid.jsonl"
        p.write_bytes(p.read_bytes() + b"\n")
        bad = [m for ok, m in self.repo.verify("e1") if not ok]
        self.assertTrue(any("SHA-256 TIDAK COCOK" in m for m in bad), bad)
        self.assertEqual([m for ok, m in self.repo.verify("debby") if not ok], [])  # lingkup lain tidak terpengaruh
        before = self.repo.lock.read_bytes()
        code, out = self.repo.lock_run()
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("GAGAL: npc_v2_valid.jsonl"), out)
        self.assert_unchanged(before)

    def test_gate_false_refuses_lock(self):
        self.repo.edit_json("data/audit/DATA-09-stats.json", lambda d: d["gates"].update(K7_train_zero=False))
        code, out = self.repo.lock_run()
        self.assertEqual(code, 1)
        self.assertIn("gerbang", out)
        self.assert_unchanged(None)

    def test_rebuild_must_be_byte_identical(self):
        def rebuild(r):
            shas = L.default_rebuild(r, **self.repo.inputs)
            shas[S.PACK_REL] = "0" * 64
            return shas
        code, out = self.repo.lock_run(rebuild=rebuild)
        self.assertEqual(code, 1)
        self.assertIn("byte-identik", out)
        self.assert_unchanged(None)

    def test_raw_run_sha_checked(self):
        code, out = self.repo.lock_run(raw_run_sha="1" * 64)
        self.assertEqual(code, 1)
        self.assertIn("DATA-08-raw-run.json", out)

    def test_required_must_match_manifest(self):
        self.repo.required["e1"]["data/splits_v2/npc_v2_train.jsonl"] = {"npc_v2": 999}
        code, out = self.repo.lock_run()
        self.assertEqual(code, 1)
        self.assertIn("REQUIRED", out)

    def test_invalid_row_rejected(self):
        p = self.repo.dir / "data/splits_v2/light_train.jsonl"
        rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
        rows[0]["language"] = "id"
        p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
        self.repo.edit_json("data/audit/DATA-09-manifest.json",
                            lambda d: d["outputs"]["light_train"].update(sha256=sha_file(p)))
        code, out = self.repo.lock_run()
        self.assertEqual(code, 1)
        self.assertIn("validate_v2", out)

    def test_lock_list_and_script_checks(self):
        self.assertEqual(self.repo.lock_run()[0], 0)
        lock = json.loads(self.repo.lock.read_text(encoding="utf-8"))
        lock["packages"]["yasser"] = lock["packages"]["yasser"][:-1] + ["data/extra.jsonl"]
        self.repo.lock.write_text(json.dumps(lock), encoding="utf-8")
        bad = [m for ok, m in self.repo.verify("yasser") if not ok]
        self.assertTrue(any("DAFTAR LOCK TIDAK SESUAI packages.yasser" in m for m in bad), bad)
        (self.repo.dir / "data/scripts/validate_v2.py").write_text("# diubah\n", encoding="utf-8")
        bad = [m for ok, m in self.repo.verify("debby") if not ok]
        self.assertTrue(any("SKRIP BERBEDA data/scripts/validate_v2.py" in m for m in bad), bad)
        self.repo.lock.write_text("{", encoding="utf-8")
        with self.assertRaises(V.VerifyError):
            self.repo.verify()

    def test_missing_artifact_reported(self):
        self.assertEqual(self.repo.lock_run()[0], 0)
        (self.repo.dir / "data/synth_raw/DATA-08-raw.jsonl").unlink()
        bad = [m for ok, m in self.repo.verify() if not ok]
        self.assertTrue(any(m.startswith("HILANG data/synth_raw/DATA-08-raw.jsonl") for m in bad), bad)
        self.assertEqual([m for ok, m in self.repo.verify("yasser") if not ok], [])


class TestRequiredReal(unittest.TestCase):
    def test_required_groups_and_split_files(self):
        self.assertEqual(set(V.REQUIRED), set(V.GROUPS))
        listed = {rel for g in V.REQUIRED.values() for rel in g}
        self.assertTrue(set(L.SPLIT_FILES.values()) <= listed)
        self.assertIn(S.PACK_REL, V.REQUIRED["yasser"])
        self.assertTrue({*L.PROCESSED.values(), L.RAW_REL, L.RAW_RUN_REL, *L.DOCS.values()} <= listed)

    def test_required_counts_match_committed_manifest(self):
        path = REAL_REPO / "data/audit/DATA-09-manifest.json"
        if not path.exists():
            self.skipTest("DATA-09-manifest.json belum ada")
        counts = json.loads(path.read_text(encoding="utf-8"))["counts"]
        for (src, sp), rel in L.SPLIT_FILES.items():
            need = {rel: n for g in V.REQUIRED.values() for rel, n in g.items()}
            self.assertEqual(need[rel], {src: counts[src][sp]}, rel)

    def test_cli_usage(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(V.main(["--scope", "salah"]), 2)
            self.assertEqual(L.main(["x"]), 2)


if __name__ == "__main__":
    unittest.main()
