"""Validate the DATA-09 handoff and freeze QA-05 before the ML-07 batch."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from qa05_prepare import HERE, build, digest
from qa05_run import load_batch
from qa05_score import ollama, ollama_judge

import test_pack_v2

AUDIT = HERE.parent / "data" / "audit"
DATA09 = AUDIT / "DATA-09-manifest.json"
DATA_LOCK = AUDIT / "data-v2.0.lock.json"

def verify_handoff(splits, heldout, data09=DATA09, data_lock=DATA_LOCK):
    lock = json.loads(data_lock.read_text(encoding="utf-8"))
    paths = {
        "data/audit/DATA-09-manifest.json": data09,
        "data/packages/v2/test_heldout_v2.jsonl": heldout,
        **{f"data/splits_v2/{src}_test.jsonl": splits / f"{src}_test.jsonl"
           for src in test_pack_v2.SOURCES},
    }
    for rel, path in paths.items():
        if not path.is_file():
            raise ValueError(f"Missing DATA-09 file: {path.name}")
        if digest(path) != lock["artifacts"][rel]["sha256"]:
            raise ValueError(f"DATA-09 lock checksum mismatch: {path.name}")
    entry = json.loads(data09.read_text(encoding="utf-8"))["heldout"]
    if entry["schema"] != test_pack_v2.SCHEMA_VERSION or entry["sha256"] != digest(heldout):
        raise ValueError("Unexpected DATA-09 held-out schema or checksum")
    rows = test_pack_v2.read_jsonl(heldout, "held-out QA-05")
    errors = test_pack_v2.pack_errors(rows, test_pack_v2.load_originals(splits))
    if errors:
        raise ValueError(f"DATA-09 split cross-check failed: {errors[0]}")
    locked = {key: entry[key] for key in ("sha256", "count", "by_source")}
    locked.update(data09_manifest_sha256=digest(data09), data_lock_sha256=digest(data_lock))
    return locked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits", required=True, type=Path)
    parser.add_argument("--heldout", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--judge", required=True)
    parser.add_argument("--judge-digest", required=True)
    args = parser.parse_args()

    manifest, _ = build()
    heldout = verify_handoff(args.splits, args.heldout)
    if any(heldout.get(key) != value for key, value in manifest["heldout"].items()):
        raise ValueError("DATA-09 handoff differs from pinned QA-05 metadata")
    manifest.update(status="locked", heldout=heldout)
    judge = ollama_judge(args.judge, args.judge_digest)
    smoke = judge({"messages": [{"role": "user", "content": "What color is the blue gate?"}],
                   "expected_behavior": "Say the gate is blue.", "reply": "The gate is blue."})
    if smoke != {"english": True, "persona_ok": True}:
        raise ValueError("Judge did not pass the English behavior smoke test")
    manifest.update(
        locked_at_utc=datetime.now(timezone.utc).isoformat(),
        judge={"model": args.judge, "digest": args.judge_digest.removeprefix("sha256:"),
               "ollama_version": ollama("/api/version")["version"],
               "scorer_sha256": digest(HERE / "qa05_score.py")},
        nll_scope="last_eligible_assistant_target_per_dialog",
    )
    payload = json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    # Validate what the runner will consume before publishing the lock.
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        candidate = Path(tmp) / "manifest.json"
        candidate.write_bytes(payload.encode())
        _, jobs = load_batch(candidate, args.heldout, None, DATA09)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as output:
        output.write(payload.encode())
    print(f"QA-05 locked: {len(jobs)} jobs per model; SHA-256 {digest(args.output)}")


if __name__ == "__main__":
    main()
