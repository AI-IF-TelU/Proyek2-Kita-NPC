"""DATA-09: split v2, audit kebocoran K1-K7, statistik wajib, porsi E3-v2, dan paket test v2.

Arahan data v2 bagian 6-7. Masukan (SHA dicek terhadap statistik tahap sebelumnya, berhenti bila beda):
  data/processed_v2/npc_v2.jsonl         = DATA-05-stats.json  npc_v2.output.sha256
  data/processed_v2/light_d06.jsonl      = DATA-06-stats.json  outputs.light_d06.sha256
  data/processed_v2/synthetic_d08.jsonl  = DATA-08-stats.json  output.sha256
  data/audit/DATA-06-peringkat.csv       = DATA-06-stats.json  outputs.ranking.sha256
  data/audit/DATA-03-manifest.json       anggota data-v1.0 dan SHA tokenizer
  data/splits/{npc_v2,light}_{valid,test}.jsonl  = data-v1.0.lock.json (conversation_id valid/test v1.0)
  evaluation/cases.jsonl + evaluation/qa05_dev_cards.json (= DATA-08-stats.json k7.references.devset.sha256)
  tokenizer Qwen cdbee75f... di data/raw/ (= manifest DATA-03)
Keluaran:
  data/splits_v2/{npc_v2,light}_{train,valid,test}.jsonl, synthetic_train.jsonl   (diabaikan Git)
  data/packages/v2/test_heldout_v2.jsonl  (test-pack/2, test_pack_v2.py)          (diabaikan Git)
  data/audit/DATA-09-manifest.json, DATA-09-stats.json, DATA-09-porsi.csv         (angka dan ID saja)

    data/.venv/Scripts/python -I data/scripts/split_v2.py

Aturan:
  - NPC: anggota data-v1.0 per split (train boleh berkurang, dicatat). LIGHT: train terseleksi DATA-06 (semua
    peringkat; potongan ditetapkan Darel di ML-06) + valid/test v1.0. Sintetis DATA-08: train saja.
  - Valid/test dirender ulang ke kartu varian 1 (isi field sama, transform `template_variant_fixed`).
  - K1-K6 (definisi split.CRITERIA, fitur dari kartu v2) dihitung ulang lengkap atas semua baris final, termasuk
    sintetis; K2 juga mencakup nama persona sintetis. Antarsplit harus 0, di dalam split dilaporkan. Tabrakan
    antarsplit yang melibatkan train diselesaikan dengan membuang baris sisi train (dicatat per cek); K1, tabrakan
    valid-test, atau pembuangan > 2% per sumber membuat proses berhenti.
  - K7 (keputusan Dianne, DATA-09): gerbang inti = entitas kartu evaluation/cases.jsonl dan field kartu dev set
    QA-05 (nama, peran, aturan, bigram kata isi), ditambah Jaccard bigram >= 0,5 kartu dan giliran. Baris train
    NPC/LIGHT yang kena dibuang (`k7_leak`); lebih dari 2% per sumber berarti berhenti (perlu keputusan
    Dianne). Hit di valid/test hanya dilaporkan (keanggotaan tetap, tidak dilatih). Entitas satu kata opsi B
    dev set (nama diri, kata benda inti) dilaporkan saja. Sintetis memakai K7 penuh DATA-08 dan harus 0.
  - Token dihitung dengan chat template + loss mask (token_mask.py); baris > 2.048 token membuat proses gagal.
  - Tabel porsi E3-v2 untuk setiap potongan peringkat k: penyebut NPC train v2 + LIGHT[:k] + sintetis, bilangan
    bulat untuk batas 30% (LIGHT, giliran dan token) dan 15% (sintetis, giliran).
Tanpa RNG, sehingga dua kali run byte-identik. Masukan buruk: `GAGAL: ...`, kode keluar 1, tidak ada berkas
yang diubah. Skrip ini tidak mengunci data; penguncian lewat lock_data_v2.py.
"""
from __future__ import annotations

import bisect
import collections
import csv
import io
import json
import sys
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402
import audit_sources as a  # noqa: E402
import card_v2  # noqa: E402
import normalize_v2 as n2  # noqa: E402
import split as s1  # noqa: E402
import synth_k7 as k7  # noqa: E402
import test_pack_v2 as tp  # noqa: E402
import token_mask as tm  # noqa: E402
import validate_v2  # noqa: E402

InputError = s1.InputError

TASK, VERSION = "DATA-09", "data-v2.0"
SPLITS = s1.SPLITS
SOURCES = ("npc_v2", "light", "synthetic")
FILES = [(src, sp) for src in ("npc_v2", "light") for sp in SPLITS] + [("synthetic", "train")]
GROUP_SOURCES = ("npc_v2", "synthetic")  # sumber dengan nama karakter untuk K2
VARIANT_FIXED = 1
LIGHT_CAP_PCT, SYNTH_CAP_PCT, MEDIAN_MIN, K7_DROP_GUARD_PCT = 30, 15, 25, 2
SINGLE_WORD_KEYS = ("proper_", "item_")  # entitas satu kata opsi B dev set (synth_k7.card_entities)

REPO_DIR = a.DATA_DIR.parent
PROC_DIR = n2.OUT_DIR
AUDIT_DIR = a.DATA_DIR / "audit"
V1_SPLITS_DIR = a.DATA_DIR / "splits"
OUT_DIR = a.DATA_DIR / "splits_v2"
PACK_PATH = tp.PACK_PATH
PACK_REL = "data/packages/v2/test_heldout_v2.jsonl"
DEVSET_PATH = REPO_DIR / "evaluation" / "qa05_dev_cards.json"
INPUT_FILES = {"npc_v2": "npc_v2.jsonl", "light": "light_d06.jsonl", "synthetic": "synthetic_d08.jsonl"}
OUT_NAMES = {"manifest": "DATA-09-manifest.json", "stats": "DATA-09-stats.json", "porsi": "DATA-09-porsi.csv"}

