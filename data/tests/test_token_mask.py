"""Tes DATA-09: token_mask.py (chat template + loss mask), fixture sintetis.

Paritas dengan training/scripts/chat_data.py (ML-01) dibuktikan pada percakapan tanpa `loss: false`:
format latih harus sama dengan format hitung porsi (arahan data v2, prinsip 1).
"""
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data" / "scripts"))
import split as s1  # noqa: E402
import token_mask as T  # noqa: E402

_spec = importlib.util.spec_from_file_location("chat_data", ROOT / "training" / "scripts" / "chat_data.py")
chat_data = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(chat_data)

PIECE = re.compile(r"<\|im_(?:start|end)\|>|\s+|[^\s<]+|<")


def fake_encode(text):
    """Tokenizer palsu: token khusus utuh, spasi, dan kata; offset karakter."""
    ms = list(PIECE.finditer(text))
    return [hash(m.group(0)) % 1000 for m in ms], [(m.start(), m.end()) for m in ms]


def fake_batch(texts):
    return [fake_encode(t) for t in texts]


SYSTEM = "You are Brannoc Vell, a quarry tallyman.\nReply in English."
CONV = [{"role": "system", "content": SYSTEM},
        {"role": "assistant", "content": "Mind the slate dust, stranger.", "loss": False},
        {"role": "user", "content": "How many carts left today?"},
        {"role": "assistant", "content": "Eleven carts rolled out before the noon horn sounded twice."},
        {"role": "user", "content": "And tomorrow?"},
        {"role": "assistant", "content": "Tomorrow the cutters rest, so the tally board stays blank.", "loss": True}]


def strip_loss(msgs):
    return [{"role": m["role"], "content": m["content"]} for m in msgs]


class TestTokenMask(unittest.TestCase):
    def test_render_same_as_split_and_chat_data(self):
        self.assertEqual(T.render(CONV), s1.render_chat(CONV))
        self.assertEqual(T.render(CONV), chat_data.render_chat(strip_loss(CONV)))

    def test_parity_with_chat_data_without_loss_false(self):
        msgs = [m for m in CONV if m.get("loss", True) is not False]
        msgs = [CONV[0]] + msgs[1:]
        ref = chat_data.encode(strip_loss(msgs), fake_encode, 10_000)
        got = T.encode_counts([msgs], fake_batch)[0]
        self.assertEqual((got["n_tokens"], got["n_target"], got["boundary"]),
                         (ref["n_tokens"], ref["n_target"], ref["boundary_tokens"]))

    def test_loss_false_turn_not_counted(self):
        full = chat_data.encode(strip_loss(CONV), fake_encode, 10_000)  # semua assistant target
        got = T.encode_counts([CONV], fake_batch)[0]
        greet = len(fake_encode(CONV[1]["content"])[0]) + 1  # isi + <|im_end|>
        self.assertEqual(got["n_tokens"], full["n_tokens"])
        self.assertEqual(got["n_target"], full["n_target"] - greet)

    def test_missing_loss_counts_as_target(self):
        a = T.encode_counts([[CONV[0], CONV[2], {"role": "assistant", "content": "Two carts."}]], fake_batch)[0]
        b = T.encode_counts([[CONV[0], CONV[2], {"role": "assistant", "content": "Two carts.", "loss": True}]],
                            fake_batch)[0]
        self.assertEqual(a, b)
        self.assertEqual(a["n_target"], 4)  # "Two", " ", "carts.", <|im_end|>

    def test_boundary_token_excluded(self):
        # target [5, 10): token (3, 7) melintasi batas, (7, 9) di dalam, (9, 12) melintasi
        self.assertEqual(T.label_counts([(0, 3), (3, 7), (7, 9), (9, 12)], [(5, 10)]), (1, 2))

    def test_length_mismatch_rejected(self):
        with self.assertRaises(T.TokenError):
            T.encode_counts([CONV], lambda texts: [([1, 2], [(0, 1)]) for _ in texts])

    def test_load_encoder_rejects_wrong_sha(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "tokenizer.json").write_text("{}", encoding="utf-8")
            (Path(d) / "tokenizer_config.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(T.TokenError):
                T.load_encoder("0" * 64, Path(d))
            with self.assertRaises(T.TokenError):
                T.load_encoder("0" * 64, Path(d) / "tidak-ada")


def _real_sha():
    try:
        m = json.loads((ROOT / "data" / "audit" / "DATA-03-manifest.json").read_text(encoding="utf-8"))
        return m["tokenizer"]["tokenizer_json_sha256"]
    except (OSError, KeyError, ValueError):
        return None


@unittest.skipUnless((T.TOKENIZER_DIR / "tokenizer.json").is_file(), "tokenizer Qwen lokal tidak ada")
class TestRealTokenizer(unittest.TestCase):
    def test_parity_with_chat_data_real_tokenizer(self):
        batch, info = T.load_encoder(_real_sha())
        single = chat_data.load_encode_fn(T.TOKENIZER_DIR / "tokenizer.json")
        msgs = [CONV[0], CONV[2], CONV[3], CONV[4], CONV[5]]
        ref = chat_data.encode(strip_loss(msgs), single, 10_000)
        got = T.encode_counts([msgs], batch)[0]
        self.assertEqual((got["n_tokens"], got["n_target"], got["boundary"]),
                         (ref["n_tokens"], ref["n_target"], ref["boundary_tokens"]))
        self.assertEqual(info["revision"], s1.QWEN_REVISION)


if __name__ == "__main__":
    unittest.main()
