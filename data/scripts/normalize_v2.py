"""DATA-05: render keluaran DATA-02 ke kartu persona kanonik v2, penanda `loss`, dan aksi `*…*`.

Masukan  : data/processed/{npc_v2,light}.jsonl (DATA-02 v1.0, SHA dicek terhadap DATA-02-stats.json)
           data mentah terkunci: Generated_info.jsonl NPC v2 dan parquet LIGHT (checksum inventaris DATA-01)
Keluaran : data/processed_v2/{npc_v2,light}.jsonl     (diabaikan Git; berisi teks data)
           data/audit/DATA-05-stats.json              (angka saja)
           data/audit/DATA-05-kartu-contoh.json       (kartu contoh sintetis untuk QA-05 / DEP-05)
           data/samples/DATA-05-rules-sample.md       (diabaikan Git; 15 contoh rules untuk cek manual)
           data/samples/DATA-05-paren-sample.md       (diabaikan Git; kurung tetap vs diubah)

    data/.venv/Scripts/python -I data/scripts/normalize_v2.py

Semua baris DATA-02 dirender; example_id, conversation_id, split, dan isi giliran (selain bentuk aksi)
tidak berubah. Baris tanpa satu pun giliran target dibuang dan dicatat (`no_loss_target`); jika baris
itu anggota valid/test data-v1.0 (manifest DATA-03), proses gagal.

Batas aksi (revisi Darel, giliran user dan assistant): maksimal satu *aksi* per giliran, maksimal 15 kata.
Penekanan satu kata di tengah kalimat (`*do*`) bukan aksi: bintangnya dilepas di semua giliran. Aksi
berdampingan yang totalnya <= 15 kata digabung menjadi satu. Giliran yang tetap melanggar tidak bisa
dipendekkan tanpa mengubah makna (`action_review`): dialog dipotong tepat sebelum giliran itu; anggota
valid/test data-v1.0 dipertahankan utuh (assistant loss:false) dan ID-nya dicatat untuk ditinjau. Tanpa RNG kecuali sampel rules (seed tetap), sehingga dua kali run byte-identik.
Semua keluaran disiapkan sebagai .tmp, divalidasi validate_v2, lalu diganti bersama (atomic.py).
Kode keluar 1 tanpa traceback jika input tidak sah, ada baris gagal validasi, ada percakapan
> 2.048 token, atau penulisan gagal; pada kasus itu tidak ada berkas yang diubah.
"""
from __future__ import annotations

import collections
import difflib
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
import card_v2  # noqa: E402
import normalize as n1  # noqa: E402
import split as s1  # noqa: E402
import validate_v2  # noqa: E402

InputError = s1.InputError

OUT_DIR = a.DATA_DIR / "processed_v2"
IN_DIR = s1.IN_DIR
DATA02_STATS = s1.DATA02_STATS
STATS_PATH = a.DATA_DIR / "audit" / "DATA-05-stats.json"
EXAMPLE_PATH = a.DATA_DIR / "audit" / "DATA-05-kartu-contoh.json"
RULES_SAMPLE_PATH = a.SAMPLE_DIR / "DATA-05-rules-sample.md"
DATA03_MANIFEST = s1.MANIFEST_PATH

RULES_SAMPLE_SEED = 20261211
RULES_SAMPLE_SIZE = 15
PAREN_SAMPLE_PATH = a.SAMPLE_DIR / "DATA-05-paren-sample.md"
PAREN_SAMPLE_SIZE = 10
CARD_WORDS = (60, 180)
ACTION_MAX_WORDS = 15
MAX_SEQ_LEN = s1.MAX_SEQ_LEN
NEAR_MATCH_MIN = 0.9
NPC_PARTNER = "the traveler"
INFO_FILE = "Generated_info.jsonl"

# ---------- teks ----------

SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'])")


def squash(text: str) -> str:
    return " ".join(str(text).split())


def sentences(text: str) -> list[str]:
    text = squash(text)
    return [x for x in SENT.split(text) if x] if text else []


def words(text: str) -> int:
    return len(text.split())


# ---------- rules: hanya kebiasaan/larangan yang jelas dan berlaku sekarang ----------
# Dipakai untuk persona LIGHT dan bio NPC v2 (revisi Darel DATA-05).
# Syarat: subjek tepat sebelum kata kunci adalah karakter (I/he/she atau bagian namanya), boleh
# diselingi modal, lalu kata kerja bentuk sekarang. Kasus ragu tetap di persona: subjek lain ("her
# courage never fades"), kata sifat/partisip ("always ready", "never resting"), bentuk lampau
# atau perfek ("has always been", "never knew"), dan kemampuan/keadaan ("can never swim").

FREQ = re.compile(r"\b([A-Za-z]+)\s+(?:(will|would|shall)\s+)?(always|never)\s+([a-z']+)\b")
REFUSE = re.compile(r"\b([A-Za-z]+)\s+(?:will\s+|would\s+)?(?:always\s+)?refuses?\s+to\b")
PRONOUNS = {"I", "he", "she", "He", "She"}
# Kalimat yang dibuka anak kalimat/keterangan adalah deskripsi, bukan aturan ("Though he never …, …").
SUBORDINATE_START = re.compile(r"(?:Though|Although|While|Despite|With|As|Beneath|Behind|Having|Hailing|Once|"
                               r"When|If|After|Before|Since|Because|Even)\b")
