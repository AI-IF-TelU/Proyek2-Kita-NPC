"""DATA-02: validator skema JSONL dialog ternormalisasi.

Setiap baris wajib berisi tepat field REQUIRED_FIELDS. `messages` memakai role
system/user/assistant, `system` hanya satu dan di posisi 0, role percakapan
berselang-seling, tidak ada pesan kosong, dan pesan terakhir `assistant`.
`example_id` harus unik di seluruh berkas yang diperiksa bersama.

    data/.venv/Scripts/python -I data/scripts/validate.py data/processed/*.jsonl
Kode keluar 1 jika ada baris yang ditolak.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_sources import message_defects  # noqa: E402

REQUIRED_FIELDS = {"example_id", "source", "conversation_id", "split", "messages", "provenance"}
SOURCES = {"npc_v2", "light"}
# Nilai split sebelum DATA-03: nama split resmi LIGHT, "unassigned" untuk NPC v2.
SPLITS = {"train", "valid", "test", "unassigned"}
PROVENANCE_FIELDS = {"repo", "revision", "file", "row_index", "content_sha256", "transforms"}


def row_errors(row) -> list[str]:
    """Pelanggaran skema untuk satu baris (tanpa cek duplikat lintas baris)."""
    if not isinstance(row, dict):
        return ["not_an_object"]
    errors = []
    keys = set(row)
    errors += [f"missing_field:{k}" for k in sorted(REQUIRED_FIELDS - keys)]
    errors += [f"unknown_field:{k}" for k in sorted(keys - REQUIRED_FIELDS)]
    for k in ("example_id", "conversation_id"):
        if k in row and (not isinstance(row[k], str) or not row[k].strip()):
            errors.append(f"bad_{k}")
    if "source" in row and row["source"] not in SOURCES:
        errors.append("bad_source")
    if "split" in row and row["split"] not in SPLITS:
        errors.append("bad_split")
    prov = row.get("provenance")
    if "provenance" in row:
        if not isinstance(prov, dict) or set(prov) != PROVENANCE_FIELDS:
            errors.append("bad_provenance")
        elif not isinstance(prov["row_index"], int) or not isinstance(prov["transforms"], list):
            errors.append("bad_provenance")
    msgs = row.get("messages")
    if "messages" in row:
        errors += message_defects(msgs)
        if isinstance(msgs, list):
            roles = [m.get("role") if isinstance(m, dict) else None for m in msgs]
            if not roles or roles[0] != "system" or roles.count("system") != 1:
                errors.append("system_not_single_first")
            if any(isinstance(m, dict) and set(m) != {"role", "content"} for m in msgs):
                errors.append("malformed_message")
    return sorted(set(errors))


def validate_rows(rows) -> list[tuple[int, list[str]]]:
    """Kembalikan (nomor baris mulai 1, pelanggaran) untuk setiap baris yang ditolak."""
    seen = set()
    bad = []
    for i, row in enumerate(rows, 1):
        errs = row_errors(row)
        eid = row.get("example_id") if isinstance(row, dict) else None
        if isinstance(eid, str):
            if eid in seen:
                errs.append("duplicate_example_id")
            seen.add(eid)
        if errs:
            bad.append((i, errs))
    return bad


def read_jsonl(paths):
    for p in paths:
        with open(p, encoding="utf-8") as f:
            for line in f:
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    yield None


def main(paths: list[str]) -> int:
    if not paths:
        print("pemakaian: validate.py <berkas.jsonl...>")
        return 2
    rows = list(read_jsonl(paths))
    bad = validate_rows(rows)
    print(f"baris diperiksa: {len(rows)}, ditolak: {len(bad)}")
    for i, errs in bad[:20]:
        print(f"  baris {i}: {', '.join(errs)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
