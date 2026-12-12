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
Revisi DATA-08 (opsi B, dev set QA-05 asli): kata berhuruf kapital di awal kalimat bukan nama diri
("Green tally sticks …"); frasa benda berhenti sebelum kata kerja (-s diikuti determiner: "a tag identifies a …"),
sesudah kata benda jamak ("the ribbons dry …"), dan tanpa kata sifat predikatif di ujung ("a vessel ready").
Dev set bisa dibaca langsung dari evaluation/qa05_dev_cards.json (dirender seperti qa05_prepare.py).

Modul murni tanpa dependensi; dipakai DATA-08 (synth_filter.py, synth_spec.py) dan DATA-09.
"""
from __future__ import annotations

import hashlib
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
SENTENCE_START = re.compile(r"(?:^|[.!?;:\n])\s*$")
# Kata sifat predikatif yang sering menyusul kata benda ("a vessel ready for …"); daftar tetap.
POSTNOMINAL = frozenset("ready dry wet warm cold hot open closed full empty done finished broken safe clean".split())


def proper_nouns(text: str) -> list[str]:
    """Token berhuruf kapital (>= 3 huruf, bukan kata fungsi) yang tidak berada di awal kalimat."""
    return sorted({m.group(0).lower() for m in CAPITAL.finditer(text)
                   if len(m.group(0)) >= 3 and m.group(0).lower() not in FUNCTION_WORDS | DETERMINERS
                   and not SENTENCE_START.search(text[:m.start()])})


def _plural(w: str) -> bool:
    return len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is"))


def head_nouns(text: str) -> list[str]:
    """Kata isi terakhir setiap frasa benda yang diawali determiner, di dalam satu kalimat."""
    out = set()
    for sent in SENTENCE.split(text.lower()):
        toks = TOKEN.findall(sent)
        for i, t in enumerate(toks):
            if t not in DETERMINERS:
                continue
            run, j = [], i + 1
            while j < len(toks) and toks[j] not in FUNCTION_WORDS and toks[j] not in DETERMINERS:
                run.append(toks[j])
                j += 1
            stop = toks[j] if j < len(toks) else None
            for k in range(1, len(run)):  # kata kerja -s langsung diikuti determiner/"one": frasa berhenti
                if run[k].endswith("s") and (k + 1 < len(run) and run[k + 1] == "one"
                                              or k + 1 == len(run) and stop in DETERMINERS):
                    run = run[:k]
                    break
            for k, w in enumerate(run[:-1]):  # sesudah kata benda jamak, frasa selesai
                if _plural(w):
                    run = run[:k + 1]
                    break
            while len(run) > 1 and run[-1] in POSTNOMINAL:
                run.pop()
            head = run[-1] if run else None
            if head and len(head) >= 3 and head not in POSTNOMINAL:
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


DEV_FIELDS = ("name", "role", "rule", "knowledge", "world", "prompts")


def load_dev_json(path: Path) -> list[dict]:
    """Dev set QA-05 terstruktur (evaluation/qa05_dev_cards.json), dirender persis seperti qa05_prepare.py:
    who(name, role), rules=[rule], knowledge, world, varian 1; giliran = semua prompt. Tipe dicek dulu."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise K7Error(f"{Path(path).name}: bukan JSON yang sah ({type(e).__name__})") from None
    if not isinstance(data, list) or not data:
        raise K7Error(f"{Path(path).name}: harus daftar kartu yang tidak kosong")
    cards = []
    for n, npc in enumerate(data, 1):
        ok = (isinstance(npc, dict) and all(isinstance(npc.get(k), str) and npc[k].strip() for k in DEV_FIELDS[:5])
              and isinstance(npc.get("prompts"), dict)
              and all(isinstance(v, list) and v and isinstance(v[0], str) for v in npc["prompts"].values()))
        if not ok:
            raise K7Error(f"{Path(path).name} kartu {n}: field {', '.join(DEV_FIELDS)} tidak lengkap atau salah tipe")
        system = card_v2.render_card({"who": card_v2.who(npc["name"], npc["role"]), "rules": [npc["rule"]],
                                      "knowledge": npc["knowledge"], "world": npc["world"]}, 1)
        cards.append({"id": f"qa05-dev-{n:02d}", "system": system, "entities": card_entities(system),
                      "turns": [v[0] for v in npc["prompts"].values()]})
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
        devset_path = Path(devset_path)
        dev = load_dev_json(devset_path) if devset_path.suffix == ".json" else load_cards(devset_path)
        cards += dev
        sources["devset"] = {"path": devset_path.name, "cards": len(dev),
                             "sha256": hashlib.sha256(devset_path.read_bytes()).hexdigest()}
    return {"cards": cards, "entities": entity_set(cards), "sources": sources,
            "turns": sorted({t for c in cards for t in c["turns"]})}
