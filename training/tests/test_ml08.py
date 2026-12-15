"""Tes paket ML-08 tanpa GPU: checksum adapter, verifikasi paket, dan berkas pendukung merged."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import ml08_package as ml08  # noqa: E402


class Package(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.adapter = self.dir / "adapter"
        self.adapter.mkdir()
        for name in ml08.ADAPTER_FILES:
            (self.adapter / name).write_text("isi " + name, encoding="utf-8")
        self.audit = self.dir / "audit.json"
        self.audit.write_text(json.dumps({"experiment_id": "E3-v2", "status": "ok", "best": {"adapter_sha256": {
            n: ml08.sha256(self.adapter / n) for n in ml08.ADAPTER_FILES}}}), encoding="utf-8")

    def package(self):
        folder = self.dir / "paket"
        (folder / "base-e0").mkdir(parents=True)
        (folder / "base-e0" / "model.safetensors").write_bytes(b"bobot")
        (folder / "contoh.json").write_text("[]", encoding="utf-8")
        (folder / "manifest.json").write_text(json.dumps({"files": ml08.file_table(folder)}), encoding="utf-8")
        return folder

    def test_adapter_must_match_audit(self):
        self.assertEqual(set(ml08.check_adapter(self.adapter, self.audit, "E3-v2")), set(ml08.ADAPTER_FILES))
        with self.assertRaises(ml08.PackageError):
            ml08.check_adapter(self.adapter, self.audit, "E1")
        (self.adapter / "adapter_model.safetensors").write_text("lain", encoding="utf-8")
        with self.assertRaises(ml08.PackageError):
            ml08.check_adapter(self.adapter, self.audit, "E3-v2")

    def test_failed_run_is_not_packaged_even_when_hash_matches(self):
        doc = json.loads(self.audit.read_text(encoding="utf-8"))
        doc.update(status="failed", checks={"adapter_reloads_on_same_base": False})
        self.audit.write_text(json.dumps(doc), encoding="utf-8")
        with self.assertRaisesRegex(ml08.PackageError, "adapter_reloads_on_same_base"):
            ml08.check_adapter(self.adapter, self.audit, "E3-v2")

    def test_old_report_without_status_is_rejected(self):
        doc = json.loads(self.audit.read_text(encoding="utf-8"))
        del doc["status"]
        self.audit.write_text(json.dumps(doc), encoding="utf-8")
        with self.assertRaises(ml08.PackageError):
            ml08.check_adapter(self.adapter, self.audit, "E3-v2")

    def test_verify_reports_each_problem(self):
        folder = self.package()
        self.assertEqual(ml08.verify(folder), [])
        weights = folder / "base-e0" / "model.safetensors"
        weights.write_bytes(b"BOBOT")
        self.assertIn("SHA-256", ml08.verify(folder)[0])
        weights.write_bytes(b"bob")
        self.assertIn("terpotong", ml08.verify(folder)[0])
        weights.unlink()
        self.assertIn("tidak ada", ml08.verify(folder)[0])

    def test_verify_rejects_path_outside_package(self):
        folder = self.package()
        (folder / "manifest.json").write_text(json.dumps(
            {"files": {"../audit.json": {"sha256": "x", "bytes": 1}}}), encoding="utf-8")
        self.assertIn("jalur tidak sah", ml08.verify(folder)[0])

    def test_cli_exit_codes(self):
        folder = self.package()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ml08.main(["verify", str(folder)]), 0)
            (folder / "contoh.json").unlink()
            self.assertEqual(ml08.main(["verify", str(folder)]), 1)
            self.assertEqual(ml08.main(["verify", str(self.dir / "kosong")]), 1)

    def test_support_files_skip_weights_and_index(self):
        snap, merged = self.dir / "snap", self.dir / "merged"
        snap.mkdir()
        merged.mkdir()
        (merged / "config.json").write_text("dari transformers", encoding="utf-8")
        for name in ("config.json", "tokenizer.json", "merges.txt", "LICENSE", "README.md",
                     "model.safetensors.index.json", "model-00001-of-00003.safetensors"):
            (snap / name).write_text("base", encoding="utf-8")
        ml08.copy_support_files(snap, merged)
        self.assertEqual({p.name for p in merged.iterdir()},
                         {"config.json", "tokenizer.json", "merges.txt", "LICENSE"})
        self.assertEqual((merged / "config.json").read_text(encoding="utf-8"), "base")

    def test_example_card_exists(self):
        self.assertIn("1", json.loads(ml08.CARDS.read_text(encoding="utf-8"))["cards"])


if __name__ == "__main__":
    unittest.main()