K7_GATE = ("inti: entitas kartu evaluation/cases.jsonl (nama, pemberi, peran, kebiasaan, barang, tempat) dan field "
           "kartu dev set QA-05 (nama, peran, aturan, bigram kata isi Knowledge/World), kecocokan persis batas token; "
           "ditambah Jaccard bigram >= 0,5 untuk setiap pasangan kartu dan giliran. Train NPC/LIGHT yang kena "
           "dibuang; valid/test dilaporkan. Sintetis: K7 penuh DATA-08 (termasuk entitas satu kata), harus 0.")


def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_DIR).as_posix()
    except ValueError:
        return path.name


# ---------- masukan ----------

def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise InputError(f"{rel(path)} tidak ada") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise InputError(f"{rel(path)} bukan JSON yang sah: {e}") from None


def dig(doc, *keys):
    for k in keys:
        doc = doc.get(k) if isinstance(doc, dict) else None
    return doc


def expected_shas(audit_dir: Path) -> dict:
    d5, d6, d8 = (load_json(audit_dir / f"DATA-0{n}-stats.json") for n in (5, 6, 8))
    want = {"npc_v2": dig(d5, "npc_v2", "output", "sha256"), "light": dig(d6, "outputs", "light_d06", "sha256"),
            "synthetic": dig(d8, "output", "sha256"), "ranking": dig(d6, "outputs", "ranking", "sha256"),
            "devset": dig(d8, "k7", "references", "devset", "sha256"),
            "raw_d08": dig(d8, "inputs", "raw", "sha256")}
    bad = sorted(k for k, v in want.items() if not isinstance(v, str))
    if bad:
        raise InputError(f"statistik DATA-05/06/08 tidak memuat SHA untuk {', '.join(bad)}")
    return want


def check_sha(path: Path, expected: str, what: str) -> str:
    if not path.is_file():
        raise InputError(f"{rel(path)} tidak ada ({what})")
    sha = a.sha256_file(path)
    if sha != expected:
        raise InputError(f"SHA-256 {rel(path)} = {sha[:12]}… tidak cocok dengan {what} ({expected[:12]}…)")
    return sha


def load_rows(proc_dir: Path, want: dict) -> tuple[dict[str, list[dict]], dict]:
    rows, info = {}, {}
    for src, name in INPUT_FILES.items():
        path = proc_dir / name
        sha = check_sha(path, want[src], f"statistik tahap sebelumnya untuk {src}")
        try:
            parsed = validate_v2.read_jsonl(path)
        except UnicodeDecodeError:
            raise InputError(f"{name} bukan UTF-8") from None
        if not parsed:
            raise InputError(f"{name} kosong")
        bad = validate_v2.validate_rows(parsed, validate_v2.GREETING_SOURCES_D06)
        if bad:
            first = "; ".join(f"baris {i}: {', '.join(e)}" for i, e in bad[:3])
            raise InputError(f"{name}: {len(bad)} baris ditolak validate_v2 ({first})")
        if any(r["source"] != src for r in parsed):
            raise InputError(f"{name}: ada baris dengan source selain {src}")
        rows[src] = parsed
        info[src] = {"path": rel(path), "sha256": sha, "rows": len(parsed)}
    return rows, info


def load_ranking(path: Path, expected: str) -> tuple[list[str], str]:
    sha = check_sha(path, expected, "DATA-06-stats.json outputs.ranking.sha256")
    with open(path, encoding="utf-8", newline="") as f:
        recs = list(csv.DictReader(f))
    try:
        ranked = sorted(recs, key=lambda x: int(x["rank"]))
        ids = [x["example_id"] for x in ranked]
        ranks = [int(x["rank"]) for x in ranked]
    except (KeyError, ValueError, TypeError) as e:
        raise InputError(f"{path.name} tidak sah ({type(e).__name__}: {e})") from None
    if ranks != list(range(1, len(ranks) + 1)) or len(set(ids)) != len(ids):
        raise InputError(f"{path.name}: rank harus 1..n tanpa ID ganda")
    return ids, sha


def load_members(manifest: dict) -> dict:
    try:
        ids = {src: {sp: list(manifest["ids"][src][sp]) for sp in SPLITS} for src in s1.SOURCES}
    except (KeyError, TypeError) as e:
        raise InputError(f"DATA-03-manifest.json tidak memuat ids per sumber/split ({e})") from None
    for src, per in ids.items():
        for sp, xs in per.items():
            if not xs or not all(isinstance(x, str) for x in xs):
                raise InputError(f"DATA-03-manifest.json: daftar ID {src}/{sp} kosong atau rusak")
    return ids


def load_v1_heldout(v1_dir: Path, lock: dict) -> dict[str, str]:
    """example_id -> conversation_id anggota valid/test data-v1.0, dari split v1 yang SHA-nya cocok dengan lock."""
    out = {}
    for src in s1.SOURCES:
        for sp in ("valid", "test"):
            path = v1_dir / f"{src}_{sp}.jsonl"
            expected = dig(lock, "artifacts", f"data/splits/{src}_{sp}.jsonl", "sha256")
            if not isinstance(expected, str):
                raise InputError(f"data-v1.0.lock.json tidak memuat SHA split {src}_{sp}")
            check_sha(path, expected, "data-v1.0.lock.json")
            for r in validate_v2.read_jsonl(path):
                if not isinstance(r, dict):
                    raise InputError(f"{path.name}: baris rusak")
                out[r["example_id"]] = r["conversation_id"]
    return out


# ---------- split ----------

