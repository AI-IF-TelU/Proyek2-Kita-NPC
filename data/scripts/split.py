"""DATA-03: bersihkan kebocoran dan bentuk split train/valid/test per sumber.

Masukan  : data/processed/{npc_v2,light}.jsonl dari DATA-02 (SHA-256 dicek terhadap DATA-02-stats.json).
Keluaran : data/splits/<sumber>_<split>.jsonl        (diabaikan Git; berisi teks data)
           data/audit/DATA-03-manifest.json          (ID, angka, SHA, seed; tanpa teks data)
           data/audit/DATA-03-stats.json             (audit overlap dan token; tanpa teks data)

    data/.venv/Scripts/python -I data/scripts/split.py

Kriteria kebocoran K1-K6 ada di CRITERIA. NPC v2 dibagi per kelompok karakter (K2) agar satu
karakter hanya ada di satu split. LIGHT mempertahankan split resmi (split final = split asal) dan
memilih sampel di dalamnya sehingga persona (K3/K4), dialog (K5), dan ucapan panjang (K6) tidak
menyeberang split. Semua keluaran disiapkan sebagai berkas sementara, divalidasi dan diaudit,
lalu diganti bersamaan hanya jika semuanya lolos (atomic.py). Kode keluar 1 jika input tidak
sah, target tidak tercapai, audit menemukan overlap, atau penulisan gagal; tidak ada berkas
yang diubah pada kasus itu.
"""
from __future__ import annotations

import collections
import json
import math
import random
import re
import statistics
import sys
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402
import audit_sources as a  # noqa: E402
from validate import validate_rows  # noqa: E402

SEED = 20261206
SPLITS = ("train", "valid", "test")
SOURCES = ("npc_v2", "light")
TARGETS = {"npc_v2": {"train": 1350, "valid": 169, "test": 169},
           "light": {"train": 2700, "valid": 169, "test": 169}}

IN_DIR = a.DATA_DIR / "processed"
DATA02_STATS = a.DATA_DIR / "audit" / "DATA-02-stats.json"
OUT_DIR = a.DATA_DIR / "splits"
MANIFEST_PATH = a.DATA_DIR / "audit" / "DATA-03-manifest.json"
STATS_PATH = a.DATA_DIR / "audit" / "DATA-03-stats.json"

# Tokenizer untuk anggaran token Darel. Revisi dikunci saat DATA-03 (HF model_info, 2026-12-06);
# Darel perlu mencocokkannya dengan revisi model di ML-01.
QWEN_REPO = "Qwen/Qwen3-4B-Instruct-2507"
QWEN_REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"

TOKEN = re.compile(r"[a-z0-9']+")
NPC_SYSTEM = re.compile(r"Enter roleplay mode\. You are (.+?)\. Background:(.*)", re.S)
HONORIFICS = {"dr", "mr", "mrs", "ms", "lady", "lord", "sir", "captain", "agent"}
PERSONA_NGRAM, PERSONA_JACCARD = 2, 0.5
DIALOG_NGRAM, DIALOG_JACCARD = 5, 0.5
UTTERANCE_MIN_CHARS = 40
SHINGLE_DF_MAX = 50  # shingle yang muncul di > 50 dokumen dilewati saat mencari pasangan kandidat

CRITERIA = {
    "K1_ids": "example_id, conversation_id, dan provenance.content_sha256 unik di semua split dan sumber.",
    "K2_npc_character": ("Kunci kelompok NPC = token pertama nama karakter dari 'You are (.+?)\\. Background:' "
                         "(huruf kecil, honorifik dr/mr/mrs/ms/lady/lord/sir/captain/agent dibuang). "
                         "Satu kelompok hanya di satu split."),
    "K3_persona_exact": ("Persona ternormalisasi (huruf kecil, token [a-z0-9']+) sama tidak boleh ada di dua split, "
                         "termasuk lintas sumber. LIGHT: self_persona (baris 2 system). NPC: teks setelah 'Background:'."),
    "K4_persona_near": f"Jaccard bigram kata persona >= {PERSONA_JACCARD} tidak boleh ada di dua split.",
    "K5_dialog_near": (f"Jaccard {DIALOG_NGRAM}-gram kata atas pesan non-system >= {DIALOG_JACCARD}, atau dialog "
                       "ternormalisasi identik, tidak boleh ada di dua split. Di dalam satu split diambil "
                       "satu baris per kelompok (dedup memakai pencarian cepat); pasangan di dalam split yang "
                       "terlewat dedup dilaporkan audit akhir, tidak diubah."),
    "K6_shared_utterance": (f"Ucapan ternormalisasi >= {UTTERANCE_MIN_CHARS} karakter yang identik tidak boleh ada "
                            "di dua split."),
    "candidate_search": (f"Hanya untuk seleksi dan dedup: pasangan kandidat dicari lewat indeks terbalik shingle; "
                         f"shingle dengan frekuensi dokumen > {SHINGLE_DF_MAX} dilewati. Cepat, tetapi bisa "
                         "melewatkan pasangan yang shingle bersamanya sebagian besar umum."),
    "final_audit": ("Audit akhir K4/K5 lengkap (review Darel PR #4): Jaccard dihitung dari SEMUA shingle untuk "
                    "setiap pasangan baris final (dialog) dan setiap pasangan persona unik, di split berbeda "
                    "termasuk lintas sumber, serta di dalam split yang sama (dilaporkan). Jalan pintas eksak: "
                    "J(A,B) <= min(|A|,|B|)/max(|A|,|B|), jadi pasangan dengan rasio ukuran < ambang pasti "
                    "di bawah ambang dan irisannya tidak perlu dihitung. Pasangan antarsplit harus 0."),
    "reported_only": "Overlap setting LIGHT dan nama karakter LIGHT diukur dan dilaporkan, bukan syarat mutlak.",
}


