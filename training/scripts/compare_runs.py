"""ML-01: bandingkan dua smoke run untuk membuktikan run pendek dapat diulang.

Lulus jika kedua run berstatus ok, memakai konfigurasi, model, dan data yang sama, dan selisih
loss per langkah serta loss probe tidak melebihi `checks.repeat_loss_abs_tol` di konfigurasi.
Pustaka standar saja.

    python -I training/scripts/compare_runs.py training/runs/<id>/a training/runs/<id>/b
Kode keluar 0 jika lulus, 1 jika tidak.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def compare(a: dict, b: dict) -> dict:
    tol = a["config"]["checks"]["repeat_loss_abs_tol"]
    la, lb = a.get("train", {}).get("losses", []), b.get("train", {}).get("losses", [])
    diffs = [abs(x - y) for x, y in zip(la, lb)]
    pa, pb = a.get("probe", {}).get("trained"), b.get("probe", {}).get("trained")
    checks = {
        "both_ok": a.get("status") == "ok" and b.get("status") == "ok",
        "same_config": a.get("config_sha256") == b.get("config_sha256"),
        "same_model": a.get("model") == b.get("model"),
        "same_data": a.get("data", {}).get("files") == b.get("data", {}).get("files"),
        "same_steps": bool(la) and len(la) == len(lb),
        "loss_within_tol": bool(diffs) and max(diffs) <= tol,
        "probe_within_tol": pa is not None and pb is not None and abs(pa - pb) <= tol,
    }
    return {"tolerance": tol, "max_step_loss_diff": max(diffs, default=None),
            "probe_trained": [pa, pb], "checks": checks, "status": "ok" if all(checks.values()) else "failed"}


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("pemakaian: compare_runs.py <run_a> <run_b>")
        return 2
    try:
        a, b = (json.loads((Path(p) / "report.json").read_text(encoding="utf-8")) for p in argv)
        result = compare(a, b)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"GAGAL: {type(e).__name__}: {e}")
        return 1
    out = Path(argv[0]).parent / "compare.json"
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for k, v in result["checks"].items():
        print(f"  {k}: {'lulus' if v else 'GAGAL'}")
    print(f"selisih loss per langkah maks {result['max_step_loss_diff']}, toleransi {result['tolerance']}")
    print(f"{'LULUS' if result['status'] == 'ok' else 'GAGAL'}: pengulangan smoke run ({out})")
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
