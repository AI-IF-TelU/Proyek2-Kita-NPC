"""DATA-09: grafik analisis data (PNG) hanya dari statistik yang di-commit (angka saja, tanpa teks data).

Masukan : data/audit/DATA-09-stats.json, DATA-09-porsi.csv, DATA-06-stats.json, DATA-08-stats.json
Keluaran: data/audit/DATA-09-grafik-panjang.png  distribusi kata per giliran target per sumber (train)
          data/audit/DATA-09-grafik-porsi.png    porsi LIGHT/sintetis per potongan k dan komposisi E1/E3-v2
          data/audit/DATA-09-grafik-buang.png    giliran loss:false per alasan (DATA-06) dan dialog dibuang
                                                  per alasan (DATA-06, DATA-08, DATA-09)

    data/.venv/Scripts/python -I -m pip install -r data/requirements-grafik.txt   # sekali
    data/.venv/Scripts/python -I data/scripts/grafik_data.py

Backend Agg dan metadata PNG dikosongkan, sehingga dua kali run byte-identik pada versi matplotlib yang sama
(versi dicatat di requirements-grafik.txt). Warna: tiga slot pertama palet acuan dataviz (lolos semua pasangan
CVD); identitas juga ditulis sebagai label, tidak hanya warna. Kode keluar 1 tanpa traceback bila masukan
tidak ada; tidak ada berkas yang diubah.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402

AUDIT_DIR = Path(__file__).resolve().parents[1] / "audit"
NAMES = {"panjang": "DATA-09-grafik-panjang.png", "porsi": "DATA-09-grafik-porsi.png",
         "buang": "DATA-09-grafik-buang.png"}
SOURCE_COLOR = {"npc_v2": "#257de0", "light": "#f47230", "synthetic": "#00b894"}
SOURCE_LABEL = {"npc_v2": "NPC v2", "light": "LIGHT", "synthetic": "Sintetis"}
TEXT, TEXT2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
DPI = 120


class GrafikError(Exception):
    pass


def load(audit_dir: Path) -> dict:
    try:
        docs = {n: json.loads((audit_dir / f).read_text(encoding="utf-8")) for n, f in
                (("d9", "DATA-09-stats.json"), ("d6", "DATA-06-stats.json"), ("d8", "DATA-08-stats.json"))}
        with open(audit_dir / "DATA-09-porsi.csv", encoding="utf-8", newline="") as f:
            docs["porsi"] = list(csv.DictReader(f))
    except (OSError, ValueError) as e:
        raise GrafikError(f"masukan grafik tidak terbaca: {e}") from None
    return docs


def style(plt) -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": TEXT,
                         "axes.labelcolor": TEXT2, "axes.edgecolor": GRID, "xtick.color": TEXT2,
                         "ytick.color": TEXT2, "axes.facecolor": SURFACE, "figure.facecolor": SURFACE,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                         "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
                         "svg.hashsalt": "DATA-09"})


def chart_length(plt, d9: dict):
    srcs = ["npc_v2", "light", "synthetic"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    for ax, src in zip(axes, srcs):
        st = d9["per_source_split"][src]["train"]
        hist = st["target_words_histogram"]
        total = sum(c for _, c in hist)
        shares = [100 * c / total for _, c in hist]
        ax.bar(range(len(hist)), shares, color=SOURCE_COLOR[src], width=0.85)
        ax.set_xticks(range(len(hist)), [lab for lab, _ in hist], rotation=60, ha="right", fontsize=7)
        tw = st["target_words"]
        ax.set_title(f"{SOURCE_LABEL[src]} train · {total:,} giliran target".replace(",", "."), loc="left",
                     fontsize=10, color=TEXT, pad=16)
        ax.text(0.0, 1.0, f"p10 {tw['p10']} · median {tw['median']:g} · p90 {tw['p90']} kata", transform=ax.transAxes,
                ha="left", va="bottom", fontsize=8, color=TEXT2)
        ax.set_xlabel("kata per giliran target (loss: true)")
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("% giliran target")
    fig.suptitle("Distribusi panjang giliran target per sumber (data-v2.0, train)", x=0.01, ha="left",
                 fontsize=11, color=TEXT)
    fig.tight_layout()
    return fig


def chart_portion(plt, d9: dict, rows: list[dict]):
    k = [int(r["k"]) for r in rows]
    series = [("light_share_turns", "LIGHT · giliran", SOURCE_COLOR["light"], "-"),
              ("light_share_target_tokens", "LIGHT · token target", SOURCE_COLOR["light"], "--"),
              ("synthetic_share_turns", "Sintetis · giliran", SOURCE_COLOR["synthetic"], "-")]
    por = d9["e3v2_portion"]
    kmax = por["k_max_within_caps"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [3, 2]})
    for key, label, color, ls in series:
        y = [100 * float(r[key]) for r in rows]
        ax.plot(k, y, color=color, linestyle=ls, linewidth=2)
        ax.annotate(label, (k[-1], y[-1]), xytext=(4, 0), textcoords="offset points", va="center",
                    fontsize=8, color=TEXT)
    for cap, label in ((30, "batas LIGHT 30%"), (15, "batas sintetis 15%")):
        ax.axhline(cap, color=TEXT2, linewidth=1, linestyle=":")
        ax.text(2, cap + 0.6, label, fontsize=8, color=TEXT2)
    if kmax is not None:
        ax.axvline(kmax, color=TEXT2, linewidth=1)
        ax.text(kmax + 15, 2, f"k terbesar dalam batas = {kmax}", fontsize=8, color=TEXT)
    ax.set_xlim(0, k[-1] * 1.18)
    ax.set_ylim(0, 60)
    ax.set_xlabel("potongan k (peringkat grounding DATA-06)")
    ax.set_ylabel("% dari train E3-v2")
    ax.set_title("Porsi per potongan (token = chat template + loss mask)", loc="left", fontsize=10, color=TEXT)

    npc, syn = por["npc_v2_train"], por["synthetic_train"]
    at = por["at_k_max"] or por["at_k_all"]
    bars = [("E1 · giliran", {"npc_v2": npc["loss_true_turns"]}),
            ("E1 · token", {"npc_v2": npc["target_tokens"]}),
            (f"E3-v2 k={at['k']} · giliran", {"npc_v2": npc["loss_true_turns"], "light": int(at["cum_light_turns"]),
                                               "synthetic": syn["loss_true_turns"]}),
            (f"E3-v2 k={at['k']} · token", {"npc_v2": npc["target_tokens"],
                                             "light": int(at["cum_light_target_tokens"]),
                                             "synthetic": syn["target_tokens"]})]
    for i, (label, parts) in enumerate(bars):
        total, left = sum(parts.values()), 0.0
        for src in ("npc_v2", "light", "synthetic"):
            if src not in parts:
                continue
            w = 100 * parts[src] / total
            bx.barh(i, w, left=left, color=SOURCE_COLOR[src], edgecolor=SURFACE, linewidth=2, height=0.6)
            if w >= 11:
                bx.text(left + w / 2, i, f"{SOURCE_LABEL[src]}\n{w:.1f}%".replace(".", ","), ha="center",
                        va="center", fontsize=7.5, color=SURFACE)
            left += w
    from matplotlib.patches import Patch
    bx.legend(handles=[Patch(color=SOURCE_COLOR[s], label=SOURCE_LABEL[s]) for s in ("npc_v2", "light", "synthetic")],
              loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False, fontsize=8)
    labels = [b[0] + (f"\n(sintetis {100 * b[1]['synthetic'] / sum(b[1].values()):.1f}%)".replace(".", ",")
                      if "synthetic" in b[1] else "") for b in bars]
    bx.set_yticks(range(len(bars)), labels, fontsize=8)
    bx.invert_yaxis()
    bx.set_xlim(0, 100)
    bx.set_xlabel("% giliran atau token target train")
    bx.grid(axis="y", visible=False)
    bx.set_title("Komposisi sumber", loc="left", fontsize=10, color=TEXT)
    fig.suptitle("Porsi sumber E1 dan E3-v2 (potongan final ditetapkan Darel di ML-06)", x=0.01, ha="left",
                 fontsize=11, color=TEXT)
    fig.tight_layout()
    return fig


def hbars(ax, items: list[tuple[str, int]], color: str, title: str, xlabel: str) -> None:
    ax.barh(range(len(items)), [v for _, v in items], color=color, height=0.6)
    ax.set_yticks(range(len(items)), [lab for lab, _ in items], fontsize=8)
    ax.invert_yaxis()
    top = max((v for _, v in items), default=1) or 1
    for i, (_, v) in enumerate(items):
        ax.text(v + top * 0.01, i, f"{v:,}".replace(",", "."), va="center", fontsize=8, color=TEXT)
    ax.set_xlim(0, top * 1.15)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(xlabel)
    ax.set_title(title, loc="left", fontsize=10, color=TEXT)


def chart_dropped(plt, d6: dict, d8: dict, d9: dict):
    reasons = ("greeting", "short", "punct_or_greeting", "duplicate")
    label6 = {"greeting": "sapaan pembuka", "short": "≤ 5 kata", "punct_or_greeting": "tanda baca/sapaan generik",
              "duplicate": "duplikat"}
    turns = [(label6[r], sum(d6["light"][sp]["loss_false_data06_rows_in"][r] for sp in d6["light"])) for r in reasons]
    f8 = d8["filter"]
    label8 = {"bad_format": "format salah", "not_english": "bukan bahasa Inggris",
              "out_of_character": "keluar peran", "rule_not_kept": "aturan tidak dijalankan",
              "rule_violated": "aturan dilanggar", "turn_length": "panjang giliran",
              "action_nonconforming": "aksi tidak seragam", "k7_leak": "K7 (bocor evaluasi)"}
    passed = sum(f8["passed_by_category"].values())
    dialogs = ([(f"DATA-06 · < 3 target (train)", d6["train_dropped_lt_min_targets"])]
               + [(f"DATA-08 · {label8[r]}", f8["dropped_by_first_reason"][r]) for r in f8["order"]]
               + [("DATA-08 · aksi dihapus mematahkan kalimat", len(f8["action_repeat"]["dropped_broken_sentence"])),
                  ("DATA-08 · tidak terpilih (kuota/batas)",
                   passed - len(f8["action_repeat"]["dropped_broken_sentence"]) - d8["selection"]["selected"]),
                  ("DATA-09 · K7 inti (train)", len(d9["k7"]["train_dropped"])),
                  ("DATA-09 · K1–K6 antarsplit (train)", len(d9["audit_k1_k6"]["train_dropped"]))])
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [2, 3]})
    hbars(ax, turns, SOURCE_COLOR["light"], "DATA-06 · giliran LIGHT diberi loss: false",
          "giliran (train + valid + test, sebelum buang < 3 target)")
    hbars(bx, dialogs, SOURCE_COLOR["npc_v2"], "Dialog yang dibuang per alasan", "dialog")
    fig.suptitle("Data yang tidak menjadi target atau dibuang (DATA-06, DATA-08, DATA-09)", x=0.01, ha="left",
                 fontsize=11, color=TEXT)
    fig.tight_layout()
    return fig


def render_all(audit_dir: Path = AUDIT_DIR, out_dir: Path | None = None) -> dict[str, Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir = out_dir or audit_dir
    docs = load(audit_dir)
    style(plt)
    figs = {"panjang": chart_length(plt, docs["d9"]), "porsi": chart_portion(plt, docs["d9"], docs["porsi"]),
            "buang": chart_dropped(plt, docs["d6"], docs["d8"], docs["d9"])}
    tmps = []
    try:
        for key, fig in figs.items():
            path = out_dir / NAMES[key]
            tmp = atomic.tmp_path(path)
            fig.savefig(tmp, format="png", dpi=DPI, metadata={"Software": None})
            tmps.append((tmp, path))
            plt.close(fig)
        atomic.commit_all(tmps)  # semua atau tidak sama sekali
    except BaseException:
        atomic.discard(t for t, _ in tmps)
        raise
    return {path.stem: path for _, path in tmps}


def main(args: list[str]) -> int:
    if args:
        print("pemakaian: grafik_data.py (tanpa argumen)")
        return 1
    try:
        written = render_all()
    except (GrafikError, KeyError, ImportError) as e:
        print(f"GAGAL: {type(e).__name__}: {e}. Tidak ada berkas yang diubah.")
        return 1
    for p in written.values():
        print(f"ditulis {p.relative_to(AUDIT_DIR.parents[1]).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