class InputError(Exception):
    """Masukan tidak sah; dilaporkan sebagai pesan, bukan traceback."""


# ---------- fitur teks ----------

def norm_tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def shingles(tokens: list[str], n: int) -> set[str]:
    if len(tokens) < n:
        return {" ".join(tokens)} if tokens else set()
    return {" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def npc_group_key(name: str) -> str:
    toks = norm_tokens(name)
    rest = [t for t in toks if t not in HONORIFICS] or toks
    return rest[0] if rest else name.strip().lower()


def features(row: dict) -> dict:
    sys_text = row["messages"][0]["content"]
    if row["source"] == "npc_v2":
        m = NPC_SYSTEM.match(sys_text)
        if not m:
            raise InputError(f"{row['example_id']}: system NPC tidak diawali 'Enter roleplay mode. You are <nama>. Background:'")
        name, persona, setting, partner = m.group(1).strip(), m.group(2), None, None
    else:
        lines = sys_text.split("\n")
        if (len(lines) != 4 or not lines[0].startswith("Character: ") or not lines[2].startswith("Setting: ")
                or not lines[3].startswith("Talking to: ")):
            raise InputError(f"{row['example_id']}: system LIGHT tidak mengikuti template 4 baris DATA-02")
        name = lines[0][len("Character: "):].rstrip(".")
        persona, setting = lines[1], " ".join(norm_tokens(lines[2]))
        partner = lines[3][len("Talking to: "):].rstrip(".")
    ptoks = norm_tokens(persona)
    turns = [m["content"] for m in row["messages"][1:]]
    dtoks = norm_tokens("\n".join(turns))
    utts = {" ".join(norm_tokens(t)) for t in turns}
    return {"name": name, "partner": partner, "setting": setting,
            "persona_key": " ".join(ptoks), "persona_sh": shingles(ptoks, PERSONA_NGRAM),
            "dialog_key": " ".join(dtoks), "dialog_sh": shingles(dtoks, DIALOG_NGRAM),
            "utterances": {u for u in utts if len(u) >= UTTERANCE_MIN_CHARS},
            "group_key": npc_group_key(name) if row["source"] == "npc_v2" else None}


def similar_pairs(sets: list[set], threshold: float) -> list[tuple[int, int]]:
    """Pasangan (i, j), i < j, dengan Jaccard >= threshold (lihat CRITERIA.candidate_search)."""
    inv = collections.defaultdict(list)
    for k, s in enumerate(sets):
        for g in s:
            inv[g].append(k)
    shared = collections.Counter()
    for ks in inv.values():
        if 1 < len(ks) <= SHINGLE_DF_MAX:
            for x in range(len(ks)):
                for y in range(x + 1, len(ks)):
                    shared[(ks[x], ks[y])] += 1
    return sorted((i, j) for (i, j), c in shared.items()
                  if c / (len(sets[i]) + len(sets[j]) - c) >= threshold)


def exhaustive_pairs(sets: list[set], threshold: float) -> list[tuple[int, int, float]]:
    """Audit akhir (review Darel PR #4): Jaccard dari SEMUA shingle untuk setiap pasangan (i < j).

    Tidak ada shingle yang dilewati. Satu-satunya jalan pintas adalah batas atas yang eksak
    J(A, B) <= min(|A|, |B|) / max(|A|, |B|): jika rasio ukuran < threshold, pasangan pasti di bawah
    ambang sehingga irisannya tidak perlu dihitung. Indeks diurutkan menurut ukuran, sehingga
    pasangan yang memenuhi batas itu adalah rentang yang bersebelahan.
    """
    vocab: dict[str, int] = {}
    enc = [frozenset(vocab.setdefault(g, len(vocab)) for g in s) for s in sets]
    order = sorted((k for k in range(len(enc)) if enc[k]), key=lambda k: (len(enc[k]), k))
    sizes = [len(enc[k]) for k in order]
    out = []
    for x, i in enumerate(order):
        a, la = enc[i], sizes[x]
        limit = la / threshold  # |B| <= |A| / threshold agar rasio ukuran >= threshold
        for y in range(x + 1, len(order)):
            lb = sizes[y]
            if lb > limit:
                break
            j = order[y]
            c = len(a & enc[j])
            if c and c >= threshold * (la + lb - c):
                out.append((min(i, j), max(i, j), c / (la + lb - c)))
    return sorted(out)


def exact_groups(keys: list[str]) -> list[list[int]]:
    by = collections.defaultdict(list)
    for k, key in enumerate(keys):
        by[key].append(k)
    return [v for v in by.values() if len(v) > 1]


class UnionFind:
    def __init__(self, n: int):
        self.p = list(range(n))

    def find(self, x: int) -> int:
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, x: int, y: int) -> None:
        rx, ry = self.find(x), self.find(y)
        if rx != ry:
            self.p[max(rx, ry)] = min(rx, ry)


