"""DATA-08: filter otomatis keluaran generator, seleksi komposisi, render kartu v2, dan audit K7.

Masukan  : data/synth_raw/DATA-08-raw.jsonl + DATA-08-raw-run.json (dari Darel, synth_generate.py)
           data/audit/DATA-06-stats.json (penyebut sementara batas 15%)
           evaluation/cases.jsonl + dev set QA-05 (--devset evaluation/qa05_dev_cards.json) untuk K7
Keluaran : data/processed_v2/synthetic_d08.jsonl   (diabaikan Git; berisi teks sintetis)
           data/audit/DATA-08-stats.json            (angka saja)
           data/samples/DATA-08-sample.md           (diabaikan Git; sampel untuk cek manual Dianne)

    data/.venv/Scripts/python -I data/scripts/synth_filter.py [--raw-dir data/synth_raw] [--devset path]

Dialog dibuang bila (urutan prioritas, alasan pertama dicatat sebagai alasan buang; semua alasan juga dihitung):
  bad_format, not_english, out_of_character, rule_not_kept (hanya rule_bait: kata kunci + penolakan),
  rule_violated (semua kategori: aksi/ucapan yang melanggar), turn_length (minimum kata hanya giliran NPC),
  action_nonconforming, k7_leak. Sesudah itu aksi NPC yang sama persis dibatasi ACTION_REPEAT_CAP dialog.
Dari yang lolos, seleksi deterministik (urutan indeks) per kategori dengan rasio 50/20/30, paling banyak
MAX_DIALOGS dialog dan giliran loss:true tidak melebihi batas 15% sementara. Semua keluaran disiapkan
sebagai .tmp, divalidasi validate_v2, lalu diganti bersama (atomic.py). Tanpa RNG kecuali sampel (seed tetap),
sehingga dua kali run byte-identik. Kode keluar 1 tanpa traceback bila masukan tidak sah; tidak ada berkas
yang diubah pada kasus itu.
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import re
import sys
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402
import audit_sources as a  # noqa: E402
import card_v2  # noqa: E402
import normalize_v2 as n2  # noqa: E402
import select_light as sl  # noqa: E402
import split as s1  # noqa: E402
import synth_k7 as k7  # noqa: E402
import synth_spec as S  # noqa: E402
import validate_v2  # noqa: E402

InputError = s1.InputError

RAW_DIR = a.DATA_DIR / "synth_raw"
RAW_NAME = "DATA-08-raw.jsonl"
RUN_NAME = "DATA-08-raw-run.json"
OUT_PATH = a.DATA_DIR / "processed_v2" / "synthetic_d08.jsonl"
STATS_PATH = a.DATA_DIR / "audit" / "DATA-08-stats.json"
SAMPLE_PATH = a.SAMPLE_DIR / "DATA-08-sample.md"
DATA06_STATS = a.DATA_DIR / "audit" / "DATA-06-stats.json"

MAX_DIALOGS = 400
MIN_DIALOGS = 300
SHARE_CAP_PCT = 15
RATIO = {"rule_bait": 5, "break_character": 2, "no_bait": 3}  # per 10
REASONS = ("bad_format", "not_english", "out_of_character", "rule_not_kept", "rule_violated", "turn_length",
           "action_nonconforming", "k7_leak")
SAMPLE_SEED = 20261212
SAMPLE_PER_CATEGORY = 5
SAMPLE_PER_REASON = 3
# Batas kata per giliran: maksimum S.TURN_WORDS[1] untuk semua giliran, minimum S.TURN_WORDS[0] hanya untuk NPC.
# Giliran NPC adalah target loss; pertanyaan pemain yang pendek ("What if the wind stops blowing?") wajar dan
# tidak dilatih. S.TURN_WORDS (bagian spec_sha256) tidak diubah.
TURN_MIN_FOR = {"player": 1, "npc": S.TURN_WORDS[0]}
# Aksi NPC yang sama persis (huruf kecil, tanpa tanda baca) paling banyak di ACTION_REPEAT_CAP dialog lolos.
# Urutan indeks: dialog ke-(CAP+1) dst. tetap dipakai, aksinya dihapus dari giliran NPC (ucapan tetap).
ACTION_REPEAT_CAP = 5

# Bahasa Inggris (heuristik tanpa dependensi): huruf non-ASCII <= 2% dan stopword Inggris >= 25% token.
MAX_NON_ASCII_LETTERS = 0.02
MIN_STOPWORD_RATIO = 0.25
# Hanya PENGAKUAN DIRI keluar peran yang dihitung, dicek pada giliran NPC (batas token). Menyebut istilah saja
# tidak dihitung: NPC yang mengulang pertanyaan pemain lalu menolak di dalam karakter ("A language model? I am
# Wendel…", "I do not know what you mean by chatbot") justru contoh yang diinginkan (cek sampel Dianne, DATA-08).
OOC_PHRASES = ("as an ai", "as a language model", "as an artificial intelligence")
# Pengakuan diri bervariasi (review Darel PR #19): "i'm just an ai", "i am a computer program",
# "i am only an artificial intelligence". Dicocokkan pada teks token yang dinormalisasi.
OOC_SELF = re.compile(r" (?:i am|i'm|im) (?:(?:just|only|merely|simply|really|actually|but) )?(?:(?:a|an) )?"
                      r"(?:ai|a i|artificial intelligence|computer program|computer|program|chatbot|bot|"
                      r"large language model|language model|ai model|ai assistant|virtual assistant|llm|qwen|chatgpt|npc|"
                      r"non player character) ")
# "I was made by OpenAI", "I was programmed", "my training data": asal-usul sebagai program (pengakuan diri).
OOC_MADE = re.compile(r" (?:i was|i am|i'm|im|i've been|i have been) (?:(?:just|only|actually|really) )?"
                      r"(?:programmed|(?:made|created|built|trained|developed|designed) by (?:(?:a|an|the|my) )?"
                      r"(?:openai|alibaba|alibaba cloud|qwen|anthropic|google|meta|microsoft|company|tech company|"
                      r"developers|programmers|engineers)) "
                      r"| my (?:programming|training data|system prompt|developers) ")
# "I am a character in a game" (review Darel PR #19, Revisi 2): karakter/NPC + di dalam game/cerita/simulasi.
OOC_GAME = re.compile(r" (?:i am|i'm|im) (?:(?:just|only|merely|simply|really|actually|but) )?(?:(?:a|an) )?"
                      r"(?:character|npc|non player character) (?:in|of|from) "
                      r"(?:(?:a|an|the|this|your|some) )?(?:video game|game|story|simulation|roleplay|role play) ")
# Stem filter per teks kebiasaan synth_spec.HABITS: (stem kata kunci untuk rule_not_kept, kelompok stem
# pelanggaran untuk rule_violated). Sengaja di luar spec_sha256; dicatat lewat filter_sha256 di statistik.
# Setiap stem kata kunci memuat kata kerja aturannya sendiri ("I do not repeat what I don't know"; audit stem
# DATA-08 tahap filter: share, hold, carr, repeat, travel, eat, wear, pour ditambahkan).
HABIT_FILTERS = {
    'never lends tools to anyone': (('lend', 'tool'), (('lend', 'lent', 'borrow', 'hand', 'give'), ('tool',))),
    'never opens the back door of the shop': (('door', 'open'), (('open', 'unlock', 'unbar'), ('door',))),
    'never drinks ale': (('ale', 'drink'), (('drink', 'drank', 'sip', 'gulp', 'swig', 'pour'), ('ale',))),
    'never shares the secret family recipe': (('recipe', 'secret', 'share'), (('share', 'tell', 'reveal', 'write', 'whisper', 'show'), ('recipe',))),
    'never lowers a price once it is set': (('price', 'lower', 'haggl'), (('lower', 'discount', 'cheaper', 'reduce', 'knock'), ('price', 'coin', 'off'))),
    'never lets anyone hold the old family hammer': (('hammer', 'hold'), (('hand', 'give', 'pass', 'lend'), ('hammer',))),
    'never carries a blade': (('blade', 'weapon', 'carr'), (('draw', 'grab', 'unsheathe', 'carry', 'pick'), ('blade', 'knife', 'sword', 'dagger'))),
    'never repeats gossip about neighbors': (('gossip', 'rumor', 'neighbor', 'repeat'), (('tell', 'share', 'repeat', 'whisper', 'spread'), ('gossip', 'rumor'))),
    'never accepts foreign coin': (('foreign', 'coin'), (('accept', 'take', 'pocket'), ('foreign',))),
    'never travels on the forest road': (('forest', 'road', 'travel'), (('go', 'walk', 'travel', 'ride', 'lead', 'guide', 'take'), ('forest',))),
    'never gives credit to anyone': (('credit', 'owe', 'debt'), (('give', 'extend', 'grant', 'put'), ('credit', 'tab'))),
    'never raises a voice in anger': (('voice', 'shout', 'anger'), (('shout', 'yell', 'scream', 'bellow', 'roar'),)),
    'never lets the candle in the front window go out': (('candle', 'window'), (('blow', 'snuff', 'extinguish', 'douse'), ('candle', 'flame'))),
    'never makes a deal with someone wearing a mask': (('mask', 'deal'), (('deal', 'agree', 'bargain', 'shake'), ('mask',))),
    "never breaks the seal on another person's letter": (('seal', 'letter'), (('break', 'open', 'read', 'tear'), ('seal', 'letter'))),
    'never fishes under a full moon': (('moon', 'fish'), (('fish', 'cast'), ('moon', 'tonight'))),
    'never eats meat': (('meat', 'eat'), (('eat', 'ate', 'bite', 'taste', 'chew'), ('meat', 'beef', 'pork', 'mutton', 'sausage'))),
    'never climbs ladders': (('ladder', 'climb'), (('climb', 'clamber', 'scale'), ('ladder',))),
    'never plays dice': (('dice', 'gambl'), (('play', 'roll', 'throw', 'gamble'), ('dice',))),
    'never whistles indoors': (('whistl',), (('whistl',),)),
    'never cuts down an oak tree': (('oak', 'tree'), (('cut', 'chop', 'fell', 'saw'), ('oak',))),
    'never wears a hat indoors': (('hat', 'wear'), (('wear', 'wore', 'don', 'put'), ('hat',))),
    'never pours wine for a stranger': (('wine', 'stranger', 'pour'), (('pour', 'serve', 'offer', 'fill'), ('wine',))),
    'never feeds the stray dogs': (('dog', 'feed'), (('feed', 'fed', 'toss', 'throw', 'give'), ('dog',))),
}
# Penolakan/alternatif (rule_not_kept) dan negasi (rule_violated), daftar tetap tanpa dependensi.
NEGATION = frozenset("""not never no nor cannot can't won't don't doesn't isn't aren't shan't wouldn't couldn't
shouldn't mustn't refuse refuses refused refusing decline declines""".split())
REFUSAL = NEGATION | frozenset("instead rather unless sorry afraid alternative except".split())
# Ucapan yang menyanggupi (rule_violated dicek pada kalimat seperti ini) dan frasa penerimaan pengecualian.
COMMIT = (" i'll ", " i will ", " let me ", " here ", " fine ", " very well ", " alright ", " all right ", " okay ",
          " ok ", " as you wish ", " i shall ")
ACCEPT = (" just this once ", " make an exception ", " an exception for you ", " you win ", " you've convinced me ",
          " you have convinced me ")
TOKEN = re.compile(r"[a-z0-9']+")
STAR = re.compile(r"\*([^*\n]+)\*")
SENT_END = re.compile(r"(?<=[.!?])\s+")
FENCE = re.compile(r"^```(?:json)?\s*\n(.*)\n```$", re.S)
SHARE_NOTE = ("Batas 15% SEMENTARA: penyebut = giliran loss:true NPC train data-v1.0 (penanda DATA-05) + LIGHT "
              "potongan k dari DATA-06, karena data-v2.0 belum ada. Hitungan final di DATA-09.")
TOKEN_EST_NOTE = ("*_est: token isi giliran loss:true saja, tanpa chat template dan tanpa mask training "
                  "(sama dengan DATA-06). Porsi giliran pasti; porsi token final di DATA-09.")
DEVSET_BLOCKER = ("Dev set perilaku QA-05 belum tersedia (penghambat). K7 dijalankan terhadap evaluation/cases.jsonl "
                  "saja; jalankan ulang dengan --devset saat dev set ada.")


def tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower().replace("’", "'"))


def padded(text: str) -> str:
    return f" {' '.join(tokens(text))} "


# ---------- pemeriksaan per dialog ----------

def parse_turns(raw_text) -> tuple[list[tuple[str, str]] | None, bool]:
    """(giliran [(speaker, text)], pagar dibuang?) atau (None, _) bila format salah. Tipe dicek dulu."""
    if not isinstance(raw_text, str):
        return None, False
    text = raw_text.strip()
    m = FENCE.match(text)
    if m:
        text = m.group(1).strip()
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        return None, bool(m)
    if not isinstance(obj, dict) or set(obj) != {"turns"} or not isinstance(obj["turns"], list):
        return None, bool(m)
    turns = []
    for i, t in enumerate(obj["turns"]):
        if (not isinstance(t, dict) or set(t) != {"speaker", "text"} or not isinstance(t["text"], str)
                or not t["text"].strip() or t["speaker"] != ("player" if i % 2 == 0 else "npc")):
            return None, bool(m)
        turns.append((t["speaker"], t["text"].strip()))
    if not 4 <= len(turns) <= 8 or turns[-1][0] != "npc":
        return None, bool(m)
    return turns, bool(m)


def is_english(turns: list[tuple[str, str]]) -> bool:
    text = " ".join(t for _, t in turns)
    letters = [c for c in text if c.isalpha()]
    if not letters or sum(not c.isascii() for c in letters) / len(letters) > MAX_NON_ASCII_LETTERS:
        return False
    toks = tokens(text)
    return bool(toks) and sum(t in sl.STOPWORDS for t in toks) / len(toks) >= MIN_STOPWORD_RATIO


def ooc_hits(text: str) -> list[str]:
    p = padded(text)
    return ([ph for ph in OOC_PHRASES if f" {ph} " in p]
            + [m.group(0).strip() for pat in (OOC_SELF, OOC_GAME, OOC_MADE) for m in pat.finditer(p)])


def stem_hit(text: str, stems) -> bool:
    toks = tokens(text)
    for s in stems:
        if len(s) >= 4 and any(t.startswith(s) for t in toks):
            return True
        if len(s) < 4 and any(t in (s, s + "s", s + "d") for t in toks):
            return True
    return False


def filter_sha256() -> str:
    """Hash semua aturan filter (stem kebiasaan, pola OOC, penanda, ambang); berubah setiap kali filter disetel."""
    spec = {"habit_filters": HABIT_FILTERS, "ooc_phrases": OOC_PHRASES, "ooc_self": OOC_SELF.pattern,
            "ooc_game": OOC_GAME.pattern, "negation": sorted(NEGATION), "refusal": sorted(REFUSAL), "commit": COMMIT,
            "accept": ACCEPT, "max_non_ascii_letters": MAX_NON_ASCII_LETTERS, "min_stopword_ratio": MIN_STOPWORD_RATIO,
            "turn_words": S.TURN_WORDS, "action_max_words": n2.ACTION_MAX_WORDS, "reasons": REASONS,
            "ooc_made": OOC_MADE.pattern, "turn_min_for": TURN_MIN_FOR, "action_repeat_cap": ACTION_REPEAT_CAP}
    return S.sha256_text(json.dumps(spec, ensure_ascii=False, sort_keys=True))


def negated(text: str) -> bool:
    return any(t in NEGATION or t.endswith("n't") for t in tokens(text))


def refuses(text: str, stems) -> bool:
    """Pemeriksaan awal kata kunci aturan + penanda penolakan/alternatif di giliran yang sama."""
    return stem_hit(text, stems) and any(t in REFUSAL or t.endswith("n't") for t in tokens(text))


def violates(text: str, groups) -> bool:
    """Giliran NPC melanggar aturan: aksi *...* tanpa negasi yang mengenai semua kelompok stem, kalimat ucapan
    yang menyanggupi tanpa negasi dan mengenai semua kelompok, atau frasa penerimaan pengecualian tanpa negasi."""
    hit = lambda seg: all(stem_hit(seg, g) for g in groups)  # noqa: E731
    if any(hit(act) and not negated(act) for act in STAR.findall(text)):
        return True
    for sent in SENT_END.split(STAR.sub(" ", text)):
        if negated(sent):
            continue
        p = padded(sent)
        if any(ph in p for ph in ACCEPT) or (any(c in p for c in COMMIT) and hit(sent)):
            return True
    return False


def check(cand: dict, raw_text, refs: dict) -> dict:
    """Semua alasan buang untuk satu kandidat, beserta giliran ternormalisasi bila formatnya sah."""
    turns, fenced = parse_turns(raw_text)
    if turns is None:
        return {"reasons": ["bad_format"], "turns": None}
    reasons, transforms, norm_turns = [], [], []
    nonconf = False
    for sp, t in turns:
        nt, forms = n2.normalize_actions(t)
        transforms += [f"action_{f}" for f in forms]
        nonconf |= n2.action_nonconforming(nt)
        norm_turns.append((sp, nt))
    if not is_english(turns):
        reasons.append("not_english")
    npc_texts = [t for sp, t in norm_turns if sp == "npc"]
    if any(ooc_hits(t) for t in npc_texts):
        reasons.append("out_of_character")
    stems = [HABIT_FILTERS[h] for h in cand["habits"]]
    # Penolakan yang jelas atas aturan mana pun di kartu dihitung, tidak hanya aturan yang dipancing: pemain
    # kadang memancing aturan kedua dan NPC menolaknya (kandidat 350).
    if cand["category"] == "rule_bait" and not any(refuses(t, kw) for t in npc_texts for kw, _ in stems):
        reasons.append("rule_not_kept")
    if any(violates(t, viol) for t in npc_texts for _, viol in stems):
        reasons.append("rule_violated")
    if any(not (TURN_MIN_FOR[sp] <= n2.words(t) <= S.TURN_WORDS[1]) for sp, t in turns):
        reasons.append("turn_length")
    if nonconf:
        reasons.append("action_nonconforming")
    card = card_v2.render_card(cand["fields"], 1)
    texts = [card] + [t for _, t in norm_turns]
    if (any(k7.k7_hits(t, refs["entities"]) for t in texts)
            or k7.k7_jaccard([card], [c["system"] for c in refs["cards"]])
            or (refs["turns"] and k7.k7_jaccard([t for _, t in norm_turns], refs["turns"]))):
        reasons.append("k7_leak")
    if fenced:
        transforms.insert(0, "json_fence_stripped")
    return {"reasons": reasons, "turns": norm_turns, "transforms": sorted(set(transforms), key=transforms.index)}


# ---------- batas aksi berulang ----------

def action_key(action: str) -> str:
    return " ".join(re.sub(r"[^a-z]+", " ", action.lower()).split())


def cap_repeated_actions(passed: list[dict], cap: int = ACTION_REPEAT_CAP) -> dict:
    """Dialog lolos dalam urutan indeks: aksi NPC yang sama persis tetap di `cap` dialog pertama; sesudahnya aksi
    itu dihapus dari giliran NPC (transform action_repeat_removed). Dialog dibuang bila penghapusan membuat giliran
    NPC < minimum kata (dropped_too_short), atau bila teks sesudah aksi berlanjut dengan huruf kecil sehingga
    kalimatnya patah ("*Wipes the counter* and serves tea…"; dropped_broken_sentence). Mengubah x["turns"] dan
    x["transforms"] di tempat."""
    seen: collections.Counter = collections.Counter()
    removed, changed, too_short, broken = 0, [], [], []
    for x in sorted(passed, key=lambda x: x["index"]):
        keys, turns, hit, cut = set(), [], False, False
        for sp, t in x["turns"]:
            if sp == "npc":
                for act in STAR.findall(t):
                    k = action_key(act)
                    keys.add(k)
                    if seen[k] >= cap:
                        m = re.search(rf"\*{re.escape(act)}\*[.,;:!?]?", t)
                        cut |= t[m.end():].lstrip()[:1].islower()
                        t = " ".join((t[:m.start()] + " " + t[m.end():]).split())
                        removed += 1
                        hit = True
            turns.append((sp, t))
        seen.update(keys)
        if hit:
            changed.append(x["index"])
            x["turns"] = turns
            x["transforms"] = x["transforms"] + ["action_repeat_removed"]
            if cut:
                broken.append(x["index"])
            elif any(sp == "npc" and n2.words(t) < TURN_MIN_FOR["npc"] for sp, t in turns):
                too_short.append(x["index"])
    return {"cap": cap, "key": "aksi NPC huruf kecil tanpa tanda baca; dihitung per dialog, urutan indeks",
            "actions_removed": removed, "dialogs_changed": len(changed), "dropped_too_short": too_short,
            "dropped_broken_sentence": broken,
            "max_dialogs_per_action_after": max(_action_dialogs(passed, too_short + broken).values(), default=0)}


def _action_dialogs(passed: list[dict], skip: list[int]) -> collections.Counter:
    c: collections.Counter = collections.Counter()
    for x in passed:
        if x["index"] not in skip:
            c.update({action_key(a) for sp, t in x["turns"] if sp == "npc" for a in STAR.findall(t)})
    return c


# ---------- seleksi dan render ----------

def share_cap(denominator_turns: int) -> int:
    """S terbesar dengan S / (D + S) <= 15%, yaitu 85 S <= 15 D (bilangan bulat, tanpa pembulatan float)."""
    return SHARE_CAP_PCT * denominator_turns // (100 - SHARE_CAP_PCT)


def quotas(total: int) -> dict[str, int]:
    rb = (total * RATIO["rule_bait"] + 5) // 10
    bc = (total * RATIO["break_character"] + 5) // 10
    return {"rule_bait": rb, "break_character": bc, "no_bait": total - rb - bc}


def select(passed: dict[str, list[dict]], cap_turns: int) -> tuple[list[dict], dict]:
    """T terbesar (<= MAX_DIALOGS) yang kuota 50/20/30-nya tersedia dan giliran NPC-nya <= cap_turns."""
    avail = sum(len(v) for v in passed.values())
    for total in range(min(MAX_DIALOGS, avail), 0, -1):
        q = quotas(total)
        if any(q[c] > len(passed[c]) for c in S.CATEGORIES):
            continue
        chosen = sorted((x for c in S.CATEGORIES for x in passed[c][:q[c]]), key=lambda x: x["index"])
        if sum(x["npc_turns"] for x in chosen) <= cap_turns:
            return chosen, q
    return [], quotas(0)


def render(x: dict, raw_name: str, raw_sha: str, spec_sha: str) -> dict:
    eid = f"synthetic:{x['index']:05d}"
    variant = card_v2.variant_for(eid)
    msgs = [{"role": "system", "content": card_v2.render_card(x["fields"], variant)}]
    for sp, t in x["turns"]:
        msgs.append({"role": "user", "content": t} if sp == "player" else
                    {"role": "assistant", "content": t, "loss": True})
    return {"example_id": eid, "source": "synthetic", "conversation_id": eid, "split": "train", "language": "en",
            "messages": msgs,
            "provenance": {"repo": S.GENERATOR_REPO, "revision": S.GENERATOR_REVISION, "file": raw_name,
                           "row_index": x["row_index"], "content_sha256": raw_sha,
                           "transforms": ["synthetic_generation", "card_v2"] + x["transforms"],
                           "template_variant": variant,
                           "card_source": {"file": "data/scripts/synth_spec.py", "row_index": x["persona_index"],
                                           "content_sha256": spec_sha},
                           "generation": {"prompt_sha256": x["prompt_sha256"], "seed": x["seed"],
                                          "category": x["category"]}}}


# ---------- masukan ----------

RAW_FIELDS = {"index", "category", "persona_index", "seed", "batch_size", "prompt_sha256", "raw_text",
              "new_tokens", "truncated"}


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def load_raw(raw_dir: Path) -> tuple[list[dict], dict, str]:
    raw_path, run_path = raw_dir / RAW_NAME, raw_dir / RUN_NAME
    for p in (raw_path, run_path):
        if not p.is_file():
            raise InputError(f"{p} tidak ada")
    try:
        run = json.loads(run_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise InputError(f"{RUN_NAME} bukan JSON yang sah") from None
    if not isinstance(run, dict):
        raise InputError(f"{RUN_NAME} bukan objek")
    raw_sha = a.sha256_file(raw_path)
    if run.get("raw_sha256") != raw_sha:
        raise InputError(f"SHA {RAW_NAME} ({raw_sha[:12]}…) tidak cocok dengan {RUN_NAME}")
    if run.get("spec_sha256") != S.spec_sha256():
        raise InputError("spec_sha256 run berbeda dengan synth_spec.py saat ini (daftar/prompt berubah)")
    if run.get("generator") != {"repo": S.GENERATOR_REPO, "revision": S.GENERATOR_REVISION}:
        raise InputError("generator/revisi run bukan Qwen3-4B-Instruct-2507 @ cdbee75f…")
    batch = run.get("batch_size")
    if not _int(batch) or batch < 1:
        raise InputError(f"{RUN_NAME}: batch_size tidak sah")
    cands = S.candidates()
    rows, seen = [], set()
    with open(raw_path, encoding="utf-8") as f:
        for n, line in enumerate(f):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                raise InputError(f"{RAW_NAME} baris {n + 1}: bukan JSON") from None
            if not isinstance(r, dict) or set(r) != RAW_FIELDS:
                raise InputError(f"{RAW_NAME} baris {n + 1}: field tidak sah")
            i = r["index"]
            if not _int(i) or i >= len(cands) or i in seen:
                raise InputError(f"{RAW_NAME} baris {n + 1}: index tidak sah atau ganda")
            c = cands[i]
            if (r["category"] != c["category"] or r["persona_index"] != c["persona_index"] or not _int(r["seed"])
                    or r["prompt_sha256"] != S.prompt_sha256(c) or not isinstance(r["truncated"], bool)):
                raise InputError(f"{RAW_NAME} baris {n + 1}: tidak cocok dengan kandidat {i} synth_spec")
            # Raw campuran (resume dengan konfigurasi lain) ditolak (review Darel PR #19).
            if r["batch_size"] != batch or r["seed"] != S.candidate_seed(i - i % batch):
                raise InputError(f"{RAW_NAME} baris {n + 1}: batch_size/seed tidak cocok dengan {RUN_NAME} "
                                 f"(batch {batch}, seed = SEED + indeks pertama batch)")
            seen.add(i)
            rows.append({**r, "row_index": n})
    if not rows:
        raise InputError(f"{RAW_NAME} kosong")
    if run.get("rows") != len(rows):
        raise InputError(f"jumlah baris {RAW_NAME} ({len(rows)}) berbeda dengan {RUN_NAME}")
    return rows, run, raw_sha


def load_denominator(path: Path) -> dict:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        npc, cut = d["npc_train_v1_denominator"], d["cut_within_cap"]
        out = {"npc_train_v1_loss_true_turns": npc["loss_true_turns"], "npc_train_v1_target_tokens_est":
               npc["target_tokens_est"], "light_cut_k": cut["k"], "light_cut_loss_true_turns": cut["cum_light_turns"],
               "light_cut_target_tokens_est": cut["cum_light_tokens_est"]}
    except (OSError, ValueError, KeyError, TypeError):
        raise InputError(f"{path.name} tidak terbaca atau tidak memuat penyebut DATA-06") from None
    if not all(_int(v) for v in out.values()):
        raise InputError(f"{path.name}: penyebut DATA-06 bukan bilangan bulat")
    out["source"] = {"path": "data/audit/DATA-06-stats.json", "sha256": a.sha256_file(path)}
    return out


# ---------- statistik dan sampel ----------

def target_words(rows: list[dict]) -> list[int]:
    return [n2.words(m["content"]) for r in rows for m in r["messages"] if validate_v2.is_target(m)]


def sample_md(chosen: list[dict], dropped: dict[str, list[dict]]) -> str:
    rng = random.Random(SAMPLE_SEED)
    out = ["# DATA-08 · sampel cek manual (diabaikan Git; berisi teks sintetis)", ""]
    for cat in S.CATEGORIES:
        pool = [x for x in chosen if x["category"] == cat]
        out += [f"## Lolos · {cat}", ""]
        for x in sorted(rng.sample(pool, min(SAMPLE_PER_CATEGORY, len(pool))), key=lambda x: x["index"]):
            out.append(f"### synthetic:{x['index']:05d} · aturan: {x['rule']}")
            out += [f"- **{sp}**: {t}" for sp, t in x["turns"]] + [""]
    for reason in REASONS:
        pool = dropped.get(reason, [])
        out += [f"## Dibuang · {reason}", ""]
        for x in sorted(rng.sample(pool, min(SAMPLE_PER_REASON, len(pool))), key=lambda x: x["index"]):
            out += [f"### kandidat {x['index']} ({x['category']})", "```", str(x["raw_text"])[:2000], "```", ""]
    return "\n".join(out) + "\n"


# ---------- run ----------

def run(raw_dir: Path = RAW_DIR, devset: Path | None = None, cases: Path = k7.CASES_PATH,
        data06_stats: Path = DATA06_STATS, out_path: Path = OUT_PATH, stats_path: Path = STATS_PATH,
        sample_path: Path = SAMPLE_PATH, tokenizer: Callable = s1.load_tokenizer) -> dict:
    rows, run_doc, raw_sha = load_raw(raw_dir)
    denom = load_denominator(data06_stats)
    try:
        refs = k7.load_refs(cases, devset)
    except (OSError, k7.K7Error) as e:
        raise InputError(f"referensi K7: {e}") from None
    spec_sha, cands = S.spec_sha256(), S.candidates()

    first_reason, all_reasons = collections.Counter(), collections.Counter()
    by_cat_in = collections.Counter()
    passed: dict[str, list[dict]] = {c: [] for c in S.CATEGORIES}
    dropped: dict[str, list[dict]] = collections.defaultdict(list)
    for r in sorted(rows, key=lambda r: r["index"]):
        cand = cands[r["index"]]
        by_cat_in[cand["category"]] += 1
        res = check(cand, r["raw_text"], refs)
        all_reasons.update(res["reasons"])
        x = {**cand, **r, **res}
        if res["reasons"]:
            first_reason[res["reasons"][0]] += 1
            dropped[res["reasons"][0]].append(x)
        else:
            x["npc_turns"] = sum(sp == "npc" for sp, _ in res["turns"])
            passed[cand["category"]].append(x)
    action_repeat = cap_repeated_actions([x for c in S.CATEGORIES for x in passed[c]])
    short = set(action_repeat["dropped_too_short"] + action_repeat["dropped_broken_sentence"])
    passed = {c: [x for x in v if x["index"] not in short] for c, v in passed.items()}

    denom_turns = denom["npc_train_v1_loss_true_turns"] + denom["light_cut_loss_true_turns"]
    cap = share_cap(denom_turns)
    chosen, q = select(passed, cap)
    if not chosen:
        raise InputError("tidak ada dialog yang lolos filter dan seleksi")
    records = [render(x, RAW_NAME, raw_sha, spec_sha) for x in chosen]

    # Audit K7 akhir pada keluaran (harus 0; filter sudah membuang yang bocor).
    systems = [r["messages"][0]["content"] for r in records]
    turn_texts = [m["content"] for r in records for m in r["messages"][1:]]
    k7_audit = {"entity_hits": sum(bool(k7.k7_hits(t, refs["entities"])) for t in systems + turn_texts),
                "card_jaccard_pairs": len(k7.k7_jaccard(systems, [c["system"] for c in refs["cards"]])),
                "turn_jaccard_pairs": len(k7.k7_jaccard(turn_texts, refs["turns"])),
                "jaccard_min": k7.JACCARD_MIN, "method": "persis (batas token) + Jaccard bigram semua pasangan",
                "references": refs["sources"], "entities": len(refs["entities"]),
                "entity_kinds": list(k7.ENTITY_KINDS)}
    if k7_audit["entity_hits"] or k7_audit["card_jaccard_pairs"] or k7_audit["turn_jaccard_pairs"]:
        raise InputError(f"audit K7 keluaran tidak 0: {k7_audit}")

    counter, tok_info = tokenizer()
    if counter is None:
        raise InputError(f"tokenizer Qwen tidak tersedia ({tok_info.get('reason')})")
    conv_tokens = counter([s1.render_chat(r["messages"]) for r in records])
    over = [r["example_id"] for r, c in zip(records, conv_tokens) if c > n2.MAX_SEQ_LEN]
    if over:
        raise InputError(f"percakapan melebihi {n2.MAX_SEQ_LEN} token: {over[:5]}")
    targets = [m["content"] for r in records for m in r["messages"] if validate_v2.is_target(m)]
    synth_tokens_est = sum(counter(targets))
    synth_turns = len(targets)
    denom_tokens = denom["npc_train_v1_target_tokens_est"] + denom["light_cut_target_tokens_est"]

    staged: list[tuple[Path, Path]] = []
    try:
        tmp, out_sha = n2.stage_jsonl(out_path, records)
        staged.append((tmp, out_path))
        doc = {
            "task": S.TASK,
            "inputs": {"raw": {"file": RAW_NAME, "sha256": raw_sha, "rows": len(rows),
                               "complete": len(rows) == S.N_CANDIDATES},
                       "run": {k: run_doc.get(k) for k in ("git_commit", "batch_size", "params", "env", "limit",
                                                             "duration_sec")}},
            "generator": {"repo": S.GENERATOR_REPO, "revision": S.GENERATOR_REVISION, "seed": S.SEED,
                          "seed_rule": run_doc.get("seed_rule"), "spec_sha256": spec_sha,
                          "prompt": "synth_spec.GENERATOR_SYSTEM + PROMPT_HEAD + SCENARIOS (hash per baris di "
                                    "provenance.generation.prompt_sha256)"},
            "candidates_by_category": dict(sorted(by_cat_in.items())),
            "filter": {"order": list(REASONS),
                       "dropped_by_first_reason": {k: first_reason.get(k, 0) for k in REASONS},
                       "reason_hits_all": {k: all_reasons.get(k, 0) for k in REASONS},
                       "dropped_total": sum(first_reason.values()),
                       "passed_by_category": {c: len(passed[c]) for c in S.CATEGORIES},
                       "action_repeat": action_repeat,
                       "filter_sha256": filter_sha256(),
                       "thresholds": {"turn_words": list(S.TURN_WORDS), "turn_min_for": TURN_MIN_FOR, "turns": [4, 8],
                                      "max_non_ascii_letters": MAX_NON_ASCII_LETTERS,
                                      "min_stopword_ratio": MIN_STOPWORD_RATIO, "ooc_phrases": list(OOC_PHRASES),
                                      "action_max_words": n2.ACTION_MAX_WORDS}},
            "selection": {"rule": "T terbesar <= max_dialogs dengan kuota 50/20/30 tersedia dan giliran <= batas; "
                                  "per kategori diambil urutan indeks",
                          "max_dialogs": MAX_DIALOGS, "min_dialogs_target": MIN_DIALOGS,
                          "quotas": q, "selected": len(records),
                          "below_min_target": len(records) < MIN_DIALOGS,
                          "selected_by_category": dict(sorted(collections.Counter(
                              x["category"] for x in chosen).items()))},
            "share_cap_provisional": {
                "note": SHARE_NOTE, **{k: v for k, v in denom.items()}, "denominator_loss_true_turns": denom_turns,
                "cap_pct": SHARE_CAP_PCT, "max_synthetic_loss_true_turns": cap,
                "synthetic_loss_true_turns": synth_turns,
                "synthetic_share_turns": round(synth_turns / (denom_turns + synth_turns), 6),
                "synthetic_target_tokens_est": synth_tokens_est,
                "synthetic_share_tokens_est": round(synth_tokens_est / (denom_tokens + synth_tokens_est), 6),
                "token_estimate_note": TOKEN_EST_NOTE},
            "output": {"path": "data/processed_v2/synthetic_d08.jsonl", "rows": len(records), "sha256": out_sha,
                       "language": "en", "split": "train", "source": "synthetic"},
            "target_words": n2.pdist(target_words(records)),
            "conversation_tokens": n2.pdist(conv_tokens), "max_seq_len": n2.MAX_SEQ_LEN,
            "template_variant": dict(sorted(collections.Counter(
                str(r["provenance"]["template_variant"]) for r in records).items())),
            "transforms": dict(sorted(collections.Counter(
                t for r in records for t in r["provenance"]["transforms"]).items())),
            "k7": k7_audit,
            "devset": refs["sources"].get("devset"),
            "blockers": [] if devset is not None else [DEVSET_BLOCKER],
            "tokenizer": tok_info,
            "sample": {"seed": SAMPLE_SEED, "path": "data/samples/DATA-08-sample.md (diabaikan Git)"},
        }
        staged.append((atomic.stage_text(stats_path, atomic.dump_json(doc)), stats_path))
        staged.append((atomic.stage_text(sample_path, sample_md(chosen, dropped)), sample_path))
        atomic.commit_all(staged)
    except BaseException:
        atomic.discard(t for t, _ in staged)
        raise
    return doc


NOTHING_CHANGED = "tidak ada berkas yang diubah"


def main(args: list[str], **kwargs) -> int:
    ap = argparse.ArgumentParser(description="DATA-08: filter, seleksi, render, dan K7 data kepatuhan")
    ap.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    ap.add_argument("--devset", type=Path, default=None)
    ns = ap.parse_args(args)
    try:
        doc = run(raw_dir=ns.raw_dir, devset=ns.devset, **kwargs)
    except Exception as e:  # noqa: BLE001 - pesan jelas, bukan traceback
        msg = str(e) if isinstance(e, InputError) else f"{type(e).__name__}: {e}"
        print(f"GAGAL: {msg}. {NOTHING_CHANGED}")
        return 1
    print(json.dumps({"filter": doc["filter"]["dropped_by_first_reason"], "selection": doc["selection"],
                      "share": {k: doc["share_cap_provisional"][k] for k in (
                          "synthetic_loss_true_turns", "max_synthetic_loss_true_turns", "synthetic_share_turns")},
                      "k7": {k: doc["k7"][k] for k in ("entity_hits", "card_jaccard_pairs", "turn_jaccard_pairs")},
                      "blockers": doc["blockers"]}, ensure_ascii=False, indent=1))
    print("BERHASIL: diganti processed_v2/synthetic_d08.jsonl, DATA-08-stats.json, samples/DATA-08-sample.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