DOUBT_BEFORE = re.compile(r"\b(has|have|had|'ve|was|were|is|are|am|'s|'m|not|n't|can|could|hope|hopes|almost|nearly)"
                          r"\s+(always|never)\b", re.I)
NOT_VERB = {
    "been", "had", "has", "have", "was", "were", "is", "are", "be", "did", "do", "does", "ready", "willing",
    "eager", "able", "there", "here", "on", "in", "at", "to", "a", "an", "the", "so", "very", "quite", "too",
    "more", "one", "far", "his", "hers", "its", "this", "thus", "as", "less", "knew", "taught", "got", "made",
    "seen", "heard", "gone", "met", "felt", "thought", "found", "saw", "came", "went", "left", "lost", "won",
    "wanted", "loved", "liked", "known", "seems", "seem", "fails", "ceases", "stops",
    # keadaan atau keyakinan, bukan kebiasaan: "I will never know rest", "always feel calm"
    "know", "knows", "feel", "feels", "emerge", "emerges",
    # klaim hasil, bukan perilaku: "I always win at cards" (cek Dianne DATA-05)
    "win", "wins", "succeed", "succeeds", "prevail", "prevails",
}


def is_rule(sentence: str, names: set[str] = frozenset(), at_start: bool = False) -> bool:
    """at_start (bio NPC): subjek harus kata pertama kalimat, agar anak kalimat deskripsi ("…, yet she would
    never admit …", "Fueled by …, Sonic always welcomes …") tidak menjadi aturan (cek Dianne DATA-05)."""
    if sentence.endswith("?") or DOUBT_BEFORE.search(sentence) or SUBORDINATE_START.match(sentence):
        return False
    subjects = PRONOUNS | set(names)
    if any(m.group(1) in subjects and (not at_start or m.start() == 0) for m in REFUSE.finditer(sentence)):
        return True
    for m in FREQ.finditer(sentence):
        subj, modal, w = m.group(1), m.group(2), m.group(4).lower()
        if at_start and m.start() != 0:
            continue
        if subj not in subjects or w in NOT_VERB or w.endswith(("ing", "ed", "ly", "'s")):
            continue
        if modal or subj == "I":  # bentuk dasar: "I always fight", "he will never stop"
            return True
        if w.endswith("s") and not w.endswith(("ss", "us", "is", "ous")) and len(w) > 3:
            return True  # orang ketiga bentuk sekarang: "Tovin never skips the bell"
    return False


def split_rules(persona_sents: list[str], names: set[str] = frozenset(),
                at_start: bool = False) -> tuple[list[str], list[str]]:
    rules = [x for x in persona_sents if is_rule(x, names, at_start)]
    return [x for x in persona_sents if x not in rules], rules


# ---------- kartu ----------

def card_words_max(fields: dict) -> int:
    """Panjang kartu terpanjang di antara ketiga varian."""
    return max(card_v2.word_count(card_v2.render_card(fields, v)) for v in card_v2.VARIANTS)


def fit_card(parts: dict) -> tuple[dict, bool]:
    """Bangun fields dari kalimat; ringkas ekstraktif sampai muat CARD_WORDS[1] kata di KETIGA varian.

    Ringkasan dilakukan sekali untuk semua varian (review PR #17), sehingga isi kartu tidak bergantung
    pada varian terpilih. `parts`: who, partner (str), rules (list), persona/knowledge/world (list
    kalimat). Yang dibuang hanya kalimat terakhir dari field terpanjang (world, knowledge, persona);
    persona dan world minimal satu kalimat, knowledge boleh habis. Tidak ada kalimat yang dikarang.
    """
    sents = {k: list(parts.get(k) or []) for k in ("persona", "knowledge", "world")}
    floor = {"persona": 1, "knowledge": 0, "world": 1}

    def build():
        f = {"who": parts["who"]}
        for k in ("persona", "knowledge", "world"):
            if sents[k]:
                f[k] = " ".join(sents[k])
        if parts.get("rules"):
            f["rules"] = list(parts["rules"])
        if parts.get("partner"):
            f["partner"] = parts["partner"]
        return f

    fields, summarized = build(), False
    while card_words_max(fields) > CARD_WORDS[1]:
        cands = [k for k in ("world", "knowledge", "persona") if len(sents[k]) > floor[k]]
        if not cands:
            break
        k = max(cands, key=lambda k: words(" ".join(sents[k])))  # seri: urutan world, knowledge, persona
        sents[k].pop()
        fields, summarized = build(), True
    return fields, summarized


def light_name(self_name: str) -> str:
    """Artikel hanya bila pasti: pertahankan artikel yang ada, nama diri tanpa artikel, selain itu 'the'."""
    name = squash(self_name)
    if re.match(r"(a|an|the)\s", name, re.I) or name[:1].isupper():
        return name
    return f"the {name}"


def light_parts(raw: dict) -> dict:
    c, st = raw["characters"], raw["setting"]
    persona, rules = split_rules(sentences(c["self_persona"]))
    place = squash(st["name"]).rstrip(".")
    world = ([f"{place}."] if place else []) + sentences(st["description"])
    return {"who": light_name(c["self_name"]), "persona": persona, "rules": rules, "knowledge": [],
            "world": world, "partner": squash(c["partner_name"])}