class Index:
    """Relasi kemiripan antar-baris untuk kriteria K3-K6."""

    def __init__(self, feats: list[dict]):
        self.feats = feats
        keys = sorted({f["persona_key"] for f in feats})
        kid = {k: i for i, k in enumerate(keys)}
        psh = [None] * len(keys)
        for f in feats:
            psh[kid[f["persona_key"]]] = f["persona_sh"]
        self.persona_near = collections.defaultdict(set)  # persona_key -> persona_key lain yang mirip (K4)
        for i, j in similar_pairs(psh, PERSONA_JACCARD):
            self.persona_near[keys[i]].add(keys[j])
            self.persona_near[keys[j]].add(keys[i])
        self.dialog_near = collections.defaultdict(set)  # baris -> baris lain yang mirip (K5)
        for i, j in similar_pairs([f["dialog_sh"] for f in feats], DIALOG_JACCARD):
            self.dialog_near[i].add(j)
            self.dialog_near[j].add(i)
        for grp in exact_groups([f["dialog_key"] for f in feats]):
            for i in grp:
                self.dialog_near[i].update(x for x in grp if x != i)
        self.utt_rows = collections.defaultdict(list)  # ucapan panjang -> baris (K6)
        for k, f in enumerate(feats):
            for u in f["utterances"]:
                self.utt_rows[u].append(k)


# ---------- masukan ----------

