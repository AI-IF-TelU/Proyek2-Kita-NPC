"""Terima paket data-v1.0 (DATA-04) di mesin mana pun: cek clone, verifikasi, dan baca dengan loader ML.

Clone data harus clone bersih repo ini pada commit rilis DATA-04, terpisah dari clone kerja
(lihat data/audit/DATA-04-serah-terima.md). Skrip ini tidak mengubah berkas di clone tersebut,
kecuali bila --regenerate diberikan: saat itu skrip Dianne dijalankan untuk membuat ulang data/.

    python -I training/scripts/receive_data.py --clone <folder-clone-data> [--regenerate]
           [--python <python-venv-data>] [--out training/runs/data_receipt.json]

Cek: HEAD clone, `git status --porcelain` kosong, SHA-256 lock, `verify_data.py --scope darel` exit 0,
dan keempat berkas train/valid lolos loader chat_data (skema dialog-jsonl/1, jumlah baris).
Berkas test tidak dibaca. Kode keluar 0 jika semua lulus.
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chat_data as cd  # noqa: E402

LOCK = "data/audit/data-v1.0.lock.json"
LOCK_SHA256 = "760a41d7ab518a8228d92a370436d672ae5e6cc1cc4cea21811d79542192af94"
DAREL_FILES = {"data/splits/npc_v2_train.jsonl": 1350, "data/splits/light_train.jsonl": 2700,
               "data/splits/npc_v2_valid.jsonl": 169, "data/splits/light_valid.jsonl": 169}
PIPELINE = ("audit_sources", "normalize", "split", "test_pack")


def git(clone: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(clone), *args], capture_output=True, text=True, check=True).stdout.strip()


def venv_python(clone: Path) -> Path:
    win = clone / "data" / ".venv" / "Scripts" / "python.exe"
    return win if win.exists() else clone / "data" / ".venv" / "bin" / "python"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clone", required=True, type=Path)
    ap.add_argument("--python", type=Path, help="Python venv data (default <clone>/data/.venv)")
    ap.add_argument("--regenerate", action="store_true", help="jalankan pipeline Dianne sebelum verifikasi")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "runs" / "data_receipt.json")
    args = ap.parse_args(argv)
    clone, py = args.clone.resolve(), (args.python or venv_python(args.clone.resolve()))
    receipt = {"task": "DATA-04 diterima untuk ML-02", "checked_utc": datetime.now(timezone.utc).isoformat(
        timespec="seconds"), "os": platform.platform(), "clone": str(clone), "checks": {}}
    checks = receipt["checks"]
    try:
        receipt["head"] = git(clone, "rev-parse", "HEAD")
        checks["git_status_clean_before"] = git(clone, "status", "--porcelain") == ""
        checks["lock_sha256"] = cd.sha256_file(clone / LOCK) == LOCK_SHA256
        if not py.exists():
            raise FileNotFoundError(f"Python venv data tidak ada: {py}. Buat dengan langkah DATA-04-serah-terima.md")
        # -I mengabaikan PYTHONIOENCODING; -X utf8 memaksa keluaran anak UTF-8 di Windows (cp1252).
        run = lambda *a: subprocess.run([str(py), "-X", "utf8", "-I", *a], cwd=clone, capture_output=True,  # noqa: E731
                                        text=True, encoding="utf-8", errors="replace")
        receipt["python"] = run("-c", "import sys; print(sys.version.split()[0])").stdout.strip()
        if args.regenerate:
            for step in PIPELINE:
                r = run(f"data/scripts/{step}.py")
                checks[f"regenerate_{step}"] = r.returncode == 0
                if r.returncode:
                    raise RuntimeError(f"{step}.py exit {r.returncode}: {(r.stdout + r.stderr)[-1500:]}")
        r = run("data/scripts/verify_data.py", "--scope", "darel")
        lines = r.stdout.strip().splitlines()
        receipt["verify_data"] = {"exit": r.returncode, "first_line": lines[0] if lines else "",
                                  "last_line": lines[-1] if lines else ""}
        checks["verify_data_darel"] = r.returncode == 0
        loaded = {}
        for rel, want in DAREL_FILES.items():
            rows = cd.load_jsonl(clone / rel)
            loaded[rel] = {"rows": len(rows), "sources": sorted({x["source"] for x in rows}),
                           "splits": sorted({x["split"] for x in rows})}
            checks[f"loader_{Path(rel).stem}"] = len(rows) == want
        receipt["loaded"] = loaded
        checks["git_status_clean_after"] = git(clone, "status", "--porcelain") == ""
    except Exception as e:  # noqa: BLE001 - dicatat di receipt
        receipt["error"] = f"{type(e).__name__}: {e}"
        checks.setdefault("completed", False)
    receipt["status"] = "LULUS" if checks and all(checks.values()) and "error" not in receipt else "GAGAL"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in checks.items():
        print(f"  {k}: {'lulus' if v else 'GAGAL'}")
    if "error" in receipt:
        print(f"  error: {receipt['error']}")
    print(f"{receipt['status']}: penerimaan data-v1.0 di {receipt['os']} (receipt {args.out})")
    return 0 if receipt["status"] == "LULUS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
