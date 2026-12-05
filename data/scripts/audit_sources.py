"""DATA-01: audit dua sumber data (NPC-Dialogue v2 dan mirror LIGHT).

Mengunduh berkas pada revisi Hugging Face yang dikunci ke data/raw/ (diabaikan Git),
memverifikasi checksum terhadap metadata HF, lalu menulis inventaris deterministik
tanpa teks mentah ke data/audit/source_inventory.json. Sampel kecil ditulis ke
data/samples/ (diabaikan Git).

Jalankan dari root repo:
    data/.venv/Scripts/python -I data/scripts/audit_sources.py
Kode keluar 1 jika checksum tidak cocok.
"""
from __future__ import annotations

import collections
import difflib
import hashlib
import json
import random
import re
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = DATA_DIR / "raw"
SAMPLE_DIR = DATA_DIR / "samples"
INVENTORY_PATH = DATA_DIR / "audit" / "source_inventory.json"
SAMPLE_SEED = 20261205
SAMPLES_PER_SPLIT = 5

SOURCES = {
    "npc_dialogue_v2": {
        "repo_id": "chimbiwide/NPC-Dialogue_v2",
        "url": "https://huggingface.co/datasets/chimbiwide/NPC-Dialogue_v2",
        "revision": "098599c78366d56e15ba49db0b0484fc0931f302",
        "files": {"npc_dialogue.jsonl": "train", "Generated_info.jsonl": "info"},
    },
    "light_dap_exp": {
        "repo_id": "dap-exp/light_dialog",
        "url": "https://huggingface.co/datasets/dap-exp/light_dialog",
        "revision": "71a32a9923578c08c93821aaa645d5dbe87531eb",
        "files": {
            "data/train-00000-of-00001.parquet": "train",
            "data/valid-00000-of-00001.parquet": "valid",
            "data/test-00000-of-00001.parquet": "test",
        },
    },
}

VALID_ROLES = {"system", "user", "assistant"}
NPC_EXPECTED_LEN = 16
PERSONA_PREFIX = "Enter roleplay mode."

# Pola kandidat aksi/emote di teks LIGHT. Hitungan ini kandidat, bukan klasifikasi pasti.
EMOTE_PATTERNS = {
    "asterisk": re.compile(r"\*[^*\n]+\*"),
    "square_bracket": re.compile(r"\[[^\]\n]*\]"),
    "parenthesis": re.compile(r"\([^)\n]*\)"),
    "parlai_tag": re.compile(r"(^|\s)_(partner|self)_\w+"),
    "action_prefix": re.compile(r"^\s*(emote|act|action)\s*:", re.I),
}


# ---------- utilitas murni (diuji di data/tests/test_audit.py) ----------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(path: Path) -> str:
    """SHA-1 objek blob Git, sama dengan 'oid' berkas non-LFS di Hugging Face."""
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def text_hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def message_defects(messages) -> list[str]:
    """Cacat struktural untuk daftar pesan berformat {role, content}."""
    if not isinstance(messages, list):
        return ["not_a_list"]
    defects = []
    if len(messages) <= 1:
        defects.append("turns_0_1")
    roles = []
    for m in messages:
        if not isinstance(m, dict) or "role" not in m or "content" not in m:
            defects.append("malformed_message")
            continue
        roles.append(m["role"])
        if m["role"] not in VALID_ROLES:
            defects.append("bad_role")
        if not isinstance(m["content"], str) or not m["content"].strip():
            defects.append("empty_message")
    convo = [r for r in roles if r != "system"]
    if any(a == b for a, b in zip(convo, convo[1:])):
        defects.append("non_alternating")
    if convo and convo[-1] != "assistant":
        defects.append("no_final_assistant")
    if "assistant" not in roles:
        defects.append("no_assistant")
    return sorted(set(defects))


def utterance_defects(dialogue) -> list[str]:
    """Cacat struktural untuk daftar ucapan tanpa label (LIGHT)."""
    if dialogue is None or len(dialogue) <= 1:
        return ["turns_0_1"]
    defects = []
    if any(not isinstance(u, str) or not u.strip() for u in dialogue):
        defects.append("empty_message")
    if len(dialogue) % 2:
        defects.append("odd_length")
    return defects


def emote_hits(utterance: str) -> list[str]:
    return [k for k, p in EMOTE_PATTERNS.items() if p.search(utterance)]


