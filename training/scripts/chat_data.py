"""Loader dialog-jsonl/1 & dialog-jsonl/2 dan tokenisasi dengan masking assistant untuk Qwen3-4B-Instruct-2507.

Hanya memakai pustaka standar. Tokenizer disuntikkan sebagai fungsi `encode_fn(text) -> (ids, offsets)`,
sehingga modul ini bisa diuji di laptop tanpa torch. Di mesin GPU, `encode_fn` berasal dari
`tokenizer.json` pada revisi model yang dikunci (lihat `load_encode_fn`).

Format render sama dengan `render_chat` di data/scripts/split.py (DATA-03), yaitu chat template Qwen
tanpa tools dan tanpa generation prompt: '<|im_start|>{role}\\n{content}<|im_end|>\\n' per pesan.

Aturan label (ML-01/ML-05):
- Token yang ikut loss: isi setiap pesan assistant target (`is_target`) + token '<|im_end|>' penutupnya.
- Header '<|im_start|>role\\n', pesan system/user, assistant `loss: false`, dan '\\n' setelah '<|im_end|>' diberi -100.
- Token yang melintasi batas target dan non-target tidak ikut loss dan dihitung di `boundary_tokens`.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Callable

SCHEMA = "dialog-jsonl/1"
SCHEMA_V2 = "dialog-jsonl/2"
FIELDS = ("example_id", "source", "conversation_id", "split", "messages", "provenance")
FIELDS_V2 = (*FIELDS, "language")
ROLES = ("system", "user", "assistant")
IM_START, IM_END = "<|im_start|>", "<|im_end|>"
IGNORE = -100

EncodeFn = Callable[[str], tuple[list[int], list[tuple[int, int]]]]


class DataError(ValueError):
    """Baris atau berkas tidak sesuai skema dialog-jsonl/1 atau dialog-jsonl/2."""


def is_target(msg: dict) -> bool:
    """Pesan assistant ikut loss kecuali bila `loss: false` eksplisit."""
    return msg["role"] == "assistant" and msg.get("loss", True) is not False


def check_row(row: object, where: str = "", schema: str = SCHEMA) -> dict:
    """Validasi struktur satu baris dialog-jsonl/1 atau dialog-jsonl/2. Mengembalikan baris bila sah."""
    if schema == SCHEMA:
        expected_fields = FIELDS
    elif schema == SCHEMA_V2:
        expected_fields = FIELDS_V2
    else:
        raise DataError(f"{where}: skema tidak dikenal {schema}")
    if not isinstance(row, dict) or tuple(sorted(row)) != tuple(sorted(expected_fields)):
        raise DataError(f"{where}: field harus tepat {expected_fields}")
    for k in ("example_id", "source", "conversation_id", "split"):
        if not isinstance(row[k], str) or not row[k]:
            raise DataError(f"{where}: {k} harus string tidak kosong")
    if schema == SCHEMA_V2 and row["language"] != "en":
        raise DataError(f"{where}: language harus 'en' untuk {SCHEMA_V2}")
    if not isinstance(row["provenance"], dict):
        raise DataError(f"{where}: provenance harus objek")
    msgs = row["messages"]
    if not isinstance(msgs, list) or len(msgs) < 2:
        raise DataError(f"{where}: messages minimal 2 pesan")
    for i, m in enumerate(msgs):
        if not isinstance(m, dict) or m.get("role") not in ROLES or not isinstance(m.get("content"), str) \
                or not m["content"].strip():
            raise DataError(f"{where}: pesan {i} harus {{role, content}} dengan isi tidak kosong")
        if schema == SCHEMA or m["role"] != "assistant":
            if set(m) != {"role", "content"}:
                raise DataError(f"{where}: pesan {i} hanya boleh berisi {{role, content}}")
        else:
            if not set(m) <= {"role", "content", "loss"}:
                raise DataError(f"{where}: pesan {i} memuat field tidak dikenal {sorted(set(m) - {'role', 'content', 'loss'})}")
            if "loss" in m and type(m["loss"]) is not bool:
                raise DataError(f"{where}: pesan {i} field loss harus boolean")
    roles = [m["role"] for m in msgs]
    if roles[0] != "system" or "system" in roles[1:]:
        raise DataError(f"{where}: hanya pesan pertama yang boleh system")
    if roles[-1] != "assistant":
        raise DataError(f"{where}: pesan terakhir harus assistant")
    if any(a == b for a, b in zip(roles[1:], roles[2:])):
        raise DataError(f"{where}: assistant/user harus bergantian")
    if schema == SCHEMA_V2 and not any(is_target(m) for m in msgs):
        raise DataError(f"{where}: baris tanpa target assistant loss:true")
    return row


def load_jsonl(path: Path, schema: str = SCHEMA) -> list[dict]:
    """Baca dan validasi berkas dialog-jsonl/1 atau dialog-jsonl/2. `example_id` harus unik."""
    rows, seen = [], set()
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            where = f"{Path(path).name}:{n}"
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                raise DataError(f"{where}: bukan JSON ({e})") from None
            check_row(row, where, schema=schema)
            if row["example_id"] in seen:
                raise DataError(f"{where}: example_id ganda {row['example_id']}")
            seen.add(row["example_id"])
            rows.append(row)
    if not rows:
        raise DataError(f"{path}: berkas kosong")
    return rows


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def segments(messages: list[dict]) -> list[tuple[str, bool]]:
    """Potongan teks hasil render beserta penanda target loss."""
    out = []
    for m in messages:
        target = is_target(m)
        out += [(f"{IM_START}{m['role']}\n", False), (m["content"], target), (IM_END, target), ("\n", False)]
    return out


def render_chat(messages: list[dict]) -> str:
    return "".join(text for text, _ in segments(messages))


def encode(messages: list[dict], encode_fn: EncodeFn, max_len: int) -> dict:
    """Tokenisasi satu percakapan utuh, lalu beri label per token dari offset karakter.

    Mengembalikan input_ids, labels, attention_mask, dan statistik (target, boundary, truncated)."""
    spans, pos = [], 0
    for text, target in segments(messages):
        if target and text:
            spans.append((pos, pos + len(text)))
        pos += len(text)
    ids, offsets = encode_fn(render_chat(messages))
    if len(ids) != len(offsets):
        raise DataError("encode_fn harus mengembalikan ids dan offsets dengan panjang sama")
    labels, boundary, j = [], 0, 0
    for tok, (s, e) in zip(ids, offsets):
        while j < len(spans) and spans[j][1] <= s:
            j += 1
        inside = j < len(spans) and spans[j][0] <= s and e <= spans[j][1] and e > s
        overlaps = j < len(spans) and s < spans[j][1] and e > spans[j][0]
        labels.append(tok if inside else IGNORE)
        boundary += int(overlaps and not inside)
    truncated = len(ids) > max_len
    ids, labels = ids[:max_len], labels[:max_len]
    return {"input_ids": ids, "labels": labels, "attention_mask": [1] * len(ids),
            "n_tokens": len(ids), "n_target": sum(1 for x in labels if x != IGNORE),
            "boundary_tokens": boundary, "truncated": truncated}


def load_encode_fn(tokenizer_json: Path) -> EncodeFn:
    """encode_fn dari tokenizer.json (pustaka `tokenizers`, backend yang sama dengan tokenizer cepat HF)."""
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(tokenizer_json))

    def encode_fn(text: str):
        enc = tok.encode(text, add_special_tokens=False)
        return list(enc.ids), [tuple(o) for o in enc.offsets]

    return encode_fn


def summarize(examples: list[dict]) -> dict:
    return {"rows": len(examples), "tokens_total": sum(e["n_tokens"] for e in examples),
            "target_tokens_total": sum(e["n_target"] for e in examples),
            "max_tokens": max((e["n_tokens"] for e in examples), default=0),
            "boundary_tokens": sum(e["boundary_tokens"] for e in examples),
            "truncated_rows": sum(1 for e in examples if e["truncated"])}
