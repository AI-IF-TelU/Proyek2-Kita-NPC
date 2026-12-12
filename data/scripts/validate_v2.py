"""DATA-05: validator skema v2 (kartu persona kanonik, `language`, penanda `loss`).

Skema v2 = skema v1 (validate.py) dengan perubahan berikut:
  - field baris `language`, wajib "en";
  - `provenance` menambah `template_variant` (1..3) dan `card_source` {file, row_index, content_sha256};
  - `loss` opsional di pesan `assistant` (bool; tanpa `loss` = true, kontrak v2 dan revisi Darel DATA-05);
    `loss` pada role lain ditolak;
  - setiap baris wajib punya minimal satu target efektif (`is_target`); aturan yang sama dipakai untuk
    statistik target (DATA-05/06/08) dan handoff ML;
  - sapaan pembuka (assistant sebelum pesan user pertama) wajib ditulis `loss: false` untuk sumber di
    `greeting_sources`: selalu npc_v2; light hanya untuk keluaran DATA-06 (`--light-d06`), kecuali baris
    `loss_kept_heldout`;
  - `system` wajib kartu v2 yang bisa di-parse card_v2.parse_card, dengan varian = template_variant.
  - DATA-08: sumber `synthetic` diterima dan wajib `provenance.generation` {prompt_sha256, seed, category};
    sumber lain tidak boleh punya `generation`.
Cek v1 tetap berlaku: role dan urutan, pesan kosong, pesan terakhir assistant, example_id unik.

    data/.venv/Scripts/python -I data/scripts/validate_v2.py data/processed_v2/npc_v2.jsonl data/processed_v2/light.jsonl
    data/.venv/Scripts/python -I data/scripts/validate_v2.py --light-d06 data/processed_v2/light_d06.jsonl
    data/.venv/Scripts/python -I data/scripts/validate_v2.py --card kartu.txt      # satu kartu (DEP-05, DATA-09)
Kode keluar 1 jika ada baris ditolak, berkas kosong, hilang, atau tidak terbaca; 2 jika tanpa argumen.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card_v2  # noqa: E402
from audit_sources import message_defects  # noqa: E402
from validate import PROVENANCE_FIELDS, SOURCES, SPLITS  # noqa: E402

REQUIRED_FIELDS = {"example_id", "source", "conversation_id", "split", "language", "messages", "provenance"}
LANGUAGES = {"en"}
PROVENANCE_FIELDS_V2 = PROVENANCE_FIELDS | {"template_variant", "card_source"}
CARD_SOURCE_FIELDS = {"file", "row_index", "content_sha256"}
SOURCES_V2 = SOURCES | {"synthetic"}
GENERATION_FIELDS = {"prompt_sha256", "seed", "category"}
SYNTH_CATEGORIES = {"rule_bait", "break_character", "no_bait"}
SHA256_HEX = re.compile(r"[0-9a-f]{64}")
GREETING_SOURCES = frozenset({"npc_v2"})
GREETING_SOURCES_D06 = frozenset({"npc_v2", "light"})
HELDOUT_EXEMPT = "loss_kept_heldout"


def is_target(m) -> bool:
    """Giliran target efektif: assistant dengan `loss` tidak ada atau true."""
    return isinstance(m, dict) and m.get("role") == "assistant" and m.get("loss", True) is True


def _index_ok(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def generation_ok(gen) -> bool:
    return (isinstance(gen, dict) and set(gen) == GENERATION_FIELDS
            and isinstance(gen["prompt_sha256"], str) and SHA256_HEX.fullmatch(gen["prompt_sha256"]) is not None
            and _index_ok(gen["seed"]) and isinstance(gen["category"], str) and gen["category"] in SYNTH_CATEGORIES)


def provenance_ok(prov, source=None) -> bool:
    expected = PROVENANCE_FIELDS_V2 | ({"generation"} if source == "synthetic" else set())
    if not isinstance(prov, dict) or set(prov) != expected:
        return False
    if source == "synthetic" and not generation_ok(prov["generation"]):
        return False
    cs = prov["card_source"]
    return (all(isinstance(prov[k], str) for k in ("repo", "revision", "file", "content_sha256"))
            and _index_ok(prov["row_index"])
            and isinstance(prov["transforms"], list) and all(isinstance(t, str) for t in prov["transforms"])
            and type(prov["template_variant"]) is int and prov["template_variant"] in card_v2.VARIANTS
            and isinstance(cs, dict) and set(cs) == CARD_SOURCE_FIELDS
            and isinstance(cs["file"], str) and isinstance(cs["content_sha256"], str) and _index_ok(cs["row_index"]))


def message_errors(m) -> list[str]:
    if not isinstance(m, dict) or not isinstance(m.get("role"), str) or not isinstance(m.get("content"), str):
        return ["malformed_message"]
    keys = set(m) - {"role", "content"}
    if m["role"] == "assistant":
        if keys - {"loss"}:
            return ["malformed_message"]
        if keys and not isinstance(m["loss"], bool):
            return ["loss_not_bool"]
        return []
    if "loss" in keys:
        return [f"loss_on_{m['role']}"]
    return ["malformed_message"] if keys else []


def greeting_errors(row, msgs: list, sources) -> list[str]:
    """Assistant sebelum pesan user pertama wajib `loss: false` eksplisit (sumber di `sources`)."""
    if row.get("source") not in sources:
        return []
    prov = row.get("provenance")
    if isinstance(prov, dict) and HELDOUT_EXEMPT in (prov.get("transforms") or []):
        return []
    for m in msgs:
        if m["role"] == "user":
            return []
        if m["role"] == "assistant" and m.get("loss") is not False:
            return ["greeting_not_loss_false"]
    return []


def row_errors(row, greeting_sources=GREETING_SOURCES) -> list[str]:
    """Pelanggaran skema v2 untuk satu baris. Tipe dicek sebelum isi agar tipe salah tidak crash."""
    if not isinstance(row, dict):
        return ["not_an_object"]
    keys = set(row)
    errors = [f"missing_field:{k}" for k in sorted(REQUIRED_FIELDS - keys)]
    errors += [f"unknown_field:{k}" for k in sorted(keys - REQUIRED_FIELDS)]
    for k in ("example_id", "conversation_id"):
        if k in row and (not isinstance(row[k], str) or not row[k].strip()):
            errors.append(f"bad_{k}")
    if "source" in row and (not isinstance(row["source"], str) or row["source"] not in SOURCES_V2):
        errors.append("bad_source")
    if "split" in row and (not isinstance(row["split"], str) or row["split"] not in SPLITS):
        errors.append("bad_split")
    if "language" in row and (not isinstance(row["language"], str) or row["language"] not in LANGUAGES):
        errors.append("bad_language")
    prov_ok = "provenance" in row and provenance_ok(row["provenance"], row.get("source"))
    if "provenance" in row and not prov_ok:
        errors.append("bad_provenance")
    if "messages" in row:
        msgs = row["messages"]
        if not isinstance(msgs, list):
            errors.append("messages_not_a_list")
        else:
            msg_errs = [e for m in msgs for e in message_errors(m)]
            errors += msg_errs
            if "malformed_message" not in msg_errs:
                errors += message_defects(msgs)
                roles = [m["role"] for m in msgs]
                if not roles or roles[0] != "system" or roles.count("system") != 1:
                    errors.append("system_not_single_first")
                else:
                    parsed = card_v2.parse_card(msgs[0]["content"])
                    if parsed is None:
                        errors.append("system_not_card_v2")
                    elif prov_ok and parsed[0] != row["provenance"]["template_variant"]:
                        errors.append("template_variant_mismatch")
                if not any(is_target(m) for m in msgs):
                    errors.append("no_loss_target")
                errors += greeting_errors(row, msgs, greeting_sources)
    return sorted(set(errors))


def validate_rows(rows, greeting_sources=GREETING_SOURCES) -> list[tuple[int, list[str]]]:
    """(nomor baris mulai 1, pelanggaran) untuk setiap baris yang ditolak."""
    seen, bad = set(), []
    for i, row in enumerate(rows, 1):
        errs = row_errors(row, greeting_sources)
        eid = row.get("example_id") if isinstance(row, dict) else None
        if isinstance(eid, str):
            if eid in seen:
                errs.append("duplicate_example_id")
            seen.add(eid)
        if errs:
            bad.append((i, errs))
    return bad


def read_jsonl(path) -> list:
    """Baris JSON yang rusak menjadi None (ditolak validator sebagai not_an_object)."""
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                out.append(None)
    return out


def card_errors(text) -> list[str]:
    """Teks satu kartu `system` (mis. yang dikirim simulator DEP-05) harus kartu v2 yang bisa di-parse balik."""
    if not isinstance(text, str) or not text.strip():
        return ["kartu_kosong"]
    return [] if card_v2.parse_card(text) is not None else ["bukan_kartu_v2"]


def main_card(paths: list[str]) -> int:
    """`--card`: setiap berkas berisi satu teks kartu (UTF-8; satu baris baru di akhir berkas diabaikan)."""
    if not paths:
        print("pemakaian: validate_v2.py --card <kartu.txt...>")
        return 2
    bad = 0
    for p in paths:
        try:
            text = Path(p).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            print(f"  {p}: tidak terbaca ({type(e).__name__})")
            bad += 1
            continue
        text = text[:-1] if text.endswith("\n") else text
        errs = card_errors(text)
        parsed = card_v2.parse_card(text) if not errs else None
        print(f"  {p}: " + (f"sah, varian {parsed[0]}" if parsed else ", ".join(errs)
                            + " (bentuk: data/audit/DATA-05-kartu-contoh.json)"))
        bad += bool(errs)
    print(f"kartu diperiksa: {len(paths)}, ditolak: {bad}")
    return 1 if bad else 0


def main(paths: list[str]) -> int:
    if paths[:1] == ["--card"]:
        return main_card(paths[1:])
    d06 = "--light-d06" in paths
    paths = [p for p in paths if p != "--light-d06"]
    if not paths:
        print("pemakaian: validate_v2.py [--light-d06] <berkas.jsonl...>")
        return 2
    rows, problems = [], []
    for p in paths:
        try:
            file_rows = read_jsonl(p)
        except (OSError, UnicodeDecodeError) as e:
            problems.append(f"{p}: tidak terbaca ({type(e).__name__})")
            continue
        if not file_rows:
            problems.append(f"{p}: berkas kosong")
        rows += file_rows
    # Semua berkas divalidasi bersama agar example_id ganda lintas berkas terdeteksi.
    bad = validate_rows(rows, GREETING_SOURCES_D06 if d06 else GREETING_SOURCES)
    print(f"baris diperiksa: {len(rows)}, ditolak: {len(bad)} (nomor baris = urutan gabungan semua berkas)")
    for msg in problems:
        print(f"  {msg}")
    for i, errs in bad[:20]:
        print(f"  baris {i}: {', '.join(errs)}")
    return 1 if bad or problems or not rows else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
