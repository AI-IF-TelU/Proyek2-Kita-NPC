"""DEP-02: jalankan dev set QA-05 lewat Ollama (GGUF Q4_K_M), format sama dengan qa05_run.py.

    python evaluation/qa05_prepare.py --output D:/Model/qa05-preview
    python deployment/qa05_ollama_run.py --dev D:/Model/qa05-preview/qa05-dev.jsonl --model e0 --output D:/Model/qa05-ollama-e0
    python evaluation/qa05_score.py --dev D:/Model/qa05-preview/qa05-dev.jsonl --predictions D:/Model/qa05-ollama-e0/predictions.jsonl --output D:/Model/qa05-ollama-e0-scores.jsonl

Decoding mengikuti evaluation/run.py (DECODE, seed 42); hanya mesin inferensinya yang berbeda.

Penilai terkunci butuh Ollama 0.17.7 + gemma2:9b. Jalankan versi itu dengan folder model sendiri
(mis. OLLAMA_MODELS=D:/Ollama/judge-models), karena `pull` di 0.17.7 menghapus model yang dibuat
Ollama versi baru di folder yang sama. Ringkasan hasil: deployment/qa05-ollama-hasil.json.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 42
OPTIONS = dict(temperature=0.7, top_p=0.9, top_k=20, num_predict=256, seed=SEED)


def generate(host: str, alias: str, messages: list[dict], num_ctx: int) -> dict:
    body = dict(model=alias, messages=messages, stream=False, options=dict(OPTIONS, num_ctx=num_ctx))
    req = urllib.request.Request(f"{host}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())


def record(experiment: str, row: dict, data: dict | None, error: str | None, ms: int) -> dict:
    rec = dict(run_id=f"dep02-{experiment.lower()}", experiment_id=experiment, test_id=row["test_id"],
               seed=SEED, source="custom", response="", input_tokens=0, output_tokens=0,
               truncated=False, status="ok", error_code=None, latency_ms=ms)
    if error:
        rec.update(status="error", error_code=error)
    else:
        rec.update(response=data["message"]["content"], input_tokens=data.get("prompt_eval_count", 0),
                   output_tokens=data.get("eval_count", 0), truncated=data.get("done_reason") == "length")
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dev", required=True, type=Path)
    ap.add_argument("--model", required=True, help="kunci model di models.json, mis. e0 atau ft")
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()

    cfg = json.loads((HERE / "models.json").read_text(encoding="utf-8"))
    model = cfg["models"][args.model]
    rows = [json.loads(l) for l in args.dev.read_text(encoding="utf-8").splitlines() if l.strip()]
    args.output.mkdir(parents=True, exist_ok=False)
    failures = 0
    with (args.output / "predictions.jsonl").open("x", encoding="utf-8") as out:
        for i, row in enumerate(rows, 1):
            start = time.perf_counter()
            data, error = None, None
            try:
                data = generate(cfg["ollama_host"], model["alias"], row["messages"], cfg["options"]["num_ctx"])
            except (urllib.error.URLError, OSError, KeyError) as e:
                error, failures = type(e).__name__, failures + 1
            rec = record(model["label"].split()[0], row, data, error, round((time.perf_counter() - start) * 1000))
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"{i}/{len(rows)} {row['test_id']} {rec['status']} {rec['latency_ms']} ms", flush=True)
    meta = dict(model=model, options=OPTIONS, num_ctx=cfg["options"]["num_ctx"], dev=str(args.dev),
                rows=len(rows), failures=failures)
    (args.output / "run_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