def parse_extracted(text: str) -> dict:
    """Pecah `Extracted Info` NPC v2: Character Name, Character Biography, Current Emotion."""
    text = squash(text)
    bio_at = text.find("Character Biography:")
    if bio_at < 0:
        return {"bio": "", "emotion": ""}
    rest = text[bio_at + len("Character Biography:"):]
    ends = [i for i in (rest.find("Sample Question:"), rest.find("Current Emotion:")) if i >= 0]
    bio = rest[:min(ends)] if ends else rest
    emo_at = rest.find("Current Emotion:")
    emotion = rest[emo_at + len("Current Emotion:"):].strip().rstrip(".") if emo_at >= 0 else ""
    return {"bio": bio.strip(), "emotion": emotion}


ROLE = re.compile(r"(?P<subj>[^,;]{1,60}?)\s+is\s+(?P<role>(?:a|an|the)\s.+)$")
ROLE_CUT = re.compile(r",|;|\s(?:who|that|which|whose|and is|known)\s")


def npc_role(name: str, first_sentence: str) -> str | None:
    m = ROLE.match(first_sentence.rstrip(".!, "))
    if not m:
        return None
    name_toks = {t.lower() for t in re.findall(r"[A-Za-z']+", name)}
    subj_toks = {t.lower() for t in re.findall(r"[A-Za-z']+", m.group("subj"))}
    if not (name_toks & subj_toks) or words(m.group("subj")) > 6:
        return None
    role = ROLE_CUT.split(m.group("role"), maxsplit=1)[0].strip().rstrip(".")
    return role if 2 <= words(role) <= 12 else None


def role_is_whole(first_sentence: str, role: str) -> bool:
    """Peran mencakup seluruh bagian peran kalimat (ROLE_CUT tidak memotong apa pun)."""
    return ROLE.match(first_sentence.rstrip(".!, ")).group("role").strip().rstrip(".") == role


def npc_parts(name: str, info: dict) -> tuple[dict, dict]:
    ext = parse_extracted(info.get("Extracted Info", ""))
    bio = sentences(ext["bio"])
    role = npc_role(name, bio[0]) if bio else None
    # Rules hanya kebiasaan/larangan eksplisit di bio (is_rule, subjek = nama atau kata ganti); bio yang
    # hanya menggambarkan kepribadian atau masa lalu menghasilkan rules kosong (revisi Darel DATA-05).
    persona, rules = split_rules(sentences(info.get("Character Bio", "")), {name, *name.split()}, at_start=True)
    flags = {"role": role is not None, "mood": False}
    if ext["emotion"] and words(ext["emotion"]) <= 8:
        persona.append(f"Current mood: {ext['emotion']}.")
        flags["mood"] = True
    seen = set(persona) | set(rules)
    # Kalimat pertama dilewati hanya bila peran mencakup seluruh isinya; bila ada sisa sesudah koma/anak
    # kalimat ("…, who guards the gate."), kalimat utuh masuk Knowledge (review PR #17).
    # Kalimat utuh saja: Extracted Info kadang terpotong di tengah kalimat.
    skip_first = role is not None and role_is_whole(bio[0], role)
    knowledge = [x for x in (bio[1:] if skip_first else bio) if x[-1:] in ".!?" and x not in seen]
    return ({"who": card_v2.who(name, role), "persona": persona, "rules": rules, "knowledge": knowledge,
             "world": sentences(info.get("Location Description", "")), "partner": NPC_PARTNER}, flags)


def map_info(systems: list[str], info_rows: list[dict]) -> list[tuple[int, float]]:
    """Pasangkan system v1 NPC (persona asli) ke baris Generated_info: persis dulu, lalu difflib
    di antara kandidat bernama sama (pola map_to_info DATA-01). Wajib 1:1."""
    prompts = [squash(r.get("System Prompt", "")) for r in info_rows]
    exact, by_name = {}, collections.defaultdict(list)
    for i, p in enumerate(prompts):
        exact.setdefault(p, i)
        by_name[a.npc_name(p)].append(i)
    out = []
    for sys_text in systems:
        s = squash(sys_text)
        if s in exact:
            out.append((exact[s], 1.0))
            continue
        cands = by_name.get(a.npc_name(s))
        if not cands:
            raise InputError(f"persona NPC tanpa pasangan di {INFO_FILE} (nama {a.npc_name(s)!r})")
        best = max(cands, key=lambda i: (difflib.SequenceMatcher(None, prompts[i], s, autojunk=False).ratio(), -i))
        ratio = difflib.SequenceMatcher(None, prompts[best], s, autojunk=False).ratio()
        if ratio < NEAR_MATCH_MIN:
            raise InputError(f"persona NPC paling mirip di {INFO_FILE} hanya rasio {ratio:.3f}")
        out.append((best, min(ratio, 0.999999)))  # tidak persis selalu < 1.0, juga bila difflib memberi 1.0
    used = collections.Counter(i for i, _ in out)
    if any(c > 1 for c in used.values()):
        raise InputError(f"pemetaan {INFO_FILE} tidak 1:1 ({sum(c > 1 for c in used.values())} baris info dipakai > 1x)")
    return out


# ---------- aksi dan loss ----------

