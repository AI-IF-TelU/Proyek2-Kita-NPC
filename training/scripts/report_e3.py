"""ML-02/ML-03: tulis hasil kelayakan GPU dan pelatihan E3 ke progres Darel dan ke training/audit/.

Membaca training/runs/<id>/ml02/report.json dan (bila ada) ml03/report.json, lalu:
- menyalin laporan tanpa path lokal ke training/audit/ML-02-feasibility.json dan ML-03-E3-run.json
  (hanya angka, versi, dan hash; tidak ada teks data);
- mengganti baris ML-02 dan ML-03 di tabel progres dan menambah entri riwayat.
Tahap yang tidak dijalankan (tidak ada report.json) dibiarkan apa adanya.

    python -I training/scripts/report_e3.py --run training/runs/<id> [--progres docs/progres/darel.md]
Kode keluar 0 jika setiap tahap yang dijalankan lulus.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_ml01 as rm  # noqa: E402

TRAINING = Path(__file__).resolve().parents[1]
GIB = 2**30


def error_summary(report: dict) -> str:
    """Baris terakhir traceback (jenis dan pesan exception) tanpa path lokal; traceback penuh tetap di runs/."""
    lines = (report.get("error") or "").strip().splitlines()
    return rm.scrub(lines[-1])[:300] if lines else ""


def sanitized(report: dict, run_id: str, stage_dir: str) -> dict:
    """Salinan laporan untuk Git: tanpa path Python, tanpa traceback, dan semua path lokal disaring."""
    r = json.loads(json.dumps(report))
    r.get("env", {}).pop("python_executable", None)
    if r.pop("error", None) is not None:
        r["error_summary"] = error_summary(report)
        r["error_detail"] = f"traceback lengkap di training/runs/{run_id}/{stage_dir}/report.json (tidak di-commit)"
    return rm.scrub_tree(r)


def failed_checks(r: dict) -> list[str]:
    return [k for k, v in r.get("checks", {}).items() if not v]


def problem(r: dict) -> str:
    err = error_summary(r)
    return f"status {r.get('status')}" + (f", cek gagal {failed_checks(r)}" if failed_checks(r) else "") \
        + (f", {err[:200]}" if err else "")


def ml02_entry(r: dict, plan: dict | None, run_id: str, today: str) -> str:
    lad, thr, b = r.get("ladder") or {}, r.get("throughput") or {}, (plan or {}).get("budget", {})
    tried = "; ".join(f"{t['micro_batch']}×{t['grad_accum']} " + ("OOM" if t.get("oom") else
                      f"{t['peak_reserved_bytes'] / GIB:.2f} GiB") for t in lad.get("tried", []))
    gpu = (r.get("env", {}).get("nvidia_smi", {}).get("gpus") or [{}])[0]
    lines = [f"### {today} · ML-02 · Kelayakan konfigurasi E3 di GPU `{run_id}`", "",
             f"- **Status:** {'lulus' if r.get('status') == 'ok' else problem(r)}.",
             f"- **Konfigurasi:** [`training/configs/e3.json`](../../training/configs/e3.json), sha256 "
             f"`{r.get('config_sha256', '-')[:12]}…`. Rencana CPU: [`ML-02-plan.json`](../../training/audit/ML-02-plan.json).",
             f"- **Anggaran:** sampling {b.get('rule', '-')}, {b.get('epochs', '-')} epoch, "
             f"{b.get('target_tokens_budget', '-')} token target, porsi {b.get('target_token_share', '-')}.",
             f"- **VRAM ({gpu.get('name', '-')}):** batas {lad.get('limit_bytes', 0) / GIB:.2f} GiB; percobaan {tried or '-'}; "
             f"terpilih micro-batch × accum {lad.get('chosen')}.",
             f"- **Throughput:** {thr.get('tokens_per_second', '-')} token/s; perkiraan latih "
             f"{thr.get('estimated_training_minutes', '-')} menit.",
             "- **Bukti:** [`training/audit/ML-02-feasibility.json`](../../training/audit/ML-02-feasibility.json)."]
    return "\n".join(lines) + "\n"


def ml03_entry(r: dict, run_id: str, today: str) -> str:
    tr, best, e0 = r.get("train", {}), r.get("best", {}), r.get("e0_valid", {})
    f = lambda d, k: f"{d[k]:.4f}" if isinstance(d.get(k), (int, float)) else "-"  # noqa: E731
    bv = best.get("valid", {})
    sft = r.get("sft_config", {})
    lines = [f"### {today} · ML-03 · Pelatihan E3 `{run_id}`", "",
             f"- **Status:** {'lulus semua cek' if r.get('status') == 'ok' else problem(r)}.",
             f"- **Pelatihan:** {tr.get('global_step', '-')} langkah optimizer (perkiraan {tr.get('expected_steps', '-')}), "
             f"micro-batch {sft.get('micro_batch', '-')} × accum {sft.get('grad_accum', '-')}, presisi "
             f"{sft.get('precision', '-')}, {tr.get('seconds', '-')} s, puncak VRAM "
             f"{tr.get('peak_vram_reserved_bytes', 0) / GIB:.2f} GiB reserved.",
             f"- **Token aktual:** {tr.get('unique_samples', '-')} sampel unik, masing-masing dilihat "
             f"{tr.get('times_each_sample_seen', '-')}×; token target {tr.get('target_tokens_actual', '-')}, "
             f"porsi {tr.get('target_token_share', '-')}.",
             f"- **Validasi (NLL per token target):** E0 npc_v2 {f(e0, 'npc_v2')}, light {f(e0, 'light')}, macro "
             f"{f(e0, 'macro_valid_nll')}. E3 terbaik langkah {best.get('step', '-')}: npc_v2 {f(bv, 'npc_v2')}, light "
             f"{f(bv, 'light')}, macro {f(bv, 'macro_valid_nll')} (dipilih dengan {best.get('metric', '-')}; "
             f"langkah dengan NLL valid NaN/Inf ditolak: {best.get('rejected_nonfinite_steps') or 'tidak ada'}; "
             f"langkah dengan loss train NaN/Inf: {tr.get('nonfinite_loss_steps') or 'tidak ada'}).",
             f"- **Adapter terbaik:** `adapter_model.safetensors` sha256 "
             f"`{best.get('adapter_sha256', {}).get('adapter_model.safetensors', '-')}`; lokasi lokal "
             f"`training/runs/{run_id}/ml03/adapter_best/` (diabaikan Git).",
             f"- **Penyimpangan anggaran:** {'; '.join(r.get('deviations') or []) or 'tidak ada'}.",
             "- **Bukti:** [`training/audit/ML-03-E3-run.json`](../../training/audit/ML-03-E3-run.json) "
             "(semua evaluasi validasi, konfigurasi efektif, checksum).",
             "- **Langkah berikut:** unggah `adapter_best/` ke penyimpanan tim dan catat lokasinya untuk ML-04/ML-05."]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True, type=Path)
    ap.add_argument("--progres", type=Path, default=rm.REPO / "docs" / "progres" / "darel.md")
    ap.add_argument("--plan", type=Path, help="rencana CPU (default: <run>/ml02/plan.json, lalu audit/ML-02-plan.json)")
    ap.add_argument("--audit-dir", type=Path, default=TRAINING / "audit")
    ap.add_argument("--date", default=date.today().isoformat())
    ap.add_argument("--stage", choices=("ML-02", "ML-03"), help="catat satu tahap saja (commit per tugas)")
    args = ap.parse_args(argv)
    run_id = args.run.name
    plan_path = args.plan or next((p for p in (args.run / "ml02" / "plan.json", TRAINING / "audit" / "ML-02-plan.json")
                                   if p.is_file()), None)
    r2, r3 = rm.load(args.run / "ml02" / "report.json"), rm.load(args.run / "ml03" / "report.json")
    plan = rm.load(plan_path) if plan_path else None
    want2, want3 = args.stage in (None, "ML-02"), args.stage in (None, "ML-03")
    if want2 and r2 is None and (plan or {}).get("status") not in (None, "ok"):
        # Pengecekan CPU gagal sehingga kelayakan GPU sengaja tidak dijalankan: catat sebagai Terhambat.
        failed = [k for k, v in plan.get("checks", {}).items() if not v]
        r2 = {"status": "blocked", "checks": {}, "error": f"E3Error: pengecekan CPU ML-02 gagal {failed}; GPU tidak dijalankan"}
    for want, rep, name in ((want2, r2, "ml02"), (args.stage == "ML-03", r3, "ml03")):
        if want and rep is None:
            print(f"GAGAL: {args.run / name / 'report.json'} tidak ada; tahap belum dijalankan")
            return 1
    edits, ok = [], True
    args.audit_dir.mkdir(parents=True, exist_ok=True)
    if want2:
        ok2 = r2.get("status") == "ok" and (plan or {}).get("status") == "ok"
        ok &= ok2
        (args.audit_dir / "ML-02-feasibility.json").write_text(
            json.dumps(sanitized(r2, run_id, "ml02"), indent=2) + "\n", encoding="utf-8")
        edits.append(("ML-02", "Siap ditinjau" if ok2 else "Terhambat",
                      f"Konfigurasi terkunci `training/configs/e3.json`, rencana CPU dan kelayakan GPU `{run_id}` di riwayat",
                      "Konfigurasi dipakai ML-03." if ok2 else problem(r2), ml02_entry(r2, plan, run_id, args.date)))
    if want3 and r3 is not None:
        ok3 = r3.get("status") == "ok"
        ok &= ok3
        (args.audit_dir / "ML-03-E3-run.json").write_text(
            json.dumps(sanitized(r3, run_id, "ml03"), indent=2) + "\n", encoding="utf-8")
        edits.append(("ML-03", "Siap ditinjau" if ok3 else "Terhambat",
                      f"Pelatihan E3 `{run_id}` di riwayat, adapter terbaik langkah {r3.get('best', {}).get('step', '-')}",
                      "Unggah adapter_best ke penyimpanan tim dan catat lokasinya." if ok3 else problem(r3),
                      ml03_entry(r3, run_id, args.date)))

    def edit(text: str) -> str:
        for task, status, evidence, handoff, _ in edits:
            text = rm.set_row(text, task, status, evidence, handoff)
        for *_, new_entry in edits:  # disisipkan berurutan, sehingga ML-03 (terbaru) berada paling atas
            text = rm.add_entry(text, new_entry)
        return text

    rm.rewrite(args.progres, edit)
    for task, status, *_ in edits:
        print(f"  {task}: {status}")
    print(f"{'LULUS' if ok else 'BELUM LULUS'}: ML-02/ML-03 dicatat di {args.progres}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
