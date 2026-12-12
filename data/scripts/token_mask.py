"""DATA-09: token percakapan dan token target dengan chat template Qwen dan loss mask.

Aturan label sama dengan training/scripts/chat_data.py (ML-01, `segments`/`encode`), ditambah penanda `loss` v2:
  - render = chat template Qwen3-4B-Instruct-2507 tanpa tools dan tanpa generation prompt
    ('<|im_start|>{role}\\n{content}<|im_end|>\\n' per pesan, sama dengan split.render_chat);
  - token target = isi pesan assistant dengan target efektif (validate_v2.is_target: `loss` tidak ada atau true)
    beserta token '<|im_end|>' penutupnya;
  - header, pesan system/user, assistant `loss: false`, dan '\\n' sesudah '<|im_end|>' tidak ikut loss;
  - token yang melintasi batas target dan non-target tidak ikut loss dan dihitung sebagai `boundary`.
Label diberikan dari offset karakter hasil tokenisasi seluruh percakapan, bukan dari tokenisasi per potongan.
Tanpa pemotongan: panjang dilaporkan, dan pemanggil menolak percakapan di atas MAX_SEQ_LEN.

Tokenizer disuntikkan sebagai `encode_batch(texts) -> [(ids, offsets)]` agar modul bisa diuji tanpa berkas model.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_sources as a  # noqa: E402
import split as s1  # noqa: E402
import validate_v2  # noqa: E402

IM_START, IM_END = "<|im_start|>", "<|im_end|>"
MAX_SEQ_LEN = s1.MAX_SEQ_LEN
TOKENIZER_DIR = a.RAW_DIR / "Qwen__Qwen3-4B-Instruct-2507" / s1.QWEN_REVISION

EncodeBatch = Callable[[list[str]], list[tuple[list[int], list[tuple[int, int]]]]]


class TokenError(ValueError):
    """Tokenizer tidak tersedia atau tidak cocok dengan revisi yang dikunci."""


def segments(messages: list[dict]) -> list[tuple[str, bool]]:
    """Potongan teks hasil render beserta penanda target (chat_data.segments + `loss`)."""
    out = []
    for m in messages:
        target = validate_v2.is_target(m)
        out += [(f"{IM_START}{m['role']}\n", False), (m["content"], target), (IM_END, target), ("\n", False)]
    return out


def render(messages: list[dict]) -> str:
    return "".join(text for text, _ in segments(messages))


def target_spans(messages: list[dict]) -> list[tuple[int, int]]:
    spans, pos = [], 0
    for text, target in segments(messages):
        if target and text:
            spans.append((pos, pos + len(text)))
        pos += len(text)
    return spans


def label_counts(offsets: list[tuple[int, int]], spans: list[tuple[int, int]]) -> tuple[int, int]:
    """(token target, token batas). Algoritme sama dengan chat_data.encode."""
    n_target = boundary = j = 0
    for s, e in offsets:
        while j < len(spans) and spans[j][1] <= s:
            j += 1
        inside = j < len(spans) and spans[j][0] <= s and e <= spans[j][1] and e > s
        overlaps = j < len(spans) and s < spans[j][1] and e > spans[j][0]
        n_target += int(inside)
        boundary += int(overlaps and not inside)
    return n_target, boundary


def encode_counts(rows_messages: list[list[dict]], encode_batch: EncodeBatch) -> list[dict]:
    """Per percakapan: n_tokens, n_target, boundary."""
    encoded = encode_batch([render(msgs) for msgs in rows_messages])
    out = []
    for msgs, (ids, offsets) in zip(rows_messages, encoded):
        if len(ids) != len(offsets):
            raise TokenError("encode_batch harus mengembalikan ids dan offsets dengan panjang sama")
        n_target, boundary = label_counts(offsets, target_spans(msgs))
        out.append({"n_tokens": len(ids), "n_target": n_target, "boundary": boundary})
    return out


def load_encoder(expected_json_sha256: str, tok_dir: Path = TOKENIZER_DIR) -> tuple[EncodeBatch, dict]:
    """encode_batch dari tokenizer.json lokal @ QWEN_REVISION; SHA wajib sama dengan manifest DATA-03."""
    path, config = tok_dir / "tokenizer.json", tok_dir / "tokenizer_config.json"
    if not path.is_file() or not config.is_file():
        raise TokenError(f"tokenizer Qwen tidak ada di {tok_dir}; jalankan split.load_tokenizer() sekali (DATA-03)")
    sha = a.sha256_file(path)
    if sha != expected_json_sha256:
        raise TokenError(f"SHA-256 tokenizer.json {sha[:12]}… tidak cocok dengan manifest DATA-03 "
                         f"({expected_json_sha256[:12]}…)")
    try:
        import tokenizers
        from tokenizers import Tokenizer
    except ImportError as e:
        raise TokenError(f"pustaka tokenizers tidak tersedia ({e})") from None
    tok = Tokenizer.from_file(str(path))

    def encode_batch(texts: list[str]):
        return [(list(e.ids), [tuple(o) for o in e.offsets])
                for e in tok.encode_batch(texts, add_special_tokens=False)]

    info = {"repo": s1.QWEN_REPO, "revision": s1.QWEN_REVISION, "tokenizer_json_sha256": sha,
            "tokenizer_config_json_sha256": a.sha256_file(config), "tokenizers": tokenizers.__version__,
            "method": "render chat template (tanpa tools/generation prompt), tokenisasi utuh, label dari offset; "
                      "target = isi assistant is_target + <|im_end|> (sama dengan training/scripts/chat_data.py)"}
    return encode_batch, info