def name_mention_parity(dialogue, self_name, partner_name) -> collections.Counter:
    """Heuristik pembicara: penyebutan nama lawan bicara di ucapan genap/ganjil.

    Indeks ucapan mulai dari 0 (dialogue[0] = genap, dialogue[1] = ganjil).

    Pembicara biasanya menyebut nama lawan, bukan namanya sendiri. Jika ucapan
    genap lebih sering menyebut partner_name, ucapan genap kemungkinan milik self_name.
    """
    c = collections.Counter()
    for i, u in enumerate(dialogue or []):
        low = u.lower()
        par = "even" if i % 2 == 0 else "odd"
        if partner_name and partner_name.lower() in low and (not self_name or self_name.lower() not in low):
            c[f"partner_named_{par}"] += 1
        if self_name and self_name.lower() in low and (not partner_name or partner_name.lower() not in low):
            c[f"self_named_{par}"] += 1
    return c


def npc_name(prompt: str) -> str | None:
    m = re.match(r"Enter roleplay mode\. You are (.+?)\. Background", prompt or "")
    return m.group(1) if m else None


def map_to_info(first_messages, system_prompts) -> dict:
    """Pasangkan pesan pertama tiap percakapan ke baris Generated_info (System Prompt).

    Cocok persis lebih dulu. Sisanya dicocokkan ke kandidat dengan nama karakter sama
    (atau semua baris bila nama tak terbaca) memakai difflib tanpa autojunk.
    """
    prompts = [p.strip() for p in system_prompts]
    exact_idx = {}
    for i, p in enumerate(prompts):
        exact_idx.setdefault(p, i)
    by_name = collections.defaultdict(list)
    for i, p in enumerate(prompts):
        by_name[npc_name(p)].append(i)
    used, ratios = collections.Counter(), []
    for f in first_messages:
        f = f.strip()
        if f in exact_idx:
            used[exact_idx[f]] += 1
            continue
        cands = by_name.get(npc_name(f)) or range(len(prompts))
        best, best_r = None, -1.0
        for i in cands:
            r = difflib.SequenceMatcher(None, prompts[i], f, autojunk=False).ratio()
            if r > best_r:
                best, best_r = i, r
        used[best] += 1
        ratios.append(round(best_r, 3))
    return {
        "conversations": len(first_messages),
        "exact_matches": len(first_messages) - len(ratios),
        "near_matches": len(ratios),
        "near_match_min_ratio": min(ratios) if ratios else None,
        "info_rows_matched_once": sum(1 for c in used.values() if c == 1),
        "info_rows_matched_more_than_once": sum(1 for c in used.values() if c > 1),
        "info_rows_unmatched": len(prompts) - len(used),
    }


