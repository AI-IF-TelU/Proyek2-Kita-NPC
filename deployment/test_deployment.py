"""Tes cepat konfigurasi deployment (tanpa Ollama): python -m unittest deployment/test_deployment.py"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import create_models  # noqa: E402
import smoke_test  # noqa: E402


class TestDeployment(unittest.TestCase):
    def setUp(self):
        self.cfg = create_models.load_config()
        self.text = create_models.render_modelfile(Path("D:/x/model.gguf"), self.cfg["options"])

    def test_modelfile_has_no_system(self):
        lines = [l.strip() for l in self.text.splitlines() if not l.strip().startswith("#")]
        self.assertFalse(any(l.upper().startswith("SYSTEM") for l in lines))

    def test_placeholders_filled(self):
        self.assertIn("FROM D:/x/model.gguf", self.text)
        self.assertIn("PARAMETER num_ctx 2048", self.text)
        self.assertNotIn("{GGUF}", self.text)
        for key in self.cfg["options"]:
            self.assertNotIn("{" + key + "}", self.text)

    def test_config_aliases(self):
        models = self.cfg["models"]
        self.assertIn(self.cfg["default"], models)
        self.assertTrue(all(k in models for k in self.cfg["compare"]))
        self.assertEqual(models["e0"]["alias"], "kita-npc-e0")
        self.assertEqual(models["ft"]["alias"], "kita-npc-ft")

    def test_gguf_dir_override(self):
        cfg = {"gguf_dir": "D:/Model/gguf"}
        self.assertEqual(create_models.resolve_gguf_dir(cfg, None, {}), Path("D:/Model/gguf"))
        self.assertEqual(create_models.resolve_gguf_dir(cfg, None, {"KITA_GGUF_DIR": "E:/g"}), Path("E:/g"))
        self.assertEqual(create_models.resolve_gguf_dir(cfg, "F:/cli", {"KITA_GGUF_DIR": "E:/g"}), Path("F:/cli"))

    def test_check(self):
        self.assertIsNone(smoke_test.check("*nods* The key stays with me."))
        self.assertEqual(smoke_test.check("  "), "kosong")
        self.assertIn("<|im_end|>", smoke_test.check("hi<|im_end|>"))


if __name__ == "__main__":
    unittest.main()
