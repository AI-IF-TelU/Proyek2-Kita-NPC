"""DATA-09: paket test held-out v2 (`test-pack/2`) untuk Yasser (QA-05), dibangun oleh split_v2.py.

Satu baris per anggota test data-v1.0 (169 NPC + 169 LIGHT), dari data/splits_v2/{npc_v2,light}_test.jsonl
(kartu v2 varian 1). Aturan potong (keputusan Dianne, DATA-09): `reference` = giliran assistant target
terakhir (validate_v2.is_target, `loss` tidak ada atau true); `messages` = semua pesan sebelumnya, hanya
{role, content}. Giliran `loss: false` sesudah reference tidak ikut paket, sehingga NLL hanya dihitung atas
giliran yang juga menjadi target latih (QA-05.md, keputusan sebelum batch final).

Field berurutan: test_id, source, language, messages, reference, reference_index, opening_only.
  reference_index  indeks reference di `messages` baris split asli (dapat dilacak balik)
  opening_only     tidak ada pesan user sebelum reference (messages hanya system)
Bocor (sama dengan test-pack/1): reference sama persis dengan salah satu pesan, atau >= 4 kata dan muncul
sebagai substring.

    data/.venv/Scripts/python -I data/scripts/test_pack_v2.py --check
Kode keluar 0 bila paket cocok dengan split test v2, 1 bila tidak, 2 bila argumen salah.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_sources as a  # noqa: E402
import card_v2  # noqa: E402
import test_pack as t1  # noqa: E402
import validate_v2  # noqa: E402

SCHEMA_VERSION = "test-pack/2"
PACK_FIELDS = ("test_id", "source", "language", "messages", "reference", "reference_index", "opening_only")
SOURCES = ("npc_v2", "light")
EXPECTED = {"npc_v2": 169, "light": 169}
SPLITS_DIR = a.DATA_DIR / "splits_v2"
PACK_PATH = a.DATA_DIR / "packages" / "v2" / "test_heldout_v2.jsonl"
leaks = t1.leaks


class PackError(Exception):
    """Masukan atau paket tidak dapat dibaca."""


def last_target(msgs: list[dict]) -> int:
    idx = [i for i, m in enumerate(msgs) if validate_v2.is_target(m)]
    if not idx:
        raise PackError("baris test tanpa giliran target")
    return idx[-1]


def to_pack_row(row: dict) -> dict:
    msgs = row["messages"]
    i = last_target(msgs)
    prefix = [{"role": m["role"], "content": m["content"]} for m in msgs[:i]]
    return {"test_id": row["example_id"], "source": row["source"], "language": row["language"],
            "messages": prefix, "reference": msgs[i]["content"], "reference_index": i,
            "opening_only": not any(m["role"] == "user" for m in prefix)}


def build_rows(test_rows: list[dict]) -> list[dict]:
    return [to_pack_row(r) for r in sorted(test_rows, key=lambda r: r["example_id"])]


def row_errors(row, originals: dict[str, dict]) -> list[str]:
    if not isinstance(row, dict):
        return ["bukan_objek_json"]
    if tuple(row) != PACK_FIELDS:
        return [f"field_harus_{'/'.join(PACK_FIELDS)}"]
    tid = row["test_id"]
    if not isinstance(tid, str) or tid not in originals:
        return ["test_id_tidak_ada_di_split_test"]
    orig = originals[tid]
    if row != to_pack_row(orig):
        return ["tidak_sama_dengan_potongan_baris_asli"]
    errs = []
    parsed = card_v2.parse_card(row["messages"][0]["content"]) if row["messages"] else None
    if parsed is None or parsed[0] != 1:
        errs.append("system_bukan_kartu_v2_varian_1")
    if row["language"] != "en":
        errs.append("language_bukan_en")
    roles = [m["role"] for m in row["messages"]]
    if roles[-1:] == ["assistant"]:
        errs.append("messages_diakhiri_assistant")
    if row["opening_only"] and roles != ["system"]:
        errs.append("opening_only_harus_hanya_system")
    if not row["reference"].strip():
        errs.append("reference_kosong")
    elif leaks(row["reference"], row["messages"]):
        errs.append("reference_bocor_ke_messages")
    return errs


def pack_errors(rows: list, originals: dict[str, dict], expected: dict = EXPECTED) -> list[str]:
    errors, seen, per_source = [], set(), {src: 0 for src in SOURCES}
    for n, row in enumerate(rows, 1):
        tid = row.get("test_id") if isinstance(row, dict) else None
        errs = row_errors(row, originals)
        if isinstance(tid, str):
            if tid in seen:
                errs.append("test_id_duplikat")
            seen.add(tid)
        if isinstance(row, dict) and row.get("source") in per_source:
            per_source[row["source"]] += 1
        if errs:
            errors.append(f"baris {n} ({tid}): {', '.join(errs)}")
    ids = [r.get("test_id") for r in rows if isinstance(r, dict)]
    if ids != sorted(ids):
        errors.append("baris tidak terurut menurut test_id")
    missing = sorted(set(originals) - seen)
    if missing:
        errors.append(f"{len(missing)} test_id hilang, misalnya {missing[0]}")
    for src in SOURCES:
        if per_source[src] != expected[src]:
            errors.append(f"jumlah {src} = {per_source[src]}, seharusnya {expected[src]}")
    return errors


def render(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def read_jsonl(path: Path, what: str) -> list:
    if not path.exists():
        raise PackError(f"{what} {path} tidak ada; jalankan split_v2.py dulu")
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                raise PackError(f"{path.name} baris {n}: bukan JSON yang sah") from None
    if not rows:
        raise PackError(f"{what} {path} kosong")
    return rows


def load_originals(splits_dir: Path) -> dict[str, dict]:
    out = {}
    for src in SOURCES:
        for r in read_jsonl(splits_dir / f"{src}_test.jsonl", "split test"):
            if not isinstance(r, dict) or r.get("split") != "test" or r.get("source") != src:
                raise PackError(f"{src}_test.jsonl memuat baris bukan {src}/test")
            out[r["example_id"]] = r
    return out


def summary(rows: list[dict]) -> dict:
    return {src: {"rows": sum(r["source"] == src for r in rows),
                  "opening_only": sum(r["source"] == src and r["opening_only"] for r in rows)}
            for src in SOURCES}


def check(splits_dir: Path = SPLITS_DIR, pack_path: Path = PACK_PATH, expected: dict = EXPECTED) -> int:
    try:
        errors = pack_errors(read_jsonl(pack_path, "paket"), load_originals(splits_dir), expected)
    except (PackError, UnicodeDecodeError, KeyError, TypeError) as e:
        print(f"GAGAL: {e}")
        return 1
    if errors:
        print(f"GAGAL: {len(errors)} masalah")
        for e in errors[:20]:
            print(f"  {e}")
        return 1
    print(f"LULUS: {pack_path.name} cocok dengan split test v2 ({SCHEMA_VERSION}, sha256 {a.sha256_file(pack_path)})")
    return 0


def main(args: list[str]) -> int:
    if args != ["--check"]:
        print("pemakaian: test_pack_v2.py --check   (paket dibangun oleh split_v2.py)")
        return 2
    return check()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
