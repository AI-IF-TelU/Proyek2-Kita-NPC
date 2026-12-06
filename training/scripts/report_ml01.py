"""ML-01: tulis hasil smoke run GPU dan receipt data ke progres Darel, tanpa menyalin manual.

Membaca training/runs/<id>/{a,b}/report.json, compare.json, dan receipt data, lalu:
- mengganti baris ML-01 di tabel progres (Siap ditinjau jika semua lulus, Terhambat jika tidak);
- menyisipkan entri riwayat di bawah '## Riwayat' (paling atas).
Pustaka standar saja. Teks data tidak pernah disalin; hanya angka, versi, dan hash.

    python -I training/scripts/report_ml01.py --run training/runs/<id> \
        [--receipt training/runs/data_receipt.json] [--lock training/env/lock/windows-cu130.txt] \
        [--progres docs/progres/darel.md]
Kode keluar 0 jika ML-01 lulus, 1 jika tidak (progres tetap ditulis).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
KEY_PACKAGES = ("torch", "unsloth", "trl", "transformers", "peft", "bitsandbytes", "triton-windows", "triton")


def load(path: Path) -> dict | None:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def gib(b) -> str:
    return f"{b / 2**30:.2f} GiB" if isinstance(b, (int, float)) else "-"


def num(x, nd=4) -> str:
    return f"{x:.{nd}f}" if isinstance(x, (int, float)) else "-"


def evaluate(a: dict | None, b: dict | None, cmp: dict | None, receipt: dict | None) -> tuple[bool, list[str]]:
    problems = []
    for name, r in (("run a", a), ("run b", b)):
        if not r:
            problems.append(f"{name}: report.json tidak ada")
        elif r.get("status") != "ok":
            failed = [k for k, v in r.get("checks", {}).items() if not v]
            problems.append(f"{name}: status {r.get('status')}" + (f", cek gagal {failed}" if failed else ""))
    if not cmp:
        problems.append("compare.json tidak ada")
    elif cmp.get("status") != "ok":
        problems.append(f"pengulangan gagal: {[k for k, v in cmp.get('checks', {}).items() if not v]}")
    if receipt is not None and receipt.get("status") != "LULUS":
        problems.append(f"penerimaan data-v1.0 {receipt.get('status')}: {receipt.get('error', '')}".strip())
    return not problems, problems


def entry(run_id: str, a, b, cmp, receipt, lock: str | None, ok: bool, problems: list[str], today: str) -> str:
    r = a or b or {}
    env, cfg = r.get("env", {}), r.get("config", {})
    gpu = (env.get("nvidia_smi", {}).get("gpus") or [{}])[0]
    pk = env.get("packages", {})
    lines = [f"### {today} · ML-01 · Hasil smoke run GPU `{run_id}`", "",
             f"- **Status:** {'lulus semua cek' if ok else 'belum lulus'}.",
             f"- **Mesin:** {env.get('os', '-')}, Python {env.get('python', '-')}, {gpu.get('name', '-')} "
             f"({gpu.get('memory.total', '-')}, compute {gpu.get('compute_cap', '-')}), driver "
             f"{gpu.get('driver_version', '-')}, CUDA driver {env.get('nvidia_smi', {}).get('driver_cuda_version', '-')}.",
             "- **Paket:** " + ", ".join(f"{k} {pk[k]}" for k in KEY_PACKAGES if k in pk)
             + (f". Daftar persis: `{lock}`." if lock else "."),
             f"- **Konfigurasi efektif:** model `{cfg.get('model', {}).get('repo', '-')}` @ "
             f"`{cfg.get('model', {}).get('revision', '-')}`, 4-bit {cfg.get('model', {}).get('load_in_4bit', '-')}, "
             f"presisi {r.get('sft_config', {}).get('precision', '-')}, max_seq_len {cfg.get('max_seq_len', '-')}, "
             f"LoRA r {cfg.get('lora', {}).get('r', '-')}, batch {cfg.get('train', {}).get('per_device_train_batch_size', '-')}"
             f" × accum {cfg.get('train', {}).get('gradient_accumulation_steps', '-')}, "
             f"{cfg.get('train', {}).get('max_steps', '-')} langkah, seed {cfg.get('train', {}).get('seed', '-')}, "
             f"config sha256 `{str(r.get('config_sha256', '-'))[:12]}…`.",
             f"- **Argumen SFTConfig yang tidak dikenal versi TRL terpasang:** "
             f"{r.get('sft_config', {}).get('dropped') or 'tidak ada'}."]
    for name, rep in (("a", a), ("b", b)):
        if not rep:
            continue
        tr, st, pr = rep.get("train", {}), rep.get("vram_stress", {}), rep.get("probe", {})
        losses = tr.get("losses") or [None]
        lines.append(
            f"- **Run {name}:** status {rep.get('status')}; loss {num(losses[0])} → {num(losses[-1])} "
            f"({tr.get('steps', '-')} langkah, {tr.get('seconds', '-')} s, ~{tr.get('approx_tokens_per_second', '-')} "
            f"token/s); puncak VRAM latih {gib(tr.get('peak_vram_allocated_bytes'))} allocated / "
            f"{gib(tr.get('peak_vram_reserved_bytes'))} reserved; uji tekanan {st.get('batch_size', '-')}×"
            f"{st.get('seq_len', '-')} {st.get('status', '-')} ({gib(st.get('peak_reserved_bytes'))} reserved); "
            f"probe base {num(pr.get('base'))}, terlatih {num(pr.get('trained'))}, adapter dimuat ulang "
            f"{num(pr.get('adapter_reloaded'))}; adapter "
            f"`{str(rep.get('adapter', {}).get('sha256', {}).get('adapter_model.safetensors', '-'))[:12]}…`.")
    if cmp:
        lines.append(f"- **Pengulangan:** {cmp.get('status')}, selisih loss per langkah maks "
                     f"{num(cmp.get('max_step_loss_diff'))} (toleransi {cmp.get('tolerance')}).")
    if receipt:
        vd = receipt.get("verify_data", {})
        lines.append(f"- **Penerimaan data-v1.0 (DATA-04) di mesin ini:** {receipt.get('status')}; clone "
                     f"`{str(receipt.get('head', '-'))[:12]}`, Python {receipt.get('python', '-')}, "
                     f"`{vd.get('last_line', '-')}` ({vd.get('first_line', '-')}).")
    if problems:
        lines.append("- **Masalah:** " + "; ".join(problems) + ".")
    lines.append(f"- **Bukti lengkap:** `training/runs/{run_id}/` di mesin GPU (diabaikan Git).")
    lines.append("- **Langkah berikut:** " + ("buka PR `darel/ml-01-gpu` untuk ditinjau, lalu ML-02."
                                             if ok else "perbaiki masalah di atas (bila OOM, ulangi dengan "
                                             "konfigurasi lebih ringan) lalu jalankan ulang gpu_run.ps1."))
    return "\n".join(lines) + "\n"


_QUOTED_PATH = re.compile(r"""(['"])(?:[A-Za-z]:[\\/]|\\\\|/)[^'"\n]*\1""")
_BARE_PATH = re.compile(r"""(?:\b[A-Za-z]:[\\/]|\\\\[^\\\s]+\\|(?<![\w.])/(?:home|Users|root|tmp|content|mnt|var|opt|private|media|srv)/)[^\s'"<>|,;()]*""")


def scrub(text: str) -> str:
    """Hapus path lokal (Windows, UNC, home POSIX) dari teks yang akan masuk Git, termasuk path berspasi."""
    for base in {str(REPO.parent), str(Path.home())}:
        for form in (base, base.replace("\\", "/"), base.replace("\\", "\\\\")):
            text = text.replace(form, "<path>")
    text = _QUOTED_PATH.sub(lambda m: f"{m.group(1)}<path>{m.group(1)}", text)
    return _BARE_PATH.sub("<path>", text)


def scrub_tree(value):
    """scrub() untuk setiap string di dalam struktur JSON."""
    if isinstance(value, str):
        return scrub(value)
    if isinstance(value, list):
        return [scrub_tree(v) for v in value]
    if isinstance(value, dict):
        return {k: scrub_tree(v) for k, v in value.items()}
    return value


def set_row(text: str, task: str, status: str, evidence: str, handoff: str) -> str:
    """Ganti satu baris tabel progres `| <task> | ... |`."""
    clean = lambda s: scrub(s).replace("|", "/").replace("\n", " ")  # noqa: E731
    row = f"| {task} | {status} | {clean(evidence)} | {clean(handoff)} |"
    text, n = re.subn(rf"^\| {re.escape(task)} \|.*\|$", lambda _: row, text, count=1, flags=re.M)
    if n != 1:
        raise ValueError(f"baris {task} tidak ditemukan di tabel progres")
    return text


def add_entry(text: str, new_entry: str) -> str:
    """Sisipkan entri riwayat paling atas di bawah '## Riwayat'."""
    if "\n## Riwayat\n" not in text:
        raise ValueError("bagian '## Riwayat' tidak ditemukan di progres")
    return text.replace("\n## Riwayat\n", f"\n## Riwayat\n\n{scrub(new_entry)}", 1)


def rewrite(path: Path, edit) -> None:
    """Terapkan edit(text) -> text pada progres dengan mempertahankan CRLF bila checkout Windows."""
    raw = Path(path).read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    new = edit(raw.replace("\r\n", "\n"))
    Path(path).write_bytes((new.replace("\n", "\r\n") if crlf else new).encode("utf-8"))


def update_progres(text: str, run_id: str, ok: bool, problems: list[str], new_entry: str) -> str:
    status = "Siap ditinjau" if ok else "Terhambat"
    handoff = ("Menunggu tinjauan PR. Bukti VRAM dan pengulangan ada di riwayat." if ok else "; ".join(problems))
    evidence = (f"Smoke run GPU `{run_id}` di riwayat · kode di [`training/`](../../training/README.md),"
                f" branch `darel/ml-01-gpu`")
    return add_entry(set_row(text, "ML-01", status, evidence, handoff), new_entry)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True, type=Path)
    ap.add_argument("--receipt", type=Path)
    ap.add_argument("--lock", help="path daftar paket persis relatif repo, dicatat di entri")
    ap.add_argument("--progres", type=Path, default=REPO / "docs" / "progres" / "darel.md")
    ap.add_argument("--date", default=date.today().isoformat())
    args = ap.parse_args(argv)
    a, b = load(args.run / "a" / "report.json"), load(args.run / "b" / "report.json")
    cmp, receipt = load(args.run / "compare.json"), (load(args.receipt) if args.receipt else None)
    if args.receipt and receipt is None:
        receipt = {"status": "GAGAL", "error": f"receipt {args.receipt} tidak ada"}
    ok, problems = evaluate(a, b, cmp, receipt)
    new_entry = entry(args.run.name, a, b, cmp, receipt, args.lock, ok, problems, args.date)
    rewrite(args.progres, lambda text: update_progres(text, args.run.name, ok, problems, new_entry))
    print(f"{'LULUS' if ok else 'BELUM LULUS'}: ML-01 dicatat di {args.progres}")
    for p in problems:
        print(f"  {p}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