def assign(rows: dict[str, list[dict]], members: dict, v1_conv: dict[str, str]) -> tuple[dict, dict]:
    """Baris per (sumber, split) dalam urutan masukan, beserta catatan baris yang berkurang."""
    out = {f: [] for f in FILES}
    notes = {}
    npc_split = {x: sp for sp, xs in members["npc_v2"].items() for x in xs}
    npc_ids = {r["example_id"] for r in rows["npc_v2"]}
    for sp in ("valid", "test"):
        lost = [x for x in members["npc_v2"][sp] if x not in npc_ids]
        if lost:
            raise InputError(f"{len(lost)} anggota NPC {sp} data-v1.0 tidak ada di masukan (mis. {lost[0]})")
    notes["npc_v2_train_v1_missing"] = [x for x in members["npc_v2"]["train"] if x not in npc_ids]
    notes["npc_v2_non_members"] = 0
    for r in rows["npc_v2"]:
        sp = npc_split.get(r["example_id"])
        if sp is None:
            notes["npc_v2_non_members"] += 1
        else:
            out[("npc_v2", sp)].append({**r, "split": sp})
    light_split = {x: sp for sp, xs in members["light"].items() for x in xs}
    for r in rows["light"]:
        if light_split.get(r["example_id"]) != r["split"]:
            raise InputError(f"{r['example_id']}: split LIGHT {r['split']} tidak sesuai anggota data-v1.0")
        out[("light", r["split"])].append(r)
    notes["light_train_v1_not_selected"] = len(members["light"]["train"]) - len(out[("light", "train")])
    for r in rows["synthetic"]:
        if r["split"] != "train":
            raise InputError(f"{r['example_id']}: baris sintetis harus split train")
        out[("synthetic", "train")].append(r)
    for src in s1.SOURCES:
        for sp in ("valid", "test"):
            got = out[(src, sp)]
            if {r["example_id"] for r in got} != set(members[src][sp]):
                raise InputError(f"anggota {src} {sp} berubah dari data-v1.0")
            moved = [r["example_id"] for r in got if v1_conv.get(r["example_id"]) != r["conversation_id"]]
            if moved:
                raise InputError(f"conversation_id {src} {sp} berbeda dari data-v1.0 (mis. {moved[0]})")
    return out, notes


def fix_variant(row: dict) -> dict:
    """Kartu valid/test ke varian 1; isi field dan giliran tidak berubah."""
    parsed = card_v2.parse_card(row["messages"][0]["content"])
    if parsed is None:
        raise InputError(f"{row['example_id']}: system bukan kartu v2")
    variant, fields = parsed
    if variant == VARIANT_FIXED:
        return row
    card = card_v2.render_card(fields, VARIANT_FIXED)
    if card_v2.parse_card(card) != (VARIANT_FIXED, fields):
        raise InputError(f"{row['example_id']}: render ulang varian 1 mengubah isi kartu")
    msgs = [{**row["messages"][0], "content": card}] + [dict(m) for m in row["messages"][1:]]
    prov = {**row["provenance"], "template_variant": VARIANT_FIXED,
            "transforms": n2._dedup(row["provenance"]["transforms"] + ["template_variant_fixed"])}
    return {**row, "messages": msgs, "provenance": prov}


# ---------- K7 ----------

def k7_sets(refs: dict) -> tuple[frozenset, frozenset]:
    """(inti, satu kata opsi B dev set) dari kunci entitas synth_k7.card_entities."""
    core, single = set(), set()
    for c in refs["cards"]:
        for key, e in c["entities"].items():
            if e:
                (single if key.startswith(SINGLE_WORD_KEYS) else core).add(e)
    return frozenset(core), frozenset(single - core)


def k7_scan(rows: list[dict], refs: dict, core: frozenset, single: frozenset) -> list[dict]:
    """Per baris: entitas inti, entitas satu kata, jumlah pasangan Jaccard kartu dan giliran (setiap pasangan)."""
    res = [{"core": set(), "single": set(), "card_pairs": 0, "turn_pairs": 0} for _ in rows]
    for x, r in zip(res, rows):
        for m in r["messages"]:
            x["core"].update(k7.k7_hits(m["content"], core))
            x["single"].update(k7.k7_hits(m["content"], single))
    for i, _, _ in k7.k7_jaccard([r["messages"][0]["content"] for r in rows], [c["system"] for c in refs["cards"]]):
        res[i]["card_pairs"] += 1
    owner, turns = [], []
    for i, r in enumerate(rows):
        for m in r["messages"][1:]:
            owner.append(i)
            turns.append(m["content"])
    for t, _, _ in k7.k7_jaccard(turns, refs["turns"]):
        res[owner[t]]["turn_pairs"] += 1
    return res


def k7_hit(x: dict, source: str) -> bool:
    return bool(x["core"] or x["card_pairs"] or x["turn_pairs"] or (source == "synthetic" and x["single"]))


def k7_entry(r: dict, x: dict) -> dict:
    return {"example_id": r["example_id"], "split": r["split"], "entities": sorted(x["core"]),
            "card_pairs": x["card_pairs"], "turn_pairs": x["turn_pairs"]}


