"""DATA-09: pastikan berkas yang akan di-commit tidak memuat teks NPC v2, LIGHT, atau sintetis data v2.

Pelengkap check_no_light_text.py (DATA-01, hanya LIGHT mentah): korpus di sini adalah isi kartu v2 (field persona,
rules, knowledge, world, who; baris template kartu tidak ikut karena memang ada di card_v2.py) dan semua giliran
dari data/processed_v2/{npc_v2,light,synthetic_d08}.jsonl (diabaikan Git). Metode dan ambang sama dengan
check_no_light_text.Index: shingle 6 kata dan kecocokan persis teks pendek >= 4 kata. Kontrol positif: satu
giliran acak disisipkan ke teks uji di memori dan harus terdeteksi. Teks data tidak ditulis dan tidak dicetak.

    data/.venv/Scripts/python -I data/scripts/check_no_dataset_text.py <berkas...>
Kode keluar 1 bila ada temuan, kontrol positif gagal, atau korpus tidak ada.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card_v2  # noqa: E402
from check_no_light_text import SHINGLE, Index, tokens  # noqa: E402

DATA_DIR = Path(__file__).resolve().parents[1]
CORPUS = ("npc_v2.jsonl", "light.jsonl", "synthetic_d08.jsonl")


def corpus_texts(proc_dir: Path = DATA_DIR / "processed_v2") -> list[str]:
    texts = []
    for name in CORPUS:
        path = proc_dir / name
        if not path.is_file():
            raise SystemExit(f"korpus {path} tidak ada; jalankan DATA-05/DATA-08 dulu")
        with open(path, encoding="utf-8") as f:
            for line in f:
                msgs = json.loads(line)["messages"]
                parsed = card_v2.parse_card(msgs[0]["content"])
                if parsed:
                    fields = parsed[1]
                    texts += [fields.get(k) or "" for k in ("who", "persona", "knowledge", "world")]
                    texts += fields.get("rules") or []
                texts += [m["content"] for m in msgs[1:]]
    return [t for t in texts if t.strip()]


def main(paths: list[str]) -> int:
    texts = corpus_texts()
    idx = Index(texts)
    print(f"teks data v2 diindeks: {len(texts)}, shingle unik: {len(idx.shingles)}")
    rng = random.Random(0)
    probe = next(t for t in rng.sample(texts, 200) if len(tokens(t)) >= SHINGLE + 2)
    control_ok = idx.scan("teks sintetis pembuka. " + probe + " penutup sintetis.")["shingle_hits"] > 0
    print(f"kontrol positif (giliran data disisipkan di memori): {'TERDETEKSI' if control_ok else 'GAGAL'}")
    found = 0
    for p in paths:
        res = idx.scan(Path(p).read_text(encoding="utf-8", errors="replace"))
        bad = res["shingle_hits"] + res["exact_short_hits"]
        found += bad
        print(f"{'TEMUAN' if bad else 'bersih'}  {p}  shingle={res['shingle_hits']} persis_pendek={res['exact_short_hits']}")
    return 0 if control_ok and not found else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
