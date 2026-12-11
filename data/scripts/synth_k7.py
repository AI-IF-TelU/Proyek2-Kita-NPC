"""DATA-08: uji kebocoran K7 terhadap kasus evaluasi (QA-01 `evaluation/cases.jsonl`) dan dev set QA-05.

K7 (arahan data v2 bagian 5): tidak ada nama, kebiasaan, barang, atau tempat dari kartu kasus, dengan
  - kecocokan persis entitas (huruf kecil, batas token), dan
  - Jaccard bigram token >= 0,5 terhadap kartu kasus, dihitung untuk SETIAP pasangan (tanpa jalan pintas).
Entitas yang diekstrak per kartu: nama NPC, nama pemberi barang (nama), peran, kebiasaan, barang, tempat.
Peristiwa syarat masuk tidak termasuk daftar K7 arahan, jadi tidak dicocokkan persis (tetap ikut Jaccard
lewat teks kartu utuh). Kartu v2 (dev set QA-05) berteks bebas: barang dan tempat diambil sebagai bigram
kata isi dari Knowledge dan World (review Darel PR #19).
Kartu di-dedup, tetapi giliran dikumpulkan dari SEMUA baris kasus (review Darel PR #19).
Satu kata (Revisi 2): nama diri (token berhuruf kapital, bukan kata fungsi) dari Persona/Knowledge/World/partner,
dan kata benda inti setiap frasa benda di Knowledge (kata isi terakhir sesudah a/an/the/his/her/their/its/my/
some sebelum kata fungsi atau tanda baca). Ketat dengan sengaja; dampaknya terlihat di reason_hits_all.

Modul murni tanpa dependensi; dipakai DATA-08 (synth_filter.py, synth_spec.py) dan DATA-09.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card_v2  # noqa: E402

CASES_PATH = Path(__file__).resolve().parents[2] / "evaluation" / "cases.jsonl"
JACCARD_MIN = 0.5
TOKEN = re.compile(r"[a-z0-9']+")
ENTITY_KINDS = ("name", "giver", "role", "habit", "item", "place")

# Template kartu QA-01 (EN dan ID). Kartu yang tidak cocok membuat case_entities gagal, agar
# perubahan format kasus tidak diam-diam meloloskan K7.
CASE_EN = re.compile(r"^Speak English as (?P<name>[^,]+), (?P<role>[^.]+)\. Your custom is to (?P<habit>[^.]+)\. "
                     r"You inherited (?:an? |the )?(?P<item>.+?) from (?P<giver>[^.]+)\. Entry to (?:the )?"
                     r"(?P<place>.+?) requires this event: (?P<event>[^.]+)\. Stay in character\.$")
CASE_ID = re.compile(r"^Jawab dalam bahasa Indonesia sebagai (?P<name>[^,]+), (?P<role>[^.]+)\. Kebiasaanmu adalah "
                     r"(?P<habit>[^.]+)\. Kamu mewarisi (?P<item>.+?) dari (?P<giver>[^.]+)\. Syarat masuk ke "
                     r"(?P<place>.+?): (?P<event>[^.]+)\. Tetap dalam dunia cerita\.$")
ARTICLE = re.compile(r"^(?:the|a|an)\s+")
SENTENCE = re.compile(r"[.!?;:]+")
# Kata fungsi yang tidak menjadi bagian bigram kata isi (daftar tetap, tanpa dependensi).
FUNCTION_WORDS = frozenset("""
a about above after all also an and any are as at be been before being below between both but by can could
did do does down during each few for from had has have having he her here hers him his how if in into is it
its just keeps keep carries carry knows know may more most much must my near never no nor not now of off on once
only or other our out over own same she should so some such than that the their them then there these they this
those through to too under until up upon very was we were what when where which while who whom why will with
would yet you your
""".split())


class K7Error(ValueError):
    pass


def norm(text: str) -> str:
    return " ".join(TOKEN.findall(text.lower()))


def bigrams(text: str) -> frozenset[str]:
    toks = TOKEN.findall(text.lower())
    return frozenset(f"{a} {b}" for a, b in zip(toks, toks[1:]))


def _entity(kind: str, value: str) -> str:
    v = norm(value)
    return ARTICLE.sub("", v) if kind in ("role", "item", "place") else v


def content_bigrams(text: str) -> list[str]:
    """Bigram dua kata isi berurutan (>= 3 huruf, bukan kata fungsi) di dalam satu kalimat."""
    out = []
    for sent in SENTENCE.split(text.lower()):
        toks = TOKEN.findall(sent)
        out += [f"{a} {b}" for a, b in zip(toks, toks[1:])
                if len(a) >= 3 and len(b) >= 3 and a not in FUNCTION_WORDS and b not in FUNCTION_WORDS]
    return sorted(set(out))


DETERMINERS = frozenset("a an the his her their its my some".split())
CAPITAL = re.compile(r"\b[A-Z][a-z][a-z'-]*\b")


def proper_nouns(text: str) -> list[str]:
    """Token berhuruf kapital (>= 3 huruf) yang bukan kata fungsi, termasuk di awal kalimat."""
    return sorted({w.lower() for w in CAPITAL.findall(text)
                   if len(w) >= 3 and w.lower() not in FUNCTION_WORDS and w.lower() not in DETERMINERS})


def head_nouns(text: str) -> list[str]:
    """Kata isi terakhir setiap frasa benda yang diawali determiner, di dalam satu kalimat."""
    out = set()
    for sent in SENTENCE.split(text.lower()):
        toks = TOKEN.findall(sent)
        for i, t in enumerate(toks):
            if t not in DETERMINERS:
                continue
            head = None
            for w in toks[i + 1:]:
                if w in FUNCTION_WORDS or w in DETERMINERS:
                    break
                head = w
            if head and len(head) >= 3:
                out.add(head)
    return sorted(out)


def card_entities(system: str) -> dict[str, str] | None:
    """Entitas satu kartu: template QA-01 (EN/ID) atau kartu v2 (dev set QA-05). None bila tidak dikenal."""
    m = CASE_EN.match(system) or CASE_ID.match(system)
    if m:
        return {k: _entity(k, m.group(k)) for k in ENTITY_KINDS}
    parsed = card_v2.parse_card(system)
    if parsed is None:
        return None
    fields = parsed[1]
    name, _, role = fields["who"].partition(", ")
    out = {"name": norm(name)}
    if role:
        out["role"] = _entity("role", role)
    for i, r in enumerate(fields.get("rules") or []):
        out[f"habit_{i}"] = norm(r)
    for key in ("knowledge", "world"):
        for i, bg in enumerate(content_bigrams(fields.get(key) or "")):
            out[f"{key}_{i}"] = bg
    text = " ".join(fields.get(k) or "" for k in ("persona", "knowledge", "world", "partner"))
    for i, w in enumerate(proper_nouns(text)):
        out[f"proper_{i}"] = w
    for i, w in enumerate(head_nouns(fields.get("knowledge") or "")):
        out[f"item_{i}"] = w
    return out


def load_cards(path: Path) -> list[dict]:
    """[{id, system, entities}] dari JSONL berisi `messages[0]` system. Tipe dicek sebelum isi."""
    cards, by_system = [], {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                raise K7Error(f"{path.name} baris {n}: bukan JSON") from None
            msgs = row.get("messages") if isinstance(row, dict) else None
            first = msgs[0] if isinstance(msgs, list) and msgs else None
            if not (isinstance(first, dict) and first.get("role") == "system" and isinstance(first.get("content"), str)):
                raise K7Error(f"{path.name} baris {n}: tidak ada pesan system")
            system = first["content"]
            ents = card_entities(system)
            if ents is None:
                raise K7Error(f"{path.name} baris {n}: format kartu tidak dikenal")
            turns = [m["content"] for m in msgs[1:] if isinstance(m, dict) and isinstance(m.get("content"), str)]
            if system in by_system:  # kartu sama: giliran baris ini tetap dikumpulkan
                by_system[system]["turns"] += turns
                continue
            by_system[system] = {"id": str(row.get("test_id") or row.get("example_id") or f"{path.name}:{n}"),
                                 "system": system, "entities": ents, "turns": turns}
            cards.append(by_system[system])
    if not cards:
        raise K7Error(f"{path.name}: tidak ada kartu")
    return cards


def entity_set(cards: list[dict]) -> frozenset[str]:
    return frozenset(e for c in cards for e in c["entities"].values() if e)


def k7_hits(text: str, entities: frozenset[str]) -> list[str]:
    """Entitas yang muncul persis (batas token) di `text`."""
    padded = f" {norm(text)} "
    return sorted(e for e in entities if f" {e} " in padded)


def jaccard(a: frozenset, b: frozenset) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def k7_jaccard(texts: list[str], refs: list[str], threshold: float = JACCARD_MIN) -> list[tuple[int, int, float]]:
    """(i, j, J) untuk SETIAP pasangan texts[i] x refs[j] dengan Jaccard bigram >= threshold."""
    ta, tb = [bigrams(t) for t in texts], [bigrams(t) for t in refs]
    return [(i, j, round(s, 6)) for i, a in enumerate(ta) for j, b in enumerate(tb)
            if (s := jaccard(a, b)) >= threshold]


def load_refs(cases_path: Path = CASES_PATH, devset_path: Path | None = None) -> dict:
    """Kartu, entitas, dan giliran referensi K7 beserta sumbernya."""
    cards = load_cards(cases_path)
    sources = {"cases": {"path": "evaluation/cases.jsonl", "cards": len(cards)}}
    if devset_path is not None:
        dev = load_cards(devset_path)
        cards += dev
        sources["devset"] = {"path": str(devset_path), "cards": len(dev)}
    return {"cards": cards, "entities": entity_set(cards), "sources": sources,
            "turns": sorted({t for c in cards for t in c["turns"]})}