BOLD = re.compile(r"\*\*([^*\n]*\S[^*\n]*)\*\*")
WRAPPED = re.compile(r"\*[\[(]([^\[\]()*\n]*\S[^\[\]()*\n]*)[\])]\*")  # *[aksi]* atau *(aksi)*
# Placeholder/meta-instruksi generator NPC v2 ("[player name]", "[NPC responds …]"): bukan aksi.
PLACEHOLDER = re.compile(r"\[[^\[\]\n]*\b(?:player|npc|insert|name)\b[^\[\]\n]*\]", re.I)
BRACKET = re.compile(r"\[([^\[\]\n]*\S[^\[\]\n]*)\]")
UNDER = re.compile(r"(?<![\w*])_([^_\n]*[^\s_][^_\n]*)_(?![\w*])")
PAREN = re.compile(r"\(([^()\n]*\S[^()\n]*)\)")
STAR = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")
# Penekanan: satu kata berbintang di tengah kalimat ("what makes you think *I* fit", "if you *do* find").
EMPHASIS = re.compile(r"(?<=[A-Za-z,] )\*([A-Za-z']+)\*(?=[,.!?;:]+(?:\s|$)|\s+[a-z])")
FORM_TRANSFORMS = {"emphasis": "emphasis_unstarred", "merged": "actions_merged"}


FIRST_PERSON = {"i", "i'm", "i'd", "i'll", "i've", "me", "my", "mine", "myself",
                "we", "we're", "we'd", "we'll", "we've", "us", "our", "ours", "ourselves"}
THIRD_START = {"he", "she", "they", "it", "his", "her", "their", "its", "the", "a", "an", "another", "some"}


def _verb_3s(w: str) -> bool:
    return len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is", "'s"))


def paren_is_action(inner: str) -> bool:
    """Isi kurung berupa narasi/aksi, bukan ucapan (review kedua PR #17).

    Ucapan: ada kata ganti orang pertama atau diakhiri '?'. Aksi: diawali huruf kecil ("sighs"),
    subjek orang ketiga/artikel/posesif/gerund di awal ("He taps …", "Zed's eyes …", "Crying"),
    atau nama (≤ 2 kata kapital) + adverbia -ly opsional + kata kerja orang ketiga ("Zed quickly bows").
    Akhiran '.' tidak dipakai: narasi NPC sering berbentuk kalimat utuh ("(He taps the lantern twice.)").
    """
    toks = re.findall(r"[A-Za-z][A-Za-z']*", inner)
    if not toks:
        return False
    low = [t.lower() for t in toks]
    if any(t in FIRST_PERSON for t in low) or inner.rstrip().endswith("?"):
        return False
    if toks[0][0].islower():
        return True
    if low[0] in THIRD_START or low[0].endswith(("'s", "ing")):
        return True
    if len(toks) == 1:
        return _verb_3s(low[0])  # "(Nods)"
    i = 1
    while i < min(len(toks), 2) and toks[i][0].isupper():
        i += 1
    while i < len(toks) and low[i].endswith("ly"):
        i += 1
    return i < len(toks) and _verb_3s(low[i])


def _paren_standalone(m: re.Match) -> bool:
    """Kurung berdiri sendiri: di awal/akhir giliran atau di antara kalimat."""
    before, after = m.string[:m.start()].rstrip(), m.string[m.end():].lstrip()
    return ((not before or before[-1] in ".!?…\"*")
            and (not after or after[0].isupper() or after[0] in "\"*"))


def normalize_actions(text: str, paren_log: list | None = None) -> tuple[str, list[str]]:
    """Seragamkan bentuk aksi ke *aksi*. Hanya penanda yang berubah; isi ucapan tidak diubah.
    paren_log (opsional) menerima (isi, diubah?) untuk tiap kurung yang berdiri sendiri."""
    forms = []

    def paren(m):
        if not _paren_standalone(m):
            return False
        act = paren_is_action(m.group(1))
        if paren_log is not None:
            paren_log.append((m.group(1).strip(), act))
        return act

    def sub(form, pattern, check=None):
        nonlocal text
        hit = False

        def repl(m):
            nonlocal hit
            if check and not check(m):
                return m.group(0)
            hit = True
            return f"*{m.group(1).strip()}*"
        text = pattern.sub(repl, text)
        if hit:
            forms.append(form)
    sub("bold", BOLD)
    sub("wrapped", WRAPPED, lambda m: not PLACEHOLDER.fullmatch(f"[{m.group(1)}]"))
    sub("bracket", BRACKET, lambda m: not PLACEHOLDER.fullmatch(m.group(0)))
    sub("underscore", UNDER)
    sub("paren", PAREN, paren)
    unstarred = EMPHASIS.sub(lambda m: m.group(0) if _verb_3s(m.group(1).lower()) else m.group(1), text)
    if unstarred != text:  # "*sighs*" (kata kerja orang ketiga) tetap aksi
        text = unstarred
        forms.append("emphasis")
    merged = merge_adjacent_actions(text)
    if merged != text:
        text = merged
        forms.append("merged")
    return text, forms


def merge_adjacent_actions(text: str) -> str:
    """Aksi berdampingan (hanya spasi di antaranya) dengan total <= ACTION_MAX_WORDS kata menjadi satu aksi."""
    spans = list(STAR.finditer(text))
    groups, cur = [], spans[:1]
    for prev, m in zip(spans, spans[1:]):
        if text[prev.end():m.start()].strip():
            groups.append(cur)
            cur = [m]
        else:
            cur.append(m)
    if cur:
        groups.append(cur)
    for g in reversed(groups):
        parts = [m.group(1).strip() for m in g]
        if len(g) > 1 and sum(words(x) for x in parts) <= ACTION_MAX_WORDS:
            joined = ", ".join([x.rstrip(".,;!") for x in parts[:-1]] + parts[-1:])
            text = text[:g[0].start()] + f"*{joined}*" + text[g[-1].end():]
    return text


