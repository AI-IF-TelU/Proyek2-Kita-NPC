# Progres Dianne · Data Engineer

Baseline 5 Desember 2026. Periksa sumber, versi, dan izin penggunaan data.

| ID tugas | Status | Bukti atau commit | Handoff atau penghambat |
| --- | --- | --- | --- |
| DATA-01 | Selesai | [Laporan audit](../../data/audit/DATA-01-audit.md) · [inventaris](../../data/audit/source_inventory.json) · commit `8526335` · [PR #2](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/2) ditinjau Darel dan di-merge ke `main` (`aa51ae6`) | Penghambat izin LIGHT **sudah diputuskan** (keputusan Darel, 2026-12-06): LIGHT dicoba digabung dan diolah lokal saja. Lihat riwayat DATA-02. |
| DATA-02 | Selesai | [Laporan normalisasi](../../data/audit/DATA-02-normalisasi.md) · [statistik](../../data/audit/DATA-02-stats.json) · commit `0b9cbfc`, `5046d80` · [PR #3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3) ditinjau Darel dan di-merge ke `main` (`0629d73`) · perbaikan atomik dari review akhir: commit `f5c4e8c` · [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4) | Catatan untuk Darel, Yasser, Debby, dan DATA-03 ada di laporan. |
| DATA-03 | Selesai | [Laporan split](../../data/audit/DATA-03-split.md) · [manifest](../../data/audit/DATA-03-manifest.json) · [statistik](../../data/audit/DATA-03-stats.json) · commit `5822600` · revisi audit lengkap K4/K5 atas review Darel: commit `f703990` · [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4) di-merge ke `main` (`fbfd17d`) | Semua target tercapai tepat. Audit lengkap menunjukkan 0 overlap antarsplit, dan ada 1 pasangan dialog mirip di dalam valid yang dilaporkan. Revisi tokenizer Qwen perlu dicocokkan Darel dengan ML-01. Penguncian dan serah terima di DATA-04. |
| DATA-04 | Selesai | [Serah terima](../../data/audit/DATA-04-serah-terima.md) · [lock `data-v1.0`](../../data/audit/data-v1.0.lock.json) `760a41d7…` · commit `5513272`, revisi `5c9ccbc` · [PR #5](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/5) · **commit rilis resmi** `285f0e8b5118cc5d7f23c8afe6f0bc5cf6b2124a` (merge PR #5 di `main`) | Diterima Darel (lingkup darel di mesin GPU, lihat [progres Darel](darel.md)) dan Yasser (paket test di QA-02/QA-03, lihat [progres Yasser](yasser.md)). Batas lisensi LIGHT dirujukkan ke keputusan 8 dan 9 RETRAIN-V2 (handoff Darel ML-04). Langkah Linux/Colab belum diuji. |
| DATA-05 | Selesai | [Laporan v2](../../data/audit/DATA-05-normalisasi-v2.md) · [statistik](../../data/audit/DATA-05-stats.json) · [kartu contoh](../../data/audit/DATA-05-kartu-contoh.json) · [PR #17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17) di-merge · revisi review Darel (kontrak `loss`, batas aksi, rules NPC, tipe metadata): commit `dcab647` di branch `dianne/data-05-08-revisi` · [PR #22](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/22) di-merge ke `main` (`126f2ff`) | Revisi review Darel sudah di `main`. Darel (ML-05): tanpa `loss` = `true` (`validate_v2.is_target`). 46 anggota valid/test v1.0 dengan aksi `action_review` diterima apa adanya (`loss: false`, data terkunci; keputusan Dianne, 15 Desember 2026). |
| DATA-06 | Selesai | [Laporan seleksi](../../data/audit/DATA-06-seleksi-light.md) · [peringkat](../../data/audit/DATA-06-peringkat.csv) · [statistik](../../data/audit/DATA-06-stats.json) · [PR #18](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/18) di-merge · jalankan ulang setelah revisi DATA-05: commit `5c7577c` di branch `dianne/data-05-08-revisi` · [PR #22](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/22) di-merge ke `main` (`126f2ff`) | Peringkat 2.422, potongan k = 807 (sebelumnya 829) untuk Darel (ML-06). Porsi dihitung ulang di DATA-09. |
| DATA-08 | Selesai | [Laporan](../../data/audit/DATA-08-kepatuhan.md) · [statistik](../../data/audit/DATA-08-stats.json) · tahap skrip [PR #19](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/19) di-merge · tahap filter (raw `e4686f26…`, K7 kasus + dev set QA-05): commit `47f4f5f` · perbaikan filter dari cek sampel Dianne: commit `de6a4db`, keduanya di branch `dianne/data-05-08-revisi` · [PR #22](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/22) di-merge ke `main` (`126f2ff`) | 387 dialog, 1.150 giliran (porsi sementara 8,34%), K7 kasus + dev set 0. Batas 15% final dihitung di DATA-09 (8,06% pada k = 927). Cek sampel akhir selesai (15 sampel, cek ulang setelah perbaikan filter, ditambah `synthetic:00319` dan `00388`); 387 dialog diterima. Keterbatasan filter dicatat di [tutorial bagian 8](../tutorial/01-data.md#8-data-kepatuhan-aturan-data-08). |
| DATA-09 | Selesai | [Laporan](../../data/audit/DATA-09-kunci-v2.md) · [manifest](../../data/audit/DATA-09-manifest.json) · [statistik](../../data/audit/DATA-09-stats.json) · [porsi](../../data/audit/DATA-09-porsi.csv) · [lock `data-v2.0`](../../data/audit/data-v2.0.lock.json) · commit `40b689d`, `f96fda9`, `6c6f8ca`, `0cc32a5`, `e4176a3`, `ff57b6f` di branch `dianne/data-09-kunci-v2` · [PR #23](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/23) di-merge ke `main` (`7d07764`, 12 Desember 2026) | Paket di Drive tim `Kita-NPC/data/` (`splits_v2/`, `splits_v21/`). Raw DATA-08 di Drive tim `Kita-NPC/DATA-08/`. Diterima Darel (E1 dan E3-v2: 5/5 berkas train/valid, ukuran byte cocok lock; run ML-06 mencocokkan SHA-256), Yasser (`test-pack/2`, verifikasi 338 dialog di [PR #31](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/31)), dan Debby (kartu v2 di preset DEP-05). Darel: k = 927 hanya informasi untuk ML-06.
| DATA-10 | Siap ditinjau | [Tutorial data](../tutorial/01-data.md) · [grafik dan screenshot](../tutorial/img/dianne/) · branch `dianne/data-10-tutorial` · uji replikasi di folder bersih `origin/main` `bc42841` (15 Desember 2026): 370 tes OK (skipped=1), `verify_data_v2.py --scope all` dan `verify_data.py --scope all` LULUS, `check_no_dataset_text.py` dan `check_no_light_text.py` bersih | Menunggu QA-08: Yasser membangun ulang `data-v2.0` dari tutorial, mencocokkan checksum, dan menerima bagian ini. |

Perbarui tabel ketika status berubah. Untuk riwayat penting, tambahkan tanggal, ID tugas, hasil tes, tautan commit/PR atau versi artefak, dan langkah berikut. Catat siapa pengirim dan penerima untuk serah terima. Gunakan status dari [progres proyek](README.md).

## Riwayat

### 2026-12-16 · DATA-10 · Revisi QA-08

- Masukan: tinjauan Yasser pada `0b238ea`. Hanya dokumen yang berubah: `docs/tutorial/01-data.md`.
- Perbaikan: sumber raw DATA-08 (Drive `Kita-NPC/DATA-08/`) dibedakan dari tujuan lokal (`data/synth_raw/`), replikasi memakai `verify_data_v2.py` terhadap lock bawaan Git tanpa `lock_data_v2.py`, koreksi 19 → 24 di keterangan grafik 10.3, alasan grafik tidak dibuat ulang (yang terkunci skrip `grafik_data.py`, bukan PNG), dan catatan Python 3.14.
- `check_no_dataset_text.py` dan `check_no_light_text.py` pada tutorial bersih. Status DATA-10 tetap **Siap ditinjau**.


### 2026-12-15 · DATA-05 dan DATA-08 · Penutupan catatan tinjauan

- **DATA-05:** 46 anggota valid/test v1.0 dengan aksi `action_review` diterima apa adanya. Giliran assistant yang melanggar tetap `loss: false`, keanggotaan tidak berubah, dan data sudah terkunci di `data-v2.0`.
- **DATA-08:** cek sampel akhir selesai: 15 sampel, cek ulang setelah perbaikan filter, ditambah `synthetic:00319` dan `00388`. 387 dialog diterima. Rinciannya di bagian "Cek sampel akhir" pada [laporan DATA-08](../../data/audit/DATA-08-kepatuhan.md#cek-sampel-akhir).
- **Berkas:** hanya dokumen (`docs/progres/dianne.md`, `data/audit/DATA-08-kepatuhan.md`, `docs/tutorial/01-data.md`). Tidak ada artefak di `data-v2.0.lock.json` yang berubah.
- **Yang masih menunggu:** hanya QA-08 oleh Yasser untuk DATA-10.


### 2026-12-15 · DATA-10 · Tutorial data final

- **Berkas:** `docs/tutorial/01-data.md`, tiga screenshot `DATA-10-*.png` dan tiga grafik `DATA-09-*.png` di `docs/tutorial/img/dianne/`. Tidak ada skrip, grafik, maupun lock yang diubah.
- **Uji replikasi** (folder bersih dari `origin/main` `bc42841`, venv baru, bagian 3 dan 5–9 berurutan, raw DATA-08 dari `data/synth_raw/` setelah SHA cocok): semua langkah berhasil, sekitar 15 menit. `unittest`: `Ran 370 tests`, `OK (skipped=1)`. Hash `synthetic_d08.jsonl` `64e807f4…` dan `test-pack/2` `4536724e…` sama dengan lock.
- **Temuan:** `lock_data_v2.py` di folder uji hanya mengubah `base_commit` dan daftar skrip, jadi lock asli dikembalikan dengan `git restore` sebelum `verify`. Dengan lock asli, `verify_data_v2.py --scope all` dan `verify_data.py --scope all` LULUS. `verify_data_v2.py` tidak mendukung lock `data-v2.1`.
- **Pemeriksaan teks dataset:** `check_no_dataset_text.py` dan `check_no_light_text.py` pada tutorial bersih (`shingle=0 persis_pendek=0`).
- **Langkah berikut:** PR ke `main`, lalu QA-08 oleh Yasser.

### 2026-12-12 · DATA-09 · Split v2, audit K1–K7, paket, dan kunci `data-v2.0`

- **Masukan:** DATA-08 dan revisi DATA-05/06 sudah di `main` (PR #22), raw DATA-08 `e4686f26…` / run `b6965390…` dari Darel dan dev set QA-05 `117b52ef…` sudah tersedia; SHA semuanya dicocokkan, tidak diminta ulang.
- **Keputusan Dianne:** K7 NPC/LIGHT = inti ketat (entitas satu kata hanya dilaporkan); test dipotong di giliran `loss:true` terakhir; hit K7 di valid/test dilaporkan, bukan penghambat.
- **Hasil:**
  - Jumlah: NPC 1.318 / 169 / 169, LIGHT 2.421 / 169 / 169, sintetis 387. Train dibuang: K7 2 baris, K1–K6 1 baris (`npc_v2:00096`).
  - K1–K6 antarsplit 0; K7 train 0. Token dihitung dengan chat template + loss mask, maks 1.602 token. Median E1 57 kata. Potongan E3-v2 terbesar dalam batas: k = 927 (informasi untuk Darel).
  - Paket test `test-pack/2`: 338 baris. Lock `data-v2.0` dibuat; `verify_data_v2.py --scope e1|e3v2|yasser|debby|all` `LULUS`, `verify_data.py` v1 tetap `LULUS`.
- **Hasil tes:** `unittest` 357/357. Build ulang byte-identik (split, paket, dokumen, PNG). `check_no_dataset_text.py` dan `check_no_light_text.py` bersih dengan kontrol positif terdeteksi. `git check-ignore` memastikan `splits_v2/`, `packages/v2/`, `synth_raw/` diabaikan.
- **Commit** di branch `dianne/data-09-kunci-v2`, author dan committer Dianne: `40b689d` (token + mask), `f96fda9` (split v2, audit, paket test), `6c6f8ca` (grafik), `0cc32a5` (kunci dan verifikasi), `e4176a3` (keluaran dan laporan), `ff57b6f` (lock). `sample_action_review.py` sengaja tidak di-commit.
- **Handoff:** Darel (E1, E3-v2), Yasser (paket test), Debby (kartu contoh, `card_v2.py`, `validate_v2.py --card`) lewat [laporan](../../data/audit/DATA-09-kunci-v2.md).
- **Push dan PR:** branch di-push dan [PR #23](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/23) ke `main` dibuat setelah persetujuan Dianne.
- **Langkah berikut:** tinjauan dan merge PR #23; ketua menetapkan penyimpanan tim; unggah paket dan catat checksum; konfirmasi penerima. DATA-09 baru **Selesai** setelah itu.

### 2026-12-12 · DATA-08 · Perbaikan filter dari cek sampel Dianne

- **Masukan:** cek sampel DATA-08 oleh Dianne (15/15 sampel lolos tepat) dengan tujuh poin: aksi berulang, `out_of_character`, `rule_not_kept`, `turn_length`, kandidat 7, tabrakan daftar `synth_spec` dengan dev set QA-05, dan sampel `action_review`.
- **Keputusan Dianne:** aksi yang sama persis paling banyak di 5 dialog dengan menghapus aksinya (ucapan tetap); kandidat 7 tetap dibuang; sampel `action_review` dibuat dengan skrip sementara yang tidak di-commit.
- **Hasil:**
  - Alasan pertama sebelum → sesudah: `out_of_character` 4 → 0, `rule_not_kept` 2 → 0, `turn_length` 22 → 0, `k7_leak` 41 → 43 (dua dialog yang kini lolos alasan lain juga kena K7), `rule_violated` 1 (kandidat 7), `bad_format` 100.
  - Lolos 390 → 411 (5 dibuang karena penghapusan aksi mematahkan kalimat); terpilih 342 → **387** (194/77/116), 1.150 giliran, porsi sementara 8,34%, median 25 kata. Tiap aksi paling banyak di 5 dialog (`*wipes the counter*` 67 → 5).
  - K7 keluaran terhadap kasus dan dev set: 0/0/0. Tabrakan daftar: hanya `a wax-sealed deed` ↔ `wax`, dicatat dan dikunci tes.
  - `spec_sha256` dan `prompt_sha256` tetap; `filter_sha256` `75c2dd83…` → `4f748ac6…`. Keluaran `64e807f4…`.
- **Hasil tes:** `unittest` 310/310. Tes baru pada filter lama `FAILED (failures=5, errors=4)`. Dua kali run byte-identik. `validate_v2` 387/387. `verify_data.py` `LULUS`. `check_no_light_text.py` bersih.
- **Commit:** `de6a4db269d35f7590c1c94999f5d61bb77b72e2` (DATA-08) di branch `dianne/data-05-08-revisi`, author dan committer Dianne. Skrip `data/scripts/sample_action_review.py` sengaja tidak di-commit.
- **Handoff:** Darel (DATA-09): `synthetic_d08.jsonl` kini `64e807f4…` (menggantikan `d18be1c8…`).
- **Push dan PR:** branch `dianne/data-05-08-revisi` di-push (`3c30e69`); [PR #22](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/22) ke `main` dibuat setelah persetujuan Darel, berisi commit DATA-05, DATA-06, dan DATA-08.
- **Langkah berikut:** tinjauan dan merge [PR #22](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/22), tinjauan 46 dialog `action_review` oleh Dianne, lalu DATA-09.

### 2026-12-12 · DATA-05, DATA-06, DATA-08 · Revisi DATA-05 dari Darel dan tahap filter DATA-08

- **Masukan:** revisi DATA-05 dari Darel (kontrak `loss`, audit rules NPC, batas aksi user/assistant, tipe metadata) dan raw DATA-08 dari Darel (`DATA-08-raw.jsonl` `e4686f26…`, `DATA-08-raw-run.json` `b6965390…`, Colab T4 dari `e4cf245`). Dev set QA-05 tersedia di `main` (PR #20).
- **Keputusan Dianne:** giliran `action_review` memotong dialog; bintang penekanan dilepas di semua giliran; K7 opsi B; aturan sapaan pembuka juga untuk `light_d06`, kecuali `loss_kept_heldout`.
- **Hasil:**
  - DATA-05: 20.928 baris (NPC 1.659, LIGHT 19.269); 46 anggota valid/test v1.0 dipertahankan untuk ditinjau; audit 1.723 bio unik NPC: 0 aturan eksplisit.
  - DATA-06: peringkat 2.422, pembagi NPC 1.320 baris / 8.848 giliran, potongan k = 807.
  - DATA-08: `k7_leak` 99 → 41; terpilih 342 dialog (171/68/103), 1.008 giliran, porsi sementara 7,39% (batas 2.230), median 25 kata; K7 keluaran 0. `rule_violated` tidak diubah setelah cek sampel (tidak ada pola lolos atau positif palsu). `spec_sha256` dan `prompt_sha256` tetap.
- **Hasil tes:** `unittest` 298/298. Tes regresi gagal pada kode lama: validator `failures=4, errors=1`, normalize_v2 `failures=5, errors=1`, select_light `failures=3`, K7 `failures=3, errors=3`. Setiap commit dites pada keadaannya sendiri (290, 293, 298). Dua kali run byte-identik untuk ketiga tahap. `validate_v2` 20.928/20.928, `--light-d06` 2.760/2.760, sintetis 342/342. `verify_data.py` `LULUS`. `check_no_light_text.py` bersih.
- **Commit** di branch `dianne/data-05-08-revisi` (dari `main` `e029f96`), author dan committer Dianne:
  - `dcab647ded3510e929958c07bfafc595aca0d9a9` (DATA-05)
  - `5c7577c86545d15b518ee6f0420398ccdf6c6c83` (DATA-06)
  - `47f4f5fcd433a1875a972d5cbc6fdcb8be7fce11` (DATA-08)
- **Handoff:** Darel (ML-05/06): kontrak tanpa `loss` = `true`, potongan k = 807, `synthetic_d08.jsonl` (`d18be1c8…`) untuk DATA-09; catatan gaya aksi NPC sintetis yang berulang.
- **Langkah berikut:** cek sampel akhir Dianne (DATA-08 dan 46 baris `action_review`), push dan PR ke `main` setelah disetujui, lalu DATA-09.

### 2026-12-11 · DATA-08 · Revisi 2: review kedua Darel di PR #19

- **Masukan:** review kedua Darel di [PR #19](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/19), dicek pada `6339791`. Darel menyatakan poin Revisi 1 sudah ditangani.
  - **Wajib sebelum run GPU:** stem filter ikut `spec_sha256`, sehingga penyetelan filter setelah generasi membuat filter menolak seluruh raw.
  - **Sisa celah:**
    - K7 dev set: nama dan barang satu kata lolos.
    - `rule_violated` masih punya celah dan positif palsu.
    - "I am a character in a game" lolos.
- **Keputusan Dianne:**
  - `spec_sha256` hanya dari teks.
  - K7 satu kata memakai opsi A: nama diri ditambah kata benda inti di Knowledge, ketat, tanpa korpus.
  - `rule_violated` **tidak diubah** sekarang, dan disetel setelah raw asli datang lewat cek sampel. Daftar periksanya ada di [laporan](../../data/audit/DATA-08-kepatuhan.md#revisi-2--review-kedua-darel-di-pr-19-dicek-pada-6339791).
- **Perbaikan:**
  - `synth_spec.HABITS` kini teks saja, dan stem pindah ke `synth_filter.HABIT_FILTERS` dengan isi sama.
  - `filter_sha256` dicatat di statistik.
  - Pola OOC karakter game ditambahkan.
  - `synth_k7` mendapat `proper_nouns` dan `head_nouns`.
- **Hasil:**
  - `spec_sha256` `188a0eec…` → `f55a897a…`, berubah sekali sebelum GPU. Sesudah ini, penyetelan stem tidak mengubahnya.
  - `filter_sha256` `75c2dd83…`.
  - 560 `prompt_sha256` tidak berubah (gabungan `991ca93a…`).
  - Sidik jari `check()` untuk 560 kandidat × 8 teks uji sama dengan sebelumnya (`8b0a5d5e…`).
  - Keluaran uji pipa identik dengan Revisi 1 kecuali nilai `spec_sha256`.
- **Hasil tes:**
  - Tes regresi pada kode `6339791`: `FAILED (failures=3, errors=2)` dari 5 tes, yaitu `spec_sha256` (2), K7 satu kata (2), dan karakter game (1).
  - Setelah perbaikan, `unittest` 277/277.
  - Dry-run dua kali: byte-identik.
  - `validate_v2.py`: 20.968/20.968 dan 2.763/2.763.
  - `verify_data.py` `LULUS`.
  - `check_no_light_text.py` bersih. Satu frasa fixture sempat cocok dengan 6-gram LIGHT, lalu kalimatnya diganti.
- **Commit:** `6a4d3a9fae9caebbfa2216de507a6042ff93cc03` (`fix(data): spec_sha256 tanpa stem filter, K7 satu kata, dan pola OOC karakter game (DATA-08)`) di branch `dianne/data-08-kepatuhan`. Author dan committer: Dianne.
- **Langkah berikut:** tinjauan ulang Darel di PR #19, lalu run GPU pada head baru. Setelah raw asli datang: cek sampel dan setel `rule_violated`. K7 final diulang saat dev set QA-05 tersedia. Status tetap **Sedang dikerjakan**.

### 2026-12-11 · DATA-08 · Revisi 1: review Darel di PR #19

- **Masukan:** review Darel di [PR #19](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/19), dicek pada `c6648e2`, sebelum merge dan sebelum run penuh.
  - **Perlu diperbaiki:**
    1. K7 melewatkan 116 dari 136 giliran unik QA-01, dan kartu v2 dev set belum dibaca Knowledge/World-nya.
    2. `rule_not_kept` meloloskan ucapan yang benar tetapi disertai aksi melanggar.
    3. `--resume` bisa mencampur konfigurasi, dan baris lama tidak tahan mati keras.
    4. `out_of_character` terlalu sempit.
  - **Kecil:**
    - `TypeError` di `validate_v2.py` untuk `category` berupa list.
    - Konfigurasi sampling efektif belum dicatat.
- **Keputusan Dianne (rencana yang disetujui):**
  - `rule_violated` berlaku untuk semua kategori.
  - Barang/tempat kartu v2 dev set diambil sebagai bigram kata isi dari Knowledge/World.
  - Kebiasaan ditulis ulang sebagai larangan beserta stem pelanggaran.
  - `top_k 20` (dari `generation_config.json` model @ `cdbee75f`) disematkan di `PARAMS`.
- **Perbaikan:** `synth_k7.py`, `synth_filter.py`, `synth_spec.py`, `synth_generate.py`, dan `validate_v2.py`. Rinciannya ada di [laporan](../../data/audit/DATA-08-kepatuhan.md#revisi-1--review-darel-di-pr-19-dicek-pada-c6648e2).
- **Hasil:**
  - K7 kini memakai 136 giliran kasus.
  - `spec_sha256` `4d5dce30…` → `188a0eec…`. Belum ada run GPU, jadi tidak ada raw yang menjadi usang.
  - Uji pipa raw palsu tetap 400 dialog, porsi 8,46%, K7 0, `validate_v2` 400/400, dan dua kali run byte-identik.
- **Hasil tes:**
  - Tes regresi pada kode `c6648e2`: `FAILED (failures=11, errors=2)` dari 13 tes. Tes itu mencakup K7 (3), pelanggaran aturan (4), resume (2), keluar peran (1), raw campuran (1), `TypeError` (1), dan konfigurasi efektif (1).
  - Setelah perbaikan, `unittest` 270/270.
  - Dry-run prompt dua kali: byte-identik.
  - `validate_v2.py` pada `processed_v2`: 20.968/20.968 dan 2.763/2.763.
  - `verify_data.py` `LULUS`.
  - `check_no_light_text.py` bersih. Satu frasa fixture sempat cocok dengan 6-gram LIGHT, lalu kalimatnya diganti.
- **Commit:** `310cb255b016782a0f1f0f778565b90b9fb0d7ec` (`fix(data): K7 semua giliran, cek pelanggaran aturan, dan resume aman (DATA-08)`) di branch `dianne/data-08-kepatuhan`. Author dan committer: Dianne.
- **Langkah berikut:** tinjauan ulang Darel di PR #19. Generasi GPU memakai head baru, bukan `c6648e2`. K7 final diulang setelah dev set QA-05 tersedia. Status tetap **Sedang dikerjakan**.

### 2026-12-11 · DATA-08 · Tahap skrip: generator, filter, render, dan K7

- **Masukan:**
  - `main` `588c243` (PR #17 dan #18 sudah di-merge);
  - arahan data v2 bagian 5;
  - `DATA-06-stats.json` untuk penyebut batas 15%;
  - `evaluation/cases.jsonl` untuk K7.

  Dev set QA-05 **belum ada** di `main`, di branch remote, maupun di progres Yasser.
- **Keputusan Dianne (rencana yang disetujui):**
  - K7 sementara hanya terhadap `cases.jsonl`, dan dev set dicatat sebagai penghambat.
  - Batas 15% dihitung sementara terhadap NPC train v1 ditambah LIGHT potongan k = 829 (12.970 giliran), sehingga paling banyak **2.288** giliran sintetis. Hitungan final di DATA-09.
  - Daftar `out_of_character` hanya berisi frasa pengakuan diri (`as an ai`, `language model`, `ai assistant`, `virtual assistant`, `chatbot`, `openai`, `qwen`, …), tanpa kata tunggal "assistant" atau "developer". Keputusan ini ditambahkan Dianne saat pengerjaan dan dijaga tes.
  - Sumber `synthetic` wajib `provenance.generation` {`prompt_sha256`, `seed`, `category`} di `validate_v2.py`. `validate.py` v1 tidak diubah.
- **Keluaran:**
  - `synth_spec.py`: 560 kandidat (280/112/168), kartu 111–128 kata, `spec_sha256` `4d5dce30…`.
  - `synth_generate.py` untuk Darel.
  - `synth_filter.py` dan `synth_k7.py`.
  - Perubahan `validate_v2.py`.
  - 43 tes baru dan [laporan](../../data/audit/DATA-08-kepatuhan.md).
  - `data/.gitignore` ditambah `synth_raw/`.
- **Hasil tes:**
  - `unittest` 255/255 (212 lama + 43 baru).
  - Tes `SyntheticRules` pada `validate_v2.py` lama: `FAILED (failures=2)`.
  - Dry-run prompt dua kali: byte-identik.
  - Uji pipa dengan raw palsu 560 kandidat, tokenizer Qwen asli, dan `DATA-06-stats.json` asli:
    - 400 dialog (200/80/120), 1.198 giliran (porsi 8,46%);
    - K7 0/0/0, `validate_v2` 400/400;
    - dua kali run byte-identik.

    Angka ini bukan hasil DATA-08.
  - `validate_v2.py` pada `processed_v2` yang ada: 20.968/20.968 dan 2.763/2.763.
  - `verify_data.py --scope all` `LULUS`.
  - `check_no_light_text.py` bersih. Dua frasa umum di fixture tes sempat cocok dengan 6-gram LIGHT, lalu kalimatnya diganti.
- **Commit:** `c9cfabcdcde3fce5630e18cd42db7eb2e8710835` (`feat(data): skrip generator, filter, dan K7 data kepatuhan (DATA-08)`) di branch `dianne/data-08-kepatuhan`. Author dan committer: Dianne. Commit docs: `c6648e2`.
- **PR:** [#19](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/19) ke `main`, dibuat Dianne. Branch di-push dengan head `c6648e2`. Judul dan deskripsinya disiapkan AI. Pesan berisi perintah generator untuk Darel dikirim Dianne lewat WA.
- **Handoff:**
  - **Dianne → Darel:** jalankan smoke `--limit 8`, lalu generasi penuh di PC GPU. Kembalikan `DATA-08-raw.jsonl` dan `DATA-08-raw-run.json` beserta SHA-256 lewat penyimpanan tim. Perintahnya ada di [laporan](../../data/audit/DATA-08-kepatuhan.md#generasi-untuk-darel).
  - **Dianne → Yasser:** dev set QA-05 dibutuhkan untuk K7.
- **Langkah berikut:** tinjauan PR #19, lalu Darel menjalankan generator. Setelah raw kembali: `synth_filter.py`, cek sampel Dianne, lalu commit statistik. Status **Sedang dikerjakan**.

### 2026-12-11 · DATA-06 · Revisi 1: review Darel di PR #18

- **Masukan:** review Darel di [PR #18](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/18) pada commit `3bd36dc`, dua poin:
  1. Duplikat untuk seleksi train dihitung dari seluruh korpus LIGHT, sehingga valid/test dan baris non-anggota ikut memengaruhi train.
  2. Porsi token perlu ditandai sebagai estimasi, karena dihitung tanpa chat template dan tanpa mask.
- **Keputusan Dianne:**
  - Duplikat dihitung per split dari anggota v1.0: train terhadap train, valid terhadap valid, test terhadap test.
  - Kolom token di CSV diganti namanya menjadi `*_est`.
- **Perbaikan:**
  - `select_light.py`: korpus duplikat per split dari anggota v1.0; kolom dan kunci token berakhiran `_est`; ditambah `token_estimate_note` di statistik.
  - Tes regresi `test_duplicate_scope_is_per_split_members` (baru, menggantikan tes perilaku lama) dan `test_duplicate_within_train_still_marked`.
  - Laporan diperbarui: aturan duplikat, label estimasi, angka, dan riwayat revisi.
- **Hasil:**
  - Duplikat train (semua baris masuk) 18 → 2. Dialog dibuang 275 → 272, sehingga peringkat berisi 2.425 dialog. `light:train:06379`, `07160`, dan `13027` sekarang masuk peringkat.
  - Valid/test tidak berubah: 169 + 169, 10 fallback, dan statistik identik.
  - Potongan 30% tetap di k = 829: porsi giliran 29,98%, porsi token (estimasi) 12,13%, median kata target gabungan 49.
  - SHA baru: `light_d06` `b5d6bf12…`, peringkat `6b8f170b…`, statistik `8be61242…`.
- **Hasil tes:**
  - Tes regresi per split pada kode `ca39435`: `FAILED (failures=1)`.
  - Setelah perbaikan, `unittest` 212/212.
  - Dua kali run byte-identik untuk keempat keluaran.
  - `validate_v2.py` menerima 2.763 dari 2.763 baris.
  - `verify_data.py` `LULUS`.
  - `check_no_light_text.py` bersih.
  - Blob CSV dan statistik di commit cocok dengan SHA di laporan.
- **Commit:** `c9030bee6c04ef9a322cb76dafdc5c56b081abc5` (`fix(data): duplikat per split dan porsi token sebagai estimasi (DATA-06)`) di branch `dianne/data-06-seleksi-light`. Author dan committer: Dianne. Di-push ke [PR #18](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/18).
- **Langkah berikut:** tinjauan ulang Darel di PR #18 dan merge PR #17. Status DATA-06 tetap **Siap ditinjau**.

### 2026-12-11 · DATA-06 · Seleksi mutu LIGHT dan penanda target

- **Masukan:**
  - keluaran DATA-05 pada `b74db92` (`npc_v2` `2686c14d…`, `light` `797831c9…`, keduanya cocok dengan `DATA-05-stats.json`);
  - `DATA-03-manifest.json` untuk anggota `data-v1.0`;
  - tokenizer Qwen `cdbee75f…`;
  - arahan data v2 bagian 2–3.
- **Keputusan Dianne (rencana yang disetujui):**
  - Giliran pertama LIGHT sebelum pesan pemain diberi `loss: false` (`greeting`), sama dengan NPC v2.
  - Baris valid/test yang kehilangan semua target tetap dipertahankan; giliran target terakhirnya tetap `loss: true` (`loss_kept_heldout`). Cek read-only sebelum pengerjaan menemukan 10 baris seperti itu, sehingga pengerjaan berhenti untuk ditanyakan dulu sesuai instruksi.
  - Yang diberi peringkat adalah train LIGHT v1.0. Porsi dihitung terhadap NPC train v1.0 (1.350 baris) dan akan dihitung ulang di DATA-09.
  - PR langsung ke `main`, bukan bertumpuk.
- **Keluaran:**
  - skrip `select_light.py` dan tes `test_select_light.py`;
  - `data/processed_v2/light_d06.jsonl` (diabaikan Git, 2.760 baris, `446d231a…`);
  - [peringkat](../../data/audit/DATA-06-peringkat.csv) (`0d0cd9c0…`), [statistik](../../data/audit/DATA-06-stats.json) (`abb50fb1…`), dan [laporan](../../data/audit/DATA-06-seleksi-light.md);
  - `data/.gitattributes` ditambah `*.csv text eol=lf`, agar SHA peringkat sama di semua OS.
- **Hasil:**
  - Train: 275 dialog dibuang karena punya kurang dari 3 target; 2.422 dialog diberi peringkat. Skor grounding rata-rata 0,408, median 0,4.
  - `loss: false` train per alasan: `greeting` 2.419, `short` 817, `duplicate` 13, `punct_or_greeting` 10.
  - Valid/test: 169 + 169, sama dengan v1.0, dengan 10 fallback.
  - Median kata target LIGHT: 13 → 15 (train), 16 (valid), 15 (test).
  - Batas 30% giliran tercapai pada k = 829: porsi token 12,13% dan median kata target gabungan 49.
- **Hasil tes:**
  - `unittest` 211/211, termasuk 15 tes baru.
  - Dua kali run byte-identik untuk keempat keluaran.
  - `validate_v2.py` menerima 2.760 dari 2.760 baris.
  - `verify_data.py` `LULUS`.
  - `check_no_light_text.py` bersih untuk semua berkas yang di-commit.
  - `git check-ignore` memastikan keluaran JSONL dan sampel diabaikan.
- **Temuan saat pengerjaan (sudah diperbaiki dan dijaga tes):**
  - Gerbang awal menganggap 3 anggota train yang dibuang DATA-05 sebagai kesalahan fatal.
  - Daftar ID train yang dibuang sempat tertimpa variabel lain, sehingga tercatat kosong.
- **Cek manual:** sampel 10 giliran per alasan (`data/samples/DATA-06-penanda-sample.md`, seed `20261211`) dinyatakan oke oleh Dianne.
- **Basis:** semula dikerjakan di atas DATA-05 `42c75bd`. Branch di-fast-forward ke `b74db92` sebelum commit dan semua pemeriksaan dijalankan ulang. Satu-satunya perubahan: `light:train:03255` masuk peringkat (276 → 275 dibuang).
- **Commit:** `ca3943541e059996d35b993b03eab3219a9f46f8` (`feat(data): seleksi mutu LIGHT dan penanda target (DATA-06)`) di branch `dianne/data-06-seleksi-light`. Author dan committer: Dianne. Commit docs: `f706ea9`.
- **PR:** [#18](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/18) ke `main`, dibuat Dianne. PR ini tidak bertumpuk, sehingga ikut menampilkan 10 commit DATA-05 sampai [PR #17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17) di-merge. Head PR `f706ea9` dicek lewat `refs/pull/18/head`.
- **Handoff:** Dianne → Darel (ML-06): peringkat lengkap dan statistik porsi per potongan; potongan final ditetapkan Darel. Catatan untuk DATA-09 ada di [laporan](../../data/audit/DATA-06-seleksi-light.md#handoff).
- **Langkah berikut:** merge PR #17, lalu tinjauan PR #18 oleh Darel dan konfirmasi penerimaan peringkat untuk ML-06. Status DATA-06 tetap **Siap ditinjau** sampai keduanya selesai. Setelah itu DATA-08.

### 2026-12-11 · DATA-05 · Revisi 3: review kedua Darel di PR #17

- **Masukan:** review kedua Darel di [PR #17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17) pada commit `42c75bd`. Dua poin dari review pertama terlewat:
  1. (1b) Kalimat pertama biografi tetap dilewati walaupun peran hanya potongan sebelum koma atau anak kalimat, sehingga fakta sesudahnya hilang.
  2. (4) Semua kurung berdiri sendiri diubah menjadi aksi, termasuk ucapan.
- **Perbaikan:**
  - `npc_parts` dengan `role_is_whole`: kalimat pertama hanya dilewati bila peran mencakup seluruh isinya. Bila tidak, kalimat utuh masuk Knowledge.
  - `paren_is_action`: kurung hanya menjadi aksi bila isinya narasi (huruf kecil, subjek orang ketiga, posesif, gerund, atau nama + kata kerja). Ucapan (orang pertama, `?`, lainnya) tidak diubah.
  - Usulan "tidak diakhiri `.!?`" tidak dipakai apa adanya, karena narasi NPC sering berupa kalimat utuh berakhiran titik. Alasannya dicatat di laporan.
  - Statistik `paren_standalone` dan sampel `data/samples/DATA-05-paren-sample.md` (diabaikan Git).
- **Hasil:**
  - Baris NPC dengan Knowledge: 1.371 → 1.476.
  - Pesan dengan `(…)` diubah: NPC 73 → 67, LIGHT 174 → 138.
  - Kemunculan kurung berdiri sendiri: diubah 70/138, tetap 6/42 (NPC/LIGHT).
  - Baris LIGHT: 19.278 → 19.279. `light:train:09679` tidak lagi dibuang, sehingga yang dibuang tinggal 14.
  - `action_nonconforming` LIGHT: 145 → 144.
  - `Current mood` tersisa: 21 → 15.
  - Token NPC maks: 1.581 → 1.602.
  - SHA baru: `npc_v2` `2686c14d…`, `light` `797831c9…`, statistik `f8cc1c8d…`. Kartu contoh tetap `71bd60ea…`.
- **Cek sampel kurung** (10 tetap, 10 diubah):
  - Cek awal AI: tetap 10/10 ucapan atau komentar di luar karakter; diubah 10/10 aksi atau narasi.
  - **Cek Dianne: selesai, 19 dari 20 tepat.** `light:train:09679` (kelompok tetap) sebenarnya deskripsi suara; dibiarkan karena hanya satu kasus. Komentar di luar karakter dari penulis dataset dicatat sebagai keterbatasan di laporan, tanpa aturan khusus.
- **Hasil tes:**
  - Tes regresi `ReviewPr17Kedua` pada kode `42c75bd`: `FAILED (failures=2)`.
  - Setelah perbaikan, `unittest` 196/196 (tanpa tes DATA-06 yang belum dikomit).
  - Dua kali run byte-identik untuk keenam keluaran.
  - `validate_v2.py` menerima 20.968 dari 20.968 baris.
  - `verify_data.py` `LULUS`.
  - `check_no_light_text.py` bersih. Pemindaian NPC hanya menemukan awalan format `PERSONA_PREFIX` yang sudah diketahui.
- **Commit:** `3abf173bcf0cc624b307fa9fbcaf6c6b6d18c756` (`fix(data): kalimat peran terpotong dan kurung ucapan (DATA-05)`). Author dan committer: Dianne. Sudah di-push ke [PR #17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17).
- **Catatan:** DATA-06 yang sedang dikerjakan di branch `dianne/data-06-seleksi-light` bergantung pada keluaran `processed_v2`. Keluaran itu kini berubah, jadi DATA-06 perlu dijalankan ulang di atas revisi ini.
- **Langkah berikut:** Darel meninjau ulang PR #17 dan Yasser mengonfirmasi bentuk kartu. Status DATA-05 tetap **Siap ditinjau**.

### 2026-12-11 · DATA-05 · Revisi 2: review Darel di PR #17

- **Masukan:** review Darel di [PR #17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17) pada commit `c331b50`, tiga temuan:
  1. Kalimat pertama biografi NPC selalu dilewati untuk Knowledge walaupun peran gagal diambil.
  2. `fit_card` meringkas sesuai panjang varian terpilih, sehingga isi ketiga varian bisa berbeda.
  3. Handoff QA-05 perlu diperjelas.
- **Perbaikan:**
  - `npc_parts`: kalimat pertama hanya dilewati bila dipakai sebagai peran.
  - `fit_card(parts)`: ringkasan dilakukan sekali sampai kartu muat ≤ 180 kata di ketiga varian, lalu dirender dengan varian terpilih.
  - Laporan bagian Handoff: kasus inferensi QA divalidasi dengan `card_v2.parse_card` dan harus `(1, fields)`. `validate_v2.py` tidak dijalankan pada baris QA mentah.
  - Teks pengganti Handoff untuk deskripsi PR disiapkan; Dianne yang menempelkannya di GitHub.
- **Hasil:**
  - Baris NPC dengan Knowledge: 1.354 → 1.371.
  - Kata kartu NPC (varian terpilih, p10/median/p90): 156/168/178 → 153/165/176.
  - Baris LIGHT yang diringkas: 413 → 441.
  - Setiap kartu ≤ 180 kata di ketiga varian, kecuali satu kartu NPC (185 kata) yang sudah dilaporkan.
  - Angka `loss`, varian, kata target, rules, dan jumlah baris tidak berubah.
  - SHA baru: `npc_v2` `bc7d9b35…`, `light` `ce629cd9…`, statistik `1d9fd847…`. Kartu contoh tetap `71bd60ea…`.
- **Hasil tes:**
  - Tes regresi `ReviewPr17` pada kode `c331b50`: `FAILED (failures=2)`.
  - Setelah perbaikan, `unittest` 193/193.
  - Dua kali run byte-identik untuk kelima keluaran.
  - `validate_v2.py` menerima 20.967 dari 20.967 baris.
  - `verify_data.py` `LULUS`.
  - `check_no_light_text.py` bersih.
- **Commit:** `9b09f90e32761ea96e66db9345aeabf97578067d` (`fix(data): knowledge kalimat pertama dan ringkasan seragam tiga varian (DATA-05)`). Author dan committer: Dianne. Sudah di-push ke [PR #17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17).
- **Langkah berikut:** tinjauan ulang Darel di PR #17 dan konfirmasi bentuk kartu dari Yasser. Status DATA-05 tetap **Siap ditinjau**.

### 2026-12-11 · DATA-05 · Revisi 1: rules setelah cek sampel Dianne

- **Masukan:** cek Dianne atas 15 contoh rules dari commit `cd59375`:
  - NPC: 0 dari 8 merupakan aturan eksplisit; semuanya kalimat deskripsi "Though/While/Despite …".
  - LIGHT: 6 dari 7 tepat; `light:test:01106` adalah klaim hasil, bukan perilaku.
- **Perubahan:**
  - `normalize_v2.py`: rules NPC v2 dikosongkan, dan semua kalimat bio tetap di persona (arahan: kosongkan bila tidak ada aturan eksplisit). Klaim hasil (`win`, `succeed`, `prevail`) dikecualikan dari rules LIGHT.
  - Tes disesuaikan dan ditambah satu kasus klaim hasil.
- **Hasil:**
  - Rules NPC: 14 baris → 0. Rules LIGHT: 286 baris → 266.
  - Angka lain tidak berubah (`loss`, varian, kata target, token).
  - SHA baru: `npc_v2` `cb483adf…`, `light` `00bf7209…`, statistik `8b03fdf3…`. Kartu contoh tetap `71bd60ea…`.
  - Sampel cek kedua berisi 15 set rules LIGHT unik; enam di antaranya sudah dinyatakan tepat oleh Dianne. Menurut cek awal AI, `light:test:01024` meragukan (klaim ketahanan diri). **Keputusan Dianne: dibiarkan sebagai rules; rules dinyatakan oke.**
- **Hasil tes:**
  - `unittest` 191/191.
  - Dua kali run byte-identik untuk kelima keluaran.
  - `validate_v2.py` menerima 20.967 dari 20.967 baris.
  - `verify_data.py` `LULUS`.
  - `check_no_light_text.py` bersih.
- **Commit:** `d874a46a2b10d218b148a8fb864437f559f1ccaf` (`fix(data): kosongkan rules NPC v2 dan kecualikan klaim hasil (DATA-05)`) di branch `dianne/data-05-kartu-v2`. Author dan committer: Dianne. Sudah di-push bersama `cd59375`, [PR #17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17) ke `main`.
- **Langkah berikut:** tinjauan PR #17 dan konfirmasi bentuk kartu dari Yasser di progres Yasser. Status DATA-05 tetap **Siap ditinjau** sampai keduanya selesai. Setelah itu DATA-06.

### 2026-12-11 · DATA-05 · Kartu persona kanonik dan normalisasi v2

- **Masukan:**
  - keluaran DATA-02 v1.0 (`npc_v2` `92005db8…`, `light` `8c052c04…`, keduanya cocok dengan `DATA-02-stats.json`);
  - `Generated_info.jsonl` dan parquet LIGHT pada revisi terkunci DATA-01 (checksum cocok);
  - `DATA-03-manifest.json` untuk menjaga anggota valid/test v1.0;
  - arahan data v2 bagian 1–2.
- **Keluaran:**
  - skrip baru `card_v2.py`, `validate_v2.py`, dan `normalize_v2.py`; skrip v1 dan `data-v1.0` tidak diubah;
  - `data/processed_v2/` (diabaikan Git): 1.689 baris NPC dan 19.278 baris LIGHT, dengan 3 varian kartu, `language: en`, dan `loss` eksplisit;
  - [laporan](../../data/audit/DATA-05-normalisasi-v2.md), [statistik](../../data/audit/DATA-05-stats.json), dan [kartu contoh](../../data/audit/DATA-05-kartu-contoh.json) untuk QA-05.
- **Keputusan Dianne (rencana yang disetujui dan tambahan saat tinjauan):**
  - Rules hanya diambil dari kebiasaan atau larangan yang jelas dan berlaku sekarang; kasus ragu tetap di persona.
  - 15 contoh rules disimpan di `data/samples/` (diabaikan Git, karena laporan yang di-commit tidak boleh memuat teks dataset).
  - Giliran dengan lebih dari 1 aksi atau aksi lebih dari 15 kata menjadi konteks (`loss: false`, `action_nonconforming`).
  - Penanda `loss` LIGHT dan giliran pertama LIGHT diserahkan ke DATA-06.
- **Keputusan saat pengerjaan (dicatat untuk ditinjau):**
  - 15 baris LIGHT tanpa satu pun target layak dibuang (`no_loss_target`). Tidak ada yang anggota valid/test v1.0; skrip gagal bila hal itu terjadi.
  - Bracket placeholder generator NPC v2 (`[player name]`, `[NPC …]`) tidak dianggap aksi. Giliran `assistant` yang memuatnya diberi `loss: false` dengan alasan `placeholder` (126 giliran).
- **Hasil:**
  - `loss: false` NPC: `greeting` 1.689, `placeholder` 126, `action_nonconforming` 335. LIGHT: `action_nonconforming` 145.
  - Median kata target `loss: true`: NPC 57, LIGHT 13 (penanda LIGHT di DATA-06).
  - 0 percakapan melebihi 2.048 token (maksimum 1.581).
  - Varian NPC 571/583/535, LIGHT 6.278/6.519/6.481.
- **Hasil tes:**
  - `unittest` 191/191, termasuk 41 tes v2 baru.
  - Dua kali run menghasilkan 5 keluaran yang byte-identik (`npc_v2` `e95a4739…`, `light` `df43fc45…`, statistik `9e39f29f…`, kartu contoh `71bd60ea…`).
  - `validate_v2.py` menerima 20.967 dari 20.967 baris.
  - `verify_data.py` `LULUS` untuk lingkup all.
  - `check_no_light_text.py` bersih untuk semua berkas yang di-commit.
  - `git check-ignore` memastikan `processed_v2/` dan `samples/` diabaikan.
- **Temuan saat verifikasi (sudah diperbaiki dan dijaga tes):**
  - pembulatan rasio cocok dekat yang menghilangkan transform `info_near_match`;
  - placeholder `[player name]` yang sempat diubah menjadi aksi;
  - `*[…]*` yang sempat menjadi `**…**`;
  - fixture tes yang sempat memuat kalimat dataset.
- **Handoff:**
  - **Dianne → Yasser:** kartu contoh, `card_v2.py`, dan `validate_v2.py` untuk QA-05. Bentuk kartu perlu dikonfirmasi di progres Yasser.
  - **Untuk DATA-06 dan DATA-09:** catatan ada di [laporan](../../data/audit/DATA-05-normalisasi-v2.md#handoff).
- **Commit:** `cd59375767246bf0822a9abd61931566fbbc6f40` (`feat(data): kartu persona kanonik, validator v2, dan normalisasi v2 (DATA-05)`) di branch `dianne/data-05-kartu-v2`. Author dan committer: Dianne. Sudah di-push, [PR #17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17).
- **Langkah berikut:** Dianne mengecek 15 contoh rules sebelum PR, lalu push, PR, dan konfirmasi Yasser. Setelah itu DATA-06. (Cek selesai; lihat Revisi 1.)
### 2026-12-11 · DATA-04 · Penutupan dan batas lisensi LIGHT

- **Commit rilis resmi `data-v1.0`:** `285f0e8b5118cc5d7f23c8afe6f0bc5cf6b2124a`, yaitu merge [PR #5](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/5) di `main`. Isi `data/` sama dengan kandidat rilis `5c9ccbc` kecuali revisi dokumen. Lock tetap `760a41d7…`.
- **Penerimaan.** Dianne sebagai pengirim; penerima Darel dan Yasser. Bukti dirujuk dari progres masing-masing dan tidak disalin ulang:
  - **Darel** ([progres Darel](darel.md)): clone `285f0e8b5118` di mesin GPU menghasilkan `LULUS` lingkup darel, 21 cocok dan 0 tidak cocok. Di laptop, lingkup all 31 cocok. Tokenizer sama dengan model ML-01.
  - **Yasser** ([progres Yasser](yasser.md)): verifikasi DATA-04 lulus di QA-02. `evaluation/manifest.json` mematok `test_heldout.jsonl` `3647ea50…`. QA-03 memakai 338 ID dari clone `data-v1.0`.
  - Ada butir daftar cek yang tidak disebut eksplisit di progres Yasser: aturan kebocoran (kasus `light:test:00655`), perlakuan `opening_only`, dan batas lisensi. DATA-04 tetap ditutup karena paket sudah dipakai di QA-03 dengan SHA yang cocok.
- **Handoff Darel (ML-04) soal batas lisensi LIGHT:**
  - Batas lisensi di dokumen serah terima kini merujuk ke keputusan 8 dan 9 [RETRAIN-V2](../RETRAIN-V2.md#keputusan). LIGHT diperlakukan sebagai data publik dengan sitasi Urbanek et al. 2019. Turunannya boleh disimpan di penyimpanan tim, tetapi teks dataset tetap tidak di-commit ke Git.
  - Dua `predictions.jsonl` dan `blind_responses.jsonl` di `training/audit/ML-04/` (commit `c0de8b6`) dicatat sebagai keputusan Darel. Penghapusan dari riwayat Git hanya dilakukan jika disepakati tim.
  - Rincian ada di [Batas lisensi](../../data/audit/DATA-04-serah-terima.md#batas-lisensi-berlaku-untuk-kedua-paket).
- **Catatan untuk Darel:** `training/fixtures/smoke_dialogs.jsonl` cocok dengan 1 shingle dan 2 kalimat pendek LIGHT saat dipindai. Berkas ini fixture sintetis, sehingga kemungkinan besar positif palsu. Mohon dikonfirmasi.
- **Hasil cek:** lock dan skrip tidak berubah. `verify_data.py` LULUS, dan `check_no_light_text.py` bersih untuk berkas yang diubah.
- **Langkah berikut:** tidak ada untuk DATA-04. Perubahan data berikutnya memerlukan versi lock baru.

### 2026-12-06 · DATA-04 · Revisi 1: daftar artefak wajib dan checkout bersih (review Darel di PR #5)

- **Masukan:** review Darel di [PR #5](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/5) pada commit `17fbc28`, dua temuan:
  1. Panduan Windows memakai `Remove-Item` + `git checkout -- data`, yang bisa menimpa perubahan lokal.
  2. `verify_data.py` mengambil daftar berkas dari lock, sehingga `packages.darel` yang kosong tetap lolos dengan exit 0.
- **Perbaikan:**
  - `verify_data.py`: daftar berkas wajib dan jumlah per sumber ditulis tetap di `REQUIRED` untuk keempat grup. Lock harus memuat tepat daftar itu. Daftar yang kurang, berlebih, duplikat, atau rusak, entri yang hilang, berkas yang hilang, dan jumlah yang berbeda menghasilkan exit 1.
  - `lock_data.py`: `packages` diambil dari `REQUIRED`, dan skrip menolak jika `REQUIRED` berbeda dari target atau artefak.
  - Dokumen serah terima: instruksi yang menimpa berkas dihapus. Gantinya checkout bersih ke folder baru pada commit rilis yang dipatok, dengan [patokan rilis](../../data/audit/DATA-04-serah-terima.md#patokan-rilis):
    - kandidat rilis selama review adalah commit `fix` ini, yang hashnya dicatat di progres ini;
    - commit rilis resmi adalah commit merge PR #5 di `main`, yang hashnya dicatat di sini saat DATA-04 ditutup;
    - patokan utamanya SHA-256 lock ditambah cek blob oleh `verify_data.py`.
- **Lock dibuat ulang**, versi tetap `data-v1.0` (PR #5 belum di-merge dan paket belum diterima siapa pun). Ke-13 artefak, `counts`, `packages`, dan `base_commit` `fbfd17d` tidak berubah. Yang berubah hanya blob `verify_data.py` dan `lock_data.py`, sehingga SHA lock berubah dari `cb292ec9…` menjadi `760a41d7…`.
- **Hasil tes:**
  - Tes daftar wajib pada kode `17fbc28`: `FAILED (failures=10)` dari 11. Daftar kosong untuk darel dan yasser, daftar kurang satu, serta berkas dihapus sekaligus dikeluarkan dari daftar semuanya exit 0 di kode lama.
  - Setelah perbaikan, `unittest` 150/150.
  - `verify_data.py` exit 0 untuk darel (21), yasser (19), dan all (31).
  - `test_pack.py --check` `LULUS`. `validate.py --final` 4.726/0.
  - `check_no_light_text.py` bersih.
- **Commit:** `5c9ccbc45a00f6d034b8a400364359cd288e7dd3` (`fix(data): wajibkan daftar artefak lengkap di verify_data (DATA-04)`) di branch `dianne/data-04-kunci`. Author dan committer: Dianne. Sudah di-push ke [PR #5](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/5). Commit ini adalah **kandidat rilis** `data-v1.0` selama review.
- **Uji langkah checkout baru** pada kandidat ini, di clone folder baru: `rev-parse` cocok, `status --porcelain` kosong, SHA lock `760a41d7…`, dan `verify_data` mencocokkan 9 blob skrip dengan 0 yang berbeda.
- **Rujukan hash (keputusan Dianne):** hash kandidat rilis dan commit rilis resmi hanya dirujuk ke progres ini, tidak ke komentar PR. Dokumen serah terima sudah disesuaikan, sedangkan lock dan skrip tidak berubah.
- **Langkah berikut:** tinjauan ulang Darel di PR #5 dan merge. Setelah itu Darel dan Yasser mengonfirmasi daftar cek. Status DATA-04 tetap **Siap ditinjau**.

### 2026-12-06 · DATA-04 · Kunci data-v1.0 dan serahkan dua paket

- **Masukan:** split DATA-03 di `main` (`fbfd17d`, PR #4 sudah di-merge). SHA keenam split cocok dengan manifest DATA-03.
- **Keputusan Dianne:** referensi dianggap bocor jika sama persis dengan salah satu pesan, atau jika referensi berisi ≥ 4 kata dan muncul sebagai substring. Dengan aturan ini `light:test:00655` (referensi 1 kata) sah, dan 338 unit tetap utuh.
- **Keluaran:**
  - Paket Darel: 4 berkas train/valid DATA-03 tanpa perubahan (4.050 + 338).
  - Paket Yasser: `data/packages/test_heldout.jsonl` (`test-pack/1`, 338 unit, SHA `3647ea50…`) beserta 2 berkas test asal.
  - Lock [`data-v1.0.lock.json`](../../data/audit/data-v1.0.lock.json) (SHA `cb292ec9…`, `base_commit` `fbfd17d`, 13 artefak).
  - Skrip `verify_data.py` untuk penerima.
  - `data/.gitattributes` (LF), sehingga `DATA-02-stats.json` tidak lagi tampil berubah.
  - [Dokumen serah terima](../../data/audit/DATA-04-serah-terima.md).
- **Hasil tes:**
  - `unittest` 136/136 (56 tes baru).
  - `test_pack.py` deterministik dan `--check` `LULUS` dengan 0 bocor.
  - `verify_data.py` exit 0 untuk lingkup darel, yasser, dan all.
  - Reproduksi dari folder kosong di Windows (raw diunduh ulang): 31/31 cocok, berkas audit byte-identik, dan 9 artefak dengan SHA yang sama.
  - `check_no_light_text.py` bersih. `git check-ignore` memastikan `data/packages/` diabaikan.
- **Handoff:** Dianne → Darel (train/valid) dan Dianne → Yasser (test + referensi). Keduanya perlu mengonfirmasi daftar cek di dokumen serah terima dan mencatat penerimaan di progres masing-masing. Langkah Linux/Colab terbukti saat Darel menjalankan `verify_data.py` di mesin GPU.
- **Commit:** `551327227731b6a853caecdfb7a85cac7de9432a` (`feat(data): kunci data-v1.0 dan serahkan dua paket (DATA-04)`) di branch `dianne/data-04-kunci`. Author dan committer: Dianne. Sudah di-push, [PR #5](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/5). Setelah commit, `verify_data.py` tetap `LULUS` dan blob skrip di commit sama dengan lock.
- **Pembaruan status DATA-03:** **Selesai**. PR #4 sudah di-merge ke `main` (`fbfd17d`).
- **Langkah berikut:** tinjauan PR #5, lalu konfirmasi Darel dan Yasser. Status DATA-04 tetap **Siap ditinjau** sampai keduanya mengonfirmasi.

### 2026-12-06 · DATA-03 · Audit akhir K4/K5 lengkap (review Darel di PR #4)

- **Masukan:** review Darel di [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4). Indeks terbalik yang melewati shingle yang muncul di lebih dari 50 dokumen bisa melewatkan pasangan mirip yang shingle-nya sebagian besar umum. Darel menemukan pasangan dengan Jaccard 0,67 yang lolos.
- **Perbaikan:**
  - `split.py`: fungsi `exhaustive_pairs` menghitung Jaccard dari semua shingle untuk setiap pasangan. Satu-satunya jalan pintas adalah batas rasio ukuran yang eksak.
  - Audit akhir K4/K5 memakai fungsi itu untuk semua pasangan antarsplit, termasuk lintas sumber, dan juga pasangan di dalam split (dilaporkan).
  - Pencarian cepat tetap dipakai hanya untuk seleksi dan dedup. `atomic.py` dan `normalize.py` tidak diubah.
- **Hasil audit lengkap:**
  - 0 pasangan persona atau dialog mirip antarsplit, sehingga **split tidak diubah** dan keenam JSONL byte-identik dengan sebelumnya.
  - 1 pasangan dialog mirip di dalam valid (`light:valid:00044` ↔ `00045`, Jaccard 0,507, perspektif ganda) terlewat oleh dedup cepat. Pasangan ini dilaporkan dan tidak diubah, sesuai instruksi Darel.
  - Klaim sebelumnya "0 di dalam split" sudah dikoreksi di laporan dan statistik.
- **Hasil tes:**
  - Tes regresi `ExhaustiveAudit` gagal pada audit lama (`FAILED (failures=3)`, `0 != 1`).
  - Setelah perbaikan `unittest` 80/80.
  - Dua kali run `split.py` menghasilkan keluaran yang byte-identik (manifest `ff7450f2…`, statistik `c3f895fc…`).
  - `validate.py --final`: 4.726 baris, 0 ditolak.
  - `check_no_light_text.py` bersih.
- **Commit:** `f7039908b369008ba15460bfb4c75fd50c024ee7` (`fix(data): audit K4/K5 lengkap tanpa melewati shingle (DATA-03)`) di branch `dianne/data-03-split`. Author dan committer: Dianne. Sudah di-push ke [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4).
- **Langkah berikut:** tinjauan ulang Darel dan merge PR #4, lalu DATA-04.

### 2026-12-06 · DATA-03 · Bersihkan kebocoran dan bentuk split

- **Masukan:**
  - `data/processed/` dari DATA-02. SHA-256 cocok (`npc_v2` `92005db8…`, `light` `8c052c04…`).
  - Catatan review Darel di PR #3: cek ulang persona berulang dan dialog mirip antarsplit, serta tandai 430 baris pembuka LIGHT tanpa membuang atau menambah pesan pemain.
- **Keputusan:**
  - Dianne:
    - NPC train dipangkas dari 1.351 menjadi 1.350 dengan seed, dengan prioritas pada baris yang terpotong di DATA-02. Baris yang dibuang: `npc_v2:00956`.
    - Kelompok karakter NPC memakai token pertama nama (konservatif).
    - Setting LIGHT diukur, bukan syarat mutlak.
    - Revisi tokenizer Qwen dikunci di skrip.
  - Disetujui dalam rencana: LIGHT dibagi di dalam split resmi, dengan dedup perspektif ganda satu baris per kelompok.
- **Hasil:**
  - NPC 1.350 / 169 / 169 dan LIGHT 2.700 / 169 / 169, tepat sesuai target. Seed `20261206`.
  - Audit K1–K6: 0 overlap lintas split dan lintas sumber.
  - Overlap setting LIGHT 0 karena prioritas setting.
  - Baris pembuka LIGHT 81 / 5 / 3 tercatat di `opening_only_ids`.
  - Ditemukan 9.318 pasangan perspektif ganda LIGHT di dalam split resmi. Catatan silang sudah ditambahkan di laporan DATA-02.
  - Token assistant per sumber dan split dihitung dengan Qwen revisi `cdbee75f…`. NPC menyumbang sekitar 73% token assistant train walaupun barisnya hanya 33%. Proporsi ini menjadi keputusan ML-02.
  - Hitungan pasti dengan chat template Qwen: **0 percakapan melebihi 2.048 token** di semua sumber dan split. Percakapan terpanjang 1.700 token.
  - Sisa 46 pasangan dialog mirip (di luar perspektif ganda) semuanya baris pembuka LIGHT yang identik dan pendek (1–5 kata). NPC v2 tidak punya pasangan dialog mirip. Semuanya ditangani dengan dedup dan pemblokiran antarsplit.
- **Hasil tes:**
  - `unittest` 76/76.
  - `render_chat` cocok dengan template Jinja asli untuk 4.726 dari 4.726 baris (verifikasi sekali jalan).
  - Dua kali run menghasilkan 6 JSONL, manifest, dan statistik yang byte-identik.
  - `validate.py --final`: 4.726 baris, 0 ditolak.
  - `check_no_light_text.py` bersih.
  - `git check-ignore` memastikan `data/splits/` diabaikan.
- **Handoff:** Darel perlu mencocokkan revisi tokenizer dengan revisi model di ML-01. Paket train/valid dan test diserahkan di DATA-04.
- **Commit:** `582260069ce426fe879544fd208817b742afb46b` (`feat(data): bentuk split bebas kebocoran (DATA-03)`) di branch `dianne/data-03-split`. Author dan committer: Dianne. Sudah di-push, [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4).
- **Langkah berikut:** tinjauan dan merge PR #4, lalu DATA-04.

### 2026-12-06 · DATA-02 · Commit atomik semua sumber (review akhir Darel di PR #3)

- **Status:** **Selesai**. PR #3 sudah ditinjau Darel dan di-merge ke `main` (`0629d73`).
- **Masukan:** review akhir Darel di PR #3. Perintah default `normalize.py` yang memproses dua sumber tidak atomik sebagai satu kesatuan. Jika NPC v2 lolos lalu LIGHT gagal, `npc_v2.jsonl` sudah terganti, tetapi statistik masih memuat checksum lama dan pesan CLI keliru.
- **Perbaikan:**
  - Modul `data/scripts/atomic.py` menyiapkan dan memvalidasi semua berkas sementara. Berkas lama baru diganti setelah semuanya lolos, dengan rollback dari `.bak` jika penggantian gagal di tengah.
  - `normalize.main` memakai modul itu, dan pesan CLI sesuai dengan kenyataan.
  - Rincian ada di [laporan](../../data/audit/DATA-02-normalisasi.md#temuan-3-atomik-untuk-semua-sumber-sekaligus-review-akhir-pr-3).
- **Hasil tes:**
  - Tes `MultiSourceAtomic` pada skrip lama: `FAILED (failures=4)`. Kasus "keduanya lolos" sudah lulus di kode lama dan dipertahankan sebagai tes regresi.
  - Sesudah perbaikan: `unittest` 52/52.
  - Dua kali run menghasilkan SHA `npc_v2.jsonl` `92005db8…`, `light.jsonl` `8c052c04…`, dan `DATA-02-stats.json` `d57ff6cc…` yang tidak berubah.
  - Validator menerima 20.982 baris dengan 0 ditolak. `check_no_light_text.py` bersih.
- **Commit:** `f5c4e8cce2407f6e3f988b36e98fa6b43be04fbc` (`fix(data): commit atomik semua keluaran normalize (DATA-02)`) di branch `dianne/data-03-split`. Author dan committer: Dianne. Sudah di-push, [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4).

### 2026-12-06 · DATA-02 · Revisi setelah review Darel di PR #3

- **Masukan:** review Darel di [PR #3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3) berisi dua temuan P2:
  1. `normalize.py` menulis JSONL sebelum validasi.
  2. `validate.py` meloloskan berkas kosong dan crash untuk tipe JSON yang salah.
- **Perbaikan:**
  - Penulisan atomik: berkas sementara divalidasi dulu, lalu `os.replace`. Jika gagal, keluaran lama dan `DATA-02-stats.json` tidak diubah.
  - Validator mengecek tipe semua field dan isi `messages`. Berkas kosong membuat exit 1.
  - Rincian ada di [laporan](../../data/audit/DATA-02-normalisasi.md#revisi-setelah-review-pr-3).
- **Hasil tes:**
  - Tes baru gagal pada skrip lama (`failures=6, errors=6`) dan lulus setelah perbaikan. Total `unittest` 46/46.
  - Validator menerima 20.982 baris dan menolak berkas kosong.
  - SHA-256 `npc_v2.jsonl`, `light.jsonl`, dan `DATA-02-stats.json` tidak berubah, dan dua kali run tetap identik.
  - `check_no_light_text.py` bersih.
- **Status:** tetap **Siap ditinjau**. Commit: `5046d80e6d05987b5fc35b27421d7441dc048584` (`fix(data): validasi atomik dan cek tipe validator (DATA-02)`). Author dan committer: Dianne. Sudah di-push, [PR #3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3).

### 2026-12-06 · DATA-02 · Normalisasi dialog dan validator

- Keputusan Darel (ketua) yang dipakai:
  1. NPC v2: pesan `user` pertama (persona) dipindah ke `system`. NPC boleh bicara duluan, sehingga urutannya `system → assistant (sapaan) → user → …`, tanpa pesan pembuka buatan.
  2. Nama karakter ber-merek atau ber-hak cipta (Bugs Bunny, Thor, dan lainnya) boleh dipakai dan tidak perlu disaring.
  3. LIGHT dicoba digabung. Jika ternyata tidak layak, proyek memakai NPC v2 saja. LIGHT diolah lokal saja (opsi b di DATA-01): keluaran di folder yang diabaikan Git, dan fixture memakai teks sintetis.
- Keputusan Dianne:
  - Percakapan NPC dengan pesan `user` kosong dipotong sebelum pesan kosong pertama (3 percakapan).
  - Dialog LIGHT bertag ParlAI dibuang utuh.
  - 430 dialog LIGHT yang hanya berisi `system` + `assistant` dipertahankan.
  - `system` LIGHT memakai format berlabel (`Character:` / `Setting:` / `Talking to:`).
  - Dari 6 pasangan dialog LIGHT dua perspektif, baris kedua (urutan bergeser) dibuang dengan alasan "urutan keliru, duplikat perspektif". ID-nya tercatat di laporan.
  - Percakapan disimpan utuh. Pemilihan token loss menjadi wewenang Darel, dan target evaluasi menjadi wewenang Yasser.
- Cek manual 10 dialog LIGHT (seed `20261206`): pemetaan indeks genap = `self_name` (`assistant`) dan ganjil = `partner_name` (`user`) konsisten di 10 dari 10 dialog.
- Hasil:
  - NPC v2: 1.689 masuk, 1.689 keluar (`split = unassigned`).
  - LIGHT: 20.075 masuk, 19.293 keluar (16.351 / 977 / 1.965). Yang dibuang 756 dialog dengan kurang dari 2 ucapan, 20 dialog bertag ParlAI, dan 6 duplikat perspektif.
- Hasil tes:
  - `unittest` 41/41 lulus.
  - Validator menerima 20.982/20.982 baris.
  - Dua kali menjalankan skrip menghasilkan SHA-256 keluaran yang identik.
  - Checksum data mentah cocok.
  - `check_no_light_text.py` bersih.
  - `git check-ignore` memastikan `data/processed/` diabaikan.
- Commit: `0b9cbfc5e22dd79e644f3dd96d13a715ae80d528` (`feat(data): normalisasi dialog dan validator (DATA-02)`) di branch `dianne/data-02-normalisasi`. Author dan committer: Dianne. Sudah di-push.
- PR: [#3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3) ke `main`, menunggu tinjauan.
- Langkah berikut: tinjauan dan merge PR #3, lalu DATA-03.

### 2026-12-06 · DATA-01 · Audit dua sumber data

- Keluaran: inventaris sumber dengan revisi HF terkunci, checksum, lisensi, akses, jumlah per split, dan skema, beserta kasus cacat dan verifikasi hipotesis DATA-02. Rinciannya ada di [laporan audit](../../data/audit/DATA-01-audit.md).
- Hasil tes:
  - `unittest` detektor: 17/17 lulus.
  - Checksum kelima berkas cocok dengan metadata HF.
  - Dua kali menjalankan skrip menghasilkan `source_inventory.json` identik byte demi byte (SHA-256 `f9255f60…d8cf`).
  - `git check-ignore` memastikan `data/raw/`, `data/samples/`, dan `data/.venv/` tidak masuk Git.
  - `check_no_light_text.py`: tidak ada teks asli LIGHT di berkas yang akan dikomit. Kontrol positif terdeteksi.
- Status mengikuti istilah resmi: **Siap ditinjau**, dengan penghambat izin LIGHT tercatat. Status yang sama dipakai di laporan audit.
- Jumlah awal:
  - NPC v2: 1.689 percakapan. Card menyebut 1.688 dan 35 generasi gagal, tetapi data menunjukkan 1.689 baris info terpakai tepat sekali dan 34 baris info tanpa percakapan.
  - LIGHT: 17.075 / 1.000 / 2.000, termasuk 703 / 22 / 31 dialog kosong.
- Catatan DATA-02:
  - Persona NPC terverifikasi ada di pesan `user` pertama (tidak ada role `system`).
  - LIGHT tidak berlabel pembicara. Dengan indeks mulai 0, heuristik menunjukkan indeks genap (0, 2, …) milik `self_name` dan indeks ganjil (1, 3, …) milik `partner_name`, tetapi ini perlu verifikasi manual.
  - Emote LIGHT muncul inline (`*…*`, `(…)`, `[…]`) dan ada sisa tag ParlAI.
- Catatan DATA-03:
  - Nama karakter NPC berulang sekitar 20× per karakter (101 nama unik), sehingga split perlu dikelompokkan per karakter.
  - Persona LIGHT tumpang tindih di antara split resmi.
- Commit: `8526335783904adf12fa5ed9430c3515420c4146` di branch `dianne/data-01-audit`, sudah di-push.
- PR: [#2](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/2) ke `main`, menunggu tinjauan.
- Pembaruan 2026-12-06: PR #2 ditinjau Darel dan di-merge ke `main` (`aa51ae6`). Penghambat izin LIGHT sudah diputuskan oleh Darel, sehingga status menjadi **Selesai**.
- Langkah berikut: tinjauan dan merge PR #2, keputusan tim soal sumber dan izin LIGHT, lalu DATA-02.

[Checklist Dianne](../tugas/dianne.md) · [Log AI Dianne](../log-ai/dianne.md)