def apply_k7(final: dict, refs: dict) -> tuple[dict, dict]:
    core, single = k7_sets(refs)
    flat = [r for f in FILES for r in final[f]]
    scan = k7_scan(flat, refs, core, single)
    by_id = dict(zip((r["example_id"] for r in flat), scan))
    drop, heldout, single_rows = [], [], collections.defaultdict(collections.Counter)
    for r, x in zip(flat, scan):
        src, sp = r["source"], r["split"]
        if src != "synthetic" and x["single"]:
            single_rows[src][sp] += 1
        if not k7_hit(x, src):
            continue
        if src == "synthetic":
            raise InputError(f"K7 sintetis tidak 0 ({r['example_id']}); jalankan ulang synth_filter.py --devset")
        (drop if sp == "train" else heldout).append(k7_entry(r, x))
    for src in ("npc_v2", "light"):
        n = sum(1 for d in drop if d["example_id"].startswith(f"{src}:"))
        if 100 * n > K7_DROP_GUARD_PCT * len(final[(src, "train")]):
            raise InputError(f"K7 akan membuang {n} dari {len(final[(src, 'train')])} train {src} "
                             f"(> {K7_DROP_GUARD_PCT}%); perlu keputusan Dianne, tidak ada yang dibuang")
    dropped = {d["example_id"] for d in drop}
    final = {f: [r for r in rs if r["example_id"] not in dropped] for f, rs in final.items()}
    report = {"method": K7_GATE, "references": refs["sources"], "jaccard_min": k7.JACCARD_MIN,
              "entities_core": len(core), "entities_single_word_reported": len(single),
              "reference_cards": len(refs["cards"]), "reference_turns": len(refs["turns"]),
              "train_dropped": drop, "heldout_hits_reported": heldout,
              "single_word_hit_rows_reported": {src: {sp: single_rows[src][sp] for sp in SPLITS}
                                                for src in ("npc_v2", "light")},
              "train_output_hits": sum(1 for f in FILES if f[1] == "train" for r in final[f]
                                       if k7_hit(by_id[r["example_id"]], r["source"]))}
    if report["train_output_hits"]:
        raise InputError("audit K7 train keluaran tidak 0")
    return final, report


# ---------- K1-K6 ----------

def features_v2(row: dict) -> dict:
    _, f = card_v2.parse_card(row["messages"][0]["content"])
    name = f["who"].partition(", ")[0]
    ptoks = s1.norm_tokens(" ".join([f.get("persona", ""), *f.get("rules", [])]))
    turns = [m["content"] for m in row["messages"][1:]]
    dtoks = s1.norm_tokens("\n".join(turns))
    utts = {" ".join(s1.norm_tokens(t)) for t in turns}
    return {"name": name, "setting": " ".join(s1.norm_tokens(f.get("world", ""))),
            "persona_key": " ".join(ptoks), "persona_sh": s1.shingles(ptoks, s1.PERSONA_NGRAM),
            "dialog_key": " ".join(dtoks), "dialog_sh": s1.shingles(dtoks, s1.DIALOG_NGRAM),
            "utterances": {u for u in utts if len(u) >= s1.UTTERANCE_MIN_CHARS},
            "group_key": s1.npc_group_key(name) if row["source"] in GROUP_SOURCES else None}


def content_key(row: dict) -> str:
    """K1: content_sha256 per baris; sintetis memakai SHA raw + row_index (satu SHA untuk semua baris raw)."""
    p = row["provenance"]
    return f"{p['content_sha256']}:{p['row_index']}" if row["source"] == "synthetic" else p["content_sha256"]


def audit_v2(rows: list[dict]) -> dict:
    """K1-K6 split.CRITERIA atas baris final (semua sumber). Semua *_cross_split dan K1 harus 0.

    Untuk setiap tabrakan antarsplit dicatat baris sisi train (`train_side`, dapat dibuang karena train boleh
    berkurang) dan apakah tabrakan juga melibatkan valid dan test sekaligus (`heldout_conflict`, tidak dapat
    diselesaikan tanpa mengubah anggota v1.0)."""
    feats = [features_v2(r) for r in rows]
    sp = [r["split"] for r in rows]
    out, train_side, heldout_conflict = {}, collections.defaultdict(set), set()

    def collide(check: str, idx) -> None:
        splits = {sp[i] for i in idx}
        if len(splits) > 1:
            train_side[check].update(rows[i]["example_id"] for i in idx if sp[i] == "train")
            if {"valid", "test"} <= splits:
                heldout_conflict.add(check)

    for field in ("example_id", "conversation_id"):
        vals = collections.Counter(r[field] for r in rows)
        out[f"K1_duplicate_{field}"] = sum(1 for c in vals.values() if c > 1)
    out["K1_duplicate_content_key"] = sum(1 for c in collections.Counter(map(content_key, rows)).values() if c > 1)
    groups = collections.defaultdict(list)
    for i, f in enumerate(feats):
        if f["group_key"]:
            groups[f["group_key"]].append(i)
    out["K2_character_groups_cross_split"] = sum(1 for g in groups.values() if len({sp[i] for i in g}) > 1)
    for g in groups.values():
        collide("K2", g)
    by_persona = collections.defaultdict(list)
    for i, f in enumerate(feats):
        if f["persona_key"]:
            by_persona[f["persona_key"]].append(i)
    out["K3_persona_exact_cross_split"] = sum(1 for g in by_persona.values() if len({sp[i] for i in g}) > 1)
    for g in by_persona.values():
        collide("K3", g)
    keys = sorted(by_persona)
    near = s1.exhaustive_pairs([feats[by_persona[k][0]]["persona_sh"] for k in keys], s1.PERSONA_JACCARD)
    pcross = 0
    for i, j, _ in near:
        g = by_persona[keys[i]] + by_persona[keys[j]]
        pcross += len({sp[x] for x in g}) > 1
        collide("K4", g)
    out["K4_persona_near_pairs_cross_split"] = pcross
    out["K4_persona_near_pairs_within_split"] = len(near) - pcross
    dpairs = {(i, j): jac for i, j, jac in s1.exhaustive_pairs([f["dialog_sh"] for f in feats], s1.DIALOG_JACCARD)}
    for grp in s1.exact_groups([f["dialog_key"] for f in feats]):
        dpairs.update({(x, y): 1.0 for x in grp for y in grp if x < y})
    cross = [(i, j) for i, j in dpairs if sp[i] != sp[j]]
    for i, j in cross:
        collide("K5", (i, j))
    out["K5_dialog_near_pairs_cross_split"] = len(cross)
    out["K5_dialog_near_pairs_within_split"] = len(dpairs) - len(cross)
    out["K5_dialog_near_pairs_cross_source"] = sum(1 for i, j in dpairs if rows[i]["source"] != rows[j]["source"])
    by_utt = collections.defaultdict(list)
    for i, f in enumerate(feats):
        for u in f["utterances"]:
            by_utt[u].append(i)
    out["K6_shared_utterances_cross_split"] = sum(1 for g in by_utt.values() if len({sp[i] for i in g}) > 1)
    for g in by_utt.values():
        collide("K6", g)
    within = sorted([rows[i]["example_id"], rows[j]["example_id"], round(jac, 3)]
                    for (i, j), jac in dpairs.items() if sp[i] == sp[j])
    report = {"K5_dialog_near_pairs_within_split_ids": within}
    for label, field in (("setting", "setting"), ("character_name", "name")):
        per = {s: {f[field] for f, r in zip(feats, rows) if r["source"] == "light" and r["split"] == s}
               for s in SPLITS}
        report[f"light_{label}_shared"] = {f"{x}-{y}": len(per[x] & per[y])
                                           for x, y in (("train", "valid"), ("train", "test"), ("valid", "test"))}
    failed = sorted(k for k, v in out.items() if (k.endswith("cross_split") or k.startswith("K1_")) and v)
    return {"method": "lengkap: Jaccard semua shingle untuk setiap pasangan (split.exhaustive_pairs)",
            "criteria": {**{k: v for k, v in s1.CRITERIA.items() if k.startswith("K")},
                         "K1_ids": "example_id, conversation_id, dan content_sha256 unik (sintetis: SHA raw + "
                                   "row_index) di semua split dan sumber.",
                         "K2_npc_character": "Kunci kelompok = split.npc_group_key(nama dari `who` kartu v2) untuk "
                                             "npc_v2 dan synthetic. Satu kelompok hanya di satu split.",
                         "K3_K4_persona": "Persona = Persona + Rules kartu v2; persona kosong tidak dibandingkan."},
            "checks": out, "failed": failed, "reported_only": report,
            "train_side": {k: sorted(v) for k, v in sorted(train_side.items())},
            "heldout_conflict": sorted(heldout_conflict)}


