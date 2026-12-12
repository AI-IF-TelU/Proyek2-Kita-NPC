"""ML-06: buat 4 kurva loss PNG deterministik dari JSON laporan tersanitasi.

Berkas keluaran (hanya untuk laporan JSON yang tersedia di `--audit-dir`):
  - ML-06-kurva-pilot.png  perbandingan pilot E1 (lr 1e-4 vs 2e-4)
  - ML-06-kurva-e1.png     kurva train loss & valid NLL E1
  - ML-06-kurva-e3v2.png   kurva train loss & valid NLL E3-v2
  - ML-06-kurva-e3v1.png   kurva E3-v1 sebagai studi kasus kegagalan

    python -I training/scripts/plot_ml06_curves.py [--audit-dir training/audit] [--out-dir training/audit]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
TRAINING = SCRIPTS.parent
REPO = TRAINING.parent
DATA_SCRIPTS = REPO / "data" / "scripts"
if str(DATA_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(DATA_SCRIPTS))
import atomic  # noqa: E402

BLUE, ORANGE, GREEN = "#257de0", "#f47230", "#00b894"
TEXT, TEXT2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
DPI = 120


class PlotError(Exception):
    pass


def _style(plt) -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "text.color": TEXT,
        "axes.labelcolor": TEXT2,
        "axes.edgecolor": GRID,
        "xtick.color": TEXT2,
        "ytick.color": TEXT2,
        "axes.facecolor": SURFACE,
        "figure.facecolor": SURFACE,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "svg.hashsalt": "ML-06",
    })


def _load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise PlotError(f"{path} tidak terbaca: {e}") from None


def plot_run_curve(plt, report: dict, title: str, subtitle: str):
    tlog = report.get("train", {}).get("log") or []
    evals = report.get("evals") or []
    e0 = report.get("e0_valid") or {}
    best_step = (report.get("best") or {}).get("step")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.2))
    if tlog:
        ax1.plot([x["step"] for x in tlog], [x["loss"] for x in tlog], color=BLUE, linewidth=1.8, label="train loss")
        ax1.legend(frameon=False, fontsize=8)
    ax1.set_title("Train loss per langkah", loc="left", fontsize=10, color=TEXT)
    ax1.set_xlabel("langkah optimizer")
    ax1.set_ylabel("loss")

    series = [("npc_v2", "valid NPC v2", BLUE, "-"),
              ("light", "valid LIGHT", ORANGE, "-"),
              ("macro_valid_nll", "macro valid NLL", GREEN, "--")]
    if evals:
        steps = [e["step"] for e in evals]
        for key, label, color, ls in series:
            if key in evals[0]:
                ax2.plot(steps, [e[key] for e in evals], color=color, linestyle=ls, marker="o", markersize=4,
                         linewidth=1.8, label=label)
                if key in e0 and isinstance(e0[key], (int, float)):
                    ax2.axhline(e0[key], color=color, linestyle=":", linewidth=1.0, alpha=0.65)
        if best_step is not None:
            ax2.axvline(best_step, color=TEXT2, linestyle="-.", linewidth=1.0)
            ax2.text(best_step, ax2.get_ylim()[1], f" best={best_step}", va="top", fontsize=8, color=TEXT)
        ax2.legend(frameon=False, fontsize=8)
    ax2.set_title("Valid NLL (garis titik = E0 base)", loc="left", fontsize=10, color=TEXT)
    ax2.set_xlabel("langkah optimizer")
    ax2.set_ylabel("NLL per token target")

    fig.suptitle(f"{title} — {subtitle}", x=0.01, ha="left", fontsize=11, color=TEXT)
    fig.tight_layout()
    return fig


def plot_pilot_curve(plt, pilot_doc: dict):
    cands = pilot_doc.get("candidates") or []
    colors = [GREEN, BLUE]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.2))
    for cand, color in zip(cands, colors):
        label = f"{cand.get('run_id')} (lr={cand.get('learning_rate')})"
        tlog = cand.get("train_log") or []
        if tlog:
            ax1.plot([x["step"] for x in tlog], [x["loss"] for x in tlog], color=color, linewidth=1.8, label=label)
        nll = cand.get("macro_valid_nll")
        if isinstance(nll, (int, float)):
            ax2.bar(label, nll, color=color, width=0.45)
            ax2.text(label, nll, f"{nll:.4f}", ha="center", va="bottom", fontsize=8.5, color=TEXT)

    ax1.set_title("Train loss pilot (<= langkah 150)", loc="left", fontsize=10, color=TEXT)
    ax1.set_xlabel("langkah optimizer")
    ax1.set_ylabel("loss")
    ax1.legend(frameon=False, fontsize=8)

    ax2.set_title(f"Valid NLL @ langkah {pilot_doc.get('step', 150)}", loc="left", fontsize=10, color=TEXT)
    ax2.set_ylabel("macro valid NLL")
    ax2.grid(axis="x", visible=False)

    fig.suptitle(f"Pilot E1 · {pilot_doc.get('reason', '')}", x=0.01, ha="left", fontsize=10.5, color=TEXT)
    fig.tight_layout()
    return fig


def render_all(
    audit_dir: Path = TRAINING / "audit",
    e3v1_path: Path | None = None,
    out_dir: Path | None = None,
) -> dict[str, Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    _style(plt)
    out_dir = out_dir or audit_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    e3v1_file = e3v1_path or (audit_dir / "ML-03-E3-run.json")
    if not e3v1_file.is_file():
        e3v1_file = TRAINING / "audit" / "ML-03-E3-run.json"

    figs: dict[str, object] = {}
    pilot_file = audit_dir / "ML-06-pilot.json"
    if pilot_file.is_file():
        figs["ML-06-kurva-pilot.png"] = plot_pilot_curve(plt, _load_json(pilot_file))

    for fname, out_name, title, subtitle in (
        ("ML-06-E1-run.json", "ML-06-kurva-e1.png", "E1 (NPC v2 saja)", "data-v2.0"),
        ("ML-06-E3v2-run.json", "ML-06-kurva-e3v2.png", "E3-v2 (NPC v2 + LIGHT + Sintetis)", "data-v2.0"),
    ):
        p = audit_dir / fname
        if p.is_file():
            figs[out_name] = plot_run_curve(plt, _load_json(p), title, subtitle)

    if e3v1_file.is_file():
        figs["ML-06-kurva-e3v1.png"] = plot_run_curve(
            plt,
            _load_json(e3v1_file),
            "E3-v1 (data-v1.0)",
            "Studi kasus kegagalan: valid NLL turun, gagal kasus khusus QA-04",
        )

    if not figs:
        raise PlotError(f"tidak ada laporan JSON ML-06/ML-03 di {audit_dir}")

    tmps = []
    written: dict[str, Path] = {}
    try:
        for name, fig in figs.items():
            dest = out_dir / name
            tmp = atomic.tmp_path(dest)
            fig.savefig(tmp, format="png", dpi=DPI, metadata={"Software": None})
            tmps.append((tmp, dest))
            written[name] = dest
            plt.close(fig)
        atomic.commit_all(tmps)
    except BaseException:
        atomic.discard(t for t, _ in tmps)
        raise
    return written


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audit-dir", type=Path, default=TRAINING / "audit")
    ap.add_argument("--e3v1", type=Path)
    ap.add_argument("--out-dir", type=Path)
    args = ap.parse_args(argv)
    try:
        written = render_all(args.audit_dir, e3v1_path=args.e3v1, out_dir=args.out_dir)
    except (PlotError, KeyError, ImportError, OSError, ValueError) as e:
        print(f"GAGAL: {type(e).__name__}: {e}. Tidak ada berkas yang diubah.")
        return 1
    for name, p in written.items():
        print(f"ditulis {p.as_posix()} ({name})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
