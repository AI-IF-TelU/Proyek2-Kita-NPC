"""DATA-04: paket test held-out untuk Yasser (QA-02/QA-03), skema `test-pack/1`.

Satu baris per unit test, dengan field berurutan:
  test_id       = example_id baris test DATA-03 (kunci pencocokan hasil)
  source        = "npc_v2" | "light"
  messages      = percakapan sampai sebelum pesan assistant terakhir (satu-satunya input generasi)
  reference     = isi pesan assistant terakhir (target loss dan referensi penilai, bukan input)
  opening_only  = true jika baris pembuka (system + satu assistant), sesuai opening_only_ids manifest DATA-03

File split DATA-03 tidak diubah. Sebelum membangun paket, SHA-256 dan jumlah baris setiap
`data/splits/<sumber>_test.jsonl` dicocokkan dengan DATA-03-manifest.json.

Aturan kebocoran (disetujui Dianne, DATA-04): `reference` dianggap bocor jika sama persis
(setelah strip) dengan salah satu pesan di `messages`, atau jika `reference` berisi >= 4 kata
dan muncul sebagai substring di salah satu pesan.

    data/.venv/Scripts/python -I data/scripts/test_pack.py           # bangun data/packages/test_heldout.jsonl
    data/.venv/Scripts/python -I data/scripts/test_pack.py --check   # validasi paket yang ada
Kode keluar 1 jika input buruk atau paket tidak lolos. Penulisan atomik memakai atomic.py:
paket lama tetap utuh jika ada yang gagal.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402
from audit_sources import DATA_DIR, sha256_file  # noqa: E402
from validate import final_split_errors, validate_rows  # noqa: E402

SCHEMA_VERSION = "test-pack/1"
PACK_FIELDS = ("test_id", "source", "messages", "reference", "opening_only")
SOURCES = ("npc_v2", "light")
LEAK_MIN_WORDS = 4
SPLITS_DIR = DATA_DIR / "splits"
MANIFEST_PATH = DATA_DIR / "audit" / "DATA-03-manifest.json"
PACK_PATH = DATA_DIR / "packages" / "test_heldout.jsonl"
NOTHING_CHANGED = "Tidak ada berkas yang diubah."


class PackError(Exception):
    """Input atau paket tidak sah; pesan ditampilkan tanpa traceback."""


# ---------- masukan ----------

def load_json(path: Path, what: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PackError(f"{what} {path} tidak ada") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise PackError(f"{what} {path} bukan JSON yang sah: {e}") from None


def manifest_expectations(manifest) -> dict:
    """Ambil dari manifest DATA-03: SHA/jumlah berkas test, jumlah aktual, dan opening_only_ids test."""
    out = {}
    try:
        for src in SOURCES:
            output = manifest["outputs"][f"{src}_test"]
            sha, rows = output["sha256"], output["rows"]
            count = manifest["counts"][src]["test"]["actual"]
            opening = manifest["opening_only_ids"][src]["test"]
            if not (isinstance(sha, str) and isinstance(rows, int) and isinstance(count, int)
                    and isinstance(opening, list) and all(isinstance(i, str) for i in opening)):
                raise TypeError
            out[src] = {"sha256": sha, "rows": rows, "count": count, "opening": set(opening)}
    except (KeyError, TypeError):
        raise PackError("manifest DATA-03 tidak memuat outputs/counts/opening_only_ids test yang sah") from None
    return out


def load_test_rows(splits_dir: Path, expect: dict) -> dict[str, dict]:
    """Baca dan periksa baris test asli. Kembalikan {example_id: baris}."""
    originals: dict[str, dict] = {}
    for src in SOURCES:
        path = splits_dir / f"{src}_test.jsonl"
        if not path.exists():
            raise PackError(f"{path} tidak ada; jalankan split.py (DATA-03) dulu")
        sha = sha256_file(path)
        if sha != expect[src]["sha256"]:
            raise PackError(f"SHA-256 {path.name} = {sha[:12]}… tidak cocok dengan manifest DATA-03 "
                            f"({expect[src]['sha256'][:12]}…)")
        rows = []
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    raise PackError(f"{path.name} baris {n}: bukan JSON yang sah") from None
        if len(rows) != expect[src]["rows"]:
            raise PackError(f"{path.name}: {len(rows)} baris, manifest mencatat {expect[src]['rows']}")
        bad = validate_rows(rows) + final_split_errors(rows, "test")
        if bad:
            raise PackError(f"{path.name}: {len(bad)} baris ditolak validator (baris {bad[0][0]}: {', '.join(bad[0][1])})")
        for n, r in enumerate(rows, 1):
            if r["source"] != src:
                raise PackError(f"{path.name} baris {n}: source {r['source']} bukan {src}")
            if r["example_id"] in originals:
                raise PackError(f"{path.name} baris {n}: example_id {r['example_id']} duplikat")
            originals[r["example_id"]] = r
    return originals


# ---------- bangun dan validasi ----------

def to_pack_row(row: dict, opening_ids: set) -> dict:
    msgs = row["messages"]
    return {"test_id": row["example_id"], "source": row["source"], "messages": msgs[:-1],
            "reference": msgs[-1]["content"], "opening_only": row["example_id"] in opening_ids}


def build_rows(originals: dict[str, dict], expect: dict) -> list[dict]:
    opening = set().union(*(e["opening"] for e in expect.values()))
    return [to_pack_row(originals[i], opening) for i in sorted(originals)]


def leaks(reference: str, messages: list[dict]) -> bool:
    ref = reference.strip()
    long_ref = len(ref.split()) >= LEAK_MIN_WORDS
    return any(m["content"].strip() == ref or (long_ref and ref in m["content"]) for m in messages)


def row_errors(row, originals: dict[str, dict], opening: set) -> list[str]:
    if not isinstance(row, dict):
        return ["bukan_objek_json"]
    if tuple(row) != PACK_FIELDS:
        return [f"field_harus_{'/'.join(PACK_FIELDS)}"]
    tid, msgs, ref = row["test_id"], row["messages"], row["reference"]
    errs = []
    if not isinstance(tid, str) or tid not in originals:
        return ["test_id_tidak_ada_di_split_test"]
    orig = originals[tid]
    if row["source"] != orig["source"]:
        errs.append("source_tidak_sesuai")
    if not isinstance(ref, str) or not ref.strip():
        errs.append("reference_kosong")
    if not isinstance(row["opening_only"], bool) or row["opening_only"] != (tid in opening):
        errs.append("opening_only_tidak_sesuai_manifest")
    if not isinstance(msgs, list) or msgs + [{"role": "assistant", "content": ref}] != orig["messages"]:
        return errs + ["messages_plus_reference_beda_dari_baris_asli"]
    roles = [m["role"] for m in msgs]
    if not roles or roles[-1] == "assistant":
        errs.append("messages_diakhiri_assistant")
    if row["opening_only"] is True and roles != ["system"]:
        errs.append("opening_only_harus_hanya_system")
    if row["opening_only"] is False and roles[-1:] != ["user"]:
        errs.append("bukan_opening_only_harus_diakhiri_user")
    if isinstance(ref, str) and ref.strip() and leaks(ref, msgs):
        errs.append("reference_bocor_ke_messages")
    return errs


def pack_errors(rows: list, originals: dict[str, dict], expect: dict) -> list[str]:
    opening = set().union(*(e["opening"] for e in expect.values()))
    errors, seen, per_source = [], set(), {src: 0 for src in SOURCES}
    for n, row in enumerate(rows, 1):
        tid = row.get("test_id") if isinstance(row, dict) else None
        errs = row_errors(row, originals, opening)
        if isinstance(tid, str):
            if tid in seen:
                errs.append("test_id_duplikat")
            seen.add(tid)
        if isinstance(row, dict) and row.get("source") in per_source:
            per_source[row["source"]] += 1
        if errs:
            errors.append(f"baris {n} ({tid}): {', '.join(errs)}")
    missing = sorted(set(originals) - seen)
    if missing:
        errors.append(f"{len(missing)} test_id hilang, misalnya {missing[0]}")
    for src in SOURCES:
        if per_source[src] != expect[src]["count"]:
            errors.append(f"jumlah {src} = {per_source[src]}, seharusnya {expect[src]['count']}")
    return errors


def render(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def read_pack(path: Path) -> list:
    if not path.exists():
        raise PackError(f"paket {path} tidak ada; jalankan test_pack.py dulu")
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                raise PackError(f"{path.name} baris {n}: bukan JSON yang sah") from None
    if not rows:
        raise PackError(f"paket {path} kosong")
    return rows


def summary(rows: list[dict]) -> dict:
    return {src: {"rows": sum(r["source"] == src for r in rows),
                  "opening_only": sum(r["source"] == src and r["opening_only"] for r in rows)} for src in SOURCES}


# ---------- utama ----------

def build(splits_dir: Path = SPLITS_DIR, manifest_path: Path = MANIFEST_PATH, pack_path: Path = PACK_PATH) -> int:
    tmp = None
    try:
        expect = manifest_expectations(load_json(manifest_path, "manifest"))
        originals = load_test_rows(splits_dir, expect)
        tmp = atomic.stage_text(pack_path, render(build_rows(originals, expect)))
        written = read_pack(tmp)  # validasi dari disk, bukan dari memori
        errors = pack_errors(written, originals, expect)
        if errors:
            raise PackError(f"paket tidak lolos validasi ({len(errors)} temuan): " + "; ".join(errors[:5]))
        sha = sha256_file(tmp)
        atomic.commit_all([(tmp, pack_path)])
    except PackError as e:
        atomic.discard([tmp])
        print(f"GAGAL: {e}. {NOTHING_CHANGED}")
        return 1
    except Exception as e:  # noqa: BLE001 - pesan jelas, bukan traceback
        atomic.discard([tmp])
        print(f"GAGAL: {type(e).__name__}: {e}. {NOTHING_CHANGED}")
        return 1
    print(json.dumps({"schema": SCHEMA_VERSION, "rows": len(written), "per_source": summary(written),
                      "sha256": sha}, ensure_ascii=False, indent=2))
    print(f"BERHASIL: diganti {pack_path.name}")
    return 0


def check(splits_dir: Path = SPLITS_DIR, manifest_path: Path = MANIFEST_PATH, pack_path: Path = PACK_PATH) -> int:
    try:
        expect = manifest_expectations(load_json(manifest_path, "manifest"))
        originals = load_test_rows(splits_dir, expect)
        rows = read_pack(pack_path)
        errors = pack_errors(rows, originals, expect)
    except PackError as e:
        print(f"GAGAL: {e}")
        return 1
    except Exception as e:  # noqa: BLE001
        print(f"GAGAL: {type(e).__name__}: {e}")
        return 1
    if errors:
        print(f"GAGAL: paket {pack_path.name} tidak lolos ({len(errors)} temuan)")
        for msg in errors[:20]:
            print(f"  {msg}")
        return 1
    print(json.dumps({"schema": SCHEMA_VERSION, "rows": len(rows), "per_source": summary(rows),
                      "sha256": sha256_file(pack_path)}, ensure_ascii=False, indent=2))
    print(f"LULUS: {pack_path.name} cocok dengan split test DATA-03 dan tidak ada referensi bocor")
    return 0


def main(args: list[str]) -> int:
    if not args:
        return build()
    if args == ["--check"]:
        return check()
    print("pemakaian: test_pack.py [--check]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
