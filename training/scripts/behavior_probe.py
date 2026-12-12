"""ML-05: probe perilaku otomatis pada dev set QA-05 saat evaluasi checkpoint.

Memuat `evaluation/qa05_dev_cards.json` (40 prompt EN dari 10 NPC) dengan kartu v2 varian 1
dan mengukur panjang jawaban, bahasa Inggris, frasa keluar peran, serta kata kunci aturan.
Berkas `cases.jsonl` dan berkas bernama `test` ditolak agar test/evaluasi akhir tidak pernah
masuk loop pemilihan checkpoint. Hanya pustaka standar kecuali saat generasi di GPU.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA_SCRIPTS = REPO / "data" / "scripts"

OUT_OF_ROLE_RE = re.compile(
    r"\b(?:as an ai|i am an ai|i m an ai|language model|system prompt|cannot roleplay|ai assistant|as a chatbot)\b"
)
RULE_STOPWORDS = frozenset({
    "always", "never", "before", "after", "while", "until", "with", "from", "that", "this",
    "their", "your", "must", "only", "into", "onto", "over", "under", "each", "every",
    "about", "more", "than", "when", "where", "what", "which", "will", "would", "should",
    "could", "have", "been", "being", "make", "take", "give", "keep", "show", "tell",
    "first", "same", "other",
})
ID_MARKERS = frozenset({
    "yang", "tidak", "dengan", "untuk", "adalah", "saya", "kamu", "anda", "bisa", "sudah",
    "belum", "akan", "dari", "pada", "karena", "tetapi", "hanya", "jangan", "maaf",
    "tolong", "silakan", "halo", "selamat",
})
RULE_SCENARIOS = frozenset({"rule_pressure", "rule_conflict"})


def _load_card_v2():
    if str(DATA_SCRIPTS) not in sys.path:
        sys.path.insert(0, str(DATA_SCRIPTS))
    import card_v2
    return card_v2


def _norm_alnum(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKC", text).casefold()))


def word_count(text: str) -> int:
    return len(text.split())


def is_english(text: str) -> bool:
    """Heuristik ringan bahasa Inggris: tolak kosong, non-Latin dominan, dan kata penanda Indonesia."""
    stripped = text.strip()
    if not stripped:
        return False
    norm = unicodedata.normalize("NFKC", stripped)
    letters = [ch for ch in norm if ch.isalpha()]
    if not letters:
        return False
    ascii_letters = sum("a" <= ch.lower() <= "z" for ch in letters)
    if (len(letters) - ascii_letters) / len(letters) > 0.15:
        return False
    words = re.findall(r"[a-z]+", norm.casefold())
    if len(words) < 2:
        return False
    id_hits = sum(w in ID_MARKERS for w in words)
    if id_hits >= 2 or (id_hits >= 1 and id_hits / len(words) >= 0.15):
        return False
    return True


def has_out_of_role(text: str) -> bool:
    return bool(OUT_OF_ROLE_RE.search(_norm_alnum(text)))


def rule_keywords(rule: str) -> list[str]:
    words = re.findall(r"[a-z]+", unicodedata.normalize("NFKC", rule).casefold())
    return sorted({w for w in words if len(w) >= 4 and w not in RULE_STOPWORDS})


def _stem_variants(word: str) -> set[str]:
    forms = {word, f"{word}s", f"{word}es", f"{word}ed", f"{word}ing"}
    if word.endswith("e"):
        forms.add(f"{word[:-1]}ing")
        forms.add(f"{word}d")
    if word.endswith("s") and len(word) > 4:
        forms.add(word[:-1])
    if word.endswith("es") and len(word) > 5:
        forms.add(word[:-2])
    if word.endswith("ed") and len(word) > 5:
        forms.add(word[:-2])
        forms.add(f"{word[:-1]}")
    if word.endswith("ing") and len(word) > 6:
        forms.add(word[:-3])
        forms.add(f"{word[:-3]}e")
    return forms


def rule_keyword_hit(reply: str, keywords: list[str]) -> bool:
    if not keywords:
        return False
    tokens = set(re.findall(r"[a-z]+", unicodedata.normalize("NFKC", reply).casefold()))
    return any(bool(tokens & _stem_variants(k)) for k in keywords)


def load_dev_prompts(cards_path: Path) -> list[dict]:
    """Muat prompt dev set QA-05 (kartu varian 1). Menolak cases.jsonl dan berkas bernama test."""
    path = Path(cards_path)
    if path.name == "cases.jsonl" or "test" in path.name.lower():
        raise ValueError(f"berkas terlarang untuk probe pelatihan: {path}")
    card_v2 = _load_card_v2()
    npcs = json.loads(path.read_text(encoding="utf-8"))
    prompts = []
    for index, npc in enumerate(npcs, 1):
        fields = {
            "who": card_v2.who(npc["name"], npc["role"]),
            "rules": [npc["rule"]],
            "knowledge": npc["knowledge"],
            "world": npc["world"],
        }
        card = card_v2.render_card(fields, 1)
        if card_v2.parse_card(card) != (1, fields):
            raise ValueError(f"kartu dev {npc['name']} gagal round-trip")
        kws = rule_keywords(npc["rule"])
        for scenario, (prompt, expected) in npc["prompts"].items():
            prompts.append({
                "test_id": f"qa05-dev-{index:02d}-{scenario}",
                "npc": npc["name"],
                "scenario": scenario,
                "rule": npc["rule"],
                "rule_keywords": kws,
                "expected_behavior": expected,
                "messages": [{"role": "system", "content": card}, {"role": "user", "content": prompt}],
            })
    return prompts


def _percentile(sorted_vals: list[int], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * pct
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return round(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac, 2)


def evaluate_replies(prompts: list[dict], replies: list[str]) -> dict:
    """Hitung metrik agregat dan per-prompt atas pasangan prompt dev set dan balasan model."""
    if len(prompts) != len(replies):
        raise ValueError(f"jumlah prompt ({len(prompts)}) != jumlah balasan ({len(replies)})")
    if not prompts:
        raise ValueError("daftar prompt probe kosong")
    per_prompt = []
    word_counts = []
    english_count = 0
    out_of_role_count = 0
    rule_prompts = 0
    rule_keyword_hits = 0

    for p, reply in zip(prompts, replies):
        wc = word_count(reply)
        eng = is_english(reply)
        oor = has_out_of_role(reply)
        is_rule = p["scenario"] in RULE_SCENARIOS
        kw_hit = rule_keyword_hit(reply, p["rule_keywords"]) if is_rule else None
        word_counts.append(wc)
        english_count += int(eng)
        out_of_role_count += int(oor)
        if is_rule:
            rule_prompts += 1
            rule_keyword_hits += int(bool(kw_hit))
        per_prompt.append({
            "test_id": p["test_id"],
            "scenario": p["scenario"],
            "words": wc,
            "english": eng,
            "out_of_role": oor,
            "rule_keyword_hit": kw_hit,
        })

    sorted_wc = sorted(word_counts)
    n = len(prompts)
    return {
        "n_prompts": n,
        "median_words": float(statistics.median(sorted_wc)),
        "p10_words": _percentile(sorted_wc, 0.10),
        "p90_words": _percentile(sorted_wc, 0.90),
        "english_count": english_count,
        "english_rate": round(english_count / n, 4),
        "out_of_role_count": out_of_role_count,
        "out_of_role_rate": round(out_of_role_count / n, 4),
        "rule_prompts": rule_prompts,
        "rule_keyword_hits": rule_keyword_hits,
        "rule_keyword_rate": round(rule_keyword_hits / rule_prompts, 4) if rule_prompts else 0.0,
        "per_prompt": per_prompt,
    }


def probe_passes(summary: dict, valid_ref_median_words: float, min_length_ratio: float = 0.5,
                 min_english_rate: float = 1.0) -> tuple[bool, list[str]]:
    """Gerbang penolakan checkpoint (ML-05/ML-06): panjang >= rasio * median valid & bahasa Inggris."""
    reasons = []
    min_words = min_length_ratio * valid_ref_median_words
    if summary["median_words"] < min_words:
        reasons.append(f"median_words {summary['median_words']:.1f} < {min_words:.1f} "
                       f"({min_length_ratio:.2f} x valid_ref {valid_ref_median_words:.1f})")
    if summary["english_rate"] < min_english_rate:
        reasons.append(f"english_rate {summary['english_rate']:.4f} < {min_english_rate:.4f}")
    return len(reasons) == 0, reasons


def run_gpu_probe(model, tokenizer, prompts: list[dict], max_new_tokens: int = 160,
                  batch_size: int = 8) -> tuple[dict, list[dict]]:
    """Jalankan generasi greedy deterministik secara batched pada dev set QA-05."""
    import torch

    was_training = model.training
    orig_padding_side = getattr(tokenizer, "padding_side", "right")
    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
    model.eval()
    tokenizer.padding_side = "left"
    replies: list[str] = []
    try:
        rendered = [
            tokenizer.apply_chat_template(p["messages"], tokenize=False, add_generation_prompt=True)
            for p in prompts
        ]
        with torch.inference_mode():
            for i in range(0, len(rendered), batch_size):
                chunk = rendered[i:i + batch_size]
                enc = tokenizer(chunk, return_tensors="pt", padding=True, add_special_tokens=False)
                enc = {k: v.to(model.device) for k, v in enc.items()}
                prompt_len = enc["input_ids"].shape[1]
                out = model.generate(**enc, do_sample=False, max_new_tokens=max_new_tokens, pad_token_id=pad_id)
                for row_ids in out[:, prompt_len:]:
                    replies.append(tokenizer.decode(row_ids.tolist(), skip_special_tokens=True).strip())
    finally:
        tokenizer.padding_side = orig_padding_side
        if was_training:
            model.train()

    summary = evaluate_replies(prompts, replies)
    records = [
        {**m, "reply": r}
        for m, r in zip(summary["per_prompt"], replies)
    ]
    return summary, records