def resolve_cross_split(final: dict) -> tuple[dict, dict, list[dict]]:
    """Audit K1-K6; tabrakan antarsplit diselesaikan dengan membuang baris sisi train (train boleh berkurang,
    keanggotaan valid/test tetap; aturan DATA-03: split diubah hanya bila ada tabrakan antarsplit). Berhenti bila
    K1 gagal, tabrakan melibatkan valid dan test, atau pembuangan melebihi batas pengaman per sumber."""
    dropped, before = [], {src: len(final[(src, "train")]) for src in SOURCES}
    for _ in range(3):
        audit = audit_v2([r for f in FILES for r in final[f]])
        if not audit["failed"]:
            return final, audit, dropped
        k1 = [k for k in audit["failed"] if k.startswith("K1_")]
        if k1 or audit["heldout_conflict"]:
            raise InputError(f"audit K1-K6 antarsplit tidak 0 dan tidak dapat diselesaikan di train: "
                             f"{', '.join(k1 + audit['heldout_conflict'])}")
        ids = {x: sorted(k for k, v in audit["train_side"].items() if x in v)
               for v in audit["train_side"].values() for x in v}
        every = set(ids) | {d["example_id"] for d in dropped}
        for src in SOURCES:
            n = sum(1 for x in every if x.startswith(f"{src}:"))
            if 100 * n > K7_DROP_GUARD_PCT * before[src]:
                raise InputError(f"audit K1-K6 akan membuang {n} dari {before[src]} train {src} "
                                 f"(> {K7_DROP_GUARD_PCT}%); perlu keputusan Dianne, tidak ada yang dibuang")
        dropped += [{"example_id": x, "checks": ids[x]} for x in sorted(ids)]
        final = {f: [r for r in rs if r["example_id"] not in ids] for f, rs in final.items()}
    raise InputError("audit K1-K6 antarsplit tetap tidak 0 setelah pembuangan train")


# ---------- token dan statistik ----------

def target_words(row: dict) -> list[int]:
    return [n2.words(m["content"]) for m in row["messages"] if validate_v2.is_target(m)]


def split_stats(rows: list[dict], tok: dict) -> dict:
    words, a_turns, lf, greet = [], 0, 0, 0
    for r in rows:
        seen_user = False
        for m in r["messages"]:
            if m["role"] == "user":
                seen_user = True
            elif m["role"] == "assistant":
                a_turns += 1
                if validate_v2.is_target(m):
                    words.append(n2.words(m["content"]))
                else:
                    lf += 1
                    greet += not seen_user
    t = [tok[r["example_id"]] for r in rows]
    transforms = collections.Counter(x for r in rows for x in r["provenance"]["transforms"])
    return {"rows": len(rows), "assistant_turns": a_turns, "loss_true_turns": len(words), "loss_false_turns": lf,
            "loss_false_greeting_turns": greet,
            "loss_false_rows_by_reason": {k[len("loss_false_"):]: v for k, v in sorted(transforms.items())
                                          if k.startswith("loss_false_")},
            "loss_kept_heldout_rows": transforms["loss_kept_heldout"],
            "target_words": n2.pdist(words),
            "target_words_histogram": word_histogram(words),
            "target_tokens": sum(x["n_target"] for x in t),
            "target_tokens_per_row": n2.pdist([x["n_target"] for x in t]),
            "boundary_tokens": sum(x["boundary"] for x in t),
            "conversation_tokens": n2.pdist([x["n_tokens"] for x in t]),
            "template_variant": {str(v): sum(r["provenance"]["template_variant"] == v for r in rows)
                                 for v in card_v2.VARIANTS},
            "rows_template_variant_fixed": transforms["template_variant_fixed"],
            "rows_summarized": transforms["summarized"],
            "rows_synthetic": sum(r["source"] == "synthetic" for r in rows)}


WORD_BINS = (1, 6, 11, 16, 21, 26, 31, 41, 51, 61, 81, 101, 151)


