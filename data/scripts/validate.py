"""DATA-02: validator skema JSONL dialog ternormalisasi.

Setiap baris wajib berisi tepat field REQUIRED_FIELDS. `messages` memakai role
system/user/assistant, `system` hanya satu dan di posisi 0, role percakapan
berselang-seling, tidak ada pesan kosong, dan pesan terakhir `assistant`.
`example_id` harus unik di seluruh berkas yang diperiksa bersama.

    data/.venv/Scripts/python -I data/scripts/validate.py data/processed/*.jsonl
    data/.venv/Scripts/python -I data/scripts/validate.py --final data/splits/*.jsonl   # DATA-03
Mode --final (DATA-03) menolak split "unassigned" dan baris yang split-nya tidak sesuai nama
berkas (<sumber>_<train|valid|test>.jsonl). Skema field tidak berubah.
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
PROVENANCE_STR_FIELDS = ("repo", "revision", "file", "content_sha256")


def provenance_ok(prov) -> bool:
    if not isinstance(prov, dict) or set(prov) != PROVENANCE_FIELDS:
        return False
    idx, transforms = prov["row_index"], prov["transforms"]
    return (all(isinstance(prov[k], str) for k in PROVENANCE_STR_FIELDS)
            and isinstance(idx, int) and not isinstance(idx, bool) and idx >= 0
            and isinstance(transforms, list) and all(isinstance(t, str) for t in transforms))


def message_ok(m) -> bool:
    return (isinstance(m, dict) and set(m) == {"role", "content"}
            and isinstance(m["role"], str) and isinstance(m["content"], str))


def row_errors(row) -> list[str]:
    """Pelanggaran skema untuk satu baris (tanpa cek duplikat lintas baris).

    Tipe dicek sebelum isi, sehingga tipe JSON yang salah menjadi pelanggaran, bukan crash.
    """
    if not isinstance(row, dict):
        return ["not_an_object"]
    errors = []
    keys = set(row)
    errors += [f"missing_field:{k}" for k in sorted(REQUIRED_FIELDS - keys)]
    errors += [f"unknown_field:{k}" for k in sorted(keys - REQUIRED_FIELDS)]
    for k in ("example_id", "conversation_id"):
        if k in row and (not isinstance(row[k], str) or not row[k].strip()):
            errors.append(f"bad_{k}")
    if "source" in row and (not isinstance(row["source"], str) or row["source"] not in SOURCES):
        errors.append("bad_source")
    if "split" in row and (not isinstance(row["split"], str) or row["split"] not in SPLITS):
        errors.append("bad_split")
    if "provenance" in row and not provenance_ok(row["provenance"]):
        errors.append("bad_provenance")
    if "messages" in row:
        msgs = row["messages"]
        if not isinstance(msgs, list):
            errors.append("messages_not_a_list")
        elif not all(message_ok(m) for m in msgs):
            # message_defects (DATA-01) mengandaikan role/content berupa str.
            errors.append("malformed_message")
        else:
            errors += message_defects(msgs)
            roles = [m["role"] for m in msgs]
            if not roles or roles[0] != "system" or roles.count("system") != 1:
                errors.append("system_not_single_first")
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


FINAL_SPLITS = ("train", "valid", "test")


def expected_split(path) -> str | None:
    """Split yang diharapkan dari nama berkas DATA-03: <sumber>_<train|valid|test>.jsonl."""
    stem = Path(path).stem
    return next((s for s in FINAL_SPLITS if stem.endswith("_" + s)), None)


def final_split_errors(rows, split: str) -> list[tuple[int, list[str]]]:
    """DATA-03: setiap baris berkas split final harus ber-split `split` (bukan "unassigned")."""
    bad = []
    for i, row in enumerate(rows, 1):
        value = row.get("split") if isinstance(row, dict) else None
        if value == "unassigned":
            bad.append((i, ["unassigned_split"]))
        elif value != split:
            bad.append((i, [f"split_not_{split}"]))
    return bad


def main(paths: list[str]) -> int:
    final = bool(paths) and paths[0] == "--final"
    if final:
        paths = paths[1:]
    if not paths:
        print("pemakaian: validate.py [--final] <berkas.jsonl...>")
        return 2
    rows, empty, final_bad = [], [], []
    for p in paths:
        file_rows = list(read_jsonl([p]))
        if not file_rows:
            empty.append(p)
        if final:
            split = expected_split(p)
            if split is None:
                final_bad.append(f"{p}: nama berkas tidak berakhiran _train/_valid/_test")
            else:
                final_bad += [f"{p} baris {i}: {', '.join(e)}" for i, e in final_split_errors(file_rows, split)]
        rows += file_rows
    # Semua berkas divalidasi bersama, sehingga example_id yang sama di dua split terdeteksi.
    bad = validate_rows(rows)
    if final:
        print(f"mode --final: {len(final_bad)} pelanggaran split")
        for msg in final_bad[:20]:
            print(f"  {msg}")
    print(f"baris diperiksa: {len(rows)}, ditolak: {len(bad)} (nomor baris = urutan gabungan semua berkas)")
    for p in empty:
        print(f"  berkas kosong: {p}")
    for i, errs in bad[:20]:
        print(f"  baris {i}: {', '.join(errs)}")
    return 1 if bad or empty or final_bad or not rows else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
