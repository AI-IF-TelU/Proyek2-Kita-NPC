# DATA-06 · Seleksi mutu LIGHT dan penanda target

Status: **Dijalankan ulang setelah revisi DATA-05 (review Darel); siap ditinjau**. Pemilik: Dianne (Data Engineer). Dasar: [arahan data v2](../../docs/ARAHAN-DATA-V2.md) bagian 2–3 dan [laporan DATA-05](DATA-05-normalisasi-v2.md#handoff).

DATA-06 tidak mengubah `data-v1.0`, keluaran DATA-05, maupun skrip lama. Semua pekerjaan ada di skrip baru `select_light.py`.

## Ringkasan

- **Penanda `loss` LIGHT dari arahan bagian 2** diterapkan pada 3.033 anggota LIGHT `data-v1.0` yang ada di keluaran DATA-05. Rinciannya: 2.695 train, 169 valid, 169 test. Lima anggota train lainnya sudah dibuang DATA-05.
  - Teks giliran tidak berubah. Yang berubah hanya `loss` dan `provenance.transforms`.
- **Train:** 273 dialog dibuang karena punya kurang dari 3 giliran `loss: true`. Sisanya **2.422 dialog diberi peringkat** menurut skor grounding.
- **Valid/test:** keanggotaannya sama persis dengan v1.0, yaitu 169 + 169, termasuk `example_id` dan `conversation_id`. Ada 10 baris yang semua targetnya hilang; pada baris itu giliran target terakhir tetap `loss: true` (`loss_kept_heldout`).
- **Median kata per giliran target LIGHT:** dari 13 menjadi 15 (train), 15,5 (valid), dan 15 (test).
- **Porsi LIGHT dihitung terhadap NPC train `data-v1.0`** (1.320 dari 1.350 baris yang tersisa di DATA-05, penanda DATA-05), karena data-v2.0 belum ada. **Angka porsi ini akan dihitung ulang di DATA-09** dengan NPC train v2 dan data sintetis.
- **Batas 30% giliran:** tercapai pada potongan **k = 807** (sebelumnya 829). Pada potongan itu porsi token LIGHT (estimasi) baru 12,2%, dan median kata target gabungan NPC + LIGHT adalah 49, di atas syarat Darel ≥ 25.
- **Validasi dan pengulangan:** `validate_v2.py --light-d06` menerima 2.760 dari 2.760 baris, termasuk aturan sapaan pembuka. Dua kali run menghasilkan keempat keluaran yang byte-identik.

**Basis masukan:** DATA-05 revisi review Darel (batas aksi user/assistant, kontrak `loss`, rules NPC; lihat [laporan DATA-05](DATA-05-normalisasi-v2.md#revisi-data-05--review-darel)).

Riwayat perubahan angka:
- **Fast-forward ke DATA-05 `b74db92`** (dari `42c75bd`): `light:train:03255` sekarang punya 3 target dan masuk peringkat (276 → 275 dibuang).
- **Revisi 1, review Darel di PR #18:**
  1. **Duplikat dihitung per split dari anggota v1.0**, tidak lagi dari seluruh korpus LIGHT DATA-05, supaya valid/test dan baris non-anggota tidak memengaruhi penanda train. Keputusan Dianne: aturan yang sama dipakai untuk valid/test, masing-masing terhadap split-nya sendiri.
     - Duplikat train (semua baris masuk) turun dari 18 menjadi 2, dan dialog yang dibuang dari 275 menjadi 272.
     - `light:train:06379`, `07160`, dan `13027` sekarang masuk peringkat.
     - Valid/test tidak berubah sama sekali.
     - Tes regresi `test_duplicate_scope_is_per_split_members` gagal pada kode `ca39435` (`FAILED (failures=1)`) dan lulus setelah perbaikan.
  2. **Porsi token ditandai sebagai estimasi:** kolom CSV dan kunci statistik diberi akhiran `_est`, dan statistik memuat `token_estimate_note`. Hitungan final ada di DATA-09/ML-06.

Valid/test dan 10 fallback tidak berubah di kedua perubahan.
- **Jalankan ulang setelah revisi DATA-05 (review Darel):**
  1. Target dihitung dengan `validate_v2.is_target` (assistant tanpa `loss` = target); dulu `m["loss"]` menimbulkan `KeyError` bila `loss` tidak ada.
  2. **`light_d06` divalidasi dengan aturan sapaan pembuka** (permintaan Dianne): giliran `assistant` sebelum `user` pertama wajib `loss: false`, **kecuali baris `loss_kept_heldout`**. Pengecualian ini perlu karena pada 8 dari 10 baris fallback satu-satunya target adalah giliran pembuka (baris `opening_only`). Ada 8 giliran pembuka `loss: true` di `light_d06` (valid 5, test 3), semuanya di baris `loss_kept_heldout`.
  3. Anggota NPC train v1.0 yang dibuang DATA-05 tidak lagi membuat proses gagal; daftarnya di `npc_train_v1_denominator.train_v1_dropped_data05_ids` (30 baris).
  4. Dampak: LIGHT train masuk 2.695 (2 anggota tambahan dibuang DATA-05 setelah dipotong: `light:train:09585`, `12281`, `12440` baru; `09146` kembali), peringkat 2.422, pembagi NPC 1.320 baris / 8.848 giliran, potongan k = 807. Valid/test dan 10 fallback tetap.
  5. Tes regresi gagal pada kode lama (`failures=3`): `test_missing_loss_counts_as_target`, `test_npc_train_member_dropped_by_data05_not_fatal`, `test_output_greeting_validated_except_heldout`.

## Cara menjalankan

```powershell
data/.venv/Scripts/python -I data/scripts/select_light.py
data/.venv/Scripts/python -I data/scripts/validate_v2.py --light-d06 data/processed_v2/light_d06.jsonl
data/.venv/Scripts/python -I -m unittest discover -s data/tests
```

Masukan:
- `data/processed_v2/{npc_v2,light}.jsonl` dari DATA-05. SHA-nya dicek terhadap `DATA-05-stats.json` (`npc_v2` `fa99c26b…`, `light` `f1e6649e…`), lalu setiap baris divalidasi dengan `validate_v2`.
- `DATA-03-manifest.json`, yang memuat anggota `data-v1.0`.
- Tokenizer Qwen `cdbee75f…` di `data/raw/` (`split.load_tokenizer`).

| Berkas | Git | SHA-256 |
| --- | --- | --- |
| `data/processed_v2/light_d06.jsonl` | diabaikan (teks data) | `3e7a9c8af51446f8cc4700ab4c13d266d570cddae305f916cd926c0f94ef098e` |
| [`DATA-06-peringkat.csv`](DATA-06-peringkat.csv) | di-commit (ID dan angka) | `04180b0069efd27ebf81d0eb1afa75ccc2138f2620bbe2cfe240fd37f5d2d182` |
| [`DATA-06-stats.json`](DATA-06-stats.json) | di-commit (angka dan ID) | `24675162e2462a1356d1b5cfdc991305cdab2111b0de4407dfde8ca3fa0dfbc8` |
| `data/samples/DATA-06-penanda-sample.md` | diabaikan (teks data) | — |

**Penulisan atomik.** Penulisan memakai `atomic.py`. Keempat berkas disiapkan sebagai `.tmp`, JSONL dibaca ulang dan divalidasi `validate_v2`, lalu semuanya diganti bersama.

**Input buruk** menghasilkan `GAGAL: …`, exit 1, tanpa traceback, dan tidak ada berkas yang berubah. Yang termasuk input buruk:
- berkas hilang, SHA tidak cocok, JSON atau JSONL rusak, atau baris yang ditolak `validate_v2`;
- manifest rusak, atau tokenizer tidak tersedia;
- anggota LIGHT valid/test yang hilang, atau anggota LIGHT yang split-nya berbeda (NPC train v1.0 yang hilang hanya dicatat);
- baris keluaran yang ditolak `validate_v2`, termasuk sapaan pembuka yang bukan `loss: false` di luar `loss_kept_heldout`;
- keanggotaan valid/test yang berubah, train di luar v1.0, atau teks pesan yang berubah.

## Aturan penanda

Aturan berlaku untuk setiap giliran `assistant` LIGHT yang masih `loss: true` setelah DATA-05. Alasan pertama yang cocok dicatat sebagai alasan utama:

| Alasan | Aturan |
| --- | --- |
| `greeting` | Giliran `assistant` sebelum ada pesan `user`. **Keputusan Dianne:** aturannya sama dengan sapaan pembuka NPC v2, karena evaluasi dan simulator selalu dimulai dari pesan pemain. |
| `punct_or_greeting` | Setelah dinormalisasi (huruf kecil, token `[a-z0-9']+`), giliran kosong, atau semua tokennya ada di daftar sapaan generik di skrip (`GREETINGS`, 33 kata). |
| `short` | 5 kata atau kurang (`len(content.split())`, sama dengan DATA-05). |
| `duplicate` | Teks hasil normalisasi muncul lebih dari sekali di antara giliran `assistant` **anggota `data-v1.0` pada split yang sama** (train terhadap train, valid terhadap valid, test terhadap test; review Darel PR #18). Split lain dan baris di luar anggota tidak memengaruhi. Semua kemunculan di split itu ditandai. Giliran `user` tidak dihitung, karena giliran itu adalah cerminan perspektif. |

Giliran yang sudah `loss: false` di DATA-05 (`action_nonconforming`, kini hanya di anggota valid/test yang ditinjau) tidak diubah dan dilaporkan terpisah (`loss_false_data05`).

**Train:** dialog dengan kurang dari 3 giliran `loss: true` dibuang dari peringkat.

**Valid/test (keputusan Dianne):** baris tidak pernah dibuang. Jika semua targetnya hilang, giliran target DATA-05 terakhir tetap `loss: true` dan diberi transform `loss_kept_heldout`. Aturan yang sama berlaku untuk semua model, jadi NLL valid tetap sebanding.

Sebanyak 10 baris memakai fallback:
- test: `light:test:00655`, `00664`, `01503`, `01697`;
- valid: `light:valid:00054`, `00224`, `00280`, `00377`, `00945`, `00971`.

Delapan di antaranya adalah baris `opening_only` DATA-03, yang hanya berisi satu giliran pembuka. Dua sisanya (`light:test:00655` dan `light:valid:00224`) berisi giliran yang semuanya pendek. Tidak satu pun baris `opening_only` train masuk peringkat, karena semuanya punya kurang dari 3 target.

### `loss: false` per alasan

Hitungan pada baris yang dipertahankan:

| Alasan | Train (2.422) | Valid (169) | Test (169) |
| --- | ---: | ---: | ---: |
| `greeting` | 2.422 | 164 | 166 |
| `punct_or_greeting` | 10 | 3 | 0 |
| `short` | 820 | 69 | 61 |
| `duplicate` | 1 | 0 | 0 |
| DATA-05 `action_nonconforming` | 0 | 3 | 1 |
| **Giliran `assistant` / `loss: true`** | 14.441 / 11.188 | 963 / 724 | 956 / 728 |

Hitungan pada semua train sebelum 273 dialog dibuang (2.695 baris): `greeting` 2.695, `punct_or_greeting` 17, `short` 1.097, `duplicate` 2. Teks `assistant` ternormalisasi yang muncul lebih dari sekali per split: train 65, valid 2, test 1. Sebagian besar sudah tertangkap aturan sebelumnya (pembuka atau ≤ 5 kata).

### Kata per giliran target (p10 / median / p90)

| | Sebelum DATA-06 | Sesudah |
| --- | --- | --- |
| Train | 5 / 13 / 28 | 8 / 15 / 30 |
| Valid | 5 / 13 / 30 | 8 / 15,5 / 32 |
| Test | 5 / 14 / 28 | 7 / 15 / 31 |

Giliran LIGHT memang pendek (crowdsourcing). Seleksi ini membuang target yang paling buruk, tetapi tidak mengubah gaya dasarnya. Batas porsi di bawah menjaga agar gaya ini tidak mendominasi.

**Cek manual.** Sampel 10 giliran acak per alasan (seed `20261211`) ada di `data/samples/DATA-06-penanda-sample.md`, yang diabaikan Git. Hasil cek:
- `punct_or_greeting`, `short`, dan `duplicate` sesuai aturan: jawaban satu kata, pertanyaan pendek, dan kalimat generik yang berulang.
- `greeting` sering berisi kalimat utuh yang layak. Giliran ini tetap konteks, sesuai keputusan Dianne.

## Skor grounding dan peringkat

- **Kata isi:** token `[a-z]+` huruf kecil, paling sedikit 3 huruf, dan bukan stopword (`STOPWORDS`, daftar tetap di skrip). Kata isi diambil dari field `persona`, `rules`, dan `world` kartu v2 yang di-parse dengan `card_v2.parse_card`, yaitu persona dan setting yang dilihat model saat latih.
- **Skor:** jumlah giliran `loss: true` yang memuat minimal satu kata isi dibagi jumlah giliran `loss: true`.
- **Urutan:** skor turun, lalu jumlah giliran `loss: true` turun, lalu `example_id` naik. Tidak ada unsur acak.

Sebaran skor (2.422 dialog): rata-rata 0,408; p10 / median / p90 = 0 / 0,4 / 0,8.

| Skor | 0–0,1 | 0,2–0,3 | 0,3–0,4 | 0,4–0,5 | 0,5–0,6 | 0,6–0,7 | 0,7–0,8 | 0,8–0,9 | 0,9–1,0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dialog | 385 | 554 | 65 | 459 | 140 | 422 | 77 | 208 | 112 |

Rentang 0,1–0,2 berisi 0 dialog, karena setiap dialog punya minimal 3 target (skor 1/3 masuk 0,3–0,4; 1/5 masuk 0,2–0,3).

## Porsi LIGHT per potongan

[`DATA-06-peringkat.csv`](DATA-06-peringkat.csv) memuat satu baris untuk setiap kemungkinan potongan k = 1…2.422. Kolomnya:
- `rank`, `example_id`, `grounding`, `grounded_turns`, `loss_true_turns`, `target_tokens_est`, `target_words`;
- kumulatif `cum_light_turns` dan `cum_light_tokens_est`;
- porsi `light_share_turns` = LIGHT / (LIGHT + NPC) dan `light_share_tokens_est`, dengan rumus yang sama.

**Token target adalah estimasi** (`*_est`, review Darel PR #18): token isi giliran `loss: true` menurut tokenizer Qwen `cdbee75f…`, **tanpa chat template dan tanpa mask training**. Porsi giliran pasti. Porsi token final dihitung di DATA-09 dan ML-06.

**Pembagi NPC train `data-v1.0`:** 1.320 baris (1.350 dikurangi 30 yang dibuang DATA-05), 8.848 giliran `loss: true`, 674.635 token target (estimasi), median 57 kata per giliran target.

| Potongan | Giliran LIGHT | Token LIGHT (est.) | Porsi giliran | Porsi token (est.) | Median kata target gabungan |
| --- | ---: | ---: | ---: | ---: | ---: |
| k = 807 (terbesar yang ≤ 30% giliran dan token) | 3.790 | 93.944 | 29,99% | 12,22% | 49 |
| k = 2.422 (semua) | 11.188 | 238.738 | 55,84% | 26,14% | 28 |

Batas yang mengikat adalah **porsi giliran**: porsi token (estimasi) masih di bawah 30% bahkan pada seluruh peringkat. Potongan k = 807 berakhir di skor grounding 0,6. Potongan final ditetapkan Darel di ML-06; angka di atas hanya informasi.

## Handoff

- **Darel (ML-06):**
  - **Peringkat lengkap:** [`DATA-06-peringkat.csv`](DATA-06-peringkat.csv), dengan statistiknya di [`DATA-06-stats.json`](DATA-06-stats.json). Darel memilih k dengan batas arahan: LIGHT paling banyak 30% giliran `loss: true` dan 30% token target pada train E3-v2. Kolom token di peringkat adalah estimasi (`*_est`); cek akhir batas token dilakukan dengan chat template dan mask di ML-06.
  - **Pembagi sementara:** porsi di peringkat dihitung terhadap NPC train v1.0. Setelah data DATA-08 (paling banyak 15% giliran) masuk, pembaginya berubah, dan **DATA-09 menghitung ulang** porsi per potongan dengan NPC train v2 dan data sintetis.
  - **Masking (ML-05):** setiap giliran `assistant` membawa `loss` eksplisit; kontraknya tanpa `loss` = `true` (`validate_v2.is_target`).
- **DATA-09:**
  - **Masukan LIGHT:** `light_d06.jsonl`, yang memuat 2.422 train terseleksi dan 169 + 169 valid/test v1.0 dengan penanda baru.
  - **Test:** valid/test dirender ulang dengan varian 1. Penanda `loss` tidak bergantung pada kartu, jadi hasilnya tetap berlaku setelah render ulang.
  - **Grafik:** buat grafik jumlah `loss: false` per alasan dari `DATA-06-stats.json` (`light.*.loss_false_data06_rows_in`) beserta 273 dialog yang dibuang. Hitung ulang porsi token dengan chat template dan mask.

## Tes

- `unittest`: 212 tes OK, terdiri dari 196 tes lama dan 16 tes di `test_select_light.py`. Semua fixture sintetis. Yang diuji tes baru:
  - setiap alasan penanda dan prioritasnya;
  - duplikat dihitung lintas baris; giliran `user` tidak dihitung; duplikat hanya dihitung per split dari anggota v1.0, sehingga teks yang sama di test atau di baris non-anggota tidak menandai train (regresi review PR #18); duplikat di dalam train tetap ditandai;
  - kolom CSV token berakhiran `_est`, dan `token_estimate_note` ada di statistik;
  - teks dan penanda DATA-05 tidak berubah;
  - fallback valid/test hanya diterapkan bila target habis, dan hasilnya lolos `validate_v2`;
  - grounding: stopword diabaikan, dan kasus 0, sebagian, serta penuh;
  - urutan seri, potongan 30%, dan porsi kumulatif;
  - gerbang keanggotaan dan teks;
  - anggota train yang dibuang DATA-05 dicatat tanpa membuat proses gagal;
  - run ganda byte-identik;
  - input buruk menghasilkan exit 1 tanpa traceback, tanpa berkas yang berubah, dan tanpa sisa `.tmp`/`.bak`.
- **Bug yang ditemukan tes saat pengerjaan:**
  - **Gerbang terlalu ketat:** gerbang awal menganggap anggota train yang dibuang DATA-05 (`light:train:09146`, `11753`, `14719`) sebagai kesalahan fatal. Sekarang hanya anggota valid/test yang wajib ada; train yang hilang dicatat di `train_dropped_data05_no_loss_target_ids`.
  - **Variabel tertimpa:** nama variabel daftar itu sempat tertimpa cek NPC, sehingga daftarnya kosong. Tes regresi gagal pada kode itu, lalu lulus setelah perbaikan.
- `verify_data.py`: `LULUS` (`data-v1.0` tidak berubah).
- `check_no_light_text.py`: semua berkas yang di-commit bersih.
- `git check-ignore`: `light_d06.jsonl` dan sampel diabaikan.
