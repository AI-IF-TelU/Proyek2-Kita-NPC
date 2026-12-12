"""ML-06: agregasi, sanitasi, perbandingan pilot, dan laporan pelatihan E1 & E3-v2.

Membaca laporan run dari Colab/PC (`<runs-dir>/ml06-pilot-e1-lr1e4`, `ml06-e1-run1`, `ml06-e3v2-run1`),
menghilangkan path lokal & traceback lewat `report_e3.sanitized`, membandingkan pilot `lr 1e-4` vs
`2e-4`, lalu menulis ke `--audit-dir`:
  - ML-06-pilot.json
  - ML-06-E1-run.json
  - ML-06-E3v2-run.json
  - ML-06-laporan.md

    python -I training/scripts/report_ml06.py --runs-dir <dir_runs> [--audit-dir training/audit] [--strict]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
TRAINING = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import report_e3 as re3  # noqa: E402
import report_ml01 as rm  # noqa: E402

GIB = 2**30
KEY_PKGS = ("torch", "unsloth", "trl", "transformers", "peft", "bitsandbytes", "tokenizers")


def _write_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def _write_text(path: Path, text: str) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def eval_at_step(report: dict, step: int) -> dict | None:
    """Ambil entri evaluasi pada `step` (atau entri terakhir jika `global_step == step`)."""
    evals = report.get("evals") or []
    for ev in evals:
        if ev.get("step") == step:
            return ev
    if evals and report.get("train", {}).get("global_step") == step:
        return evals[-1]
    return None


def _pilot_candidate(report: dict, step: int) -> dict:
    sft = report.get("sft_config", {}).get("applied", {})
    lr = sft.get("learning_rate", report.get("overrides", {}).get("learning_rate"))
    ev = eval_at_step(report, step)
    probe = (ev or {}).get("probe") or {}
    tlog = [h for h in (report.get("train", {}).get("log") or []) if h.get("step", 0) <= step]
    return {
        "run_id": report.get("run_id", "-"),
        "learning_rate": lr,
        "step": step,
        "status": report.get("status"),
        "macro_valid_nll": (ev or {}).get("macro_valid_nll"),
        "npc_v2": (ev or {}).get("npc_v2"),
        "probe": probe,
        "train_log": tlog,
    }


def compare_pilots(pilot_a: dict, pilot_b: dict, step: int = 150) -> dict:
    """Bandingkan dua kandidat pilot E1 pada `step` dan pilih `lr` terbaik yang lolos probe QA-05."""
    cands = [_pilot_candidate(pilot_a, step), _pilot_candidate(pilot_b, step)]
    passing = []
    for idx, c in enumerate(cands):
        nll = c.get("macro_valid_nll")
        if c.get("probe", {}).get("passed") is True and isinstance(nll, (int, float)) and math.isfinite(nll):
            passing.append((idx, c))

    if passing:
        # NLL terendah menang; seri dipecah dengan rule_keyword_rate tertinggi, lalu kandidat B (default 2e-4).
        _, winner = min(
            passing,
            key=lambda item: (
                item[1]["macro_valid_nll"],
                -(item[1]["probe"].get("rule_keyword_rate") or 0.0),
                0 if item[0] == 1 else 1,
            ),
        )
        status = "go"
        chosen_run_id = winner["run_id"]
        chosen_lr = winner["learning_rate"]
        reason = (f"Pilih {chosen_run_id} (lr={chosen_lr}): macro_valid_nll {winner['macro_valid_nll']:.4f} "
                  f"terendah di antara kandidat yang lulus probe QA-05.")
    else:
        status = "no_go"
        chosen_run_id = None
        chosen_lr = None
        reason = "Tidak ada kandidat pilot yang lulus gerbang probe perilaku QA-05."

    return {
        "task": "ML-06",
        "kind": "pilot_comparison",
        "step": step,
        "status": status,
        "both_passed_probe": len(passing) == len(cands),
        "chosen_run_id": chosen_run_id,
        "chosen_lr": chosen_lr,
        "reason": reason,
        "candidates": cands,
    }


def _fmt(val, nd: int = 4) -> str:
    return f"{val:.{nd}f}" if isinstance(val, (int, float)) and math.isfinite(val) else "-"


def _gib(val) -> str:
    return f"{val / GIB:.2f} GiB" if isinstance(val, (int, float)) else "-"


def _run_summary_row(label: str, r: dict | None) -> str:
    if not r:
        return f"| {label} | belum dijalankan | - | - | - | - | - | - |"
    tr = r.get("train", {})
    sft = r.get("sft_config", {})
    best = r.get("best", {})
    bv = best.get("valid", {})
    e0 = r.get("e0_valid", {})
    lr = sft.get("applied", {}).get("learning_rate", "-")
    vram = _gib(tr.get("peak_vram_reserved_bytes"))
    dev = "; ".join(r.get("deviations") or []) or "0"
    return (f"| {label} (`{r.get('run_id', '-')}`) | {r.get('status', '-')} | {lr} | "
            f"{tr.get('global_step', '-')}/{tr.get('expected_steps', '-')} | {tr.get('seconds', '-')} s / {vram} | "
            f"{_fmt(e0.get('macro_valid_nll'))} → {_fmt(bv.get('macro_valid_nll'))} (step {best.get('step', '-')}) | "
            f"{tr.get('target_tokens_actual', {})} | {dev} |")


def build_markdown(pilot: dict | None, e1: dict | None, e3v2: dict | None, e3v1: dict | None) -> str:
    lines = ["# Laporan Pelatihan ML-06 · Pilot, E1, dan E3-v2", ""]

    ref = e3v2 or e1
    if ref:
        env = ref.get("env", {})
        gpu = (env.get("nvidia_smi", {}).get("gpus") or [{}])[0]
        pkgs = env.get("packages", {})
        pkg_str = ", ".join(f"{k} {pkgs[k]}" for k in KEY_PKGS if k in pkgs)
        lines += [
            "## Lingkungan GPU",
            "",
            f"- **Mesin & GPU:** {env.get('os', '-')}, Python {env.get('python', '-')}, "
            f"{gpu.get('name', '-')} ({gpu.get('memory.total', '-')}), presisi "
            f"`{ref.get('sft_config', {}).get('precision', '-')}`.",
            f"- **Paket:** {pkg_str}.",
            "",
        ]

    lines += ["## 1. Perbandingan Pilot E1", ""]
    if pilot:
        lines += [
            f"- **Keputusan (`status={pilot['status']}`):** {pilot['reason']}",
            "",
            "| Kandidat | lr | NLL valid @ step | Median kata probe | Inggris | Out-of-role | Rule keywords | Lulus probe |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |",
        ]
        for c in pilot.get("candidates", []):
            pr = c.get("probe", {})
            eng = f"{pr.get('english_count', '-')}/{pr.get('n_prompts', '-')}"
            oor = f"{pr.get('out_of_role_count', '-')}/{pr.get('n_prompts', '-')}"
            rk = f"{pr.get('rule_keyword_hits', '-')}/{pr.get('rule_prompts', '-')}"
            lines.append(
                f"| `{c.get('run_id', '-')}` | {c.get('learning_rate', '-')} | {_fmt(c.get('macro_valid_nll'))} | "
                f"{_fmt(pr.get('median_words'), 1)} | {eng} | {oor} | {rk} | "
                f"{'Ya' if pr.get('passed') else 'Tidak'} |"
            )
    else:
        lines.append("- Pilot pembanding `lr 1e-4` belum tersedia.")
    lines.append("")

    lines += [
        "## 2. Ringkasan Pelatihan E1 & E3-v2",
        "",
        "| Eksperimen | Status | lr | Langkah | Durasi / VRAM reserved | E0 → Terbaik macro NLL | Token target aktual | Deviasi |",
        "| --- | --- | ---: | ---: | --- | --- | --- | --- |",
        _run_summary_row("E1", e1),
        _run_summary_row("E3-v2", e3v2),
        "",
    ]

    if e3v2 and e3v2.get("v2_caps"):
        c = e3v2["v2_caps"]
        lines += [
            "### Potongan LIGHT & Porsi E3-v2",
            "",
            f"- **Porsi aktual:** LIGHT giliran `{c.get('light_share_turns')}`, LIGHT token "
            f"`{c.get('light_share_tokens')}`, synthetic giliran `{c.get('synthetic_share_turns')}`.",
            f"- **Token per sumber:** `{c.get('target_tokens_by_source')}`; giliran `{c.get('target_turns_by_source')}`.",
            "",
        ]

    lines += [
        "## 3. Validasi per Sumber, Probe QA-05, & Pemilihan Checkpoint",
        "",
        "| Eksperimen | Sumber valid | E0 valid NLL | Terbaik valid NLL | Probe terbaik (med / EN / OOR / rule) | Ditolak (nonfinite / probe) |",
        "| --- | --- | ---: | ---: | --- | --- |",
    ]
    for label, r in (("E1", e1), ("E3-v2", e3v2)):
        if not r:
            lines.append(f"| {label} | - | - | - | belum tersedia | - |")
            continue
        e0 = r.get("e0_valid", {})
        best = r.get("best", {})
        bv = best.get("valid", {})
        pr = best.get("probe") or {}
        srcs = [s for s in ("npc_v2", "light") if s in bv]
        e0_str = ", ".join(f"{s}={_fmt(e0.get(s))}" for s in srcs) + f" (macro={_fmt(e0.get('macro_valid_nll'))})"
        bv_str = ", ".join(f"{s}={_fmt(bv.get(s))}" for s in srcs) + f" (macro={_fmt(bv.get('macro_valid_nll'))})"
        pr_str = (f"med={_fmt(pr.get('median_words'), 1)}w, EN={pr.get('english_count', '-')}/{pr.get('n_prompts', '-')}, "
                  f"OOR={pr.get('out_of_role_count', '-')}, rule={pr.get('rule_keyword_hits', '-')}/{pr.get('rule_prompts', '-')}")
        rej = f"{best.get('rejected_nonfinite_steps') or []} / {best.get('rejected_probe_steps') or []}"
        lines.append(f"| {label} | {', '.join(srcs)} | {e0_str} | {bv_str} (step {best.get('step', '-')}) | {pr_str} | {rej} |")
    lines.append("")

    lines += [
        "## 4. Artefak Adapter & Verifikasi Muat Ulang",
        "",
        "| Eksperimen | `adapter_model.safetensors` SHA-256 | Lokasi penyimpanan tim | Cek reload E0 / Adapter |",
        "| --- | --- | --- | --- |",
    ]
    for label, r in (("E1", e1), ("E3-v2", e3v2)):
        if not r:
            lines.append(f"| {label} | - | belum tersedia | - |")
            continue
        sha = r.get("best", {}).get("adapter_sha256", {}).get("adapter_model.safetensors", "-")
        chk = r.get("checks", {})
        rel_ok = f"{chk.get('e0_base_loads_alone')} / {chk.get('adapter_reloads_on_same_base')}"
        lines.append(f"| {label} | `{sha}` | `Kita-NPC/runs/{r.get('run_id', '-')}/train/adapter_best/` | {rel_ok} |")
    lines.append("")

    lines += [
        "## 5. Kurva Loss & Studi Kasus E3-v1",
        "",
        "- [Kurva Pilot E1 (`lr 1e-4` vs `2e-4`)](ML-06-kurva-pilot.png)",
        "- [Kurva Pelatihan E1](ML-06-kurva-e1.png)",
        "- [Kurva Pelatihan E3-v2](ML-06-kurva-e3v2.png)",
        "- [Kurva Studi Kasus Kegagalan E3-v1](ML-06-kurva-e3v1.png)",
    ]
    if e3v1:
        b1 = e3v1.get("best", {})
        v1 = b1.get("valid", {})
        lines.append(
            f"- **Catatan E3-v1 (`{e3v1.get('run_id', '-')}`):** langkah terbaik {b1.get('step', '-')} "
            f"(`npc_v2={_fmt(v1.get('npc_v2'))}`, `light={_fmt(v1.get('light'))}`, "
            f"`macro={_fmt(v1.get('macro_valid_nll'))}`) gagal banyak kasus khusus QA-04 karena dominasi giliran "
            f"pendek LIGHT (58,7%) dan ketidakcocokan format `system`, sehingga menjadi studi kasus kegagalan."
        )
    lines.append("")
    return rm.scrub("\n".join(lines))


def _load_sanitized(run_dir: Path | None) -> dict | None:
    if not run_dir:
        return None
    rep = rm.load(Path(run_dir) / "train" / "report.json")
    if rep is None:
        return None
    return re3.sanitized(rep, rep.get("run_id") or Path(run_dir).name, "train")


def generate(
    runs_dir: Path | None = None,
    e1_dir: Path | None = None,
    pilot_dir: Path | None = None,
    pilot_b_dir: Path | None = None,
    e3v2_dir: Path | None = None,
    e3v1_path: Path = TRAINING / "audit" / "ML-03-E3-run.json",
    audit_dir: Path = TRAINING / "audit",
    pilot_step: int = 150,
    strict: bool = False,
) -> tuple[int, dict]:
    if runs_dir is not None:
        e1_dir = e1_dir or (runs_dir / "ml06-e1-run1")
        pilot_dir = pilot_dir or (runs_dir / "ml06-pilot-e1-lr1e4")
        e3v2_dir = e3v2_dir or (runs_dir / "ml06-e3v2-run1")

    e1 = _load_sanitized(e1_dir)
    pilot_a = _load_sanitized(pilot_dir)
    pilot_b = _load_sanitized(pilot_b_dir) if pilot_b_dir else e1
    e3v2 = _load_sanitized(e3v2_dir)
    e3v1 = rm.load(e3v1_path) if e3v1_path and Path(e3v1_path).is_file() else None

    pilot = compare_pilots(pilot_a, pilot_b, step=pilot_step) if (pilot_a and pilot_b) else None

    audit_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for name, doc in (
        ("ML-06-pilot.json", pilot),
        ("ML-06-E1-run.json", e1),
        ("ML-06-E3v2-run.json", e3v2),
    ):
        if doc is not None:
            p = audit_dir / name
            _write_json(p, doc)
            written.append(name)

    md_path = audit_dir / "ML-06-laporan.md"
    _write_text(md_path, build_markdown(pilot, e1, e3v2, e3v1))
    written.append("ML-06-laporan.md")

    loaded = [r for r in (pilot_a, e1, e3v2) if r is not None]
    all_runs_ok = bool(loaded) and all(r.get("status") == "ok" for r in loaded)
    if strict:
        ok = (
            pilot is not None and pilot.get("status") == "go"
            and e1 is not None and e1.get("status") == "ok"
            and e3v2 is not None and e3v2.get("status") == "ok"
        )
    else:
        ok = all_runs_ok and (pilot is None or pilot.get("status") == "go")
    return (0 if ok else 1), {"written": written, "pilot_status": pilot["status"] if pilot else None}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-dir", type=Path)
    ap.add_argument("--e1", type=Path)
    ap.add_argument("--pilot", type=Path)
    ap.add_argument("--pilot-b", type=Path)
    ap.add_argument("--e3v2", type=Path)
    ap.add_argument("--e3v1", type=Path, default=TRAINING / "audit" / "ML-03-E3-run.json")
    ap.add_argument("--audit-dir", type=Path, default=TRAINING / "audit")
    ap.add_argument("--pilot-step", type=int, default=150)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args(argv)
    code, info = generate(
        runs_dir=args.runs_dir,
        e1_dir=args.e1,
        pilot_dir=args.pilot,
        pilot_b_dir=args.pilot_b,
        e3v2_dir=args.e3v2,
        e3v1_path=args.e3v1,
        audit_dir=args.audit_dir,
        pilot_step=args.pilot_step,
        strict=args.strict,
    )
    print(json.dumps({"status": "ok" if code == 0 else "incomplete_or_failed", **info}, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