def length_stats(values) -> dict:
    values = sorted(values)
    if not values:
        return {"n": 0}
    return {"n": len(values), "min": values[0], "median": values[len(values) // 2], "max": values[-1]}


# ---------- unduh dan verifikasi ----------

def fetch(source_key: str) -> dict:
    from huggingface_hub import HfApi, hf_hub_download

    src = SOURCES[source_key]
    api = HfApi()
    info = api.dataset_info(src["repo_id"], revision=src["revision"])
    card = info.card_data.to_dict() if info.card_data else {}
    paths = {p.path: p for p in api.get_paths_info(
        src["repo_id"], list(src["files"]), repo_type="dataset", revision=src["revision"], expand=True)}
    local_dir = RAW_DIR / src["repo_id"].replace("/", "__") / src["revision"]
    files, ok = {}, True
    for fname, split in src["files"].items():
        local = Path(hf_hub_download(src["repo_id"], fname, repo_type="dataset",
                                     revision=src["revision"], local_dir=local_dir))
        remote = paths[fname]
        entry = {"split": split, "size_bytes": local.stat().st_size, "sha256": sha256_file(local),
                 "git_blob_sha1": git_blob_sha1(local), "remote_blob_id": remote.blob_id,
                 "remote_size": remote.size}
        if remote.lfs:
            entry["remote_lfs_sha256"] = remote.lfs.sha256
            entry["checksum_match"] = entry["sha256"] == remote.lfs.sha256
        else:
            entry["checksum_match"] = entry["git_blob_sha1"] == remote.blob_id
        entry["checksum_match"] = entry["checksum_match"] and entry["size_bytes"] == remote.size
        ok &= entry["checksum_match"]
        files[fname] = entry
        files[fname]["_local"] = local
    return {
        "repo_id": src["repo_id"], "url": src["url"], "revision": src["revision"],
        "access": {"private": info.private, "gated": info.gated, "disabled": info.disabled},
        "card_license": card.get("license"),
        "license_tags": sorted(t for t in (info.tags or []) if t.startswith("license:")),
        "files": files, "checksums_ok": ok,
    }


# ---------- audit per sumber ----------

def audit_npc(meta: dict) -> dict:
    path = meta["files"]["npc_dialogue.jsonl"]["_local"]
    lines = path.read_text(encoding="utf-8").splitlines()
    rows, parse_errors, blank = [], 0, 0
    for line in lines:
        if not line.strip():
            blank += 1
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            parse_errors += 1
    defects = collections.Counter()
    defect_rows = collections.Counter()
    roles = collections.Counter()
    lengths, first_role, persona_prefix, system_present = [], collections.Counter(), 0, 0
    convo_hash, persona_hash, names = collections.Counter(), collections.Counter(), collections.Counter()
    top_keys = collections.Counter()
    for r in rows:
        top_keys[",".join(sorted(r))] += 1
        msgs = r.get("messages")
        ds = message_defects(msgs)
        for d in ds:
            defect_rows[d] += 1
        if not isinstance(msgs, list):
            continue
        lengths.append(len(msgs))
        if len(msgs) != NPC_EXPECTED_LEN:
            defect_rows["len_not_16"] += 1
        for m in msgs:
            if isinstance(m, dict):
                roles[m.get("role")] += 1
                if isinstance(m.get("content"), str) and not m["content"].strip():
                    defects["empty_message_count"] += 1
        if msgs:
            first_role[msgs[0].get("role")] += 1
            first = msgs[0].get("content", "")
            if first.startswith(PERSONA_PREFIX):
                persona_prefix += 1
            m = re.match(r"Enter roleplay mode\. You are (.+?)\.", first)
            if m:
                names[m.group(1)] += 1
            persona_hash[text_hash(first)] += 1
        if any(isinstance(m, dict) and m.get("role") == "system" for m in msgs):
            system_present += 1
        convo_hash[text_hash(msgs)] += 1

    # Kaitkan persona di pesan user pertama dengan Generated_info.jsonl (kolom System Prompt).
    info_rows = [json.loads(x) for x in meta["files"]["Generated_info.jsonl"]["_local"]
                 .read_text(encoding="utf-8").splitlines() if x.strip()]
    info_keys = collections.Counter(",".join(sorted(r)) for r in info_rows)
    sys_prompts = {r.get("System Prompt", "").strip() for r in info_rows}
    firsts = [r["messages"][0].get("content", "").strip() for r in rows
              if isinstance(r.get("messages"), list) and r["messages"]]
    first_eq_sys = sum(1 for f in firsts if f in sys_prompts)
    first_startswith_sys = sum(1 for f in firsts if any(p and f.startswith(p) for p in sys_prompts))
    mapping = map_to_info(firsts, [r.get("System Prompt", "") for r in info_rows])

    return {
        "file_lines": len(lines), "blank_lines": blank, "parse_errors": parse_errors,
        "rows_per_split": {"train": len(rows)},
        "card_claim_conversations": 1688,
        "schema": {"top_level_keys": dict(top_keys), "message_keys": ["role", "content"],
                   "role_counts": dict(sorted(roles.items(), key=lambda kv: str(kv[0])))},
        "messages_per_conversation": length_stats(lengths),
        "length_histogram": dict(sorted(collections.Counter(lengths).items())),
        "defect_rows": dict(sorted(defect_rows.items())),
        "empty_message_count": defects["empty_message_count"],
        "duplicates": {
            "exact_conversation_dup_rows": sum(c - 1 for c in convo_hash.values() if c > 1),
            "same_first_user_message_dup_rows": sum(c - 1 for c in persona_hash.values() if c > 1),
            "character_names_unique": len(names),
            "character_names_repeated": sum(1 for c in names.values() if c > 1),
            "rows_in_repeated_names": sum(c for c in names.values() if c > 1),
        },
        "persona_hypothesis": {
            "first_role_counts": dict(first_role),
            "first_user_starts_with_enter_roleplay": persona_prefix,
            "conversations_with_system_role": system_present,
            "first_user_equals_generated_info_system_prompt": first_eq_sys,
            "first_user_starts_with_generated_info_system_prompt": first_startswith_sys,
        },
        "generated_info": {"rows": len(info_rows), "keys": dict(info_keys), "mapping_to_conversations": mapping},
        "_rows": rows,
    }


def audit_light(meta: dict) -> dict:
    import pyarrow.parquet as pq

    out = {"rows_per_split": {}, "splits": {}, "_rows": {}}
    schema = None
    dlg_split = collections.defaultdict(set)
    persona_split = collections.defaultdict(set)
    setting_split = collections.defaultdict(set)
    for fname, f in meta["files"].items():
        split = f["split"]
        table = pq.read_table(f["_local"])
        schema = schema or [f"{fld.name}: {fld.type}" for fld in table.schema]
        rows = table.to_pylist()
        out["_rows"][split] = rows
        out["rows_per_split"][split] = len(rows)
        defects, emotes, emote_rows = collections.Counter(), collections.Counter(), 0
        parity = collections.Counter()
        lengths, utt_lens, dlg_hash = [], [], collections.Counter()
        tasks, nulls = collections.Counter(), collections.Counter()
        perspective = collections.defaultdict(set)
        for r in rows:
            tasks[r.get("task")] += 1
            for k in ("task", "setting", "characters", "dialogue"):
                if r.get(k) is None:
                    nulls[k] += 1
            ch = r.get("characters") or {}
            for k in ("self_name", "partner_name", "self_persona"):
                if not (ch.get(k) or "").strip():
                    nulls[f"characters.{k}_empty"] += 1
            st = r.get("setting") or {}
            for k in ("name", "description"):
                if not (st.get(k) or "").strip():
                    nulls[f"setting.{k}_empty"] += 1
            dlg = r.get("dialogue") or []
            for d in utterance_defects(dlg):
                defects[d] += 1
            lengths.append(len(dlg))
            row_has_emote = False
            for u in dlg:
                utt_lens.append(len(u))
                hits = emote_hits(u)
                emotes.update(hits)
                row_has_emote |= bool(hits)
            emote_rows += row_has_emote
            parity.update(name_mention_parity(dlg, ch.get("self_name"), ch.get("partner_name")))
            if dlg:
                h = text_hash(dlg)
                dlg_hash[h] += 1
                dlg_split[h].add(split)
                perspective[text_hash(sorted(dlg))].add((ch.get("self_name"), ch.get("partner_name")))
            if ch.get("self_persona"):
                persona_split[text_hash(ch["self_persona"])].add(split)
            if st.get("name"):
                setting_split[st["name"]].add(split)
        swapped = sum(1 for v in perspective.values() if len(v) > 1 and any((b, a) in v for a, b in v))
        out["splits"][split] = {
            "rows": len(rows), "task_values": dict(tasks), "null_or_empty_fields": dict(sorted(nulls.items())),
            "defect_rows": dict(sorted(defects.items())),
            "utterances_per_dialogue": length_stats(lengths),
            "length_histogram": dict(sorted(collections.Counter(lengths).items())),
            "utterance_chars": length_stats(utt_lens),
            "exact_dialogue_dup_rows": sum(c - 1 for c in dlg_hash.values() if c > 1),
            "same_dialogue_two_perspectives": swapped,
            "emote_candidate_utterances": dict(sorted(emotes.items())),
            "rows_with_emote_candidate": emote_rows,
            "name_mention_parity": dict(sorted(parity.items())),
        }

    def cross(index):
        c = collections.Counter()
        for splits in index.values():
            if len(splits) > 1:
                c["+".join(sorted(splits))] += 1
        return dict(sorted(c.items()))

    out["schema"] = schema
    out["cross_split_overlap"] = {
        "identical_dialogue": cross(dlg_split),
        "identical_self_persona": cross(persona_split),
        "same_setting_name": cross(setting_split),
    }
    return out


def write_samples(npc_rows, light_rows) -> None:
    rng = random.Random(SAMPLE_SEED)
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    picks = {"npc_dialogue_v2__train": npc_rows}
    picks.update({f"light_dap_exp__{s}": rows for s, rows in sorted(light_rows.items())})
    for name, rows in picks.items():
        idx = sorted(rng.sample(range(len(rows)), min(SAMPLES_PER_SPLIT, len(rows))))
        with open(SAMPLE_DIR / f"{name}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for i in idx:
                f.write(json.dumps({"row_index": i, "row": rows[i]}, ensure_ascii=False) + "\n")


def strip_private(obj):
    if isinstance(obj, dict):
        return {str(k): strip_private(v) for k, v in obj.items() if not str(k).startswith("_")}
    return obj


def main() -> int:
    metas = {k: fetch(k) for k in SOURCES}
    npc = audit_npc(metas["npc_dialogue_v2"])
    light = audit_light(metas["light_dap_exp"])
    write_samples(npc["_rows"], light["_rows"])
    inventory = {
        "task": "DATA-01",
        "sample_seed": SAMPLE_SEED,
        "samples_per_split": SAMPLES_PER_SPLIT,
        "sources": {
            "npc_dialogue_v2": {**strip_private(metas["npc_dialogue_v2"]), "audit": strip_private(npc)},
            "light_dap_exp": {**strip_private(metas["light_dap_exp"]), "audit": strip_private(light)},
        },
    }
    INVENTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY_PATH.write_text(json.dumps(inventory, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                              encoding="utf-8", newline="\n")
    ok = all(m["checksums_ok"] for m in metas.values())
    print(f"inventaris: {INVENTORY_PATH.relative_to(DATA_DIR.parent)}")
    print(f"checksum: {'COCOK' if ok else 'TIDAK COCOK'}")
    print(f"sha256 inventaris: {sha256_file(INVENTORY_PATH)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
