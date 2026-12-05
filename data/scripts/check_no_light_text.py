"""Pastikan berkas yang akan dikomit tidak memuat teks asli LIGHT (DATA-01).

Membandingkan berkas target dengan semua ucapan, self_persona, dan deskripsi setting
dari parquet LIGHT lokal (data/raw/, diabaikan Git) dengan dua cara:
  1. kecocokan persis teks LIGHT >= MIN_EXACT_WORDS kata sebagai substring;
  2. shingle SHINGLE kata (huruf kecil, token alfanumerik) yang sama.
Kontrol positif: satu ucapan LIGHT acak disisipkan ke teks uji di memori dan harus
terdeteksi. Teks LIGHT tidak ditulis ke disk dan tidak dicetak.

    data/.venv/Scripts/python -I data/scripts/check_no_light_text.py <berkas...>
Kode keluar 1 jika ada temuan atau kontrol positif gagal.
"""
from __future__ import annotations

import random
import re
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1]
LIGHT_GLOB = "raw/dap-exp__light_dialog/*/data/*.parquet"
SHINGLE = 6
MIN_EXACT_WORDS = 4
TOKEN = re.compile(r"[a-z0-9']+")


def tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def shingles(toks: list[str], n: int = SHINGLE):
    return {" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)}


def load_light_texts() -> list[str]:
    import pyarrow.parquet as pq

    files = sorted(DATA_DIR.glob(LIGHT_GLOB))
    if not files:
        raise SystemExit("parquet LIGHT tidak ditemukan; jalankan audit_sources.py dulu")
    texts = []
    for f in files:
        for r in pq.read_table(f).to_pylist():
            texts.extend(u for u in (r.get("dialogue") or []) if u)
            texts.append((r.get("characters") or {}).get("self_persona") or "")
            texts.append((r.get("setting") or {}).get("description") or "")
    return [t for t in texts if t.strip()]


class Index:
    def __init__(self, texts):
        self.shingles = set()
        self.exact = set()
        for t in texts:
            toks = tokens(t)
            self.shingles |= shingles(toks)
            if len(toks) >= MIN_EXACT_WORDS:
                self.exact.add(" ".join(toks))

    def scan(self, text: str) -> dict:
        toks = tokens(text)
        joined = " " + " ".join(toks) + " "
        sh = shingles(toks) & self.shingles
        # Cek persis hanya untuk teks LIGHT yang shingle-nya muncul, atau teks pendek (< SHINGLE kata).
        exact = sum(1 for e in self.exact if len(e.split()) < SHINGLE and f" {e} " in joined)
        return {"shingle_hits": len(sh), "exact_short_hits": exact, "_shingles": sorted(sh)}


def main(paths: list[str]) -> int:
    texts = load_light_texts()
    idx = Index(texts)
    print(f"teks LIGHT diindeks: {len(texts)}, shingle unik: {len(idx.shingles)}")

    rng = random.Random(0)
    probe = next(t for t in rng.sample(texts, 200) if len(tokens(t)) >= SHINGLE + 2)
    ctrl = idx.scan("teks sintetis pembuka. " + probe + " penutup sintetis.")
    control_ok = ctrl["shingle_hits"] > 0
    print(f"kontrol positif (ucapan LIGHT disisipkan di memori): {'TERDETEKSI' if control_ok else 'GAGAL'}")

    found = 0
    for p in paths:
        res = idx.scan(Path(p).read_text(encoding="utf-8", errors="replace"))
        bad = res["shingle_hits"] + res["exact_short_hits"]
        found += bad
        print(f"{'TEMUAN' if bad else 'bersih'}  {p}  shingle={res['shingle_hits']} persis_pendek={res['exact_short_hits']}")
        for s in res["_shingles"][:10]:
            print(f"    shingle: {s}")
    return 0 if control_ok and not found else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
