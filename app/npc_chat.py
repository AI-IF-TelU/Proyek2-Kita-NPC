"""DEP-03: logika simulator tanpa UI (konfigurasi, kartu persona, panggilan Ollama).

Model dibaca dari deployment/models.json setiap kali dipanggil, jadi swap model cukup
mengubah file itu + `python deployment/create_models.py`, tanpa mengubah kode ini.
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import requests

APP = Path(__file__).resolve().parent
ROOT = APP.parent
MODELS_JSON = ROOT / "deployment" / "models.json"
PRESETS_JSON = APP / "presets" / "characters.json"

sys.path.insert(0, str(ROOT / "data" / "scripts"))
import card_v2  # noqa: E402


class OllamaError(RuntimeError):
    """Ollama tidak bisa dihubungi atau menolak permintaan."""


@dataclass
class Reply:
    text: str
    seconds: float


def load_models(path: Path = MODELS_JSON) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_presets(path: Path = PRESETS_JSON) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def system_card(character: dict) -> str:
    """Kartu persona v2 yang dikirim sebagai pesan system (Modelfile tidak punya SYSTEM)."""
    return card_v2.render_card(character["card_fields"], character["card_variant"])


def build_messages(character: dict, history: list[dict], user_text: str) -> list[dict]:
    """history berisi giliran sebelumnya: [{"role": "user"|"assistant", "content": str}, ...]."""
    turns = [{"role": m["role"], "content": m["content"]} for m in history]
    return [{"role": "system", "content": system_card(character)}, *turns, {"role": "user", "content": user_text}]


def chat(cfg: dict, model_key: str, messages: list[dict], timeout: float = 300) -> Reply:
    alias = cfg["models"][model_key]["alias"]
    body = {"model": alias, "messages": messages, "stream": False, "options": cfg["options"]}
    start = time.perf_counter()
    try:
        r = requests.post(f"{cfg['ollama_host']}/api/chat", json=body, timeout=timeout)
    except requests.RequestException as e:
        raise OllamaError(f"Ollama tidak bisa dihubungi di {cfg['ollama_host']} ({type(e).__name__}).") from e
    if r.status_code != 200:
        detail = r.json().get("error", r.text) if r.headers.get("content-type", "").startswith("application/json") else r.text
        raise OllamaError(f"Ollama menolak model '{alias}': {detail}")
    return Reply(r.json()["message"]["content"].strip(), time.perf_counter() - start)


def server_status(cfg: dict) -> tuple[bool, str]:
    """(siap?, keterangan). Siap jika server hidup dan semua alias di models.json terpasang."""
    try:
        tags = requests.get(f"{cfg['ollama_host']}/api/tags", timeout=3).json()["models"]
        version = requests.get(f"{cfg['ollama_host']}/api/version", timeout=3).json()["version"]
    except (requests.RequestException, KeyError, ValueError):
        return False, "Ollama is not running. Start it with `ollama serve`."
    installed = {t["name"].removesuffix(":latest") for t in tags}
    missing = [m["alias"] for m in cfg["models"].values() if m["alias"] not in installed]
    if missing:
        return False, f"Ollama {version} is running, but missing: {', '.join(missing)}. Run `python deployment/create_models.py`."
    return True, f"Ollama {version} · ready"
