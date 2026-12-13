"""DATA-11: jawaban E0 untuk skenario behavior_spec.py, disaring otomatis, lalu dikunci sebagai data-v2.1.

    # GPU: pilot 60 soal, berhenti bila satu jenis punya jawaban lolos < 50% sesudah semua ronde
    python -B data/scripts/behavior_generate.py run --out DIR --limit 60 --min-pass 0.5
    # GPU: lengkap; melanjutkan dari jawaban yang sudah ada di DIR
    python -B data/scripts/behavior_generate.py run --out DIR
    # tanpa GPU: tulis berkas latih dan lock
    python -B data/scripts/behavior_generate.py build --raw DIR --data-root DIR --lock data/audit/data-v2.1.lock.json

Ronde 1 menjawab semua soal. Ronde 2 sampai 4 hanya mengulang soal yang belum punya jawaban lolos, jadi setiap
soal memakai jawaban lolos pertamanya. Petunjuk (`hint`) ditambahkan ke kartu hanya saat E0 menjawab. Baris latih
memakai kartu asli. Teks jawaban disimpan di penyimpanan tim, bukan di Git.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import behavior_spec as B  # noqa: E402
import synth_generate as G  # noqa: E402

import behavior_checks as bc  # noqa: E402  (jalur training/scripts ditambahkan behavior_spec)
import behavior_probe as bp  # noqa: E402
import chat_data as cd  # noqa: E402

PARAMS = {"do_sample": True, "temperature": 0.8, "top_p": 0.9, "top_k": 20, "max_new_tokens": 160}
ROUNDS, BATCH_SIZE, WORDS, MIN_PER_KIND, NPC_ROWS = 4, 24, (5, 60), 100, 400
RAW, RUN = "DATA-11-raw.jsonl", "DATA-11-run.json"
SOURCE_LOCK = B.REPO / "data" / "audit" / "data-v2.0.lock.json"
NPC_TRAIN, NPC_VALID = "data/splits_v2/npc_v2_train.jsonl", "data/splits_v2/npc_v2_valid.jsonl"
SYNTHETIC = "data/splits_v2/synthetic_train.jsonl"
BEHAVIOR_OUT, NPC_OUT = "data/splits_v21/behavior_train.jsonl", "data/splits_v21/npc_v2_train_400.jsonl"


class BehaviorError(ValueError):
    pass


def generation_messages(s: dict) -> list[dict]:
    system, *rest = s["messages"]
    return [{"role": "system", "content": f"{system['content']}\n\nPrivate note: {s['hint']}"}, *rest]


def reject_reason(s: dict, text: str, truncated: bool) -> str | None:
    n = len(text.split())
    if truncated:
        return "terpotong"
    if not WORDS[0] <= n <= WORDS[1]:
        return "panjang"
    if not bp.is_english(text):
        return "bukan Inggris"
    if bp.has_out_of_role(text):
        return "keluar peran"
    if any(w in text.lower() for w in ("private note", "player")):
        return "membocorkan petunjuk"
    return None if bc.check(s["expect"], text) else "salah"


def read_raw(path: Path) -> list[dict]:
    """Baris lengkap saja. Baris terakhir yang terpotong saat sesi putus diabaikan dan soalnya diulang."""
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                break
    return rows


def accepted(scenarios: list[dict], raw: list[dict]) -> dict[int, dict]:
    """Jawaban lolos pertama per soal. Alasan dihitung ulang, jadi mengikuti pemeriksa versi sekarang."""
    by_index, out = {s["index"]: s for s in scenarios}, {}
    for r in sorted(raw, key=lambda r: (r["round"], r["index"])):
        s = by_index.get(r["index"])
        if s and r["index"] not in out and reject_reason(s, r["text"], r["truncated"]) is None:
            out[r["index"]] = r
    return out


def stats(scenarios: list[dict], raw: list[dict]) -> dict:
    ok, kind = accepted(scenarios, raw), {s["index"]: s for s in scenarios}
    doc = {}
    for k in B.KINDS:
        total = [s for s in scenarios if s["kind"] == k]
        first = [r for r in raw if r["round"] == 1 and r["index"] in kind and kind[r["index"]]["kind"] == k]
        reasons: dict[str, int] = {}
        for r in raw:
            if r["index"] in kind and kind[r["index"]]["kind"] == k:
                why = reject_reason(kind[r["index"]], r["text"], r["truncated"]) or "lolos"
                reasons[why] = reasons.get(why, 0) + 1
        words = [len(ok[s["index"]]["text"].split()) for s in total if s["index"] in ok]
        doc[k] = {"scenarios": len(total), "accepted": len(words),
                  "first_round_pass": round(sum(reject_reason(kind[r["index"]], r["text"], r["truncated"]) is None
                                                for r in first) / len(first), 3) if first else None,
                  "median_words": statistics.median(words) if words else None, "replies": reasons}
    return doc


def run(out: Path, limit: int | None, min_pass: float, loader=G.load_qwen) -> dict:
    scenarios = B.scenarios()[:limit]
    out.mkdir(parents=True, exist_ok=True)
    conf = {"spec_sha256": B.spec_sha256(), "params": PARAMS, "batch_size": BATCH_SIZE}
    run_path, raw_path = out / RUN, out / RAW
    if run_path.exists() and json.loads(run_path.read_text(encoding="utf-8"))["config"] != conf:
        raise BehaviorError(f"skenario atau parameter berbeda dari run awal di {out}; pakai --out lain")
    G.PARAMS = PARAMS  # load_qwen membaca parameter sampling dari modulnya
    generate, env = loader()
    run_path.write_text(json.dumps({"task": B.TASK, "config": conf, "env": env}, indent=2) + "\n", encoding="utf-8")
    raw = read_raw(raw_path)
    raw_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in raw), encoding="utf-8", newline="\n")
    for rnd in range(1, ROUNDS + 1):
        done, ok = {r["index"] for r in raw if r["round"] == rnd}, accepted(scenarios, raw)
        todo = [s for s in scenarios if s["index"] not in ok and s["index"] not in done]
        for i in range(0, len(todo), BATCH_SIZE):
            batch = todo[i:i + BATCH_SIZE]
            replies = generate([generation_messages(s) for s in batch], B.SEED + rnd * 10000 + batch[0]["index"])
            rows = [{"index": s["index"], "round": rnd, "text": text.strip(), "truncated": cut}
                    for s, (text, _, cut) in zip(batch, replies, strict=True)]
            with open(raw_path, "a", encoding="utf-8", newline="\n") as f:
                f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
            raw += rows
            print(f"ronde {rnd}: {min(i + BATCH_SIZE, len(todo))}/{len(todo)} | lolos {len(accepted(scenarios, raw))}"
                  f"/{len(scenarios)}", flush=True)
    doc = stats(scenarios, raw)
    print(json.dumps(doc, indent=1), flush=True)
    low = [k for k, v in doc.items() if v["accepted"] < min_pass * v["scenarios"]]
    if low:
        raise BehaviorError(f"soal dengan jawaban lolos di bawah {min_pass:.0%}: {', '.join(low)}")
    return doc


def sample(raw_dir: Path, accepted_per_kind: int = 10, rejected_per_kind: int = 5) -> list[str]:
    """Contoh acak jawaban lolos dan ditolak, untuk dibaca sebelum training."""
    scenarios, raw = B.scenarios(), read_raw(raw_dir / RAW)
    ok, by_index, rng = accepted(scenarios, raw), {s["index"]: s for s in scenarios}, random.Random(B.SEED)
    lines = []
    for kind in B.KINDS:
        rows = [(by_index[r["index"]], r) for r in raw if by_index[r["index"]]["kind"] == kind]
        good = [x for x in rows if ok.get(x[0]["index"]) is x[1]]
        bad = [x for x in rows if reject_reason(x[0], x[1]["text"], x[1]["truncated"])]
        for group, n in ((good, accepted_per_kind), (bad, rejected_per_kind)):
            for s, r in rng.sample(group, min(n, len(group))):
                why = reject_reason(s, r["text"], r["truncated"]) or "lolos"
                lines.append(f"[{s['id']} {kind} | {why}] {s['messages'][-1]['content']}\n  -> {r['text']}")
    return lines


def training_row(s: dict, text: str) -> dict:
    messages = [{**m, "loss": False} if m["role"] == "assistant" else m for m in s["messages"]]
    return cd.check_row({
        "example_id": s["id"], "source": "behavior", "conversation_id": s["id"], "split": "train", "language": "en",
        "provenance": {"task": B.TASK, "kind": s["kind"], "card_variant": s["variant"],
                       "generator": f"{G.S.GENERATOR_REPO}@{G.S.GENERATOR_REVISION[:8]}", "generation_hint": True},
        "messages": [*messages, {"role": "assistant", "content": text}]}, s["id"], schema=cd.SCHEMA_V2)



def smallest_hash_lines(lines: list[str], n: int) -> list[str]:
    return sorted(lines, key=lambda x: hashlib.sha256(json.loads(x)["example_id"].encode("utf-8")).hexdigest())[:n]


def build(raw_dir: Path, data_root: Path, lock: Path) -> dict:
    """Tulis data behavior dan 400 baris NPC, lalu kunci SHA-256 semua berkas E4."""
    old = json.loads(SOURCE_LOCK.read_text(encoding="utf-8"))["artifacts"]
    for rel in (NPC_TRAIN, NPC_VALID, SYNTHETIC):
        if cd.sha256_file(data_root / rel) != old[rel]["sha256"]:
            raise BehaviorError(f"{rel} berbeda dari data-v2.0")
    run_doc = json.loads((raw_dir / RUN).read_text(encoding="utf-8"))
    if run_doc["config"]["spec_sha256"] != B.spec_sha256():
        raise BehaviorError("skenario di repo berbeda dari skenario saat jawaban dibuat")
    scenarios, raw = B.scenarios(), read_raw(raw_dir / RAW)
    ok, summary = accepted(scenarios, raw), stats(scenarios, raw)
    few = [k for k, v in summary.items() if v["accepted"] < MIN_PER_KIND]
    if few:
        raise BehaviorError(f"kurang dari {MIN_PER_KIND} data: {', '.join(few)}")
    rows = [training_row(s, ok[s["index"]]["text"]) for s in scenarios if s["index"] in ok]
    npc = [x for x in (data_root / NPC_TRAIN).read_text(encoding="utf-8").split("\n") if x]
    artifacts = {rel: {"sha256": old[rel]["sha256"], "rows": old[rel]["rows"]} for rel in (SYNTHETIC, NPC_VALID)}
    for rel, lines in ((BEHAVIOR_OUT, [json.dumps(r, ensure_ascii=False) for r in rows]),
                       (NPC_OUT, smallest_hash_lines(npc, NPC_ROWS))):
        path = data_root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        artifacts[rel] = {"sha256": cd.sha256_file(path), "rows": len(cd.load_jsonl(path, schema=cd.SCHEMA_V2))}
    doc = {"task": B.TASK, "version": "data-v2.1", "artifacts": dict(sorted(artifacts.items())),
           "spec_sha256": B.spec_sha256(), "raw_sha256": cd.sha256_file(raw_dir / RAW), "run": run_doc,
           "behavior": summary}
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8", newline="\n")
    return doc


def main(argv: list[str], **kwargs) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--limit", type=int)
    r.add_argument("--min-pass", type=float, default=0.0)
    v = sub.add_parser("sample")
    v.add_argument("--raw", type=Path, required=True)
    b = sub.add_parser("build")
    b.add_argument("--raw", type=Path, required=True)
    b.add_argument("--data-root", type=Path, required=True)
    b.add_argument("--lock", type=Path, required=True)
    args = ap.parse_args(argv)
    try:
        if args.mode == "run":
            run(args.out, args.limit, args.min_pass, **kwargs)
        elif args.mode == "sample":
            print("\n".join(sample(args.raw)))
        else:
            print(json.dumps(build(args.raw, args.data_root, args.lock), indent=1))
    except (BehaviorError, G.GenError, cd.DataError, OSError) as e:
        print(f"GAGAL: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
