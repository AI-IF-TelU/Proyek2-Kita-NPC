"""DEP-03: tes simulator tanpa Ollama sungguhan.

    python -m unittest app/test_app.py      (butuh streamlit dari app/requirements.txt)
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
import npc_chat  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

APP_FILE = str(APP / "app.py")
COMPARE, ROLEPLAY = "Compare (E0 vs fine-tuned)", "Roleplay (one model)"


def fake_chat(cfg, key, messages, timeout=300):
    turns = sum(m["role"] == "user" for m in messages)
    return npc_chat.Reply(f"[{key}] reply {turns}", 0.5)


class TestLogic(unittest.TestCase):
    def setUp(self):
        self.cfg = npc_chat.load_models()
        self.bartender = next(c for c in npc_chat.load_presets()["characters"] if c["id"] == "bartender")

    def test_messages_start_with_card(self):
        history = [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Aye.", "seconds": 1}]
        msgs = npc_chat.build_messages(self.bartender, history, "Ale, please.")
        self.assertEqual(msgs[0], {"role": "system", "content": npc_chat.system_card(self.bartender)})
        self.assertEqual([m["role"] for m in msgs], ["system", "user", "assistant", "user"])
        self.assertTrue(all(set(m) == {"role", "content"} for m in msgs))

    def test_ollama_down_raises_clear_error(self):
        cfg = dict(self.cfg, ollama_host="http://127.0.0.1:9")
        with self.assertRaises(npc_chat.OllamaError):
            npc_chat.chat(cfg, "ft", [{"role": "user", "content": "hi"}], timeout=2)
        ready, status = npc_chat.server_status(cfg)
        self.assertFalse(ready)
        self.assertIn("ollama serve", status)


@mock.patch.object(npc_chat, "server_status", return_value=(True, "Ollama test · ready"))
@mock.patch.object(npc_chat, "chat", side_effect=fake_chat)
class TestApp(unittest.TestCase):
    def run_app(self):
        at = AppTest.from_file(APP_FILE, default_timeout=30).run()
        self.assertFalse(at.exception)
        return at

    def texts(self, at):
        return [m.markdown[0].value for m in at.chat_message if m.markdown]

    def test_compare_mode_multi_turn(self, chat, status):
        at = self.run_app()
        self.assertEqual(at.radio[0].value, COMPARE)
        at.chat_input[0].set_value("Hello").run()
        at.chat_input[0].set_value("Another ale?").run()
        texts = self.texts(at)
        self.assertIn("[e0] reply 2", texts)
        self.assertIn("[ft] reply 2", texts)
        self.assertEqual(texts.count("Another ale?"), 2)  # satu per kolom
        self.assertEqual(chat.call_count, 4)

    def test_roleplay_mode_and_reset(self, chat, status):
        at = self.run_app()
        at.radio[0].set_value(ROLEPLAY).run()
        self.assertEqual(at.selectbox[1].value, "ft")  # model default dari models.json
        at.chat_input[0].set_value("Hello").run()
        self.assertEqual(self.texts(at), ["Hello", "[ft] reply 1"])
        next(b for b in at.button if "Reset" in b.label).click().run()
        self.assertEqual(self.texts(at), [])

    def test_single_model_hides_mode(self, chat, status):
        cfg = npc_chat.load_models()
        cfg.update(models={"ft": cfg["models"]["ft"]}, compare=["ft"])
        with mock.patch.object(npc_chat, "load_models", return_value=cfg):
            at = self.run_app()
            self.assertEqual(len(at.radio), 0)
            self.assertEqual(len(at.selectbox), 1)  # hanya pilihan karakter
            at.chat_input[0].set_value("Hello").run()
        self.assertEqual(self.texts(at), ["Hello", "[ft] reply 1"])

    def test_quick_prompt_and_preset_switch(self, chat, status):
        at = self.run_app()
        at.selectbox[0].set_value("blacksmith").run()
        prompt = npc_chat.load_presets()["characters"][1]["quick_prompts"][0]
        next(b for b in at.button if b.label == prompt).click().run()
        self.assertIn(prompt, self.texts(at))
        sent = chat.call_args.args[2]
        self.assertIn("Torvald Ironbrow", sent[0]["content"])

    def test_ollama_stopped_shows_error(self, chat, status):
        status.return_value = (False, "Ollama is not running. Start it with `ollama serve`.")
        at = self.run_app()
        at.chat_input[0].set_value("Hello").run()
        self.assertTrue(any("ollama serve" in e.value for e in at.error))
        self.assertEqual(self.texts(at), [])
        chat.assert_not_called()

    def test_ollama_fails_mid_request(self, chat, status):
        chat.side_effect = npc_chat.OllamaError("Ollama tidak bisa dihubungi.")
        at = self.run_app()
        at.chat_input[0].set_value("Hello").run()
        self.assertTrue(any("tidak bisa dihubungi" in e.value for e in at.error))
        self.assertEqual(self.texts(at), [])


if __name__ == "__main__":
    unittest.main()
