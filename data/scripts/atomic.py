"""Penulisan keluaran "semua atau tidak sama sekali" (DATA-02 revisi, dipakai DATA-03).

Pola pemakaian:
  1. stage_jsonl / stage_text menulis setiap keluaran ke <nama>.tmp dan memvalidasinya;
  2. jika SEMUA lolos, commit_all mengganti berkas tujuan; jika tidak, discard membuang .tmp.
commit_all memindahkan berkas lama ke <nama>.bak lebih dulu. Jika satu penggantian gagal
(misalnya berkas terkunci), semua berkas dikembalikan dari .bak sehingga tidak ada yang berubah.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Callable, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_sources import sha256_file  # noqa: E402
from validate import read_jsonl, validate_rows  # noqa: E402


def tmp_path(path: Path) -> Path:
    return path.with_name(path.name + ".tmp")


def stage_jsonl(path: Path, records: list[dict],
                extra_check: Callable[[list], int] | None = None) -> tuple[Path | None, str | None, int]:
    """Tulis `records` ke <path>.tmp, baca ulang dari disk, lalu validasi.

    Kembalikan (tmp, sha256, 0) jika lolos, atau (None, None, jumlah_ditolak) dan .tmp dihapus.
    Daftar kosong dianggap gagal. `extra_check(rows)` mengembalikan jumlah baris tambahan yang ditolak.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = tmp_path(path)
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    written = list(read_jsonl([tmp]))
    rejected = len(validate_rows(written)) if written else 1
    if not rejected and extra_check is not None:
        rejected = extra_check(written)
    if rejected:
        tmp.unlink(missing_ok=True)
        return None, None, rejected
    return tmp, sha256_file(tmp), 0


def stage_text(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = tmp_path(path)
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return tmp


def dump_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def discard(tmps: Iterable[Path | None]) -> None:
    for t in tmps:
        if t is not None:
            Path(t).unlink(missing_ok=True)


def commit_all(pairs: list[tuple[Path, Path]]) -> None:
    """Ganti setiap `dst` dengan `tmp`. Jika ada yang gagal, kembalikan semua lalu raise ulang."""
    done: list[tuple[Path | None, Path]] = []  # (backup atau None jika dst belum ada, dst)
    try:
        for tmp, dst in pairs:
            bak = None
            if dst.exists():
                bak = dst.with_name(dst.name + ".bak")
                os.replace(dst, bak)
            done.append((bak, dst))
            os.replace(tmp, dst)
    except BaseException:
        for bak, dst in reversed(done):
            if bak is None:
                dst.unlink(missing_ok=True)
            else:
                os.replace(bak, dst)
        discard(tmp for tmp, _ in pairs)
        raise
    for bak, _ in done:
        if bak is not None:
            bak.unlink(missing_ok=True)