def action_nonconforming(text: str) -> bool:
    acts = STAR.findall(text)
    return len(acts) > 1 or any(words(x) > ACTION_MAX_WORDS for x in acts)


def convert_turns(source: str, turns: list[dict], paren_log: list | None = None
                  ) -> tuple[list[dict], list[str], collections.Counter]:
    """Kembalikan (giliran v2, transform, alasan loss:false). Giliran user hanya diseragamkan bentuknya."""
    out, transforms, reasons = [], [], collections.Counter()
    seen_user = False
    for m in turns:
        content, forms = normalize_actions(m["content"], paren_log)
        transforms += [FORM_TRANSFORMS.get(f, f"action_{f}_to_star") for f in forms]
        if m["role"] == "user":
            seen_user = True
            out.append({"role": "user", "content": content})
            continue
        reason = None
        if source == "npc_v2" and not seen_user:
            reason = "greeting"  # evaluasi dan simulator selalu dimulai dari pesan pemain
        elif PLACEHOLDER.search(content):
            reason = "placeholder"  # model tidak boleh belajar menulis "[player name]" apa adanya
        elif action_nonconforming(content):
            reason = "action_nonconforming"
        if reason:
            reasons[reason] += 1
            transforms.append(f"loss_false_{reason}")
        out.append({"role": "assistant", "content": content, "loss": reason is None})
    return out, transforms, reasons