def word_histogram(values: list[int]) -> list[list]:
    """[[rentang, jumlah], ...] giliran target per rentang kata, berurutan (untuk grafik DATA-09; angka saja).
    Daftar, bukan dict, karena dump_json mengurutkan kunci dict."""
    labels = [f"{lo}-{hi - 1}" for lo, hi in zip(WORD_BINS, WORD_BINS[1:])] + [f"{WORD_BINS[-1]}+"]
    counts = [0] * len(labels)
    for v in values:
        counts[max(0, bisect.bisect_right(WORD_BINS, v) - 1)] += 1
    return [[lab, c] for lab, c in zip(labels, counts)]


def median_sorted(v: list[int]) -> float | int:
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def ratio(x: int, total: int) -> str:
    return f"{x / total:.6f}" if total else "0.000000"


def portion_table(ranking: list[str], final: dict, tok: dict) -> tuple[list[dict], dict]:
    """Porsi E3-v2 untuk setiap potongan k (0..n) peringkat DATA-06. Baris LIGHT yang dibuang K7 dilewati."""
    light = {r["example_id"]: r for r in final[("light", "train")]}
    npc, syn = final[("npc_v2", "train")], final[("synthetic", "train")]
    base_turns = {src: sum(len(target_words(r)) for r in rs) for src, rs in (("npc_v2", npc), ("synthetic", syn))}
    base_tok = {src: sum(tok[r["example_id"]]["n_target"] for r in rs) for src, rs in (("npc_v2", npc),
                                                                                     ("synthetic", syn))}
    words = sorted(w for r in npc + syn for w in target_words(r))
    missing = sorted(set(light) - set(ranking))
    if missing:
        raise InputError(f"{len(missing)} train LIGHT tidak ada di peringkat DATA-06 (mis. {missing[0]})")
    S, St = base_turns["synthetic"], base_tok["synthetic"]
    table, L, Lt, n_rows = [], 0, 0, 0
    for k in range(len(ranking) + 1):
        eid = ranking[k - 1] if k else ""
        if k and eid in light:
            r = light[eid]
            n_rows += 1
            for w in target_words(r):
                bisect.insort(words, w)
            L += len(target_words(r))
            Lt += tok[eid]["n_target"]
        T = base_turns["npc_v2"] + L + S
        Tt = base_tok["npc_v2"] + Lt + St
        med = median_sorted(words)
        ok = (100 * L <= LIGHT_CAP_PCT * T and 100 * Lt <= LIGHT_CAP_PCT * Tt and 100 * S <= SYNTH_CAP_PCT * T
              and med >= MEDIAN_MIN)
        table.append({"k": k, "example_id": eid, "light_rows": n_rows, "cum_light_turns": L,
                      "cum_light_target_tokens": Lt, "light_share_turns": ratio(L, T),
                      "light_share_target_tokens": ratio(Lt, Tt), "synthetic_share_turns": ratio(S, T),
                      "synthetic_share_target_tokens": ratio(St, Tt), "combined_target_words_median": med,
                      "within_caps": int(ok)})
    oks = [x["k"] for x in table if x["within_caps"]]
    k_max = max(oks) if oks else None
    summary = {"npc_v2_train": {"loss_true_turns": base_turns["npc_v2"], "target_tokens": base_tok["npc_v2"]},
               "synthetic_train": {"loss_true_turns": S, "target_tokens": St},
               "caps": {"light_pct_turns_and_tokens": LIGHT_CAP_PCT, "synthetic_pct_turns": SYNTH_CAP_PCT,
                        "combined_median_words_min": MEDIAN_MIN},
               "k_max_within_caps": k_max, "within_caps_contiguous_from_0": oks == list(range(len(oks))),
               "at_k_max": table[k_max] if k_max is not None else None, "at_k_all": table[-1],
               "note": ("Informasi untuk ML-06: potongan final ditetapkan Darel. Porsi token dihitung dengan chat "
                        "template dan loss mask (token_mask.py), bukan estimasi.")}
    return table, summary


PORSI_COLUMNS = ("k", "example_id", "light_rows", "cum_light_turns", "cum_light_target_tokens", "light_share_turns",
                 "light_share_target_tokens", "synthetic_share_turns", "synthetic_share_target_tokens",
                 "combined_target_words_median", "within_caps")


