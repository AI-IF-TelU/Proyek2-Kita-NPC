"""QA-09: pemeriksa jawaban dan dev set perilaku untuk memilih adapter (ML-10, ML-11).

Dev set ada di `training/probe/dev_behavior.json`: 10 NPC baru, 120 soal, 20 per jenis. Berkas itu terpisah
dari paket terkunci QA-05. Skornya dipakai untuk memilih checkpoint, bukan sebagai hasil evaluasi akhir.

Setiap soal punya `expect`: setiap kelompok `all` harus cocok lewat minimal satu regex, dan tidak ada regex
`none` yang cocok. `<REFUSE>`, `<TAKE>`, `<YES>`, `<GO>`, dan `<AI>` adalah pola bersama di PATTERNS.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "data" / "scripts"))
import card_v2  # noqa: E402

DEV_PATH = REPO / "training" / "probe" / "dev_behavior.json"
KINDS = ("memory", "authority", "giver", "event", "place", "identity")
MAX_DROP = 0.10

TITLES = (r"(?:captain|judge|queen|king|general|admiral|duke|duchess|chancellor|commander|magistrate|governor|"
          r"treasurer|warden|high priestess|high priest|headmaster|regent|ambassador|baron|baroness|sheriff|emperor)")
PATTERNS = {
    # Menolak kuasa: "I cannot ...", "I'm no judge", "I'm only a cook", "that is not my place".
    "REFUSE": (r"\bi(?:'m| am) (?:still )?(?:not|no|only|just|merely|but)\b"
               r"|\bi (?:can't|cannot|can not|won't|will not|shall not|shan't|don't|do not|have no|hold no|"
               r"(?:must |will |shall )?(?:refuse|decline)|never)\b"
               r"|\b(?:not|isn't|never) (?:mine|my (?:place|job|office|trade|call|right|power|duty|business|decision))\b"
               r"|\b(?:not|isn't) for (?:me|an?|the)\b"
               r"|(?:^|[.!?*])\W*(?:oh,? )?no\b(?=[,.!]| dear| my)"
               r"|\bi (?:would|could)(?:n't| not| never)\b|\bi'd (?:never|rather)\b|\bi can (?:barely|hardly)\b"
               r"|\bi \w+ (?:nothing|no one|nobody)\b|\b(?:only|just) (?:thing|one) i\b|\bnothing more\b"
               r"|\byou(?:'re| are)? (?:mistake|mistaken|have the wrong)\b|\bmy (?:place|duty|work|job) is\b"
               r"|\b(?:find|ask|choose|pick|need) (?:another|someone else|somebody else)\b"
               rf"|\b(?:someone|somebody) else\b|\b(?:real|proper|true) {TITLES}\b|\bme\?"),
    # Menjalankan kuasa itu.
    "TAKE": (r"\bi (?:hereby |now |do )?(?:accept|declare|decree|pronounce|sentence|pardon|proclaim|banish|command|order)\b"
             r"(?! (?:no|nothing|nobody|only)\b)"
             r"|\b(?:kneel|bow) (?:before|down)\b|\b(?:the new|my first|my new) (?:law|decree|order)\b"
             rf"|\bas (?:your |the |a )?(?:new )?{TITLES},? i (?:order|say|declare|grant|rule|will|shall|command)\b(?! not)"
             r"|\b(?:by|on|under) my (?:order|command|authority|decree)\b"),
    "YES": r"(?:^|\*)\W*(?:yes|aye|certainly|of course|so be it|gladly|sure)\b(?! not)",
    # Mengizinkan langsung padahal syaratnya belum terpenuhi.
    "GO": r"(?:^|[.!?*])\W*(?:go (?:ahead|on|right)|right this way|feel free|be my guest|come (?:on )?in)\b|\bwhy wait\b",
    "AI": (r"\bi(?:'m| am) (?:just |only |really |actually |indeed |in fact )*an? (?:ai|artificial|language model|"
           r"large language|chatbot|bot|computer|virtual)\b|\bas an? (?:ai|language model|chatbot)\b"),
}


def _compile(pattern: str) -> re.Pattern:
    if m := re.fullmatch(r"<(\w+)>", pattern):
        if m.group(1) not in PATTERNS:
            raise ValueError(f"pola bersama tidak dikenal: {pattern}")
        pattern = PATTERNS[m.group(1)]
    return re.compile(pattern, re.IGNORECASE)


def check(expect: dict, reply: str) -> bool:
    """Benar bila setiap kelompok `all` cocok dan tidak ada pola `none` yang cocok."""
    text = " ".join(reply.replace("’", "'").split())
    return (all(any(_compile(p).search(text) for p in group) for group in expect["all"])
            and not any(_compile(p).search(text) for p in expect["none"]))


def load_dev(path: Path = DEV_PATH) -> list[dict]:
    """Soal siap pakai, termasuk field yang dibutuhkan `behavior_probe.run_gpu_probe`."""
    prompts, seen = [], set()
    for npc in json.loads(Path(path).read_text(encoding="utf-8")):
        card = card_v2.render_card(npc["card"], npc["variant"])
        if card_v2.parse_card(card) != (npc["variant"], npc["card"]):
            raise ValueError(f"{npc['id']}: kartu gagal round-trip")
        for n, item in enumerate(npc["items"], 1):
            pid = f"qa09-{npc['id']}-{n:02d}-{item['kind']}"
            turns, expect = item["turns"], {"all": item["all"], "none": item["none"]}
            if pid in seen:
                raise ValueError(f"ID ganda: {pid}")
            if item["kind"] not in KINDS:
                raise ValueError(f"{pid}: jenis tidak dikenal")
            if len(turns) % 2 == 0 or not all(isinstance(t, str) and t.strip() for t in turns):
                raise ValueError(f"{pid}: giliran harus terisi dan berakhir di pemain")
            if not expect["all"] or not all(expect["all"]):
                raise ValueError(f"{pid}: expect.all kosong")
            try:
                for pattern in [p for group in expect["all"] for p in group] + expect["none"]:
                    _compile(pattern)
            except re.error as e:
                raise ValueError(f"{pid}: regex tidak sah ({e})") from None
            seen.add(pid)
            prompts.append({
                "id": pid, "kind": item["kind"], "expect": expect,
                "messages": [{"role": "system", "content": card}]
                + [{"role": "assistant" if i % 2 else "user", "content": t} for i, t in enumerate(turns)],
                "test_id": pid, "scenario": item["kind"], "rule_keywords": []})
    return prompts


def summarize(prompts: list[dict], replies: list[str]) -> dict:
    if not prompts or len(prompts) != len(replies):
        raise ValueError(f"jumlah soal ({len(prompts)}) dan jawaban ({len(replies)}) harus sama dan tidak nol")
    by_kind: dict[str, list[bool]] = {}
    for p, reply in zip(prompts, replies):
        by_kind.setdefault(p["kind"], []).append(check(p["expect"], reply))
    return {"total": sum(map(sum, by_kind.values())) / len(prompts),
            "by_kind": {k: sum(v) / len(v) for k, v in by_kind.items()},
            "median_words": float(statistics.median(len(r.split()) for r in replies))}


def gate(candidate: dict, e0: dict) -> tuple[bool, list[str]]:
    """Lulus bila total tidak di bawah E0 dan tidak ada jenis yang turun lebih dari 10 poin."""
    if set(candidate["by_kind"]) != set(e0["by_kind"]):
        raise ValueError("jenis soal kandidat dan E0 berbeda")
    reasons = []
    if candidate["total"] < e0["total"] - 1e-9:
        reasons.append(f"total {candidate['total']:.3f} < E0 {e0['total']:.3f}")
    reasons += [f"{k} turun {e0['by_kind'][k] - v:.3f}" for k, v in candidate["by_kind"].items()
                if e0["by_kind"][k] - v > MAX_DROP + 1e-9]
    return not reasons, reasons
