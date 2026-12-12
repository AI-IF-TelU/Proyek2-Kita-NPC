"""DATA-06: penanda target LIGHT, skor grounding, dan peringkat train LIGHT (arahan data v2 bagian 2-3).

Masukan  : data/processed_v2/{npc_v2,light}.jsonl   (DATA-05, SHA dicek terhadap DATA-05-stats.json)
           data/audit/DATA-03-manifest.json          (anggota data-v1.0)
           tokenizer Qwen cdbee75f... di data/raw/   (token target)
Keluaran : data/processed_v2/light_d06.jsonl         (diabaikan Git; anggota LIGHT v1.0 dengan penanda baru)
           data/audit/DATA-06-peringkat.csv          (ID dan angka saja; peringkat lengkap + porsi per potongan)
           data/audit/DATA-06-stats.json             (angka dan ID saja)
           data/samples/DATA-06-penanda-sample.md    (diabaikan Git; contoh giliran per alasan untuk cek manual)

    data/.venv/Scripts/python -I data/scripts/select_light.py

Penanda (giliran assistant LIGHT yang masih loss:true di DATA-05; alasan pertama yang cocok dicatat):
  greeting          giliran assistant sebelum ada pesan user (keputusan Dianne, sama dengan NPC v2)
  punct_or_greeting setelah normalisasi kosong, atau semua tokennya sapaan generik
  short             <= 5 kata
  duplicate         teks ternormalisasi muncul > 1x di antara giliran assistant anggota v1.0 pada split
                    yang sama (review Darel PR #18: split lain dan baris non-anggota tidak memengaruhi)
Teks tidak diubah. Train v1.0 dengan < 3 target dibuang; valid/test v1.0 tidak pernah dibuang: bila semua
targetnya hilang, giliran target DATA-05 terakhir tetap loss:true (`loss_kept_heldout`, keputusan Dianne).
Target = validate_v2.is_target (assistant tanpa loss = true). light_d06 divalidasi dengan aturan sapaan
pembuka (assistant sebelum user pertama wajib loss:false), kecuali baris `loss_kept_heldout`.

Porsi LIGHT per potongan dihitung terhadap NPC train data-v1.0 (1.350 baris, penanda DATA-05), karena data
DATA-08 belum ada. DATA-09 menghitung ulang porsi ini.
Porsi token (*_est) adalah estimasi tanpa chat template dan mask; hitungan final di DATA-09/ML-06.
Tanpa RNG kecuali sampel cek (seed tetap), sehingga
dua kali run byte-identik. Kode keluar 1 tanpa traceback untuk input buruk; tidak ada berkas yang diubah.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import io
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
import split as s1  # noqa: E402
import validate_v2  # noqa: E402

InputError = s1.InputError

IN_DIR = n2.OUT_DIR
DATA05_STATS = n2.STATS_PATH
MANIFEST_PATH = s1.MANIFEST_PATH
OUT_PATH = a.DATA_DIR / "processed_v2" / "light_d06.jsonl"
RANK_PATH = a.DATA_DIR / "audit" / "DATA-06-peringkat.csv"
STATS_PATH = a.DATA_DIR / "audit" / "DATA-06-stats.json"
SAMPLE_PATH = a.SAMPLE_DIR / "DATA-06-penanda-sample.md"

MIN_TARGETS = 3
SHORT_MAX_WORDS = 5
SHARE_CAP = 0.30
SAMPLE_SEED = 20261211
SAMPLE_PER_REASON = 10
REASONS = ("greeting", "punct_or_greeting", "short", "duplicate")
TOKEN_ESTIMATE_NOTE = ("Kolom/kunci *_est adalah estimasi: token isi giliran loss:true saja, tanpa chat template "
                       "dan tanpa mask training. Porsi giliran pasti; porsi token final dihitung di DATA-09 dan ML-06 "
                       "(review Darel PR #18).")
RECOMPUTE_NOTE = ("Porsi dihitung terhadap NPC train data-v1.0 (1.350 baris, penanda DATA-05) karena data DATA-08 "
                  "belum ada. Angka ini akan dihitung ulang di DATA-09 dengan NPC train v2 dan data sintetis.")

TOKEN = re.compile(r"[a-z0-9']+")
WORD = re.compile(r"[a-z]+")

# Sapaan generik (kata umum bahasa Inggris, bukan teks dataset).
GREETINGS = frozenset("""
hello hi hey hiya howdy greetings greeting welcome good morning afternoon evening day night bye goodbye farewell
well met there sir madam maam my lord lady friend oh ah yes no ok okay
""".split())

# Stopword bahasa Inggris untuk skor grounding (daftar tetap, tanpa dependensi).
STOPWORDS = frozenset("""
a about above after again against all also am an and any are aren as at be because been before being below
between both but by can cannot could couldn did didn do does doesn doing don down during each else even ever
every few for from further get got had hadn has hasn have haven having he her here hers herself him himself his
how i if in into is isn it its itself just let like ll may me might more most much must mustn my myself need no
nor not now of off oh on once one only or other ought our ours ourselves out over own re same say said shall
shan she should shouldn so some such than that the their theirs them themselves then there these they this those
though through to too under until up upon us ve very was wasn we well were weren what when where whether which
while who whom whose why will with won would wouldn yes yet you your yours yourself yourselves
""".split())


def list_sha(words: frozenset) -> str:
    return hashlib.sha256("\n".join(sorted(words)).encode("utf-8")).hexdigest()


# ---------- penanda ----------

def norm_text(text: str) -> str:
    return " ".join(TOKEN.findall(text.lower()))


def assistant_counts(rows: list[dict]) -> collections.Counter:
    """Frekuensi teks ternormalisasi giliran assistant di seluruh korpus (giliran user tidak dihitung)."""
    return collections.Counter(norm_text(m["content"]) for r in rows for m in r["messages"]
                               if m["role"] == "assistant")


def marker_reason(content: str, seen_user: bool, counts: collections.Counter) -> str | None:
    if not seen_user:
        return "greeting"
    t = norm_text(content)
    if not t or set(t.split()) <= GREETINGS:
        return "punct_or_greeting"
    if len(content.split()) <= SHORT_MAX_WORDS:
        return "short"
    if counts[t] > 1:
        return "duplicate"
    return None


def mark_row(row: dict, counts: collections.Counter, heldout: bool) -> tuple[dict, list[tuple[int, str]], bool]:
    """Kembalikan (baris baru, [(indeks pesan, alasan)] untuk giliran yang menjadi loss:false, fallback?).

    Hanya `loss` dan `provenance.transforms` yang berubah. Giliran yang sudah loss:false di DATA-05 dibiarkan.
    """
    msgs = [dict(m) for m in row["messages"]]
    marked, seen_user = [], False
    for i, m in enumerate(msgs):
        if m["role"] == "user":
            seen_user = True
        elif validate_v2.is_target(m):
            reason = marker_reason(m["content"], seen_user, counts)
            if reason:
                m["loss"] = False
                marked.append((i, reason))
    fallback = False
    if heldout and marked and not any(validate_v2.is_target(m) for m in msgs):
        i, _ = marked.pop()  # giliran target DATA-05 terakhir tetap ikut loss
        msgs[i]["loss"] = True
        fallback = True
    transforms = list(row["provenance"]["transforms"])
    transforms += [f"loss_false_{r}" for r in REASONS if any(x == r for _, x in marked)]
    if fallback:
        transforms.append("loss_kept_heldout")
    out = {**row, "messages": msgs,
           "provenance": {**row["provenance"], "transforms": n2._dedup(transforms)}}
    return out, marked, fallback


# ---------- grounding ----------

def content_words(text: str) -> set[str]:
    return {w for w in WORD.findall(text.lower()) if len(w) >= 3 and w not in STOPWORDS}


def card_vocab(system: str) -> set[str]:
    parsed = card_v2.parse_card(system)
    if parsed is None:
        raise InputError("kartu system tidak bisa di-parse card_v2")
    f = parsed[1]
    return content_words(" ".join([f.get("persona", ""), *f.get("rules", []), f.get("world", "")]))


def grounding(row: dict) -> tuple[float, int, int]:
    """(skor, giliran target yang grounded, giliran target). Skor = proporsi giliran loss:true yang memuat
    minimal satu kata isi dari persona, rules, atau world kartu."""
    vocab = card_vocab(row["messages"][0]["content"])
    targets = target_texts(row)
    hit = sum(1 for t in targets if content_words(t) & vocab)
    return (hit / len(targets) if targets else 0.0), hit, len(targets)


# ---------- masukan ----------

def load_v2(in_dir: Path, data05_stats: Path) -> tuple[dict[str, list[dict]], dict[str, str]]:
    try:
        stats = json.loads(data05_stats.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise InputError(f"{data05_stats} tidak ada; jalankan normalize_v2.py (DATA-05) dulu") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise InputError(f"{data05_stats} bukan JSON yang sah: {e}") from None
    rows, shas = {}, {}
    for src in s1.SOURCES:
        path = in_dir / f"{src}.jsonl"
        out = stats.get(src) if isinstance(stats, dict) else None
        out = out.get("output") if isinstance(out, dict) else None
        expected = out.get("sha256") if isinstance(out, dict) else None
        if not isinstance(expected, str):
            raise InputError(f"{data05_stats} tidak memuat {src}.output.sha256")
        if not path.exists():
            raise InputError(f"{path} tidak ada; jalankan normalize_v2.py (DATA-05) dulu")
        sha = a.sha256_file(path)
        if sha != expected:
            raise InputError(f"SHA-256 {path.name} = {sha[:12]}… tidak cocok dengan DATA-05 ({expected[:12]}…)")
        try:
            parsed = validate_v2.read_jsonl(path)
        except UnicodeDecodeError:
            raise InputError(f"{path.name} bukan UTF-8") from None
        if not parsed:
            raise InputError(f"{path.name} kosong")
        bad = validate_v2.validate_rows(parsed)
        if bad:
            first = "; ".join(f"baris {i}: {', '.join(e)}" for i, e in bad[:3])
            raise InputError(f"{path.name}: {len(bad)} baris ditolak validate_v2 ({first})")
        if any(r["source"] != src for r in parsed):
            raise InputError(f"{path.name}: ada baris dengan source selain {src}")
        rows[src], shas[src] = parsed, sha
    return rows, shas


def load_members(manifest_path: Path) -> dict[str, dict[str, list[str]]]:
    """Anggota data-v1.0 per sumber dan split dari manifest DATA-03."""
    try:
        ids = json.loads(manifest_path.read_text(encoding="utf-8"))["ids"]
        out = {src: {sp: list(ids[src][sp]) for sp in s1.SPLITS} for src in s1.SOURCES}
    except FileNotFoundError:
        raise InputError(f"{manifest_path} tidak ada") from None
    except (json.JSONDecodeError, UnicodeDecodeError, KeyError, TypeError) as e:
        raise InputError(f"{manifest_path} tidak sah ({type(e).__name__}: {e})") from None
    for src, per in out.items():
        for sp, xs in per.items():
            if not xs or not all(isinstance(x, str) for x in xs):
                raise InputError(f"{manifest_path}: daftar ID {src}/{sp} kosong atau rusak")
    return out


# ---------- bangun ----------

def target_texts(row: dict) -> list[str]:
    return [m["content"] for m in row["messages"] if validate_v2.is_target(m)]


def build(rows: dict[str, list[dict]], members: dict, counter) -> dict:
    """Terapkan penanda, buang train < MIN_TARGETS, hitung grounding, peringkat, dan porsi per potongan."""
    light_by_id = {r["example_id"]: r for r in rows["light"]}
    npc_by_id = {r["example_id"]: r for r in rows["npc_v2"]}
    split_of = {x: sp for sp, xs in members["light"].items() for x in xs}
    missing = sorted(x for x in split_of if x not in light_by_id)
    heldout_missing = [x for x in missing if split_of[x] != "train"]
    if heldout_missing:
        raise InputError(f"{len(heldout_missing)} anggota LIGHT valid/test data-v1.0 tidak ada di masukan DATA-05 "
                         f"(mis. {heldout_missing[0]})")
    # Train boleh berkurang: DATA-05 sudah membuang baris tanpa target (no_loss_target), dicatat saja.
    wrong = sorted(x for x, sp in split_of.items() if x in light_by_id and light_by_id[x]["split"] != sp)
    if wrong:
        raise InputError(f"{len(wrong)} anggota LIGHT berbeda split dengan manifest (mis. {wrong[0]})")
    # NPC train v1.0 boleh berkurang: DATA-05 membuang baris tanpa target (no_loss_target, potong action_review).
    npc_missing = [x for x in members["npc_v2"]["train"] if x not in npc_by_id]
    npc_train = [x for x in members["npc_v2"]["train"] if x in npc_by_id]

    # Duplikat per split, hanya dari anggota v1.0 split itu (review Darel PR #18): valid/test dan baris
    # non-anggota tidak memengaruhi penanda train, dan sebaliknya.
    counts = {sp: assistant_counts([light_by_id[x] for x in xs if x in light_by_id])
              for sp, xs in members["light"].items()}
    kept, dropped_train, fallback_ids, samples = [], [], [], collections.defaultdict(list)
    per = {sp: {"rows_in": 0, "rows_out": 0, "assistant_turns": 0, "loss_true_turns": 0,
                "loss_false_data05": 0, "loss_false_data06": collections.Counter(),
                "loss_false_data06_rows_in": collections.Counter(),
                "target_words_before": [], "target_words_after": []} for sp in s1.SPLITS}
    for r in rows["light"]:  # urutan masukan (terurut example_id) dipertahankan
        sp = split_of.get(r["example_id"])
        if sp is None:
            continue
        st = per[sp]
        st["rows_in"] += 1
        st["target_words_before"] += [n2.words(t) for t in target_texts(r)]
        new, marked, fallback = mark_row(r, counts[sp], heldout=sp != "train")
        st["loss_false_data06_rows_in"].update(x for _, x in marked)
        for i, reason in marked:
            samples[reason].append((r["example_id"], i))
        n_targets = len(target_texts(new))
        if sp == "train" and n_targets < MIN_TARGETS:
            dropped_train.append(r["example_id"])
            continue
        if fallback:
            fallback_ids.append(r["example_id"])
        if not n_targets:  # tidak mungkin: fallback menjamin valid/test punya target
            raise InputError(f"{r['example_id']} (anggota {sp} data-v1.0) tidak punya target setelah penanda")
        a_turns = [m for m in new["messages"] if m["role"] == "assistant"]
        st["rows_out"] += 1
        st["assistant_turns"] += len(a_turns)
        st["loss_true_turns"] += n_targets
        st["loss_false_data05"] += sum(1 for m in r["messages"]
                                       if m["role"] == "assistant" and not validate_v2.is_target(m))
        st["loss_false_data06"].update(x for _, x in marked)
        st["target_words_after"] += [n2.words(t) for t in target_texts(new)]
        kept.append(new)
    check_kept(kept, rows["light"], members["light"])

    # Token target (estimasi): isi giliran loss:true tanpa chat template dan mask, tokenizer Qwen.
    train = [r for r in kept if r["split"] == "train"]
    light_tok = token_totals(train, counter)
    npc_rows = [npc_by_id[x] for x in sorted(npc_train)]
    npc_tok = token_totals(npc_rows, counter)
    npc = {"rows": len(npc_rows), "loss_true_turns": sum(len(target_texts(r)) for r in npc_rows),
           "target_tokens_est": sum(npc_tok), "target_words": [n2.words(t) for r in npc_rows for t in target_texts(r)]}

    ranked = []
    for r, tok in zip(train, light_tok):
        score, hit, n = grounding(r)
        ranked.append({"example_id": r["example_id"], "grounding": score, "grounded_turns": hit,
                       "loss_true_turns": n, "target_tokens_est": tok,
                       "target_words": sum(n2.words(t) for t in target_texts(r)),
                       "_words": [n2.words(t) for t in target_texts(r)]})
    ranked.sort(key=lambda x: (-x["grounding"], -x["loss_true_turns"], x["example_id"]))
    cum_t = cum_k = 0
    for k, x in enumerate(ranked, 1):
        cum_t += x["loss_true_turns"]
        cum_k += x["target_tokens_est"]
        x.update({"rank": k, "cum_light_turns": cum_t, "cum_light_tokens_est": cum_k,
                  "light_share_turns": cum_t / (cum_t + npc["loss_true_turns"]),
                  "light_share_tokens_est": cum_k / (cum_k + npc["target_tokens_est"])})
    return {"kept": kept, "per_split": per, "dropped_train": dropped_train, "fallback_ids": fallback_ids,
            "ranked": ranked, "npc": npc, "npc_train_missing": npc_missing, "samples": samples, "train_dropped_data05": missing,
            "duplicate_texts": {sp: sum(1 for c in cs.values() if c > 1) for sp, cs in counts.items()}}


def check_kept(kept: list[dict], original: list[dict], light_members: dict) -> None:
    """Gerbang: valid/test sama persis dengan v1.0, train hanya dari train v1.0, teks tidak berubah."""
    orig = {r["example_id"]: r for r in original}
    for sp in ("valid", "test"):
        got = {r["example_id"] for r in kept if r["split"] == sp}
        if got != set(light_members[sp]):
            raise InputError(f"anggota LIGHT {sp} berubah dari data-v1.0 ({len(got)} vs {len(light_members[sp])})")
        conv = {r["conversation_id"] for r in kept if r["split"] == sp}
        if conv != {orig[x]["conversation_id"] for x in light_members[sp]}:
            raise InputError(f"conversation_id LIGHT {sp} berubah dari data-v1.0")
    extra = {r["example_id"] for r in kept if r["split"] == "train"} - set(light_members["train"])
    if extra:
        raise InputError(f"{len(extra)} baris train di luar train data-v1.0")
    for r in kept:
        o = orig[r["example_id"]]
        if [(m["role"], m["content"]) for m in r["messages"]] != [(m["role"], m["content"]) for m in o["messages"]]:
            raise InputError(f"{r['example_id']}: teks pesan berubah")


def token_totals(rows: list[dict], counter) -> list[int]:
    texts, sizes = [], []
    for r in rows:
        t = target_texts(r)
        texts += t
        sizes.append(len(t))
    counts, out, i = counter(texts) if texts else [], [], 0
    for n in sizes:
        out.append(sum(counts[i:i + n]))
        i += n
    return out


def best_cut(ranked: list[dict]) -> int:
    """k terbesar dengan porsi giliran dan token LIGHT keduanya <= SHARE_CAP (porsi naik monoton)."""
    ok = [x["rank"] for x in ranked if x["light_share_turns"] <= SHARE_CAP and x["light_share_tokens_est"] <= SHARE_CAP]
    return max(ok) if ok else 0


# ---------- keluaran ----------

RANK_COLUMNS = ("rank", "example_id", "grounding", "grounded_turns", "loss_true_turns", "target_tokens_est",
                "target_words", "cum_light_turns", "cum_light_tokens_est", "light_share_turns", "light_share_tokens_est")


def rank_csv(ranked: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(RANK_COLUMNS)
    for x in ranked:
        w.writerow([f"{x[c]:.6f}" if isinstance(x[c], float) else x[c] for c in RANK_COLUMNS])
    return buf.getvalue()


def histogram(scores: list[float]) -> dict:
    bins = collections.Counter(min(int(s * 10), 9) for s in scores)
    return {f"{b / 10:.1f}-{(b + 1) / 10:.1f}": bins[b] for b in range(10)}


def stats_doc(res: dict, in_shas: dict, tok_info: dict) -> dict:
    ranked, npc = res["ranked"], res["npc"]
    cut = best_cut(ranked)

    def at(k: int) -> dict:
        if not k:
            return {"k": 0}
        x = ranked[k - 1]
        light_words = [w for y in ranked[:k] for w in y["_words"]]
        return {"k": k, **{c: x[c] for c in ("cum_light_turns", "cum_light_tokens_est")},
                "light_share_turns": round(x["light_share_turns"], 6),
                "light_share_tokens_est": round(x["light_share_tokens_est"], 6),
                "grounding_at_cut": round(x["grounding"], 6),
                "combined_target_words": n2.pdist(npc["target_words"] + light_words)}

    per = {}
    for sp, st in res["per_split"].items():
        per[sp] = {k: st[k] for k in ("rows_in", "rows_out", "assistant_turns", "loss_true_turns", "loss_false_data05")}
        per[sp]["loss_false_data06"] = {r: st["loss_false_data06"][r] for r in REASONS}
        per[sp]["loss_false_data06_rows_in"] = {r: st["loss_false_data06_rows_in"][r] for r in REASONS}
        per[sp]["target_words_before"] = n2.pdist(st["target_words_before"])
        per[sp]["target_words_after"] = n2.pdist(st["target_words_after"])
    scores = [x["grounding"] for x in ranked]
    return {
        "task": "DATA-06",
        "inputs": {"data05_sha256": in_shas, "manifest": "data/audit/DATA-03-manifest.json"},
        "rules": {"reasons_priority": list(REASONS), "short_max_words": SHORT_MAX_WORDS,
                  "duplicate_scope": "giliran assistant anggota LIGHT data-v1.0 pada split yang sama",
                  "greetings": {"n": len(GREETINGS), "sha256": list_sha(GREETINGS)},
                  "stopwords": {"n": len(STOPWORDS), "sha256": list_sha(STOPWORDS)},
                  "min_targets_train": MIN_TARGETS,
                  "heldout_fallback": "giliran target DATA-05 terakhir tetap loss:true (loss_kept_heldout)",
                  "grounding": "proporsi giliran loss:true yang memuat kata isi (>= 3 huruf, bukan stopword) "
                               "dari persona, rules, atau world kartu",
                  "rank_order": "grounding turun, loss_true_turns turun, example_id naik",
                  "target_tokens_est": "estimasi: token isi giliran loss:true, tanpa chat template dan tanpa mask"},
        "tokenizer": tok_info,
        "light": per,
        "duplicate_texts_per_split": res["duplicate_texts"],
        "train_v1_members": len(res["train_dropped_data05"]) + res["per_split"]["train"]["rows_in"],
        "train_dropped_data05_no_loss_target_ids": res["train_dropped_data05"],
        "train_dropped_lt_min_targets": len(res["dropped_train"]),
        "train_dropped_lt_min_targets_ids": res["dropped_train"],
        "heldout_fallback": len(res["fallback_ids"]),
        "heldout_fallback_ids": res["fallback_ids"],
        "grounding": {"n": len(scores), "mean": round(sum(scores) / len(scores), 6) if scores else None,
                      "pdist": {k: (round(v, 6) if isinstance(v, float) else v)
                                for k, v in n2.pdist(scores).items()} if scores else {"n": 0},
                      "histogram": histogram(scores)},
        "npc_train_v1_denominator": {k: npc[k] for k in ("rows", "loss_true_turns", "target_tokens_est")}
        | {"target_words": n2.pdist(npc["target_words"]),
           "train_v1_dropped_data05_ids": res["npc_train_missing"]},
        "greeting_validation": "light_d06 divalidasi dengan aturan sapaan pembuka (assistant sebelum user "
                               "pertama wajib loss:false), kecuali baris loss_kept_heldout",
        "share_cap": SHARE_CAP,
        "token_estimate_note": TOKEN_ESTIMATE_NOTE,
        "cut_within_cap": at(cut),
        "cut_all": at(len(ranked)),
        "recompute_note": RECOMPUTE_NOTE,
        "outputs": {},
    }


def sample_md(res: dict) -> str:
    """Contoh acak per alasan untuk cek manual. Berisi teks dataset: diabaikan Git."""
    kept = {r["example_id"]: r for r in res["kept"]}
    rng = random.Random(SAMPLE_SEED)
    lines = [f"# DATA-06 · contoh giliran loss:false per alasan (seed {SAMPLE_SEED})", "",
             "Berisi teks dataset: berkas ini diabaikan Git. Cek: apakah giliran memang tidak layak menjadi target?", ""]
    for reason in REASONS:
        pool = sorted(x for x in res["samples"][reason] if x[0] in kept)
        pick = sorted(rng.sample(pool, min(SAMPLE_PER_REASON, len(pool))))
        lines += [f"## {reason} ({len(pick)} dari {len(pool)})", ""]
        for eid, i in pick:
            lines.append(f"- `{eid}` #{i}: {json.dumps(kept[eid]['messages'][i]['content'], ensure_ascii=False)}")
        lines.append("")
    if res["fallback_ids"]:
        lines += ["## loss_kept_heldout", ""] + [f"- `{x}`" for x in res["fallback_ids"]] + [""]
    return "\n".join(lines)


def run(in_dir: Path = IN_DIR, data05_stats: Path = DATA05_STATS, manifest_path: Path = MANIFEST_PATH,
        out_path: Path = OUT_PATH, rank_path: Path = RANK_PATH, stats_path: Path = STATS_PATH,
        sample_path: Path = SAMPLE_PATH, tokenizer: Callable = s1.load_tokenizer) -> dict:
    rows, in_shas = load_v2(in_dir, data05_stats)
    members = load_members(manifest_path)
    counter, tok_info = tokenizer()
    if counter is None:
        raise InputError(f"tokenizer Qwen tidak tersedia ({tok_info.get('reason')}); token target tidak bisa dihitung")
    res = build(rows, members, counter)
    doc = stats_doc(res, in_shas, tok_info)
    staged: list[tuple[Path, Path]] = []
    try:
        tmp, sha = n2.stage_jsonl(out_path, res["kept"], validate_v2.GREETING_SOURCES_D06)
        staged.append((tmp, out_path))
        csv_text = rank_csv(res["ranked"])
        doc["outputs"] = {"light_d06": {"path": "data/processed_v2/light_d06.jsonl", "sha256": sha,
                                        "rows": len(res["kept"])},
                          "ranking": {"path": "data/audit/DATA-06-peringkat.csv", "rows": len(res["ranked"]),
                                      "sha256": hashlib.sha256(csv_text.encode("utf-8")).hexdigest()}}
        staged.append((atomic.stage_text(rank_path, csv_text), rank_path))
        staged.append((atomic.stage_text(stats_path, atomic.dump_json(doc)), stats_path))
        staged.append((atomic.stage_text(sample_path, sample_md(res)), sample_path))
        atomic.commit_all(staged)  # rollback sendiri jika gagal di tengah
    except BaseException:
        atomic.discard(tmp for tmp, _ in staged)
        raise
    return doc


NOTHING_CHANGED = "tidak ada berkas yang diubah"


def main(args: list[str], **kwargs) -> int:
    if args:
        print("pemakaian: select_light.py (tanpa argumen)")
        return 1
    try:
        doc = run(**kwargs)
    except Exception as e:  # noqa: BLE001 - pesan jelas, bukan traceback
        msg = str(e) if isinstance(e, InputError) else f"{type(e).__name__}: {e}"
        print(f"GAGAL: {msg}. {NOTHING_CHANGED}")
        return 1
    for sp, st in doc["light"].items():
        print(json.dumps({sp: {k: st[k] for k in ("rows_in", "rows_out", "loss_true_turns", "loss_false_data06")}
                          | {"target_words_after_median": st["target_words_after"].get("median")}},
                         ensure_ascii=False))
    print(json.dumps({"ranked": doc["outputs"]["ranking"]["rows"], "train_dropped": doc["train_dropped_lt_min_targets"],
                      "heldout_fallback": doc["heldout_fallback"], "cut_within_cap": doc["cut_within_cap"]},
                     ensure_ascii=False))
    print("BERHASIL: diganti processed_v2/light_d06.jsonl, DATA-06-peringkat.csv, DATA-06-stats.json, "
          "samples/DATA-06-penanda-sample.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