def load_inputs(in_dir: Path, data02_stats: Path) -> tuple[dict[str, list[dict]], dict[str, str]]:
    try:
        stats = json.loads(data02_stats.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise InputError(f"{data02_stats} tidak ada; jalankan normalize.py (DATA-02) dulu") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise InputError(f"{data02_stats} bukan JSON yang sah: {e}") from None
    rows, shas = {}, {}
    for src in SOURCES:
        path = in_dir / f"{src}.jsonl"
        expected = stats.get(src, {}).get("output", {}) if isinstance(stats, dict) else {}
        expected = expected.get("sha256") if isinstance(expected, dict) else None
        if not isinstance(expected, str):
            raise InputError(f"{data02_stats} tidak memuat {src}.output.sha256")
        if not path.exists():
            raise InputError(f"{path} tidak ada; jalankan normalize.py (DATA-02) dulu")
        sha = a.sha256_file(path)
        if sha != expected:
            raise InputError(f"SHA-256 {path.name} = {sha[:12]}… tidak cocok dengan DATA-02 ({expected[:12]}…); "
                             "jalankan ulang normalize.py lalu cek lagi")
        parsed = []
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                try:
                    parsed.append(json.loads(line))
                except json.JSONDecodeError:
                    raise InputError(f"{path.name} baris {n}: bukan JSON yang sah") from None
        if not parsed:
            raise InputError(f"{path.name} kosong")
        bad = validate_rows(parsed)
        if bad:
            first = "; ".join(f"baris {i}: {', '.join(e)}" for i, e in bad[:3])
            raise InputError(f"{path.name}: {len(bad)} baris ditolak validator ({first})")
        allowed = {"unassigned"} if src == "npc_v2" else set(SPLITS)
        for n, r in enumerate(parsed, 1):
            if r["source"] != src or r["split"] not in allowed:
                raise InputError(f"{path.name} baris {n}: source/split tidak sesuai ({r['source']}/{r['split']})")
        rows[src], shas[src] = sorted(parsed, key=lambda r: r["example_id"]), sha
    return rows, shas


# ---------- pemilihan ----------

def subset_exact(sizes: list[int], target: int) -> tuple[list[int], int]:
    """Pilih indeks (mengikuti urutan) dengan jumlah tepat target, atau jumlah terkecil > target."""
    total = sum(sizes)
    reach = [set() for _ in range(len(sizes) + 1)]  # reach[i]: jumlah yang bisa dibentuk dari sizes[i:]
    reach[len(sizes)] = {0}
    for i in range(len(sizes) - 1, -1, -1):
        reach[i] = reach[i + 1] | {s + sizes[i] for s in reach[i + 1]}
    goal = min((s for s in reach[0] if s >= target), default=None)
    if goal is None:
        return list(range(len(sizes))), total
    chosen, left = [], goal
    for i, s in enumerate(sizes):
        if left == 0:
            break
        if s <= left and (left - s) in reach[i + 1]:
            chosen.append(i)
            left -= s
    return chosen, goal


class Selector:
    def __init__(self, rows: list[dict], feats: list[dict], idx: Index, rng: random.Random):
        self.rows, self.feats, self.idx, self.rng = rows, feats, idx, rng
        self.sel = {s: [] for s in SPLITS}
        self.pkeys = {s: set() for s in SPLITS}
        self.members = {s: set() for s in SPLITS}
        self.utts = {s: set() for s in SPLITS}
        self.blocked = {s: collections.Counter() for s in SPLITS}

    def add(self, k: int, split: str) -> None:
        f = self.feats[k]
        self.sel[split].append(k)
        self.pkeys[split].add(f["persona_key"])
        self.members[split].add(k)
        self.utts[split] |= f["utterances"]

    def block_reason(self, k: int, split: str) -> str | None:
        f = self.feats[k]
        for o in SPLITS:
            if o == split:
                continue
            if f["persona_key"] in self.pkeys[o]:
                return "K3_persona_exact"
            if self.idx.persona_near[f["persona_key"]] & self.pkeys[o]:
                return "K4_persona_near"
            if self.idx.dialog_near[k] & self.members[o]:
                return "K5_dialog_near"
            if f["utterances"] & self.utts[o]:
                return "K6_shared_utterance"
        return None


def select_npc(s: Selector, ks: list[int], targets: dict) -> dict:
    """Kelompok karakter (K2) digabung dengan relasi K3-K6, lalu dibagi per kelompok."""
    uf = UnionFind(len(s.rows))
    pos = set(ks)
    first = {}
    for k in ks:
        f = s.feats[k]
        for key in (("g", f["group_key"]), ("p", f["persona_key"])):
            if key in first:
                uf.union(first[key], k)
            else:
                first[key] = k
        for j in s.idx.dialog_near[k]:
            if j in pos:
                uf.union(k, j)
        for u in f["utterances"]:
            for j in s.idx.utt_rows[u]:
                if j in pos:
                    uf.union(k, j)
    pfirst = {s.feats[k]["persona_key"]: k for k in ks}
    for k in ks:
        for other in s.idx.persona_near[s.feats[k]["persona_key"]]:
            if other in pfirst:
                uf.union(k, pfirst[other])
    comps = collections.defaultdict(list)
    for k in ks:
        comps[uf.find(k)].append(k)
    groups = sorted(comps.values(), key=lambda g: s.rows[g[0]]["example_id"])
    s.rng.shuffle(groups)
    report = {"groups_total": len(groups), "dropped_excess": {}, "dropped_train_trim": [], "groups": {}}
    remaining = groups
    for split in ("test", "valid"):
        chosen, total = subset_exact([len(g) for g in remaining], targets[split])
        picked = [remaining[i] for i in chosen]
        remaining = [g for i, g in enumerate(remaining) if i not in set(chosen)]
        rows_ = sorted((k for g in picked for k in g), key=lambda k: s.rows[k]["example_id"])
        excess = total - targets[split] if total > targets[split] else 0
        drop = set(s.rng.sample(rows_, excess)) if excess else set()
        report["dropped_excess"][split] = sorted(s.rows[k]["example_id"] for k in drop)
        report["groups"][split] = picked
        for k in rows_:
            if k not in drop:
                s.add(k, split)
    report["groups"]["train"] = remaining
    train = sorted((k for g in remaining for k in g), key=lambda k: s.rows[k]["example_id"])
    extra = len(train) - targets["train"]
    drop = set()
    if extra > 0:
        # Keputusan Dianne (DATA-03): kelebihan train dibuang, utamakan baris yang terpotong di DATA-02.
        truncated = [k for k in train if "truncated_before_empty_message" in s.rows[k]["provenance"]["transforms"]]
        others = [k for k in train if k not in set(truncated)]
        s.rng.shuffle(truncated)
        s.rng.shuffle(others)
        drop = set((truncated + others)[:extra])
        report["dropped_train_trim"] = sorted(s.rows[k]["example_id"] for k in drop)
    for k in train:
        if k not in drop:
            s.add(k, "train")
    report["groups"] = {sp: sorted(sorted({s.feats[k]["name"] for k in g}) for g in gs)
                        for sp, gs in report["groups"].items()}
    return report


def select_light(s: Selector, ks: list[int], targets: dict, npc_sel: dict) -> dict:
    """Batas split resmi dipertahankan; satu baris per kelompok dialog mirip (K5) di dalam split."""
    report = {"dedup_groups": {}, "rows_in": {}, "skipped_same_group": {}, "blocked": {}}
    split_of = {k: s.rows[k]["split"] for k in ks}
    uf = UnionFind(len(s.rows))
    for k in ks:
        for j in s.idx.dialog_near[k]:
            if split_of.get(j) == split_of[k]:
                uf.union(k, j)
    settings_tv: set = set()
    for split in ("test", "valid", "train"):
        cand = [k for k in ks if split_of[k] == split]
        report["rows_in"][split] = len(cand)
        report["dedup_groups"][split] = len({uf.find(k) for k in cand})
        s.rng.shuffle(cand)
        if split != "test":  # dahulukan setting yang belum dipakai split LIGHT sebelumnya (dilaporkan saja)
            cand =([k for k in cand if s.feats[k]["setting"] not in settings_tv]
                    + [k for k in cand if s.feats[k]["setting"] in settings_tv])
        before = collections.Counter(s.blocked[split])
        used_groups, same_group, taken = set(), 0, 0
        for k in cand:
            if taken >= targets[split]:
                break
            g = uf.find(k)
            if g in used_groups:
                same_group += 1
                continue
            reason = s.block_reason(k, split)
            if reason:
                s.blocked[split][reason] += 1
                continue
            used_groups.add(g)
            s.add(k, split)
            taken += 1
        report["skipped_same_group"][split] = same_group
        report["blocked"][split] = dict(sorted((s.blocked[split] - before).items()))
        if split != "train":
            settings_tv |= {s.feats[k]["setting"] for k in s.sel[split] if k not in npc_sel[split]}
    return report


# ---------- audit ----------

def audit(rows: list[dict], feats: list[dict], final: dict[tuple[str, str], list[int]]) -> dict:
    """Hitung ulang K1-K6 atas keluaran final saja. Semua angka *_cross_split harus 0."""
    split_of = {k: sp for (_, sp), ks in final.items() for k in ks}
    order = sorted(split_of)
    out = {}
    for field in ("example_id", "conversation_id"):
        vals = collections.Counter(rows[k][field] for k in order)
        out[f"K1_duplicate_{field}"] = sum(1 for c in vals.values() if c > 1)
    hashes = collections.Counter(rows[k]["provenance"]["content_sha256"] for k in order)
    out["K1_duplicate_content_sha256"] = sum(1 for c in hashes.values() if c > 1)
    gsplits = collections.defaultdict(set)
    for k in order:
        if rows[k]["source"] == "npc_v2":
            gsplits[feats[k]["group_key"]].add(split_of[k])
    out["K2_npc_groups_cross_split"] = sum(1 for v in gsplits.values() if len(v) > 1)
    psplits = collections.defaultdict(set)
    for k in order:
        psplits[feats[k]["persona_key"]].add(split_of[k])
    out["K3_persona_exact_cross_split"] = sum(1 for v in psplits.values() if len(v) > 1)
    # K4/K5 dihitung lengkap (exhaustive_pairs), bukan dengan indeks cepat yang dipakai saat seleksi.
    keys = sorted(psplits)
    ksh = {f["persona_key"]: f["persona_sh"] for f in (feats[k] for k in order)}
    near = exhaustive_pairs([ksh[k] for k in keys], PERSONA_JACCARD)
    pcross = sum(1 for i, j, _ in near if len(psplits[keys[i]] | psplits[keys[j]]) > 1)
    out["K4_persona_near_pairs_cross_split"] = pcross
    out["K4_persona_near_pairs_within_split"] = len(near) - pcross
    dpairs = {(i, j): jac for i, j, jac in exhaustive_pairs([feats[k]["dialog_sh"] for k in order],
                                                            DIALOG_JACCARD)}
    for grp in exact_groups([feats[k]["dialog_key"] for k in order]):
        dpairs.update({(x, y): 1.0 for x in grp for y in grp if x < y})
    cross = [(i, j) for i, j in dpairs if split_of[order[i]] != split_of[order[j]]]
    out["K5_dialog_near_pairs_cross_split"] = len(cross)
    out["K5_dialog_near_pairs_within_split"] = len(dpairs) - len(cross)
    out["K5_dialog_near_pairs_cross_source"] = sum(1 for i, j in dpairs
                                                   if rows[order[i]]["source"] != rows[order[j]]["source"])
    within_ids = sorted([rows[order[i]]["example_id"], rows[order[j]]["example_id"], round(jac, 3)]
                        for (i, j), jac in dpairs.items() if split_of[order[i]] == split_of[order[j]])
    usplits = collections.defaultdict(set)
    for k in order:
        for u in feats[k]["utterances"]:
            usplits[u].add(split_of[k])
    out["K6_shared_utterances_cross_split"] = sum(1 for v in usplits.values() if len(v) > 1)
    # Dilaporkan saja (bukan syarat).
    report = {"K5_dialog_near_pairs_within_split_ids": within_ids,
              "within_split_note": ("Pasangan mirip di dalam split yang sama tidak bocor antarsplit; dedup di dalam "
                                    "split memakai pencarian cepat sehingga pasangan ini dilaporkan, tidak diubah.")}
    for label, field in (("setting", "setting"), ("character_name", "name")):
        per = {sp: {feats[k][field] for (src, s2), ks in final.items() if src == "light" and s2 == sp for k in ks}
               for sp in SPLITS}
        report[f"light_{label}_unique"] = {sp: len(v) for sp, v in per.items()}
        report[f"light_{label}_shared"] = {f"{x}-{y}": len(per[x] & per[y])
                                           for x, y in (("train", "valid"), ("train", "test"), ("valid", "test"))}
        report[f"light_rows_with_{label}_seen_in_other_split"] = {
            sp: sum(1 for (src, s2), ks in final.items() if src == "light" and s2 == sp for k in ks
                    if any(feats[k][field] in per[o] for o in SPLITS if o != sp))
            for sp in SPLITS}
    failed = [k for k, v in out.items() if k.endswith("cross_split") or k.startswith("K1_")]
    return {"method": "lengkap: Jaccard semua shingle untuk setiap pasangan (batas rasio ukuran eksak)",
            "checks": out, "failed": sorted(k for k in failed if out[k]), "reported_only": report}


# ---------- token ----------

MAX_SEQ_LEN = 2048  # max sequence rancangan training (ML-02); dilaporkan, bukan dipotong di DATA-03


def render_chat(messages: list[dict]) -> str:
    """Chat template Qwen3-4B-Instruct-2507 (tokenizer_config.json pada QWEN_REVISION) untuk kasus
    tanpa tools dan tanpa generation prompt: setiap pesan menjadi
    '<|im_start|>{role}\\n{content}<|im_end|>\\n'. Template ini tidak menyisipkan tag think."""
    return "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages)


def load_tokenizer() -> tuple[Callable[[list[str]], list[int]] | None, dict]:
    info = {"repo": QWEN_REPO, "revision": QWEN_REVISION,
            "note": "Darel perlu mencocokkan revisi ini dengan revisi model di ML-01; jika berbeda, hitung ulang."}
    try:
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        local = a.RAW_DIR / "Qwen__Qwen3-4B-Instruct-2507" / QWEN_REVISION
        path = Path(hf_hub_download(QWEN_REPO, "tokenizer.json", revision=QWEN_REVISION, local_dir=local))
        config = Path(hf_hub_download(QWEN_REPO, "tokenizer_config.json", revision=QWEN_REVISION, local_dir=local))
        tok = Tokenizer.from_file(str(path))
        info.update({"available": True, "tokenizer_json_sha256": a.sha256_file(path),
                     "tokenizer_config_json_sha256": a.sha256_file(config),
                     "chat_template": "render_chat() = chat_template tokenizer_config.json tanpa tools/generation prompt"})
        return (lambda texts: [len(e.ids) for e in tok.encode_batch(texts, add_special_tokens=False)]), info
    except Exception as e:  # noqa: BLE001 - token hanya statistik
        info.update({"available": False, "reason": f"{type(e).__name__}: {e}"})
        return None, info


def dist(values: list[int]) -> dict:
    if not values:
        return {"n": 0}
    v = sorted(values)
    return {"n": len(v), "total": sum(v), "mean": round(sum(v) / len(v), 2), "median": statistics.median(v),
            "p95": v[math.ceil(0.95 * len(v)) - 1], "max": v[-1]}


def token_stats(rows: list[dict], final: dict, counter) -> dict:
    out = {"max_seq_len_reference": MAX_SEQ_LEN}
    if counter is not None:
        open_a, close = counter(["<|im_start|>assistant\n", "<|im_end|>\n"])
        out["template_overhead_tokens_per_assistant_turn"] = open_a + close
    for (src, sp), ks in sorted(final.items()):
        a_texts = [m["content"] for k in ks for m in rows[k]["messages"] if m["role"] == "assistant"]
        a_rows = [sum(1 for m in rows[k]["messages"] if m["role"] == "assistant") for k in ks]
        entry = {"rows": len(ks), "assistant_messages": len(a_texts),
                 "assistant_words_total": sum(len(t.split()) for t in a_texts),
                 "assistant_chars_total": sum(len(t) for t in a_texts)}
        if counter is not None:
            counts = counter(a_texts)
            per_row, i = [], 0
            for n in a_rows:
                per_row.append(sum(counts[i:i + n]))
                i += n
            # Panjang pasti: seluruh percakapan dirender dengan chat template lalu ditokenisasi utuh.
            full = counter([render_chat(rows[k]["messages"]) for k in ks])
            entry.update({"assistant_content_tokens": dist(counts), "assistant_content_tokens_per_row": dist(per_row),
                          "assistant_content_tokens_total": sum(counts),
                          "conversation_tokens_per_row": dist(full),
                          f"rows_over_{MAX_SEQ_LEN}_tokens": sum(1 for x in full if x > MAX_SEQ_LEN),
                          f"rows_over_{MAX_SEQ_LEN}_ids": [rows[k]["example_id"] for k, x in zip(ks, full)
                                                           if x > MAX_SEQ_LEN],
                          "rows_over_4096_tokens": sum(1 for x in full if x > 4096)})
        out[f"{src}_{sp}"] = entry
    return out


# ---------- utama ----------

def run(in_dir: Path = IN_DIR, data02_stats: Path = DATA02_STATS, out_dir: Path = OUT_DIR,
        manifest_path: Path = MANIFEST_PATH, stats_path: Path = STATS_PATH, targets: dict = TARGETS,
        seed: int = SEED, counter=None, tokenizer_info: dict | None = None) -> int:
    staged: list[tuple[Path, Path]] = []
    try:
        by_src, in_sha = load_inputs(in_dir, data02_stats)
        rows = by_src["npc_v2"] + by_src["light"]
        feats = [features(r) for r in rows]
        idx = Index(feats)
        rng = random.Random(seed)
        s = Selector(rows, feats, idx, rng)
        npc_ks = [k for k, r in enumerate(rows) if r["source"] == "npc_v2"]
        light_ks = [k for k, r in enumerate(rows) if r["source"] == "light"]
        npc_report = select_npc(s, npc_ks, targets["npc_v2"])
        npc_sel = {sp: set(s.sel[sp]) for sp in SPLITS}
        light_report = select_light(s, light_ks, targets["light"], npc_sel)
        final = {(src, sp): sorted((k for k in s.sel[sp] if rows[k]["source"] == src),
                                   key=lambda k: rows[k]["example_id"]) for src in SOURCES for sp in SPLITS}
        shortfall = [f"{src}/{sp} {len(ks)} < target {targets[src][sp]}"
                     for (src, sp), ks in final.items() if len(ks) != targets[src][sp]]
        if shortfall:
            raise InputError("target tidak tercapai: " + "; ".join(shortfall) + ". Perlu konfirmasi Dianne")
        aud = audit(rows, feats, final)
        if aud["failed"]:
            raise InputError(f"audit menemukan overlap: {', '.join(aud['failed'])}")

        outputs = {}
        for (src, sp), ks in final.items():
            path = out_dir / f"{src}_{sp}.jsonl"
            recs = [{**rows[k], "split": sp} for k in ks]

            def check(written, src=src, sp=sp):
                return sum(1 for r in written if r.get("source") != src or r.get("split") != sp)

            tmp, sha, rejected = atomic.stage_jsonl(path, recs, extra_check=check)
            if tmp is None:
                raise InputError(f"{path.name}: {rejected} baris ditolak validator")
            staged.append((tmp, path))
            outputs[f"{src}_{sp}"] = {"path": f"data/splits/{path.name}", "rows": len(ks), "sha256": sha}

        ids = {src: {sp: [rows[k]["example_id"] for k in final[(src, sp)]] for sp in SPLITS} for src in SOURCES}
        opening = {src: {sp: [rows[k]["example_id"] for k in final[(src, sp)] if len(rows[k]["messages"]) == 2]
                         for sp in SPLITS} for src in SOURCES}
        manifest = {
            "task": "DATA-03", "seed": seed, "script": "data/scripts/split.py",
            "inputs": {src: {"path": f"data/processed/{src}.jsonl", "sha256": in_sha[src],
                             "rows": len(by_src[src])} for src in SOURCES},
            "outputs": outputs,
            "counts": {src: {sp: {"target": targets[src][sp], "actual": len(final[(src, sp)])} for sp in SPLITS}
                       for src in SOURCES},
            "light_split_policy": ("Split final LIGHT = split resmi asal (dap-exp train/valid/test). Sampel dipilih di "
                                   "dalam split resmi; baris yang tidak terpilih tidak dipindah ke split lain."),
            "npc_split_policy": ("NPC dibagi per kelompok karakter (K2, digabung dengan relasi K3-K6). Kelebihan dari "
                                 "kelompok test/valid dibuang, tidak dipindah ke train. Kelebihan train dibuang "
                                 "dengan seed, mengutamakan baris yang terpotong di DATA-02 (keputusan Dianne)."),
            "criteria": CRITERIA,
            "ids": ids,
            "opening_only_ids": opening,
            "opening_only_note": ("Baris system + satu assistant (NPC membuka percakapan, tanpa ucapan pemain). Tidak "
                                  "dibuang dan tanpa pesan pemain buatan; filter dengan ID ini untuk evaluasi yang "
                                  "mengharuskan pemain sudah bicara."),
            "npc_dropped": {"excess_from_test_valid_groups": npc_report["dropped_excess"],
                            "train_trim": npc_report["dropped_train_trim"]},
            "npc_character_groups": npc_report["groups"],
            "deviations": [],
            "adjustments": [
                {"source": "npc_v2", "split": "train", "before": len(final[("npc_v2", "train")])
                 + len(npc_report["dropped_train_trim"]), "after": len(final[("npc_v2", "train")]),
                 "reason": ("1.689 baris DATA-02 = target 1.688 + 1; test/valid terisi tepat oleh kelompok utuh, "
                            "sehingga kelebihan train dibuang (keputusan Dianne, 2026-12-06).")}
            ] if npc_report["dropped_train_trim"] else [],
            "tokenizer": tokenizer_info or {"available": False, "reason": "tidak diminta"},
        }
        stats = {
            "task": "DATA-03", "seed": seed,
            "audit": aud,
            "npc": {k: v for k, v in npc_report.items() if k != "groups"},
            "light": light_report,
            "messages_per_row": {f"{src}_{sp}": dict(sorted(collections.Counter(
                str(len(rows[k]["messages"])) for k in ks).items())) for (src, sp), ks in final.items()},
            "near_duplicates_in_inputs": {
                "persona_near_pairs_K4": sum(len(v) for v in idx.persona_near.values()) // 2,
                "dialog_near_pairs_K5": sum(len(v) for v in idx.dialog_near.values()) // 2,
                "light_two_perspective_pairs": two_perspective_count(rows, feats, idx),
                "other_dialog_near_pairs": other_dialog_pairs(rows, feats, idx),
            },
            "tokens": token_stats(rows, final, counter),
            "tokenizer": manifest["tokenizer"],
        }
        staged.append((atomic.stage_text(manifest_path, atomic.dump_json(manifest)), manifest_path))
        staged.append((atomic.stage_text(stats_path, atomic.dump_json(stats)), stats_path))
        atomic.commit_all(staged)
    except InputError as e:
        atomic.discard(t for t, _ in staged)
        print(f"GAGAL: {e}. Tidak ada berkas yang diubah.")
        return 1
    except Exception as e:  # noqa: BLE001 - pesan jelas, bukan traceback
        atomic.discard(t for t, _ in staged)
        print(f"GAGAL: {type(e).__name__}: {e}. Tidak ada berkas yang diubah.")
        return 1
    print(json.dumps({"counts": manifest["counts"], "audit": aud["checks"], "outputs": outputs},
                     ensure_ascii=False, indent=2))
    print("BERHASIL: diganti " + ", ".join(dst.name for _, dst in staged))
    return 0


def two_perspective_count(rows: list[dict], feats: list[dict], idx: Index) -> int:
    """Pasangan LIGHT bersebelahan di split yang sama, dialog mirip (K5), nama self/partner tertukar."""
    n = 0
    for k, near in idx.dialog_near.items():
        for j in near:
            if k < j and rows[k]["source"] == rows[j]["source"] == "light" and rows[k]["split"] == rows[j]["split"] \
                    and abs(rows[k]["provenance"]["row_index"] - rows[j]["provenance"]["row_index"]) == 1 \
                    and (feats[k]["name"], feats[k]["partner"]) == (feats[j]["partner"], feats[j]["name"]):
                n += 1
    return n


def other_dialog_pairs(rows: list[dict], feats: list[dict], idx: Index) -> dict:
    """Pasangan dialog mirip (K5) di masukan yang bukan perspektif ganda LIGHT, dikelompokkan per jenis."""
    kinds = collections.Counter()
    for k, near in idx.dialog_near.items():
        for j in near:
            if k >= j:
                continue
            r1, r2 = rows[k], rows[j]
            perspective = (r1["source"] == r2["source"] == "light" and r1["split"] == r2["split"]
                           and abs(r1["provenance"]["row_index"] - r2["provenance"]["row_index"]) == 1
                           and (feats[k]["name"], feats[k]["partner"]) == (feats[j]["partner"], feats[j]["name"]))
            if perspective:
                continue
            pair = "-".join(sorted((f"{r1['source']}:{r1['split']}", f"{r2['source']}:{r2['split']}")))
            exact = "identik" if feats[k]["dialog_key"] == feats[j]["dialog_key"] else "mirip"
            opening = "pembuka" if len(r1["messages"]) == len(r2["messages"]) == 2 else "multi_giliran"
            words_ = max(len(feats[k]["dialog_key"].split()), len(feats[j]["dialog_key"].split()))
            kinds[f"{pair}|{exact}|{opening}|maks_{words_}_kata"] += 1
    return {"total": sum(kinds.values()), "by_kind": dict(sorted(kinds.items()))}


def main(args: list[str]) -> int:
    if args:
        print("pemakaian: split.py (tanpa argumen)")
        return 2
    counter, info = load_tokenizer()
    return run(counter=counter, tokenizer_info=info)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
