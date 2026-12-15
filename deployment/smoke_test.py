"""DEP-02 smoke test: kirim prompt contoh.json ke setiap alias di models.json lewat Ollama.

    python deployment/smoke_test.py "D:\\Model\\ml08-e4-final\\contoh.json"

Lulus jika setiap model menjawab, tidak kosong, dan tidak memuat token template.
Jawaban tidak harus sama dengan contoh.json (lihat training/ML-08-serah-terima.md).
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEAKS = ("<|im_start|>", "<|im_end|>", "<think>")


def chat(host: str, alias: str, messages: list[dict], options: dict, timeout: float = 600) -> tuple[str, float]:
    body = json.dumps({"model": alias, "messages": messages, "stream": False, "options": options}).encode()
    req = urllib.request.Request(f"{host}/api/chat", data=body, headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read())
    return data["message"]["content"], time.perf_counter() - start


def check(text: str) -> str | None:
    if not text.strip():
        return "kosong"
    for leak in LEAKS:
        if leak in text:
            return f"memuat {leak}"
    if sum(c.isascii() for c in text) / len(text) < 0.9:
        return "kemungkinan bukan bahasa Inggris"
    return None


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    cfg = json.loads((HERE / "models.json").read_text(encoding="utf-8"))
    cases = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    failures = 0
    for i, case in enumerate(cases, 1):
        print(f"\n=== Prompt {i}: {case['messages'][-1]['content']}")
        for key in cfg["compare"]:
            alias = cfg["models"][key]["alias"]
            try:
                text, secs = chat(cfg["ollama_host"], alias, case["messages"], cfg["options"])
            except (urllib.error.URLError, OSError) as e:
                print(f"[{key}] GAGAL koneksi ke Ollama: {e}")
                return 1
            problem = check(text)
            failures += problem is not None
            print(f"[{key} {alias} {secs:.1f}s] {'GAGAL ' + problem if problem else 'OK'}\n{text}")
    print(f"\n{'LULUS' if failures == 0 else f'GAGAL ({failures} respons)'}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
