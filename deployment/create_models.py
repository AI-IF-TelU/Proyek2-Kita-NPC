"""DEP-02: daftarkan GGUF di models.json ke Ollama dengan alias stabil.

Swap model (mis. E3-v2 -> E4) cukup ganti berkas GGUF/entri di models.json
lalu jalankan ulang skrip ini. Kode simulator hanya memakai alias.

    python deployment/create_models.py            # semua model
    python deployment/create_models.py ft         # satu model
    python deployment/create_models.py --dry-run  # hanya tulis Modelfile
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "models.json"
TEMPLATE = HERE / "Modelfile.tmpl"
BUILD = HERE / "build"
MANIFEST = HERE / "gguf-manifest.json"


def load_config(path: Path = CONFIG) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def render_modelfile(gguf: Path, options: dict, template: str | None = None) -> str:
    text = template if template is not None else TEMPLATE.read_text(encoding="utf-8")
    text = text.replace("{GGUF}", gguf.as_posix())
    for key, value in options.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    return h.hexdigest()


def ollama_exe() -> str:
    exe = shutil.which("ollama")
    if not exe:
        sys.exit("ollama tidak ditemukan di PATH. Pasang Ollama atau tambahkan foldernya ke PATH.")
    return exe


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="*", help="kunci model di models.json (default: semua)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = load_config()
    keys = args.keys or list(cfg["models"])
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    BUILD.mkdir(exist_ok=True)

    for key in keys:
        m = cfg["models"][key]
        gguf = Path(cfg["gguf_dir"]) / m["gguf"]
        if not gguf.is_file():
            print(f"GAGAL {key}: GGUF tidak ada: {gguf}")
            return 1
        modelfile = BUILD / f"Modelfile.{key}"
        modelfile.write_text(render_modelfile(gguf, cfg["options"]), encoding="utf-8")
        print(f"{key}: Modelfile -> {modelfile}")
        if args.dry_run:
            continue
        print(f"{key}: menghitung SHA-256 {gguf.name} ...")
        digest = sha256(gguf)
        exe = ollama_exe()
        subprocess.run([exe, "create", m["alias"], "-f", str(modelfile)], check=True)
        version = subprocess.run([exe, "--version"], capture_output=True, text=True).stdout.strip()
        manifest[key] = {
            "alias": m["alias"],
            "label": m["label"],
            "gguf": m["gguf"],
            "bytes": gguf.stat().st_size,
            "sha256": digest,
            "quant": m["quant"],
            "source": m["source"],
            "revision": m["revision"],
            "ollama": version.splitlines()[-1] if version else "",
        }
        print(f"{key}: OK {m['alias']} sha256={digest[:12]}")

    if not args.dry_run:
        MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"Manifest -> {MANIFEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
