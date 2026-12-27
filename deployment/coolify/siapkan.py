"""Siapkan konfigurasi demo publik saat image dibangun: E4 saja, Ollama di container lain.

    python deployment/coolify/siapkan.py <folder-keluaran>

Sumbernya tetap deployment/models.json, Modelfile.tmpl, dan gguf-manifest.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

DEPLOYMENT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEPLOYMENT))
import create_models  # noqa: E402


def main(out: Path) -> None:
    cfg = create_models.load_config()
    model = cfg["models"]["ft"]
    gguf = Path("/gguf") / model["gguf"]
    sha = json.loads(create_models.MANIFEST.read_text(encoding="utf-8"))["ft"]["sha256"]

    cfg.update(ollama_host="http://ollama:11434", models={"ft": model}, compare=["ft"], default="ft")
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "models.json": json.dumps(cfg, indent=2) + "\n",
        "Modelfile": create_models.render_modelfile(gguf, cfg["options"]),
        "model.env": f"ALIAS={model['alias']}\nGGUF={gguf.as_posix()}\nSHA={sha}\n",
    }
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
