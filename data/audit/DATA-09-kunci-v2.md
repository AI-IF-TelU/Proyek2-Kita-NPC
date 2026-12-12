# DATA-09 · Split v2, audit K1–K7, paket, dan kunci `data-v2.0`

**Anggota:** Dianne (Data Engineer). **Status:** Siap ditinjau (setelah `data-v2.0.lock.json` ada). Belum Selesai: paket belum di penyimpanan tim dan Darel, Yasser, Debby belum mencatat penerimaan.

Semua angka diambil dari [DATA-09-stats.json](DATA-09-stats.json) dan [DATA-09-manifest.json](DATA-09-manifest.json). Tidak ada teks dataset di berkas ini.

## Cara membuat ulang

```
data/.venv/Scripts/python -I data/scripts/split_v2.py          # split, paket test, manifest, stats, porsi
data/.venv/Scripts/python -I data/scripts/grafik_data.py       # PNG dari JSON stats (requirements-grafik.txt)
data/.venv/Scripts/python -I data/scripts/test_pack_v2.py --check
data/.venv/Scripts/python -I data/scripts/lock_data_v2.py      # hanya bila semua gerbang lulus
data/.venv/Scripts/python -I data/scripts/verify_data_v2.py --scope e1|e3v2|yasser|debby
```

Tanpa RNG; dua kali run byte-identik. Masukan (SHA dicek sebelum diproses): `processed_v2` DATA-05/06/08, peringkat DATA-06, raw DATA-08 `e4686f26…` dan run `b6965390…` (dicatat Darel), dev set QA-05 `117b52ef…`, tokenizer Qwen `cdbee75f`.

## Jumlah

| Sumber | train | valid | test |
| --- | ---: | ---: | ---: |
| NPC v2 | 1.318 | 169 | 169 |
| LIGHT | 2.421 | 169 | 169 |
| Sintetis | 387 | — | — |

Anggota valid/test sama dengan data-v1.0. Valid/test dirender ulang ke kartu varian 1 (transform `template_variant_fixed`).

## Pembuangan di train

| Alasan | Baris |
| --- | --- |
| K7 (`k7_leak`) | `npc_v2:01140`, `light:train:03948` |
| K1–K6 antarsplit (K4, J = 0,529 dengan test) | `npc_v2:00096` |

Kedua jumlah di bawah batas pengaman 2% per sumber.

## Audit kebocoran

- K1–K6 antarsplit: 0 untuk semua cek (dihitung lengkap, `split.exhaustive_pairs`). Di dalam split dilaporkan saja: K4 62 pasangan, K5 1 pasangan.
- K7 (keputusan Dianne): gerbang inti 185 entitas dari `evaluation/cases.jsonl` dan dev set QA-05, ditambah Jaccard bigram ≥ 0,5. Train keluaran: 0 hit. Sintetis: K7 penuh, 0 hit.
- K7 pada valid/test (dilaporkan, bukan penghambat): 2 baris, keanggotaan tidak berubah.
- Entitas satu kata opsi B hanya dilaporkan: NPC train 296 / valid 27 / test 47; LIGHT 94 / 2 / 3.

## Token (chat template + loss mask)

Dihitung dengan `token_mask.py` (paritas dengan `training/scripts/chat_data.py`). Tidak ada percakapan di atas 2.048 token (maks 1.602), token batas 0.

| Berkas | Giliran `loss:true` | Token target |
| --- | ---: | ---: |
| NPC train | 8.834 | 682.502 |
| LIGHT train (semua 2.421) | 11.183 | 249.837 |
| Sintetis train | 1.150 | 39.446 |

Median kata target E1 (NPC train): 57 (gerbang ≥ 25).

## Porsi E3-v2

Tabel lengkap k = 0…2.422 ada di [DATA-09-porsi.csv](DATA-09-porsi.csv). Semua batas memakai bilangan bulat: LIGHT ≤ 30% giliran dan token, sintetis ≤ 15% giliran, median gabungan ≥ 25.

- Potongan terbesar yang lulus: **k = 927** (LIGHT 29,99% giliran, 12,95% token; sintetis 8,06%; median 46). Hanya informasi; potongan final ditetapkan Darel di ML-06.
- Semua LIGHT (k = 2.422) tidak lulus: 52,83% giliran.

## Paket test v2 (`test-pack/2`)

Dipotong di giliran `loss:true` terakhir (keputusan Dianne; **Yasser perlu mengonfirmasi**). 338 baris (169 + 169).

| Sumber | Median kata referensi | Dipotong sebelum assistant terakhir | Opening only | Token target |
| --- | ---: | ---: | ---: | ---: |
| NPC v2 | 57 | 5 | 0 | 12.720 |
| LIGHT | 15 | 15 | 3 | 3.845 |

## Paket serah terima

| Penerima | Isi |
| --- | --- |
| Darel (E1) | `npc_v2_{train,valid}` |
| Darel (E3-v2) | `npc_v2`, `light` (+ `DATA-06-peringkat.csv`, `DATA-09-porsi.csv`), `synthetic_train` |
| Yasser | `npc_v2_test`, `light_test`, `test_heldout_v2.jsonl`, `DATA-09-manifest.json` |
| Debby | `DATA-05-kartu-contoh.json`, `card_v2.py`, `validate_v2.py --card` |

Berkas split dan paket tidak di-commit (teks data; diabaikan Git). Diverifikasi lewat `verify_data_v2.py` terhadap lock.

## Gerbang siap

Semua `true` di `DATA-09-stats.json` `gates`; `lock_data_v2.py` memeriksa ulang dari berkas, termasuk build ulang byte-identik.

## Catatan terbuka

1. **Penyimpanan tim:** lokasi resmi masih keputusan ketua ([RETRAIN-V2.md](../../docs/RETRAIN-V2.md)). Unggah paket dan pencocokan checksum dengan lock dilakukan setelahnya. Selama belum, status unggah **Terhambat** (pemilik: ketua).
2. **Yasser:** konfirmasi bentuk `test-pack/2` dan aturan potong.
3. **Darel:** k = 927 hanya informasi.
4. **Debby:** `validate_v2.py --card <berkas>` untuk memeriksa teks kartu.