def porsi_csv(table: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(PORSI_COLUMNS)
    for x in table:
        w.writerow([x[c] for c in PORSI_COLUMNS])
    return buf.getvalue()


def pack_stats(pack: list[dict], originals: dict, encode_batch) -> dict:
    convs = [[{**m, "loss": False} if m["role"] == "assistant" else m for m in p["messages"]]
             + [{"role": "assistant", "content": p["reference"]}] for p in pack]
    counts = tm.encode_counts(convs, encode_batch)
    out = {}
    for src in tp.SOURCES:
        idx = [i for i, p in enumerate(pack) if p["source"] == src]
        out[src] = {"rows": len(idx), "target_turns": len(idx),
                    "target_tokens": sum(counts[i]["n_target"] for i in idx),
                    "reference_words": n2.pdist([n2.words(pack[i]["reference"]) for i in idx]),
                    "opening_only": sum(pack[i]["opening_only"] for i in idx),
                    "cut_before_last_assistant": sum(
                        pack[i]["reference_index"] != len(originals[pack[i]["test_id"]]["messages"]) - 1
                        for i in idx)}
    return out


# ---------- utama ----------

def default_encoder(sha: str):
    try:
        return tm.load_encoder(sha)
    except tm.TokenError as e:
        raise InputError(str(e)) from None


def build(proc_dir: Path, audit_dir: Path, v1_dir: Path, cases: Path, devset: Path,
          encoder: Callable) -> dict:
    want = expected_shas(audit_dir)
    rows, in_info = load_rows(proc_dir, want)
    ranking, rank_sha = load_ranking(audit_dir / "DATA-06-peringkat.csv", want["ranking"])
    manifest3 = load_json(audit_dir / "DATA-03-manifest.json")
    members = load_members(manifest3)
    v1_lock = load_json(audit_dir / "data-v1.0.lock.json")
    v1_conv = load_v1_heldout(v1_dir, v1_lock)
    check_sha(devset, want["devset"], "DATA-08-stats.json k7.references.devset.sha256")
    try:
        refs = k7.load_refs(cases, devset)
    except (OSError, k7.K7Error) as e:
        raise InputError(f"referensi K7: {e}") from None
    tok_sha = dig(manifest3, "tokenizer", "tokenizer_json_sha256")
    if not isinstance(tok_sha, str):
        raise InputError("DATA-03-manifest.json tidak memuat tokenizer.tokenizer_json_sha256")

    final, notes = assign(rows, members, v1_conv)
    for f in FILES:
        if f[1] != "train":
            final[f] = [fix_variant(r) for r in final[f]]
    final, k7_report = apply_k7(final, refs)
    final, audit, cross_dropped = resolve_cross_split(final)
    flat = [r for f in FILES for r in final[f]]

    encode_batch, tok_info = encoder(tok_sha)
    counts = tm.encode_counts([r["messages"] for r in flat], encode_batch)
    tok = {r["example_id"]: c for r, c in zip(flat, counts)}
    over = [r["example_id"] for r in flat if tok[r["example_id"]]["n_tokens"] > tm.MAX_SEQ_LEN]
    if over:
        raise InputError(f"{len(over)} percakapan melebihi {tm.MAX_SEQ_LEN} token (mis. {over[:3]})")

    table, porsi = portion_table(ranking, final, tok)
    test_rows = final[("npc_v2", "test")] + final[("light", "test")]
    originals = {r["example_id"]: r for r in test_rows}
    pack = tp.build_rows(test_rows)
    pack_errs = tp.pack_errors(pack, originals, {src: len(members[src]["test"]) for src in tp.SOURCES})
    if pack_errs:
        raise InputError(f"paket test v2 tidak lolos: {'; '.join(pack_errs[:3])}")
    e1_med = n2.pdist([w for r in final[("npc_v2", "train")] for w in target_words(r)])["median"]
    audit["train_dropped"] = cross_dropped
    return {"final": final, "notes": notes, "k7": k7_report, "audit": audit, "tok": tok, "tok_info": tok_info,
            "table": table, "porsi": porsi, "pack": pack, "pack_stats": pack_stats(pack, originals, encode_batch),
            "e1_median": e1_med, "in_info": in_info, "want": want, "rank_sha": rank_sha, "members": members,
            "refs_sources": refs["sources"]}


def gates(res: dict) -> dict:
    """Gerbang penerimaan arahan. Nilai True tetap berarti build() sudah berhenti (exit 1) bila gerbang itu gagal;
    lock_data_v2.py memeriksa ulang semuanya dari berkas."""
    return {"validate_v2_all_rows": True, "heldout_members_equal_v1": True,
            "K1_K6_cross_split_zero": not res["audit"]["failed"],
            "K7_train_zero": res["k7"]["train_output_hits"] == 0,
            "no_row_over_max_seq_len": True,
            "e1_median_target_words_ge_25": res["e1_median"] >= MEDIAN_MIN,
            "e3v2_some_cut_within_caps": res["porsi"]["k_max_within_caps"] is not None,
            "test_pack_v2_valid": True}


def documents(res: dict, out_shas: dict, pack_sha: str, porsi_sha: str) -> tuple:
    """Manifest dan statistik. Jalur ditulis dalam tata letak repo baku agar run di direktori sementara
    (uji byte-identik lock_data_v2.py) menghasilkan dokumen yang sama."""
    final = res["final"]
    by_sp = {f"{src}_{sp}": split_stats(final[(src, sp)], res["tok"]) for src, sp in FILES}
    by_src_sp = {src: {sp: by_sp[f"{src}_{sp}"] for sp in SPLITS if f"{src}_{sp}" in by_sp} for src in SOURCES}
    outputs = {f"{src}_{sp}": {"path": f"data/splits_v2/{src}_{sp}.jsonl", "sha256": out_shas[(src, sp)],
                               "rows": len(final[(src, sp)])} for src, sp in FILES}
    pack = res["pack"]
    heldout = {"count": len(pack), "by_source": {s: sum(p["source"] == s for p in pack) for s in tp.SOURCES},
               "sha256": pack_sha, "path": PACK_REL, "schema": tp.SCHEMA_VERSION,
               "ids_by_source": {s: [p["test_id"] for p in pack if p["source"] == s] for s in tp.SOURCES}}
    packages = {"e1": [f"npc_v2_{sp}" for sp in ("train", "valid")],
                "e3v2": [f"{src}_{sp}" for src in ("npc_v2", "light") for sp in ("train", "valid")]
                + ["synthetic_train", "data/audit/DATA-06-peringkat.csv", "data/audit/DATA-09-porsi.csv"],
                "yasser": ["npc_v2_test", "light_test", heldout["path"], "data/audit/DATA-09-manifest.json"],
                "debby": ["data/audit/DATA-05-kartu-contoh.json", "data/scripts/card_v2.py",
                          "data/scripts/validate_v2.py --card"]}
    manifest = {
        "task": TASK, "version": VERSION, "status": "belum dikunci (lock_data_v2.py)",
        "script": "data/scripts/split_v2.py", "rng": "tanpa RNG: urutan example_id masukan dan peringkat DATA-06",
        "inputs": {**res["in_info"], "ranking": {"path": "data/audit/DATA-06-peringkat.csv", "sha256": res["rank_sha"]},
                   "devset": res["refs_sources"].get("devset"), "raw_d08_sha256": res["want"]["raw_d08"],
                   "members": "data/audit/DATA-03-manifest.json ids (data-v1.0)"},
        "tokenizer": res["tok_info"], "max_seq_len": tm.MAX_SEQ_LEN,
        "decisions": {"heldout_variant": "valid dan test dirender ulang ke varian 1 (handoff DATA-06)",
                      "k7": K7_GATE, "test_pack_cut": "reference = giliran target terakhir (keputusan Dianne)",
                      "light_cut": "tidak diterapkan; ditetapkan Darel di ML-06 dari DATA-09-porsi.csv"},
        "counts": {src: {sp: len(final[(src, sp)]) for sp in SPLITS if (src, sp) in final} for src in SOURCES},
        "ids": {f"{src}_{sp}": [r["example_id"] for r in final[(src, sp)]] for src, sp in FILES},
        "reductions": {"npc_v2_train_v1_missing_data05": res["notes"]["npc_v2_train_v1_missing"],
                       "npc_v2_non_members": res["notes"]["npc_v2_non_members"],
                       "light_train_v1_not_selected_data06": res["notes"]["light_train_v1_not_selected"],
                       "k7_train_dropped": [d["example_id"] for d in res["k7"]["train_dropped"]],
                       "k1_k6_train_dropped": [d["example_id"] for d in res["audit"]["train_dropped"]]},
        "outputs": outputs, "porsi": {"path": "data/audit/DATA-09-porsi.csv", "sha256": porsi_sha},
        "heldout": heldout, "packages": packages,
    }
    e3_at = res["porsi"]["at_k_max"]
    stats = {
        "task": TASK, "version": VERSION,
        "per_source_split": by_src_sp,
        "e1": {"rows": len(final[("npc_v2", "train")]), "median_target_words": res["e1_median"],
               "median_ok": res["e1_median"] >= MEDIAN_MIN},
        "e3v2_portion": res["porsi"],
        "k7": res["k7"], "audit_k1_k6": res["audit"],
        "test_pack_v2": res["pack_stats"],
        "dropped": {"data06": "lihat DATA-06-stats.json (train_dropped_lt_min_targets, light.*.loss_false_data06)",
                    "data08": "lihat DATA-08-stats.json (filter.dropped_by_first_reason)",
                    "data09_k7_train": len(res["k7"]["train_dropped"]),
                    "data09_k1_k6_train": len(res["audit"]["train_dropped"])},
        "gates": gates(res),
        "token_method": res["tok_info"].get("method"),
        "readiness": ("Skrip ini tidak menyatakan data-v2.0 siap. Kunci dengan lock_data_v2.py; DATA-09 selesai "
                      "setelah paket di penyimpanan tim dengan checksum cocok dan penerima mengonfirmasi."),
    }
    if e3_at is None:
        stats["e3v2_portion"]["warning"] = "tidak ada potongan yang memenuhi semua batas"
    return manifest, stats


def run(proc_dir: Path = PROC_DIR, audit_dir: Path = AUDIT_DIR, v1_dir: Path = V1_SPLITS_DIR,
        out_dir: Path = OUT_DIR, pack_path: Path = PACK_PATH, doc_dir: Path | None = None,
        cases: Path = k7.CASES_PATH, devset: Path = DEVSET_PATH, encoder: Callable = default_encoder) -> dict:
    """Bangun dan tulis semua keluaran secara atomik. `doc_dir` (default audit_dir) untuk manifest/stats/porsi."""
    doc_dir = doc_dir or audit_dir
    res = build(proc_dir, audit_dir, v1_dir, cases, devset, encoder)
    staged: list[tuple[Path, Path]] = []
    try:
        shas = {}
        for src, sp in FILES:
            path = out_dir / f"{src}_{sp}.jsonl"
            tmp, sha = n2.stage_jsonl(path, res["final"][(src, sp)], validate_v2.GREETING_SOURCES_D06)
            staged.append((tmp, path))
            shas[(src, sp)] = sha
        tmp = atomic.stage_text(pack_path, tp.render(res["pack"]))
        staged.append((tmp, pack_path))
        pack_sha = a.sha256_file(tmp)
        csv_text = porsi_csv(res["table"])
        porsi_path = doc_dir / OUT_NAMES["porsi"]
        staged.append((atomic.stage_text(porsi_path, csv_text), porsi_path))
        manifest, stats = documents(res, shas, pack_sha, a.sha256_file(staged[-1][0]))
        for key, doc in (("manifest", manifest), ("stats", stats)):
            path = doc_dir / OUT_NAMES[key]
            staged.append((atomic.stage_text(path, atomic.dump_json(doc)), path))
        atomic.commit_all(staged)
    except BaseException:
        atomic.discard(t for t, _ in staged)
        raise
    return {"manifest": manifest, "stats": stats}


NOTHING_CHANGED = "tidak ada berkas yang diubah"


def main(args: list[str], **kwargs) -> int:
    if args:
        print("pemakaian: split_v2.py (tanpa argumen)")
        return 1
    try:
        out = run(**kwargs)
    except Exception as e:  # noqa: BLE001 - pesan jelas, bukan traceback
        msg = str(e) if isinstance(e, InputError) else f"{type(e).__name__}: {e}"
        print(f"GAGAL: {msg}. {NOTHING_CHANGED}")
        return 1
    m, st = out["manifest"], out["stats"]
    print(json.dumps({"counts": m["counts"], "k7_train_dropped": m["reductions"]["k7_train_dropped"],
                      "k7_heldout_reported": len(st["k7"]["heldout_hits_reported"]),
                      "e1_median": st["e1"]["median_target_words"],
                      "k1_k6_train_dropped": m["reductions"]["k1_k6_train_dropped"],
                      "k_max_within_caps": st["e3v2_portion"]["k_max_within_caps"],
                      "gates": st["gates"]}, ensure_ascii=False, indent=1))
    print("BERHASIL: diganti data/splits_v2/*.jsonl, data/packages/v2/test_heldout_v2.jsonl, DATA-09-manifest.json, "
          "DATA-09-stats.json, DATA-09-porsi.csv. data-v2.0 BELUM dikunci (jalankan lock_data_v2.py).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
