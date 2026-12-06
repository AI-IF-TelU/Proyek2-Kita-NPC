"""DATA-02: normalisasi dialog NPC-Dialogue v2 dan LIGHT ke JSONL ber-role.

Membaca data mentah di data/raw/ pada revisi yang dikunci DATA-01 (checksum dicek
terhadap data/audit/source_inventory.json), lalu menulis:
  - data/processed/<sumber>.jsonl  (diabaikan Git; berisi teks data)
  - data/audit/DATA-02-stats.json  (hanya angka, tanpa teks data)

Skema baris: example_id, source, conversation_id, split, messages, provenance.
Percakapan disimpan utuh; pemilihan token assistant untuk loss ditentukan saat training.

    data/.venv/Scripts/python -I data/scripts/normalize.py [npc_v2] [light]   # tanpa argumen: keduanya
LIGHT hanya diolah lokal (keputusan tim): keluarannya tidak dibagikan lewat repo.
Kode keluar 1 jika checksum tidak cocok, keluaran gagal validasi, atau terjadi error. Semua
keluaran (JSONL tiap sumber + DATA-02-stats.json) disiapkan sebagai berkas sementara dan
divalidasi; berkas lama baru diganti setelah semuanya lolos (lihat atomic.py). Jika satu
gagal, tidak ada berkas yang berubah.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402
import audit_sources as a  # noqa: E402

OUT_DIR = a.DATA_DIR / "processed"
STATS_PATH = a.DATA_DIR / "audit" / "DATA-02-stats.json"

NPC_KEY = "npc_dialogue_v2"
NPC_FILE = "npc_dialogue.jsonl"


def provenance(source_key: str, file: str, row_index: int, raw, transforms: list[str]) -> dict:
    src = a.SOURCES[source_key]
    return {"repo": src["repo_id"], "revision": src["revision"], "file": file,
            "row_index": row_index, "content_sha256": a.text_hash(raw), "transforms": transforms}


def record(source: str, conv_id: str, split: str, messages: list[dict], prov: dict) -> dict:
    # Satu baris per percakapan, sehingga example_id = conversation_id pada tahap ini.
    return {"example_id": conv_id, "source": source, "conversation_id": conv_id,
            "split": split, "messages": messages, "provenance": prov}


# ---------- NPC-Dialogue v2 ----------

def normalize_npc_row(row_index: int, raw: dict):
    """Kembalikan (record, None) atau (None, alasan_dibuang)."""
    msgs = raw.get("messages") or []
    if not msgs or msgs[0].get("role") != "user" or not msgs[0].get("content", "").startswith(a.PERSONA_PREFIX):
        return None, "first_message_not_persona"
    transforms = ["first_user_to_system"]
    rest = [{"role": m["role"], "content": m["content"]} for m in msgs[1:]]
    empty = next((i for i, m in enumerate(rest) if not m["content"].strip()), None)
    if empty is not None:
        # Balasan NPC setelah pesan pemain kosong menanggapi ucapan yang tidak ada:
        # potong sebelum pesan kosong pertama, lalu pastikan diakhiri assistant.
        rest = rest[:empty]
        transforms.append("truncated_before_empty_message")
    while rest and rest[-1]["role"] != "assistant":
        rest.pop()
    if not rest:
        return None, "no_assistant_after_truncation"
    conv_id = f"npc_v2:{row_index:05d}"
    messages = [{"role": "system", "content": msgs[0]["content"]}] + rest
    return record("npc_v2", conv_id, "unassigned", messages,
                  provenance(NPC_KEY, NPC_FILE, row_index, raw, transforms)), None


def normalize_npc(raw_rows: list[dict]) -> tuple[list[dict], dict]:
    records, dropped, truncated = [], collections.Counter(), []
    for i, raw in enumerate(raw_rows):
        rec, reason = normalize_npc_row(i, raw)
        if reason:
            dropped[reason] += 1
            continue
        if "truncated_before_empty_message" in rec["provenance"]["transforms"]:
            truncated.append({"row_index": i, "messages_before": len(raw["messages"]),
                              "messages_after": len(rec["messages"])})
        records.append(rec)
    return records, {"rows_in": len(raw_rows), "rows_out": len(records),
                     "dropped": dict(sorted(dropped.items())), "truncated": truncated}


# ---------- LIGHT ----------

LIGHT_KEY = "light_dap_exp"
LIGHT_FILES = {split: f for f, split in a.SOURCES[LIGHT_KEY]["files"].items()}
PARLAI_TAG = a.EMOTE_PATTERNS["parlai_tag"]


def light_system(raw: dict) -> str:
    c, s = raw["characters"], raw["setting"]
    # Label, bukan kalimat "You are ...", agar tidak perlu menebak artikel untuk self_name.
    return (f"Character: {c['self_name'].strip()}.\n{c['self_persona'].strip()}\n"
            f"Setting: {s['name'].strip()}. {s['description'].strip()}\n"
            f"Talking to: {c['partner_name'].strip()}.")


def normalize_light_row(split: str, row_index: int, raw: dict):
    """Indeks genap (mulai 0) = self_name = assistant; ganjil = partner_name = user.

    Pemetaan diverifikasi heuristik DATA-01 dan cek manual 10 dialog (DATA-02).
    Aksi/emote inline (*...*, (...), [...]) dipertahankan; dialog bertag ParlAI dibuang utuh.
    """
    dialogue = raw.get("dialogue") or []
    if len(dialogue) < 2:
        return None, "fewer_than_2_utterances"
    if any(not isinstance(u, str) or not u.strip() for u in dialogue):
        return None, "empty_utterance"
    if any(PARLAI_TAG.search(u) for u in dialogue):
        return None, "parlai_tag"
    transforms = ["speaker_by_parity_even_self"]
    utts = [u.strip() for u in dialogue]
    if utts != list(dialogue):
        transforms.append("stripped_whitespace")
    turns = [{"role": "assistant" if j % 2 == 0 else "user", "content": u} for j, u in enumerate(utts)]
    if turns[-1]["role"] == "user":
        turns.pop()
        transforms.append("dropped_final_partner_turn")
    conv_id = f"light:{split}:{row_index:05d}"
    messages = [{"role": "system", "content": light_system(raw)}] + turns
    return record("light", conv_id, split, messages,
                  provenance(LIGHT_KEY, LIGHT_FILES[split], row_index, raw, transforms)), None


def normalize_light(rows_by_split: dict[str, list[dict]]) -> tuple[list[dict], dict]:
    records, stats = [], {"rows_in": {}, "rows_out": {}, "dropped": {}}
    for split in ("train", "valid", "test"):
        rows = rows_by_split.get(split, [])
        pairs = two_perspective_pairs(split, rows)
        stats.setdefault("two_perspective_pairs", []).extend(pairs)
        # Baris kedua pasangan = dialog pertama digeser satu ucapan: urutan keliru, duplikat perspektif.
        rotated = {p["row_indices"][1] for p in pairs if p["second_is_first_rotated_by_one"]}
        dropped = collections.Counter()
        out = 0
        for i, raw in enumerate(rows):
            if i in rotated:
                dropped["rotated_perspective_duplicate"] += 1
                continue
            rec, reason = normalize_light_row(split, i, raw)
            if reason:
                dropped[reason] += 1
            else:
                records.append(rec)
                out += 1
        stats["rows_in"][split], stats["rows_out"][split] = len(rows), out
        stats["dropped"][split] = dict(sorted(dropped.items()))
    stats["transforms"] = dict(sorted(collections.Counter(
        t for r in records for t in r["provenance"]["transforms"]).items()))
    return records, stats


def two_perspective_pairs(split: str, rows: list[dict]) -> list[dict]:
    """Dialog sama (multiset ucapan) dengan self/partner tertukar, seperti deteksi DATA-01.

    Jika baris kedua adalah baris pertama yang digeser satu ucapan, baris kedua dibuang
    di normalize_light (keputusan Dianne, DATA-02).
    """
    groups = collections.defaultdict(list)
    for i, r in enumerate(rows):
        if r.get("dialogue"):
            groups[a.text_hash(sorted(r["dialogue"]))].append(i)
    out = []
    for idx in groups.values():
        for i, j in zip(idx, idx[1:]):
            ci, cj = rows[i]["characters"], rows[j]["characters"]
            if (ci["self_name"], ci["partner_name"]) != (cj["partner_name"], cj["self_name"]):
                continue
            di, dj = list(rows[i]["dialogue"]), list(rows[j]["dialogue"])
            out.append({"split": split, "row_indices": [i, j],
                        "example_ids": [f"light:{split}:{i:05d}", f"light:{split}:{j:05d}"],
                        "second_is_first_rotated_by_one": dj == di[-1:] + di[:-1]})
    return out


# ---------- I/O ----------

def raw_path(source_key: str, file: str) -> Path:
    src = a.SOURCES[source_key]
    return a.RAW_DIR / src["repo_id"].replace("/", "__") / src["revision"] / file


def check_raw(source_key: str, files: list[str]) -> bool:
    inv = json.loads(a.INVENTORY_PATH.read_text(encoding="utf-8"))["sources"][source_key]["files"]
    ok = True
    for f in files:
        p = raw_path(source_key, f)
        match = p.exists() and a.sha256_file(p) == inv[f]["sha256"]
        print(f"checksum {'cocok' if match else 'TIDAK COCOK/HILANG'}: {f}")
        ok &= match
    return ok


def summarize(records: list[dict]) -> dict:
    lengths = collections.Counter(len(r["messages"]) for r in records)
    roles = collections.Counter(m["role"] for r in records for m in r["messages"])
    first = collections.Counter(r["messages"][1]["role"] for r in records)
    # Pesan non-system yang memuat kandidat aksi/emote, per role dan pola (dipertahankan apa adanya).
    emotes = collections.Counter()
    unbalanced = collections.Counter()
    for r in records:
        for m in r["messages"][1:]:
            for k in a.emote_hits(m["content"]):
                emotes[f"{m['role']}:{k}"] += 1
            t = m["content"]
            if t.count("[") != t.count("]") or t.count("(") != t.count(")") or t.count("*") % 2:
                unbalanced[m["role"]] += 1
    return {"messages_per_row": {str(k): v for k, v in sorted(lengths.items())},
            "role_counts": dict(sorted(roles.items())),
            "first_turn_after_system": dict(sorted(first.items())),
            "emote_messages": dict(sorted(emotes.items())),
            "unbalanced_emote_markers": dict(sorted(unbalanced.items())),
            "splits": dict(sorted(collections.Counter(r["split"] for r in records).items()))}


def run_npc() -> tuple[dict, list[dict]] | None:
    """Normalisasi tanpa menulis apa pun; penulisan diatur main() untuk semua sumber sekaligus."""
    if not check_raw(NPC_KEY, [NPC_FILE]):
        return None
    with open(raw_path(NPC_KEY, NPC_FILE), encoding="utf-8") as f:
        raw_rows = [json.loads(line) for line in f if line.strip()]
    records, stats = normalize_npc(raw_rows)
    stats.update(summarize(records))
    return stats, records


def run_light() -> tuple[dict, list[dict]] | None:
    import pyarrow.parquet as pq

    if not check_raw(LIGHT_KEY, list(LIGHT_FILES.values())):
        return None
    rows = {s: pq.read_table(raw_path(LIGHT_KEY, f)).to_pylist() for s, f in LIGHT_FILES.items()}
    records, stats = normalize_light(rows)
    stats.update(summarize(records))
    return stats, records


RUNNERS = {"npc_v2": run_npc, "light": run_light}
NOTHING_CHANGED = "tidak ada berkas yang diubah (JSONL dan DATA-02-stats.json tetap versi lama)"


def main(args: list[str]) -> int:
    """Semua atau tidak sama sekali (review akhir Darel, PR #3).

    Setiap JSONL dan statistik baru disiapkan sebagai berkas sementara dan divalidasi. Berkas lama
    baru diganti setelah semua sumber lolos; jika satu gagal, tidak ada berkas yang berubah.
    """
    targets = args or list(RUNNERS)
    if any(t not in RUNNERS for t in targets):
        print(f"sumber dikenal: {', '.join(RUNNERS)}")
        return 2
    staged: list[tuple[Path, Path]] = []
    failed: list[str] = []
    try:
        all_stats = json.loads(STATS_PATH.read_text(encoding="utf-8")) if STATS_PATH.exists() else {}
        for t in targets:
            result = RUNNERS[t]()
            if result is None:
                failed.append(f"{t} (checksum data mentah tidak cocok/hilang)")
                continue
            stats, records = result
            out = OUT_DIR / f"{t}.jsonl"
            tmp, sha, rejected = atomic.stage_jsonl(out, records)
            stats["output"] = {"path": f"data/processed/{t}.jsonl", "sha256": sha} if sha else None
            stats["validation_rejected"] = rejected
            print(json.dumps({t: stats}, ensure_ascii=False, indent=2))
            if tmp is None:
                failed.append(f"{t} ({rejected} baris ditolak validator atau keluaran kosong)")
                continue
            staged.append((tmp, out))
            all_stats[t] = stats
        if failed:
            atomic.discard(tmp for tmp, _ in staged)
            print(f"GAGAL: {'; '.join(failed)}. {NOTHING_CHANGED}")
            return 1
        staged.append((atomic.stage_text(STATS_PATH, atomic.dump_json(all_stats)), STATS_PATH))
        atomic.commit_all(staged)  # rollback sendiri jika gagal di tengah
    except Exception as e:  # noqa: BLE001 - pesan jelas, bukan traceback
        atomic.discard(tmp for tmp, _ in staged)
        print(f"GAGAL: {type(e).__name__}: {e}. {NOTHING_CHANGED}")
        return 1
    print("BERHASIL: diganti " + ", ".join(str(dst.name) for _, dst in staged))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
