"""DEP-04: ukur latensi dan memori demo di mesin ini, dengan alur yang sama seperti simulator.

    python deployment/demo_bench.py --label <nama-perangkat>

Untuk setiap mode (Bandingkan: semua model di "compare" bergantian; Roleplay: model "default"),
skrip mengosongkan model dari memori lalu memutar 3 quick prompt preset pertama sebagai
percakapan multi-turn. Giliran pertama = mulai dingin (model dimuat dari disk).
Hasil: deployment/bench/<label>.json. Butuh `requests` (app/requirements.txt); psutil opsional.
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "data" / "scripts"))
import card_v2  # noqa: E402


def gpu_info() -> dict | None:
    if not shutil.which("nvidia-smi"):
        return None
    out = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader,nounits"],
        capture_output=True, text=True,
    ).stdout.strip().splitlines()
    if not out:
        return None
    name, used, total = [x.strip() for x in out[0].split(",")]
    return {"name": name, "vram_used_mib": int(used), "vram_total_mib": int(total)}


def ram_info() -> dict | None:
    try:
        import psutil
    except ImportError:
        return None
    vm = psutil.virtual_memory()
    return {"ram_total_gb": round(vm.total / 2**30, 1), "ram_used_gb": round(vm.used / 2**30, 1)}


def loaded(host: str) -> list[dict]:
    """Model yang sedang dimuat Ollama: ukuran total dan bagian di VRAM (sisanya di RAM)."""
    rows = requests.get(f"{host}/api/ps", timeout=10).json().get("models", [])
    return [
        {"model": m["name"].removesuffix(":latest"), "size_gb": round(m["size"] / 2**30, 2),
         "vram_gb": round(m.get("size_vram", 0) / 2**30, 2)}
        for m in rows
    ]


def unload_all(host: str) -> None:
    for m in requests.get(f"{host}/api/ps", timeout=10).json().get("models", []):
        requests.post(f"{host}/api/generate", json={"model": m["name"], "keep_alive": 0}, timeout=60)
    time.sleep(2)


def chat(host: str, alias: str, messages: list[dict], options: dict) -> dict:
    start = time.perf_counter()
    r = requests.post(f"{host}/api/chat", json={"model": alias, "messages": messages, "stream": False,
                                               "options": options}, timeout=600)
    r.raise_for_status()
    d = r.json()
    tokens = d.get("eval_count", 0)
    return {
        "text": d["message"]["content"].strip(),
        "seconds": round(time.perf_counter() - start, 2),
        "load_s": round(d.get("load_duration", 0) / 1e9, 2),
        "tokens": tokens,
        "tok_per_s": round(tokens / (d["eval_duration"] / 1e9), 1) if d.get("eval_duration") else None,
    }


def run_mode(cfg: dict, keys: list[str], character: dict, prompts: list[str]) -> dict:
    host = cfg["ollama_host"]
    system = {"role": "system", "content": card_v2.render_card(character["card_fields"], character["card_variant"])}
    history = {k: [] for k in keys}
    turns, peak_vram, peak_ram = [], 0, 0.0
    unload_all(host)
    for i, prompt in enumerate(prompts, 1):
        row = {"turn": i, "prompt": prompt, "replies": {}}
        for k in keys:
            msgs = [system, *history[k], {"role": "user", "content": prompt}]
            rep = chat(host, cfg["models"][k]["alias"], msgs, cfg["options"])
            history[k] += [{"role": "user", "content": prompt}, {"role": "assistant", "content": rep["text"]}]
            row["replies"][k] = rep
            print(f"  giliran {i} {k}: {rep['seconds']:.1f} s (muat {rep['load_s']:.1f} s, {rep['tok_per_s']} token/s)")
            gpu, ram = gpu_info(), ram_info()
            peak_vram = max(peak_vram, gpu["vram_used_mib"] if gpu else 0)
            peak_ram = max(peak_ram, ram["ram_used_gb"] if ram else 0.0)
        row["turn_seconds"] = round(sum(r["seconds"] for r in row["replies"].values()), 2)
        row["ollama_loaded"] = loaded(host)
        turns.append(row)
    warm = [t["turn_seconds"] for t in turns[1:]]
    return {
        "models": keys,
        "cold_turn_s": turns[0]["turn_seconds"],
        "warm_turn_median_s": round(statistics.median(warm), 2) if warm else None,
        "peak_vram_mib": peak_vram or None,
        "peak_ram_used_gb": peak_ram or None,
        "turns": turns,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True, help="nama perangkat yang belum dipakai, mis. laptop-uji-2")
    ap.add_argument("--preset", default="bartender")
    args = ap.parse_args()

    out = HERE / "bench" / f"{args.label}.json"
    if out.exists():
        sys.exit(f"{out} sudah ada. Pakai --label lain agar hasil sebelumnya tidak tertimpa.")
    cfg = json.loads((HERE / "models.json").read_text(encoding="utf-8"))
    presets = json.loads((ROOT / "app" / "presets" / "characters.json").read_text(encoding="utf-8"))
    character = next(c for c in presets["characters"] if c["id"] == args.preset)
    prompts = character["quick_prompts"][:3]
    try:
        version = requests.get(f"{cfg['ollama_host']}/api/version", timeout=5).json()["version"]
    except requests.RequestException:
        sys.exit("Ollama tidak berjalan. Jalankan `ollama serve` dulu.")

    result = {
        "label": args.label,
        "date": time.strftime("%Y-%m-%d"),
        "machine": {"os": f"{platform.system()} {platform.release()}", "cpu": platform.processor(), "gpu": gpu_info(), **(ram_info() or {})},
        "ollama": version,
        "options": cfg["options"],
        "gguf": {k: cfg["models"][k]["gguf"] for k in cfg["models"]},
        "preset": args.preset,
        "modes": {},
    }
    for mode, keys in (("compare", cfg["compare"]), ("roleplay", [cfg["default"]])):
        print(f"Mode {mode}: {', '.join(keys)}")
        result["modes"][mode] = run_mode(cfg, keys, character, prompts)
        m = result["modes"][mode]
        print(f"  -> dingin {m['cold_turn_s']} s, hangat median {m['warm_turn_median_s']} s, "
              f"VRAM puncak {m['peak_vram_mib']} MiB, RAM puncak {m['peak_ram_used_gb']} GB")

    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Hasil -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