def _dedup(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


# ---------- bangun ----------

def protected_ids(manifest_path: Path) -> set[str]:
    """Anggota valid dan test data-v1.0 (manifest DATA-03): tidak boleh hilang dari keluaran v2."""
    try:
        ids = json.loads(manifest_path.read_text(encoding="utf-8"))["ids"]
        out = {x for src in s1.SOURCES for sp in ("valid", "test") for x in ids[src][sp]}
    except FileNotFoundError:
        raise InputError(f"{manifest_path} tidak ada") from None
    except (json.JSONDecodeError, UnicodeDecodeError, KeyError, TypeError) as e:
        raise InputError(f"{manifest_path} tidak sah ({type(e).__name__}: {e})") from None
    if not out or not all(isinstance(x, str) for x in out):
        raise InputError(f"{manifest_path}: daftar ID valid/test kosong atau rusak")
    return out


def build(rows: dict[str, list[dict]], info_rows: list[dict], light_raw: dict[str, list[dict]],
          protected: set[str] = frozenset()):
    """Kembalikan (records per sumber, statistik per sumber tanpa token, baris dengan rules,
    kurung berdiri sendiri [(example_id, isi, diubah?)]).

    Baris yang tidak punya satu pun giliran layak target (semua loss:false) dibuang dan dicatat,
    kecuali anggota valid/test data-v1.0 (`protected`), yang membuat proses gagal.
    """
    records, stats, with_rules, parens = {}, {}, [], []
    npc_rows = rows["npc_v2"]
    mapping = map_info([r["messages"][0]["content"] for r in npc_rows], info_rows)
    for src in s1.SOURCES:
        recs, st = [], collections.Counter()
        reasons, forms, variants = collections.Counter(), collections.Counter(), collections.Counter()
        card_words, near_ratios, dropped, src_parens = [], [], [], []
        review = {"flagged_turns": collections.Counter(), "cut_ids": [], "cut_dropped_ids": [],
                  "protected_kept_ids": []}
        for k, r in enumerate(rows[src]):
            prov = r["provenance"]
            if src == "npc_v2":
                info_i, ratio = mapping[k]
                name = a.npc_name(squash(r["messages"][0]["content"]))
                if not name:
                    raise InputError(f"{r['example_id']}: nama NPC tidak terbaca dari system v1")
                parts, flags = npc_parts(name, info_rows[info_i])
                st["role_found"] += flags["role"]
                st["mood_available"] += flags["mood"]
                card_source = {"file": INFO_FILE, "row_index": info_i,
                               "content_sha256": a.text_hash(info_rows[info_i])}
                extra = []
                if ratio < 1.0:
                    extra.append("info_near_match")
                    near_ratios.append(ratio)
            else:
                table = light_raw.get(prov["file"])
                if table is None or prov["row_index"] >= len(table):
                    raise InputError(f"{r['example_id']}: baris mentah LIGHT {prov['file']}#{prov['row_index']} tidak ada")
                raw = table[prov["row_index"]]
                if a.text_hash(raw) != prov["content_sha256"]:
                    raise InputError(f"{r['example_id']}: hash baris mentah LIGHT tidak cocok dengan provenance DATA-02")
                parts = light_parts(raw)
                card_source = {"file": prov["file"], "row_index": prov["row_index"],
                               "content_sha256": prov["content_sha256"]}
                extra = []
            variant = card_v2.variant_for(r["example_id"])
            fields, summarized = fit_card(parts)
            st["mood_kept"] += "Current mood: " in fields.get("persona", "")
            card = card_v2.render_card(fields, variant)
            plog = []
            turns, t_actions, r_reasons = convert_turns(src, r["messages"][1:], plog)
            flagged = [i for i, m in enumerate(turns) if action_nonconforming(m["content"])]
            if flagged:
                review["flagged_turns"].update(turns[i]["role"] for i in flagged)
                if r["example_id"] in protected:
                    review["protected_kept_ids"].append(r["example_id"])
                    extra = extra + ["action_review"]
                else:
                    keep = flagged[0]
                    while keep and turns[keep - 1]["role"] != "assistant":
                        keep -= 1
                    plog = []
                    turns, t_actions, r_reasons = convert_turns(src, r["messages"][1:1 + keep], plog)
                    review["cut_ids"].append(r["example_id"])
                    extra = extra + ["cut_action_review"]
            if not any(validate_v2.is_target(m) for m in turns):
                if r["example_id"] in protected:
                    raise InputError(f"{r['example_id']} (anggota valid/test data-v1.0) tidak punya giliran target")
                (review["cut_dropped_ids"] if flagged else dropped).append(r["example_id"])
                continue
            transforms = ["card_v2"] + extra + (["summarized"] if summarized else []) \
                + (["rules_extracted"] if fields.get("rules") else []) + _dedup(t_actions)
            rec = {"example_id": r["example_id"], "source": src, "conversation_id": r["conversation_id"],
                   "split": r["split"], "language": "en",
                   "messages": [{"role": "system", "content": card}] + turns,
                   "provenance": {**{k: prov[k] for k in ("repo", "revision", "file", "row_index", "content_sha256")},
                                  "transforms": _dedup(prov["transforms"] + transforms),
                                  "template_variant": variant, "card_source": card_source}}
            recs.append(rec)
            src_parens += [(r["example_id"], inner, act) for inner, act in plog]
            variants[variant] += 1
            reasons.update(r_reasons)
            forms.update(f for f in t_actions if f.startswith("action_") or f in FORM_TRANSFORMS.values())
            wc = card_v2.word_count(card)
            card_words.append(wc)
            st["cards_under_60"] += wc < CARD_WORDS[0]
            st["cards_over_180"] += wc > CARD_WORDS[1]
            st["rows_summarized"] += summarized
            st["rows_with_knowledge"] += "knowledge" in fields
            if fields.get("rules"):
                st["rows_with_rules"] += 1
                st["rules_total"] += len(fields["rules"])
                with_rules.append((r["example_id"], fields["rules"]))
        a_turns = [m for rec in recs for m in rec["messages"] if m["role"] == "assistant"]
        targets = [words(m["content"]) for m in a_turns if validate_v2.is_target(m)]
        entry = {"rows_in": len(rows[src]), "rows": len(recs),
                 "rows_dropped_no_target": len(dropped), "rows_dropped_no_target_ids": dropped,
                 "splits": dict(sorted(collections.Counter(x["split"] for x in recs).items())),
                 "template_variant": {str(v): variants[v] for v in card_v2.VARIANTS},
                 "card_words": pdist(card_words), **{k: st[k] for k in (
                     "cards_under_60", "cards_over_180", "rows_summarized", "rows_with_rules", "rules_total",
                     "rows_with_knowledge")},
                 "actions_converted_messages": dict(sorted(forms.items())),
                 "paren_standalone": {"converted": sum(x[2] for x in src_parens),
                                      "kept_as_speech": sum(not x[2] for x in src_parens)},
                 "action_review": {"rule": "giliran user/assistant dengan > 1 aksi atau aksi > "
                                           f"{ACTION_MAX_WORDS} kata setelah penekanan dilepas dan aksi "
                                           "berdampingan digabung; dialog dipotong sebelum giliran itu, "
                                           "anggota valid/test data-v1.0 dipertahankan",
                                   "flagged_turns": {k: review["flagged_turns"][k] for k in ("user", "assistant")},
                                   "rows_cut": len(review["cut_ids"]) - len(review["cut_dropped_ids"]),
                                   "rows_cut_ids": [x for x in review["cut_ids"]
                                                    if x not in set(review["cut_dropped_ids"])],
                                   "rows_dropped_after_cut": len(review["cut_dropped_ids"]),
                                   "rows_dropped_after_cut_ids": review["cut_dropped_ids"],
                                   "protected_kept_for_review": len(review["protected_kept_ids"]),
                                   "protected_kept_for_review_ids": review["protected_kept_ids"]},
                 "assistant_turns": len(a_turns), "loss_true_turns": len(targets),
                 "loss_false_turns": dict(sorted(reasons.items())),
                 "target_words": pdist(targets)}
        if src == "npc_v2":
            entry.update({"role_found": st["role_found"], "mood_available": st["mood_available"],
                          "mood_kept_after_summary": st["mood_kept"],
                          "info_match": {"exact": len(recs) - len(near_ratios), "near": len(near_ratios),
                                         "near_min_ratio": round(min(near_ratios), 3) if near_ratios else None}})
        records[src], stats[src] = recs, entry
        parens += src_parens
    return records, stats, sorted(with_rules), parens


def pdist(values: list[int]) -> dict:
    """p10, median, p90 (peringkat terdekat), min, max."""
    if not values:
        return {"n": 0}
    v = sorted(values)
    pick = lambda p: v[max(0, math.ceil(p * len(v)) - 1)]  # noqa: E731
    return {"n": len(v), "min": v[0], "p10": pick(0.10), "median": statistics.median(v), "p90": pick(0.90),
            "max": v[-1]}


def token_check(records: dict[str, list[dict]], counter) -> dict:
    out = {}
    for src, recs in records.items():
        counts = counter([s1.render_chat(r["messages"]) for r in recs])
        over = [r["example_id"] for r, c in zip(recs, counts) if c > MAX_SEQ_LEN]
        out[src] = {"conversation_tokens": pdist(counts), f"rows_over_{MAX_SEQ_LEN}": len(over),
                    f"rows_over_{MAX_SEQ_LEN}_ids": over}
    return out


# ---------- artefak pendamping ----------

def example_doc() -> dict:
    cards = {str(v): card_v2.render_card(card_v2.EXAMPLE_FIELDS, v) for v in card_v2.VARIANTS}
    return {
        "task": "DATA-05", "schema": "card-v2",
        "note": "Persona fiktif buatan DATA-05 (bukan dari NPC v2, LIGHT, atau evaluation/cases.jsonl).",
        "inputs": {"name": card_v2.EXAMPLE_NAME, "role": card_v2.EXAMPLE_ROLE},
        "fields": card_v2.EXAMPLE_FIELDS,
        "cards": cards,
        "card_words": {v: card_v2.word_count(c) for v, c in cards.items()},
        "variant_rule": "int(sha256(example_id UTF-8).hexdigest(), 16) % 3 + 1 (card_v2.variant_for). "
                        "Test DATA-09 dan kasus QA-05 memakai varian 1.",
        "field_rules": "who = '{name}, {role}' atau '{name}'; field tanpa nilai dihilangkan; satu baris per field; "
                       "rules satu kalimat per butir.",
        "row_schema": {"fields": sorted(validate_v2.REQUIRED_FIELDS), "language": "en",
                       "assistant_message": {"role": "assistant", "content": "...", "loss": True},
                       "loss": "opsional di assistant, tanpa loss = true; false = konteks, tidak ikut loss; "
                               "dilarang di role lain; sapaan pembuka NPC wajib loss:false eksplisit"},
        "validator": "data/scripts/validate_v2.py (kartu: card_v2.parse_card)",
    }


def rules_sample(with_rules: list[tuple[str, list[str]]]) -> tuple[list[str], str]:
    """Sampel dari set rules unik (persona LIGHT berulang), dibagi rata NPC v2 dan LIGHT."""
    uniq = {}
    for eid, rules in with_rules:  # with_rules terurut, jadi ID pertama per set rules deterministik
        uniq.setdefault(tuple(rules), eid)
    by_src = collections.defaultdict(list)
    for rules, eid in sorted(uniq.items(), key=lambda kv: kv[1]):
        by_src[eid.split(":")[0]].append((eid, list(rules)))
    rng = random.Random(RULES_SAMPLE_SEED)
    quota = {"npc_v2": (RULES_SAMPLE_SIZE + 1) // 2, "light": RULES_SAMPLE_SIZE // 2}
    pick = []
    for src in s1.SOURCES:  # sisa kuota satu sumber dipakai sumber lain
        k = min(len(by_src[src]), quota[src])
        pick += rng.sample(by_src[src], k)
        other = "light" if src == "npc_v2" else None
        if other:
            quota[other] += quota[src] - k
    pick = sorted(pick)
    lines = [f"# DATA-05 · {len(pick)} contoh rules acak (seed {RULES_SAMPLE_SEED})", "",
             "Berisi teks dataset: berkas ini diabaikan Git. Cek: apakah setiap butir kebiasaan/larangan yang",
             "jelas dan berlaku sekarang, bukan fakta masa lalu?", ""]
    for eid, rules in pick:
        lines.append(f"## {eid}")
        lines += [f"- {x}" for x in rules] + [""]
    return [e for e, _ in pick], "\n".join(lines)


def paren_sample(parens: list[tuple[str, str, bool]]) -> tuple[dict, str]:
    """Sampel kurung berdiri sendiri: PAREN_SAMPLE_SIZE yang tetap (ucapan) dan yang diubah (aksi)."""
    rng = random.Random(RULES_SAMPLE_SEED)
    groups = {"kept_as_speech": [x for x in parens if not x[2]], "converted": [x for x in parens if x[2]]}
    pick = {k: sorted(rng.sample(v, min(len(v), PAREN_SAMPLE_SIZE))) for k, v in groups.items()}
    lines = [f"# DATA-05 · sampel kurung berdiri sendiri (seed {RULES_SAMPLE_SEED})", "",
             "Berisi teks dataset: berkas ini diabaikan Git. Cek: 'tetap' harus ucapan, 'diubah' harus aksi/narasi.", ""]
    for k, title in (("kept_as_speech", "Tetap (ucapan)"), ("converted", "Diubah menjadi *aksi*")):
        lines += [f"## {title}: {len(pick[k])} dari {len(groups[k])}", ""]
        lines += [f"- {eid}: ({inner})" for eid, inner, _ in pick[k]] + [""]
    return {k: [eid for eid, _, _ in v] for k, v in pick.items()}, "\n".join(lines)


# ---------- I/O ----------

def load_raw() -> tuple[list[dict], dict[str, list[dict]]]:
    """Data mentah terkunci DATA-01. Raise InputError bila checksum tidak cocok atau berkas hilang."""
    import pyarrow.parquet as pq

    if not n1.check_raw(n1.NPC_KEY, [INFO_FILE]) or not n1.check_raw(n1.LIGHT_KEY, list(n1.LIGHT_FILES.values())):
        raise InputError("checksum data mentah tidak cocok atau berkas hilang; jalankan audit_sources.py (DATA-01)")
    with open(n1.raw_path(n1.NPC_KEY, INFO_FILE), encoding="utf-8") as f:
        try:
            info = [json.loads(line) for line in f if line.strip()]
        except json.JSONDecodeError as e:
            raise InputError(f"{INFO_FILE} bukan JSONL yang sah: {e}") from None
    light = {fname: pq.read_table(n1.raw_path(n1.LIGHT_KEY, fname)).to_pylist() for fname in n1.LIGHT_FILES.values()}
    return info, light


def stage_jsonl(path: Path, records: list[dict],
                greeting_sources=validate_v2.GREETING_SOURCES) -> tuple[Path, str]:
    tmp = atomic.stage_text(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
    written = validate_v2.read_jsonl(tmp)
    bad = validate_v2.validate_rows(written, greeting_sources) if written else [(0, ["empty"])]
    if bad:
        first = "; ".join(f"baris {i}: {', '.join(e)}" for i, e in bad[:3])
        tmp.unlink(missing_ok=True)
        raise InputError(f"{path.name}: {len(bad)} baris ditolak validate_v2 ({first})")
    return tmp, a.sha256_file(tmp)


def run(in_dir: Path = IN_DIR, data02_stats: Path = DATA02_STATS, out_dir: Path = OUT_DIR,
        stats_path: Path = STATS_PATH, example_path: Path = EXAMPLE_PATH,
        rules_sample_path: Path = RULES_SAMPLE_PATH, manifest_path: Path = DATA03_MANIFEST,
        paren_sample_path: Path = PAREN_SAMPLE_PATH, raw_loader: Callable = load_raw,
        tokenizer: Callable = s1.load_tokenizer) -> dict:
    rows, in_shas = s1.load_inputs(in_dir, data02_stats)
    protected = protected_ids(manifest_path)
    info_rows, light_raw = raw_loader()
    records, stats, with_rules, parens = build(rows, info_rows, light_raw, protected)
    counter, tok_info = tokenizer()
    if counter is None:
        raise InputError(f"tokenizer Qwen tidak tersedia ({tok_info.get('reason')}); batas {MAX_SEQ_LEN} token tidak bisa dicek")
    tokens = token_check(records, counter)
    over = {src: t[f"rows_over_{MAX_SEQ_LEN}"] for src, t in tokens.items() if t[f"rows_over_{MAX_SEQ_LEN}"]}
    if over:
        raise InputError(f"percakapan melebihi {MAX_SEQ_LEN} token: {over}")
    sample_ids, sample_md = rules_sample(with_rules)
    paren_ids, paren_md = paren_sample(parens)
    staged: list[tuple[Path, Path]] = []
    try:
        for src in s1.SOURCES:
            out = out_dir / f"{src}.jsonl"
            tmp, sha = stage_jsonl(out, records[src])
            staged.append((tmp, out))
            stats[src].update(tokens[src])
            stats[src]["output"] = {"path": f"data/processed_v2/{src}.jsonl", "sha256": sha}
        doc = {"task": "DATA-05",
               "inputs": {"data02_sha256": in_shas,
                          "raw": {k: a.SOURCES[k]["revision"] for k in (n1.NPC_KEY, n1.LIGHT_KEY)}},
               "card_words_target": list(CARD_WORDS), "action_max_words": ACTION_MAX_WORDS,
               "max_seq_len": MAX_SEQ_LEN, "tokenizer": tok_info,
               "rules_sample": {"seed": RULES_SAMPLE_SEED, "example_ids": sample_ids,
                                "path": "data/samples/DATA-05-rules-sample.md (diabaikan Git)"},
               "paren_sample": {"seed": RULES_SAMPLE_SEED, "example_ids": paren_ids,
                                "path": "data/samples/DATA-05-paren-sample.md (diabaikan Git)"},
               **stats}
        staged.append((atomic.stage_text(stats_path, atomic.dump_json(doc)), stats_path))
        staged.append((atomic.stage_text(example_path, atomic.dump_json(example_doc())), example_path))
        staged.append((atomic.stage_text(rules_sample_path, sample_md), rules_sample_path))
        staged.append((atomic.stage_text(paren_sample_path, paren_md), paren_sample_path))
        atomic.commit_all(staged)  # rollback sendiri jika gagal di tengah
    except BaseException:
        atomic.discard(tmp for tmp, _ in staged)
        raise
    return doc


NOTHING_CHANGED = "tidak ada berkas yang diubah"


def main(args: list[str], **kwargs) -> int:
    if args:
        print("pemakaian: normalize_v2.py (tanpa argumen; kedua sumber selalu diproses bersama)")
        return 1
    try:
        doc = run(**kwargs)
    except Exception as e:  # noqa: BLE001 - pesan jelas, bukan traceback
        msg = str(e) if isinstance(e, InputError) else f"{type(e).__name__}: {e}"
        print(f"GAGAL: {msg}. {NOTHING_CHANGED}")
        return 1
    for src in s1.SOURCES:
        st = doc[src]
        print(json.dumps({src: {k: st[k] for k in ("rows", "template_variant", "card_words", "loss_true_turns",
                                                   "loss_false_turns", "target_words", "rows_with_rules")}},
                         ensure_ascii=False))
    print("BERHASIL: diganti processed_v2/*.jsonl, DATA-05-stats.json, DATA-05-kartu-contoh.json, "
          "samples/DATA-05-rules-sample.md, samples/DATA-05-paren-sample.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
