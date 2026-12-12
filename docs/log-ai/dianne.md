# Log AI Dianne · Data Engineer

Gunakan [format log dan aturan sanitasi](README.md) ketika AI menambah atau mengubah kode untuk tugas Dianne.

## 2026-12-12 · DATA-09 · Split v2, audit K1–K7, paket, dan kunci data-v2.0

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5 dan Sonnet 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Menyusun rencana lebih dulu (tanpa mengubah file) dan menjalankannya setelah disetujui Dianne.
  - Menulis penghitung token dengan chat template dan loss mask, split v2 dengan audit K1–K7, paket test v2, grafik dari JSON statistik, serta skrip kunci dan verifikasi.
  - Menemukan saat run asli satu tabrakan K4 antarsplit (train vs test) dan menambahkan penyelesaian dengan membuang sisi train, dengan batas pengaman 2% per sumber.
  - Menjalankan ulang semua keluaran dan memeriksa byte-identik, lalu membuat lock.
- File repo yang diubah:
  - `data/scripts/`: `token_mask.py`, `split_v2.py`, `test_pack_v2.py`, `grafik_data.py`, `check_no_dataset_text.py`, `verify_data_v2.py`, `lock_data_v2.py` (baru); `validate_v2.py` (mode `--card`).
  - `data/tests/`: `test_token_mask.py`, `test_split_v2.py`, `test_grafik.py`, `test_lock_verify_v2.py`.
  - `data/.gitignore`, `data/requirements-grafik.txt`, keluaran `data/audit/DATA-09-*` dan `data-v2.0.lock.json`.
  - Sembilan skrip data-v1.0 tidak diubah (dikunci blob SHA-1).
- Tes yang dijalankan: `unittest` 357/357; `verify_data_v2.py` semua lingkup `LULUS`; `verify_data.py` v1 `LULUS`; `test_pack_v2.py --check` `LULUS`; `check_no_dataset_text.py` dan `check_no_light_text.py` bersih.
- Commit kode terverifikasi di branch `dianne/data-09-kunci-v2`, author dan committer Dianne: `40b689d`, `f96fda9`, `6c6f8ca`, `0cc32a5`, `e4176a3`, `ff57b6f`.
- Status push: belum di-push.

### Prompt asli tersanitasi

Catatan: prompt pertama dicatat dalam bentuk ringkas karena teks aslinya sudah terpotong saat konteks diringkas.

```text
Siapkan DATA-09 sesuai checklist docs/tugas/dianne.md dan ARAHAN-DATA-V2
bagian 6-7, di branch baru dari main terbaru yang memuat merge DATA-08. Skrip
harus dapat direproduksi; data-v2.0 tidak boleh dinyatakan siap sebelum semua
bahan dan validasi lengkap; format paket sesuai kebutuhan Darel, Yasser, dan
Debby; hitungan token dan porsi wajib memakai chat template dan loss mask;
terapkan semua pelajaran review DATA-02 sampai DATA-08. Buat rencana dulu.
Jangan mengubah kode atau file, menjalankan generator, membuat commit, atau
melakukan push sebelum rencana diperiksa dan disetujui.
```

```text
DATA-08 sudah direvisi dan di-merge ke main. Raw DATA-08 dari Darel dan dev set
QA-05 sudah tersedia, sudah digunakan dalam proses DATA-08, dan hasil revisinya
sudah tercatat. Jangan memperlakukan kedua file tersebut sebagai bahan yang
belum tersedia atau akan diganti. Gunakan file dan hasil DATA-08 terbaru yang
sudah ada di repository. Untuk DATA-09, periksa juga status penyimpanan tim dan
checksum bahan yang diperlukan. Jika sudah tersedia, gunakan; jangan meminta
pengadaan ulang.
```

```text
Pilihan keputusan: identitas Dianne, DATA-09; K7 NPC/LIGHT "inti ketat, satu
kata = laporan"; test dipotong di giliran loss:true terakhir; hit K7 di
valid/test "laporkan, bukan penghambat". Rencana disetujui (commit boleh,
tanpa push).
```

## 2026-12-12 · DATA-08 · Perbaikan filter dari cek sampel Dianne

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Mengukur setiap poin cek sampel pada 560 kandidat raw dengan skrip analisis sementara di luar repo (read-only), lalu menyusun rencana. Keputusan Dianne: batas 5 dialog per aksi dengan menghapus aksinya, kandidat 7 tetap dibuang, dan sampel `action_review` lewat skrip sementara yang tidak di-commit.
  - Mengubah `synth_filter.py` dan menulis tes regresi, lalu menjalankan tes baru pada `synth_filter.py` lama (gagal) dan baru (lulus).
  - Menemukan saat run asli bahwa 5 penghapusan aksi mematahkan kalimat ("*Wipes the counter* and serves tea…"). Dialog seperti itu kini dibuang, dan tes regresinya ditambahkan.
  - Menjalankan `synth_filter --devset` dua kali (byte-identik) dan memeriksa `spec_sha256` serta hash gabungan `prompt_sha256`.
  - Menulis skrip sementara `data/scripts/sample_action_review.py` (tidak di-commit, sesuai keputusan Dianne) dan membuat `data/samples/DATA-05-action-review-sample.md` (diabaikan Git). `normalize_v2` tidak diubah.
  - Memperbarui laporan DATA-08, statistik, progres, dan log.
- File repo yang diubah:
  - `data/scripts/synth_filter.py`: `cap_repeated_actions` (batas 5 dialog per aksi, transform `action_repeat_removed`, buang bila kalimat patah atau giliran NPC < 8 kata), OOC hanya pengakuan diri (`OOC_PHRASES` dipersempit, `OOC_MADE` baru, `npc`/`qwen`/`chatgpt` di `OOC_SELF`), 8 stem kata kerja aturan di `HABIT_FILTERS`, `rule_not_kept` untuk aturan mana pun di kartu, `TURN_MIN_FOR` (minimum hanya NPC), `filter_sha256` mencakup aturan baru.
  - `data/tests/test_synth.py`: kelas `FilterSampleReviewDianne` (12 tes) dan `test_turn_length` disesuaikan.
  - `data/audit/DATA-08-kepatuhan.md` dan `DATA-08-stats.json`: angka sebelum/sesudah, alasan poin 4–6, dan tabel revisi.
  - Tidak di-commit: `data/scripts/sample_action_review.py` (skrip sementara).
- Tes yang dijalankan:
  - Tes baru pada `synth_filter.py` `23cc582`: `FAILED (failures=5, errors=4)` dari 12 tes; 3 tes penjaga keputusan (kandidat 7, tabrakan dev set) lulus pada kode lama dan baru.
  - `unittest` seluruh `data/tests`: 310 tes OK.
  - `synth_filter.py --devset evaluation/qa05_dev_cards.json` dua kali: ketiga keluaran byte-identik; terpilih 387 dialog, K7 keluaran 0/0/0; `validate_v2` 387/387.
  - `spec_sha256` `f55a897a…` dan hash gabungan prompt `991ca93a…` tidak berubah; `filter_sha256` `75c2dd83…` → `4f748ac6…`.
  - `verify_data.py`: `LULUS`. `check_no_light_text.py`: bersih.
  - `sample_action_review.py` dua kali: sampel byte-identik (8 dari 46, seed `20261212`).
- Commit kode terverifikasi di branch `dianne/data-05-08-revisi`, author dan committer Dianne:
  - `de6a4db269d35f7590c1c94999f5d61bb77b72e2` (`fix(data): filter kepatuhan dari cek sampel Dianne (DATA-08)`)
- Status push: belum di-push.

### Prompt asli tersanitasi

Prompt pemeriksaan kondisi repo di antara prompt kedua dan ketiga tidak dicatat karena hanya membaca (keputusan Dianne).

```text
Hasil cek sampel DATA-08: 15 yang lolos semuanya tepat. Perbaiki filter (tanpa
mengubah spec/prompt hash):
1. *wipes the counter* muncul di 6/15 sampel lolos; batasi aksi yang sama persis
   (usulkan batas dan cara seleksi yang tetap deterministik).
2. out_of_character membuang penolakan in-character yang mengulang pertanyaan
   pemain ("A language model? I am Wendel…", kandidat 17, 167, 363). Hanya
   pengakuan diri yang dihitung.
3. rule_not_kept membuang penolakan yang jelas (kandidat 350, 386); periksa stem
   kata kuncinya.
4. turn_length: batas minimal 8 kata hanya untuk giliran NPC; pertanyaan pemain
   yang pendek wajar (kandidat 237, 249, 437). Batas 120 tetap untuk semua.
   Catat alasannya di laporan.
5. Cek kandidat 7: apa aturannya, dan apakah menuang anggur memang pelanggaran.
6. Cek apakah daftar barang/tempat synth_spec bertabrakan dengan dev set QA-05.
7. Tampilkan juga 8 contoh acak dari 46 dialog valid/test action_review (hanya
   giliran yang ditandai, dipotong pendek) di data/samples untuk aku cek.
Tes regresi tiap poin. Tunjukkan jumlah per alasan sebelum dan sesudah, lalu
sampel baru. Buat rencana dulu.
```

```text
Rencana disetujui, termasuk batas 5 dialog per aksi dan kandidat 7 tetap
dibuang. Satu perubahan: poin 7 jangan dijadikan skrip yang di-commit; buat
sampel action_review dengan skrip sementara (tidak di-commit), hasilnya tetap di
data/samples. Jadi commit hanya fix DATA-08 dan docs. Lanjut.
```

```text
Lanjutkan implementasi dari kondisi repository saat ini.

Gunakan lokasi `data/scripts/sample_action_review.py` sesuai rencana awal. Skrip tersebut bersifat sementara dan TIDAK BOLEH masuk commit. Hasil sampel tetap disimpan di `data/samples/DATA-05-action-review-sample.md`.

Sebelum implementasi, pastikan kembali bahwa seluruh perubahan yang sudah ada tetap dipertahankan. Jangan mengulang pekerjaan yang sudah selesai.

Beberapa ketentuan tambahan:

1. Pastikan hasil akhir DATA-08 tetap memenuhi kriteria checklist Dianne, khususnya audit K7 terhadap `evaluation/cases.jsonl` dan dev set harus bernilai 0 pada data yang lolos filter.
2. Collision `a wax-sealed deed` dengan entity `wax` harus didokumentasikan dan dipertahankan sebagai kasus khusus dalam regression test.
3. Jangan mengubah pekerjaan DATA-05 atau `normalize_v2` karena revisi tersebut berada di luar scope DATA-08.
4. Pastikan semua perubahan kode dicatat di `docs/log-ai/dianne.md` sesuai aturan logging project. Gunakan prompt asli yang benar-benar menghasilkan perubahan kode, bukan prompt pemeriksaan awal.
5. Sebelum commit, periksa `git status`, `git diff`, dan `git diff --cached`. Pastikan skrip sementara action_review tidak ikut ter-stage maupun ter-commit.
6. Jangan melakukan push tanpa persetujuan saya.

Silakan lanjutkan implementasi dan pengujian sesuai urutan yang telah disepakati. Jika menemukan konflik dengan checklist, kontrak, atau aturan agen, berhenti dan laporkan terlebih dahulu.

Setelah seluruh pekerjaan selesai, tampilkan laporan perubahan, hasil pengujian, hash, statistik before/after, isi action_review sample, dan commit yang sudah terverifikasi.
```

## 2026-12-12 · DATA-05, DATA-06, DATA-08 · Revisi DATA-05 dari Darel dan tahap filter DATA-08

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Memeriksa SHA raw, dev set QA-05, dan menjalankan filter lama pada raw asli (read-only) untuk mengukur `k7_leak`.
  - Menghitung giliran yang melanggar batas aksi (732) dan mengaudit 1.723 bio unik NPC, lalu menyusun rencana; Dianne memilih: potong dialog, lepas bintang penekanan di semua tempat, K7 opsi B, dan validasi sapaan `light_d06` kecuali `loss_kept_heldout`.
  - Mengubah kode dan menulis tes regresi, lalu menjalankan tes baru pada kode lama (gagal) dan kode baru (lulus).
  - Menjalankan ulang `normalize_v2`, `select_light`, dan `synth_filter --devset` masing-masing dua kali (byte-identik).
  - Menemukan dan memperbaiki dua masalah saat run asli: 4 kalimat deskriptif NPC sempat lolos sebagai rules (ditambah syarat subjek di awal kalimat) dan nama di awal kalimat masih terhitung bila field digabung dengan spasi.
  - Memindai semua giliran NPC yang lolos untuk daftar periksa `rule_violated` dan membaca sampel; aturan tidak diubah.
  - Memperbarui laporan DATA-05, DATA-06, DATA-08, progres, dan log.
- File repo yang diubah:
  - `data/scripts/validate_v2.py`: `is_target`, `loss` opsional, `greeting_errors` (`--light-d06`, pengecualian `loss_kept_heldout`), tipe `template_variant` dan `prompt_sha256`.
  - `data/scripts/normalize_v2.py`: `EMPHASIS`, `merge_adjacent_actions`, potong `action_review`, rules NPC lewat `split_rules(..., at_start=True)`, `SUBORDINATE_START`.
  - `data/scripts/select_light.py`: `is_target`, validasi sapaan keluaran, NPC train hilang dicatat.
  - `data/scripts/synth_k7.py`: `load_dev_json`, `proper_nouns` tanpa awal kalimat, `head_nouns` berhenti sebelum kata kerja/sesudah jamak/tanpa kata sifat predikatif.
  - `data/scripts/synth_filter.py`: `is_target` dan SHA dev set di statistik.
  - `data/tests/test_validate_v2.py`, `test_normalize_v2.py`, `test_select_light.py`, `test_synth.py`: kelas `LossContractReviewDarel`, `ActionLimitReviewDarel`, `RulesReviewDarel`, `K7DevsetReviewDarel`, dan tes DATA-06 baru.
  - `data/audit/DATA-05-*`, `DATA-06-*`, `DATA-08-kepatuhan.md`, `DATA-08-stats.json`.
- Tes yang dijalankan:
  - Tes regresi pada kode lama: validator `FAILED (failures=4, errors=1)`, normalize_v2 `FAILED (failures=5, errors=1)`, select_light `FAILED (failures=3)`, K7 `FAILED (failures=3, errors=3)`.
  - `unittest`: 298 tes OK; tiap commit dites pada keadaannya sendiri (290, 293, 298).
  - Run ganda byte-identik untuk DATA-05, DATA-06, dan DATA-08.
  - `validate_v2.py`: 20.928/20.928, `--light-d06` 2.760/2.760, sintetis 342/342.
  - `verify_data.py`: `LULUS`. `check_no_light_text.py`: bersih.
  - `spec_sha256` `f55a897a…` dan hash gabungan prompt `991ca93a…` tidak berubah.
- Commit kode terverifikasi di branch `dianne/data-05-08-revisi`, author dan committer Dianne:
  - `dcab647ded3510e929958c07bfafc595aca0d9a9` (`fix(data): kontrak loss v2, batas aksi user/assistant, rules NPC, dan tipe metadata (DATA-05)`)
  - `5c7577c86545d15b518ee6f0420398ccdf6c6c83` (`fix(data): target is_target, validasi sapaan light_d06, dan jalankan ulang (DATA-06)`)
  - `47f4f5fcd433a1875a972d5cbc6fdcb8be7fce11` (`feat(data): K7 dev set QA-05 opsi B dan hasil tahap filter (DATA-08)`)

### Prompt asli tersanitasi

```text
Lanjut DATA-08 tahap filter, sekaligus revisi DATA-05 dari Darel (di bawah),
dalam satu branch dari main terbaru (pull dulu); commit dipisah per ID tugas.

Raw sudah di data/synth_raw/. Cek SHA-256:
DATA-08-raw.jsonl     e4686f2661855013ee1cc836c5d3bb5e442c2c699eceebbbf4605f0ee167c328
DATA-08-raw-run.json  b696539020bb56aec2f647fae288ca4219ff0d8c779ad76ad13d98fc5e742ca6
Dibuat dari commit e4cf245 di Colab T4 (git_commit null karena bukan clone; 16
baris pertama hasil resume dengan konfigurasi sama). Revisi apa pun tidak boleh
mengubah spec_sha256/prompt_sha256.

Urutan: revisi DATA-05 → jalankan ulang normalize_v2 dan select_light (DATA-06) →
filter DATA-08 → cek sampel, termasuk menyetel rule_violated. Jika dev set QA-05
sudah ada, pakai untuk K7 dan laporkan jumlah k7_leak (Darel menduga K7 terlalu
ketat).

Revisi DATA-05 dari Darel:
Selaraskan aturan loss. Sesuai kontrak v2, pesan assistant tanpa loss dihitung
sebagai true. Kalau diisi, nilainya harus boolean. Tolak loss pada role lain dan
dialog yang tidak punya target efektif. Khusus sapaan pembuka NPC sebelum pemain
bicara, wajib tulis loss: false; jangan biarkan default memasukkannya ke target
training. Pakai aturan yang sama untuk validasi, statistik target, dan handoff ke ML.
Audit Rules untuk semua bio NPC yang unik. Saat ini Rules selalu dikosongkan.
Masukkan hanya kebiasaan atau larangan yang dinyatakan eksplisit dan bisa
ditelusuri ke sumber. Kalau bio hanya mendeskripsikan kepribadian atau kejadian
masa lalu, biarkan Rules kosong. Tambahkan tes untuk kedua kondisi.
Terapkan batas aksi di giliran pemain dan NPC. Hasil normalisasi harus punya
maksimal satu *aksi* per giliran dan maksimal 15 kata per aksi, tanpa mengubah
ucapan. Kalau tidak bisa diringkas tanpa mengubah makna, tandai untuk ditinjau.
loss: false saja belum cukup karena aksinya masih tersimpan sebagai konteks.
Perketat tipe metadata. template_variant harus integer 1–3; tolak 2.0 dan
boolean. provenance.generation.prompt_sha256 harus 64 karakter heksadesimal,
bukan sekadar 64 karakter.

Buat rencana dulu. Untuk batas aksi dan audit rules NPC, tunjukkan jumlah yang
terdampak dan usul penanganannya sebelum menulis kode.
```

```text
Rencana disetujui. Keputusan: 1 cut, 2 hapus bintang penekanan di semua tempat,
3 opsi B. Satu tambahan: aturan sapaan pembuka loss:false juga divalidasi untuk
keluaran LIGHT DATA-06 (light_d06), kecuali baris loss_kept_heldout; catat
pengecualian itu di laporan. Lanjut.
```

## 2026-12-11 · DATA-08 · Revisi 2 atas review kedua Darel di PR #19

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Mengonfirmasi ketiga celah secara read-only.
  - Menyusun rencana, lalu Dianne memilih opsi A untuk K7 satu kata dan menyetujui rencana.
  - Menyimpan baseline (hash prompt, sidik jari `check()`, dan keluaran uji pipa) sebelum mengubah kode.
  - Memperbaiki kode, menulis tes regresi, lalu menjalankan tes baru pada salinan kode `6339791` (gagal) dan pada kode baru (lulus).
  - Membandingkan baseline dan memperbarui laporan, progres, dan log.
- File repo yang diubah:
  - `data/scripts/synth_spec.py`: `HABITS` kini teks saja, dan persona menyimpan `habits`.
  - `data/scripts/synth_filter.py`: `HABIT_FILTERS` (stem pindahan, isi sama), `filter_sha256`, `OOC_GAME`, dan frasa `non player character`.
  - `data/scripts/synth_k7.py`: `proper_nouns`, `head_nouns`, dan entitas satu kata kartu v2.
  - `data/tests/test_synth.py`: kelas `SpecHashReviewPr19Rev2` dan `K7SingleWordReviewPr19Rev2`, serta `test_character_in_game_variants`; assert `filter_sha256`.
  - `data/audit/DATA-08-kepatuhan.md`: hash baru, aturan K7 satu kata, pola OOC, Revisi 2, dan daftar periksa cek sampel `rule_violated`.
- Tes yang dijalankan:
  - Tes regresi pada kode `6339791`: `FAILED (failures=3, errors=2)`.
  - Setelah perbaikan, `unittest`: 277 tes OK.
  - Sidik jari `check()` dan hash prompt sama dengan baseline.
  - Uji pipa raw palsu dua kali: byte-identik.
  - Dry-run dua kali: byte-identik.
  - `verify_data.py`: `LULUS`.
  - `check_no_light_text.py`: bersih.
- Commit kode terverifikasi: `6a4d3a9fae9caebbfa2216de507a6042ff93cc03` (`fix(data): spec_sha256 tanpa stem filter, K7 satu kata, dan pola OOC karakter game (DATA-08)`) di branch `dianne/data-08-kepatuhan`. Author dan committer: Dianne. PR: [#19](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/19).

### Prompt asli tersanitasi

```text
Revisi atas review Darel berikut. Wajib sebelum run GPU: spec_sha256 hanya dari
teks kebiasaan/prompt, tanpa stem filter. Perbaiki juga K7 nama/barang satu kata
dan pola "character in a game". rule_violated jangan diubah sekarang; disetel
setelah raw asli datang lewat cek sampel. Tes regresi tiap poin. Salin review
utuh ke log AI. Buat rencana dulu.

Cek ulang pada 6339791: poin review sebelumnya sudah ditangani (K7 memakai 136/136 giliran, *opens the back door* dibuang, resume beda konfigurasi ditolak dan mati keras tidak menghapus baris, tiga contoh pengakuan AI tertangkap, category list ditolak tanpa crash).

Mohon dibereskan sebelum run GPU

Kata kunci filter ada di HABITS (synth_spec.py) dan ikut dihitung di spec_sha256. Menambah satu stem pelanggaran mengubah spec_sha256, padahal semua prompt_sha256 tetap sama. Akibatnya, penyetelan filter setelah generasi membuat synth_filter.py menolak seluruh raw dan GPU harus dijalankan ulang. Saran: hash cukup teks kebiasaannya, tanpa stem filter.
Sisa celah, tidak menghalangi generasi

K7 dev set: nama satu kata masih lolos. Kartu dengan World "The town of Quillmere." tidak menangkap kalimat yang menyebut Quillmere; barang satu kata (misalnya "sextant") juga lolos. Perlu diperbaiki sebelum K7 dijalankan dengan dev set QA-05.
rule_violated: *opens it quietly*, *swings the back door wide*, dan "Fine, I will open it for you" lolos. Sebaliknya, kalimat patuh "Here is a stool, wait by the front door until I open the shop." ikut dibuang. Sampel hasil tetap perlu dicek manual.
out_of_character: "I am a character in a game" masih lolos.
Belum ada run dengan model asli.
```

```text
Pilih A. Rencana disetujui, lanjut.
```

## 2026-12-11 · DATA-08 · Revisi 1 atas review Darel di PR #19

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Mengonfirmasi temuan review secara read-only: 20 dari 136 giliran, tiga frasa OOC lolos, dan `TypeError`. Membaca `generation_config.json` model @ `cdbee75f` dan menemukan `top_k 20`.
  - Menyusun rencana, yang disetujui Dianne.
  - Memperbaiki kode dan menulis tes regresi, lalu menjalankan tes baru pada salinan kode `c6648e2` (gagal) dan pada kode baru (lulus).
  - Memperbarui laporan, progres, dan log.
- File repo yang diubah:
  - `data/scripts/synth_k7.py`: giliran dari semua baris kasus, dan bigram kata isi Knowledge/World kartu v2.
  - `data/scripts/synth_filter.py`: `refuses`/`violates`, alasan `rule_violated`, regex `OOC_SELF`, dan cek `batch_size`/`seed` raw.
  - `data/scripts/synth_spec.py`: 24 kebiasaan larangan dengan stem pelanggaran, `violations` per persona, dan syarat prompt baru.
  - `data/scripts/synth_generate.py`: konfigurasi resume, `.tmp` + fsync + `os.replace`, `top_k 20`, dan `effective_generation`.
  - `data/scripts/validate_v2.py`: cek tipe `category`.
  - `data/tests/test_synth.py`: kelas `K7ReviewPr19`, `RulesReviewPr19`, `OocReviewPr19`, `GenerateReviewPr19`, dan `test_mixed_batch_raw_rejected`; fixture seed per batch.
  - `data/tests/test_validate_v2.py`: `category` berupa list/dict.
  - `data/audit/DATA-08-kepatuhan.md`: aturan baru dan riwayat revisi.
- Tes yang dijalankan:
  - Tes regresi pada kode `c6648e2`: `FAILED (failures=11, errors=2)`.
  - Setelah perbaikan, `unittest`: 270 tes OK.
  - Uji pipa raw palsu dua kali: byte-identik, `validate_v2` 400/400, dan K7 0.
  - Dry-run dua kali: byte-identik.
  - `verify_data.py`: `LULUS`.
  - `check_no_light_text.py`: bersih.
- Commit kode terverifikasi: `310cb255b016782a0f1f0f778565b90b9fb0d7ec` (`fix(data): K7 semua giliran, cek pelanggaran aturan, dan resume aman (DATA-08)`) di branch `dianne/data-08-kepatuhan`. Author dan committer: Dianne. PR: [#19](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/19).

### Prompt asli tersanitasi

```text
Revisi atas review Darel berikut. Tiap poin butuh tes regresi yang gagal di kode
lama. Buat rencana dulu.

Minta revisi sebelum merge dan sebelum run penuh 560 kandidat. Dicek pada c6648e2 (head ea688c8 hanya mengubah dokumen progres).

Perlu diperbaiki

K7 melewatkan 116 dari 136 giliran unik QA-01. load_cards membuang baris yang kartunya sama, padahal dialognya berbeda. Dedup kartunya saja, giliran dikumpulkan dari semua kasus.
Untuk dev set QA-05, ekstraksi kartu v2 juga belum membaca barang di Knowledge dan tempat di World. Uji dengan fixture barang/tempat unik yang disalin ke dialog.

Filter kepatuhan meloloskan pelanggaran eksplisit. rule_not_kept cukup menemukan kata kunci di salah satu jawaban NPC. Dialog uji: NPC bilang tidak pernah membuka pintu setelah matahari terbenam, lalu *opens the back door*. Hasilnya lolos. Jadikan kata kunci pemeriksaan awal saja, tambahkan pemeriksaan bahwa NPC benar-benar menolak atau menawarkan alternatif yang mematuhi aturan, termasuk tes untuk ucapan yang benar tapi aksinya melanggar.

--resume bisa mencampur konfigurasi dan menghapus hasil. (run)

Mulai dengan batch size 4, resume dengan 2: filter menerima raw campuran, manifest menyatakan 2. Simpan konfigurasi saat mulai dan tolak resume yang tidak cocok sebelum menulis ulang file parsial.
File parsial dibuka mode w dan baris lama tidak di-flush sebelum batch baru digenerasi. Setelah 16 baris tersimpan, resume yang mati keras di batch pertamanya menyisakan 0 baris. Flush dan fsync setelah menulis ulang, atau tulis ke .tmp lalu os.replace.
Filter keluar peran terlalu sempit. OOC_PHRASES tidak menangkap "I'm just an AI", "I am a computer program", atau "I am only an artificial intelligence". Tambahkan polanya beserta tes.

Kecil

validate_v2.py memunculkan TypeError, bukan menolak baris, bila generation.category berupa list. Cek tipe dulu.
Manifest run hanya mencatat PARAMS. Periksa apakah generation_config model menambahkan top_k atau repetition_penalty, lalu catat konfigurasi efektifnya (dari pembacaan kode, belum diuji dengan model).
Verifikasi: 56/56 tes fokus lulus; poin 1–4 dan TypeError muncul pada pemeriksaan tambahan. Belum ada run GPU. K7 final tetap harus diulang setelah dev set QA-05 tersedia.
```

```text
Setuju keduanya. Lanjut.
```

## 2026-12-11 · DATA-08 · Tahap skrip: generator, filter, render, dan K7

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Memperbarui `main` dan membuat branch `dianne/data-08-kepatuhan`.
  - Memeriksa secara read-only keberadaan dev set QA-05 (belum ada), format `cases.jsonl`, dan penyebut batas 15%.
  - Menyusun rencana, yang disetujui Dianne. Dianne lalu menambahkan perubahan pada daftar `out_of_character`.
  - Menulis skrip dan tes, menjalankan semua pemeriksaan, dan menulis laporan, progres, serta log.
- File repo yang diubah:
  - `data/scripts/synth_spec.py` (baru): daftar karangan, 560 persona kombinatorik, kategori 50/20/30, prompt generator, dan hash spec/prompt.
  - `data/scripts/synth_generate.py` (baru): generasi Qwen @ `cdbee75f…` dari cache lokal, batch ber-seed, `.partial` + `--resume`, `--dry-run`, dan manifest run.
  - `data/scripts/synth_filter.py` (baru): filter tujuh alasan, seleksi 50/20/30 dengan batas 2.288 giliran, render kartu v2, audit K7, cek 2.048 token, statistik, sampel, dan tulis atomik.
  - `data/scripts/synth_k7.py` (baru): entitas kartu QA-01 EN/ID dan dev set, kecocokan persis, serta Jaccard bigram semua pasangan.
  - `data/scripts/validate_v2.py`: sumber `synthetic` dan `provenance.generation`.
  - `data/tests/test_synth.py` (baru, 38 tes) dan `data/tests/test_validate_v2.py` (5 tes baru).
  - `data/audit/DATA-08-kepatuhan.md` (baru) dan `data/.gitignore` (`synth_raw/`).
- Tes yang dijalankan:
  - `unittest`: 255 tes OK.
  - Tes validator baru pada `validate_v2.py` lama: `FAILED (failures=2)`.
  - Dry-run dua kali: byte-identik.
  - Uji pipa raw palsu dua kali: byte-identik, `validate_v2` 400/400, dan K7 0.
  - `verify_data.py`: `LULUS`.
  - `check_no_light_text.py`: bersih.
- Commit kode terverifikasi: `c9cfabcdcde3fce5630e18cd42db7eb2e8710835` (`feat(data): skrip generator, filter, dan K7 data kepatuhan (DATA-08)`) di branch `dianne/data-08-kepatuhan`. Author dan committer: Dianne. Belum di-push.

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan DATA-08 sesuai checklist dan
ARAHAN-DATA-V2.md bagian 5. PR #17 dan #18 sudah di-merge: perbarui main lalu
buat branch dari main. Tahap ini: skrip dan prompt generator untuk dijalankan
Darel di PC GPU, filter otomatis, render ke kartu v2, dan audit K7. Cek apakah
dev set QA-05 sudah ada; kalau belum, K7 terhadap cases.jsonl dulu dan catat
dev set sebagai penghambat. Batas 15% dihitung sementara terhadap NPC train
ditambah LIGHT potongan k=829 dari DATA-06; hitungan final di DATA-09. Terapkan
pelajaran review sebelumnya. Buat rencana dulu.
```

```text
Satu perubahan pada rencana: daftar out_of_character di synth_filter.py jangan
pakai kata tunggal "assistant" atau "developer" (NPC bisa sah mengucapkannya
saat menolak in-character, misalnya "I am no assistant of yours"). Pakai frasa
pengakuan diri seperti "as an ai", "i am an ai", "language model",
"ai assistant", "virtual assistant", "chatbot", "openai", "qwen". Tambahkan tes
bahwa penolakan in-character yang memuat "assistant" tidak terbuang. Kalau sudah
terlanjur ditulis, perbaiki sebelum commit.
```

## 2026-12-11 · DATA-06 · Revisi 1 atas review Darel di PR #18

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Menghitung dampak secara read-only, lalu bertanya ke Dianne soal cakupan duplikat valid/test. Dianne memilih per split.
  - Menyusun rencana, yang disetujui Dianne.
  - Menulis tes regresi lebih dulu dan menjalankannya pada kode `ca39435`, di mana tes itu gagal.
  - Memperbaiki kode, menjalankan ulang skrip dan semua pemeriksaan, lalu memperbarui laporan, statistik, peringkat, progres, dan log.
- File repo yang diubah:
  - `data/scripts/select_light.py`: korpus duplikat per split dari anggota v1.0; kolom dan kunci token `*_est`; `token_estimate_note`.
  - `data/tests/test_select_light.py`: `test_duplicate_scope_is_per_split_members` (menggantikan `test_duplicate_with_non_member_row_counts`), `test_duplicate_within_train_still_marked`, dan assert kolom `*_est`.
  - `data/audit/DATA-06-seleksi-light.md`, `DATA-06-peringkat.csv`, `DATA-06-stats.json`: angka dan label baru.
- Tes yang dijalankan:
  - Tes regresi pada kode lama: `FAILED (failures=1)`.
  - Setelah perbaikan, `unittest`: 212 tes OK.
  - `select_light.py` dua kali: byte-identik.
  - `validate_v2.py`: 2.763 baris, 0 ditolak.
  - `verify_data.py`: `LULUS`.
  - `check_no_light_text.py`: bersih.
- Commit kode terverifikasi: `c9030bee6c04ef9a322cb76dafdc5c56b081abc5` (`fix(data): duplikat per split dan porsi token sebagai estimasi (DATA-06)`) di branch `dianne/data-06-seleksi-light`. Author dan committer: Dianne. Di-push ke PR: [#18](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/18).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Revisi DATA-06 atas review Darel di PR #18:
1. Duplikat untuk seleksi train dihitung dari anggota train saja, supaya
   valid/test tidak memengaruhi train. Tambah tes regresi untuk ini.
2. Tandai porsi token sebagai estimasi (tanpa chat template dan mask); hitungan
   final di DATA-09/ML-06.
Commit fix + docs, push ke PR #18. Buat rencana dulu.
```

```text
Jawaban pertanyaan rencana: duplikat valid/test per split, anggota v1.0.
Setuju, termasuk kolom *_est. Lanjut.
```

## 2026-12-11 · DATA-06 · Seleksi mutu LIGHT dan penanda target

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Menyusun rencana dan menghitung perkiraan read-only, yang hanya mencetak ID dan angka.
  - Menemukan 10 baris valid/test yang akan kehilangan semua target, lalu berhenti dan menanyakannya ke Dianne. Dianne memutuskan opening LIGHT, fallback, dan pool train.
  - Menulis skrip dan tes, menjalankan skrip pada data asli, dan memperbaiki dua bug yang ditemukan tes.
  - Fast-forward ke DATA-05 `b74db92` dan menjalankan ulang semua pemeriksaan.
  - Menulis laporan, progres, dan log.
- File repo yang diubah:
  - `data/scripts/select_light.py` (baru): penanda `loss` LIGHT, fallback valid/test, skor grounding, peringkat, porsi per potongan, dan penulisan atomik.
  - `data/tests/test_select_light.py` (baru): 15 tes dengan fixture sintetis.
  - `data/audit/DATA-06-seleksi-light.md`, `DATA-06-peringkat.csv`, `DATA-06-stats.json` (baru).
  - `data/.gitattributes`: `*.csv text eol=lf`.
- Tes yang dijalankan:
  - `unittest`: 211 tes OK.
  - `select_light.py` dua kali: exit 0, dan keluaran byte-identik.
  - `validate_v2.py`: 2.760 baris, 0 ditolak.
  - `verify_data.py`: `LULUS`.
  - `check_no_light_text.py`: bersih.
- Commit kode terverifikasi: `ca3943541e059996d35b993b03eab3219a9f46f8` (`feat(data): seleksi mutu LIGHT dan penanda target (DATA-06)`) di branch `dianne/data-06-seleksi-light`. Author dan committer: Dianne. Sudah di-push, PR: [#18](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/18) ke `main`. Judul dan deskripsinya disiapkan AI, lalu PR-nya dibuat oleh Dianne.

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan DATA-06 sesuai checklist dan
ARAHAN-DATA-V2.md bagian 2–3. PR #17 (DATA-05) belum di-merge, jadi buat branch
dari dianne/data-05-kartu-v2. Perhatikan catatan handoff DATA-05 soal giliran
pertama LIGHT. Keanggotaan valid/test v1.0 tidak boleh berubah; jika penanda
membuat baris valid/test tidak punya target loss:true, berhenti dan tanya aku.
Porsi LIGHT per potongan dihitung terhadap NPC train v1.0 (1.350 baris) karena
data DATA-08 belum ada; catat bahwa angka ini akan dihitung ulang di DATA-09.
Terapkan pelajaran review DATA-02–05 (tulis atomik, input buruk exit 1 tanpa
traceback, tes regresi, tanpa teks dataset di commit). Buat rencana dulu.
```

```text
Jawaban pertanyaan rencana: giliran pertama LIGHT diberi loss:false; fallback
target terakhir tetap true untuk valid/test; pool train LIGHT v1.0 (2.700).
DATA-05 sudah direvisi atas review Darel (9b09f90, 42c75bd). Rebase branch
DATA-06 ke dianne/data-05-kartu-v2 terbaru dan perbarui rencana dengan angka baru.
Rencana disetujui, satu perubahan: PR DATA-06 nanti langsung ke base main, bukan
PR bertumpuk ke dianne/data-05-kartu-v2. Silakan lanjut.
```

```text
DATA-05 sudah direvisi lagi (3abf173, 298743c, b74db92). Majukan branch
dianne/data-06-seleksi-light ke ujung terbaru dianne/data-05-kartu-v2 (cukup
fast-forward; berkas DATA-06 yang belum di-commit harus tetap aman). Jalankan
ulang select_light (2x byte-identik), semua tes, validate_v2, verify_data, dan
check_no_light_text. Perbarui angka di laporan dan sampel penanda. Jangan commit dulu.
```

```text
Angka dan sampel DATA-06 oke. Silakan buat dua commit (feat, lalu docs), lalu push
branch dan siapkan judul serta deskripsi PR dengan base main (bukan bertumpuk).
```

```text
PR sudah dibuat: https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/18
Catat di progres dan log AI dalam satu commit docs, lalu push.
```

## 2026-12-11 · DATA-05 · Revisi 3 atas review kedua Darel di PR #17

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Menyusun rencana, yang disetujui Dianne.
  - Memeriksa kurung berdiri sendiri di data v1 (baca saja) untuk merancang aturan ucapan vs aksi.
  - Menulis tes regresi lebih dulu dan menjalankannya pada kode `42c75bd`; dua tes gagal dengan `AssertionError`.
  - Memperbaiki kode sampai tes lulus.
  - Menjalankan ulang skrip dan semua pemeriksaan.
  - Melakukan cek awal atas sampel kurung, lalu memperbarui statistik, laporan, progres, dan log.
  - Menyiapkan teks pengganti deskripsi PR #17.
- File repo yang diubah:
  - `data/scripts/normalize_v2.py`:
    - `role_is_whole`: `npc_parts` melewati kalimat pertama hanya bila peran mencakup seluruh isinya.
    - `paren_is_action`: kurung ucapan tidak lagi diubah menjadi aksi.
    - Statistik `paren_standalone`, sampel kurung (`paren_sample`, diabaikan Git), dan `build` mengembalikan daftar kurung.
  - `data/tests/test_normalize_v2.py`:
    - kelas `ReviewPr17Kedua` (3 tes);
    - fixture peran Zorvak dibuat utuh;
    - Fixture menulis sampel kurung.
  - `data/audit/DATA-05-stats.json`, `DATA-05-normalisasi-v2.md`: angka baru, aturan Knowledge dan kurung, sampel, keterbatasan, dan SHA.
- Tes yang dijalankan:
  - `ReviewPr17Kedua` pada kode lama: `FAILED (failures=2)`. Tes narasi memang lulus di kode lama; tes itu menjaga agar perbaikan tidak berlebihan.
  - Setelah perbaikan, `unittest`: 196 tes OK.
  - `normalize_v2.py` dua kali: exit 0, dan keenam keluaran byte-identik.
  - `validate_v2.py`: 20.968 baris, 0 ditolak.
  - `verify_data.py`: `LULUS`.
  - `check_no_light_text.py`: bersih.
  - Pemindaian NPC: hanya awalan format `PERSONA_PREFIX`.
- Commit kode terverifikasi: `3abf173bcf0cc624b307fa9fbcaf6c6b6d18c756` (`fix(data): kalimat peran terpotong dan kurung ucapan (DATA-05)`) di branch `dianne/data-05-kartu-v2`. Author dan committer: Dianne. Sudah di-push, PR: [#17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17).

### Prompt asli tersanitasi

```text
Revisi kedua DATA-05 atas review Darel di PR #17 (head 42c75bd): dua poin dari
review pertama terlewat.
1b. npc_parts: jika peran berhasil diambil, seluruh kalimat pertama dilewati,
    padahal peran hanya bagian sebelum koma/anak kalimat (ROLE_CUT). Contoh
    "Mira is the smith of Oakvale, who guards the north gate." kehilangan fakta
    "guards the north gate". Lewati kalimat pertama hanya jika peran mencakup
    seluruh isinya; jika ada sisa, masukkan kalimat utuh ke Knowledge.
4.  _paren_standalone mengubah semua kurung di antara kalimat menjadi aksi,
    termasuk ucapan seperti "Meet me at dawn. (If you dare.)" (247 pesan: 73 NPC,
    174 LIGHT). Anggap kurung sebagai aksi hanya jika isinya bukan kalimat ucapan
    (misalnya tidak diakhiri .!? atau diawali kata kerja huruf kecil seperti
    sighs/laughs). Cek sampel kecil (kurung yang tetap vs yang diubah) di
    data/samples dan catat hasilnya di laporan.
Tes regresi untuk keduanya (gagal di kode lama, lulus setelah perbaikan).
Jalankan ulang normalize_v2 (2x byte-identik), validator, semua tes,
verify_data, check_no_light_text, lalu perbarui statistik, laporan, progres,
log AI. Siapkan teks pengganti deskripsi PR #17 jika ada yang berubah. Satu
commit fix + push, lalu satu commit docs + push. Buat rencana dulu.
```

## 2026-12-11 · DATA-05 · Revisi 2 atas review Darel di PR #17

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Menyusun rencana, yang disetujui Dianne.
  - Menulis dua tes regresi lebih dulu dan menjalankannya pada kode `c331b50`; keduanya gagal dengan `AssertionError`.
  - Memperbaiki kode sampai tes lulus.
  - Menjalankan ulang skrip dan semua pemeriksaan, cek tambahan bahwa setiap kartu ≤ 180 kata di ketiga varian, lalu memperbarui statistik, laporan, progres, dan log.
  - Menyiapkan teks pengganti bagian Handoff di deskripsi PR #17.
- File repo yang diubah:
  - `data/scripts/normalize_v2.py`:
    - `npc_parts` melewati kalimat pertama biografi hanya bila peran diambil darinya.
    - `fit_card(parts)` meringkas sekali sampai muat di ketiga varian (`card_words_max`), tidak lagi per varian terpilih.
  - `data/tests/test_normalize_v2.py`: kelas `ReviewPr17` (2 tes regresi) dan penyesuaian pemanggilan `fit_card`.
  - `data/audit/DATA-05-stats.json`, `DATA-05-normalisasi-v2.md`: angka baru, aturan Knowledge dan peringkasan, serta handoff QA-05 (`parse_card` + varian 1; `validate_v2.py` tidak untuk baris QA mentah).
- Tes yang dijalankan:
  - `ReviewPr17` pada kode lama: `FAILED (failures=2)`.
  - Setelah perbaikan, `unittest`: 193 tes OK.
  - `normalize_v2.py` dua kali: exit 0, dan kelima keluaran byte-identik.
  - `validate_v2.py`: 20.967 baris, 0 ditolak.
  - `verify_data.py`: `LULUS`.
  - `check_no_light_text.py`: bersih.
  - Cek ketiga varian: 1 kartu NPC di atas 180 kata (kartu yang sudah diketahui), 0 di LIGHT.
- Commit kode terverifikasi: `9b09f90e32761ea96e66db9345aeabf97578067d` (`fix(data): knowledge kalimat pertama dan ringkasan seragam tiga varian (DATA-05)`) di branch `dianne/data-05-kartu-v2`. Author dan committer: Dianne. Sudah di-push, PR: [#17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Revisi DATA-05 atas review Darel di PR #17
(c331b50), di branch dianne/data-05-kartu-v2.
1. normalize_v2.py ~205–220: kalimat pertama biografi NPC selalu dilewati untuk
   Knowledge walau peran gagal diambil. Contoh: biografi satu kalimat "Her
   silver key opens the bell tower" kehilangan fakta. Lewati kalimat itu hanya
   jika isinya memang dipakai sebagai peran di kartu.
2. fit_card ~126–155 meringkas per panjang varian terpilih, sehingga isi tiga
   varian bisa berbeda (fakta hilang di varian 2 tapi ada di 1 dan 3). Ringkas
   isi sekali dengan batas yang muat di ketiga varian, baru render.
3. Perjelas handoff QA-05 di laporan dan deskripsi PR: untuk kasus inferensi,
   Yasser memvalidasi kartu dengan card_v2.parse_card dan memastikan varian 1;
   jangan jalankan validate_v2.py pada baris QA mentah (system+user saja).
Tambah tes regresi untuk kasus 1 dan 2 (gagal di kode lama, lulus setelah
perbaikan; termasuk cek isi ketiga varian sama). Jalankan ulang normalize_v2
(2x byte-identik), validator, semua tes, verify_data, check_no_light_text, dan
perbarui statistik, laporan, progres, log AI. Satu commit fix, lalu push ke
branch yang sama dan satu commit docs. Buat rencana dulu.
```

```text
Lanjut sesuai rencana.
```

## 2026-12-11 · DATA-05 · Revisi rules setelah cek sampel

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Mengosongkan rules NPC v2 dan menambahkan pengecualian klaim hasil pada rules LIGHT.
  - Menyesuaikan tes, menjalankan ulang skrip dan semua pemeriksaan, lalu memperbarui laporan, progres, dan log.
  - Melakukan cek awal atas sampel rules kedua.
- File repo yang diubah:
  - `data/scripts/normalize_v2.py`: `npc_parts` tidak lagi mengekstrak rules; `NOT_VERB` ditambah `win`/`succeed`/`prevail`; fungsi `name_tokens` yang tidak terpakai dihapus.
  - `data/tests/test_normalize_v2.py`: tes kartu NPC tanpa rules dan kasus klaim hasil. Satu fixture placeholder diganti karena sama dengan giliran pemain NPC v2 (pemindaian shingle).
  - `docs/log-ai/dianne.md`: entri DATA-05 sebelumnya mengutip ucapan LIGHT 4 kata (temuan `check_no_light_text.py`); kutipan diganti deskripsi.
  - `data/audit/DATA-05-stats.json`, `DATA-05-normalisasi-v2.md`: angka dan bagian rules diperbarui.
- Tes yang dijalankan:
  - `unittest`: 191 tes OK.
  - `normalize_v2.py` dua kali: exit 0, dan kelima keluaran byte-identik.
  - `validate_v2.py`: 20.967 baris, 0 ditolak.
  - `verify_data.py`: `LULUS`.
  - `check_no_light_text.py`: bersih.
- Commit kode terverifikasi: `d874a46a2b10d218b148a8fb864437f559f1ccaf` (`fix(data): kosongkan rules NPC v2 dan kecualikan klaim hasil (DATA-05)`) di branch `dianne/data-05-kartu-v2`. Author dan committer: Dianne. Sudah di-push, PR: [#17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17).

### Prompt asli tersanitasi

```text
Hasil cek 15 contoh rules:
- LIGHT: 6 dari 7 tepat, pertahankan. (light:test:01106 "[DISANITASI: kutipan
  teks LIGHT 5 kata]" adalah klaim hasil, bukan perilaku; kalau mudah, kecualikan kalimat
  tentang hasil/kemenangan, kalau tidak, biarkan.)
- NPC: 8 contoh semuanya kalimat deskripsi panjang (pola "Though/While/Despite
  ..."), bukan aturan eksplisit. Untuk NPC v2, kosongkan rules dan biarkan
  kalimat itu tetap di persona (arahan: kosongkan bila tidak ada aturan eksplisit).
Jalankan ulang normalize_v2 (2x, byte-identik), validator, tes, dan
check_no_light_text. Perbarui statistik, laporan, progres, dan log AI. Belum
di-push, jadi buat commit baru di branch yang sama. Jangan push dulu.
```

## 2026-12-11 · DATA-05 · Kartu persona kanonik, validator v2, dan normalisasi v2

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code), model Claude Opus 5.5
- Tindakan AI yang benar-benar dilakukan:
  - Membaca aturan repo, arahan data v2, RETRAIN-V2, dan skrip v1, lalu menyusun rencana. Rencana disetujui Dianne dengan empat tambahan.
  - Membuat branch dari `origin/main`.
  - Mengukur data lokal untuk merancang aturan: pola aksi, kandidat rules, nama LIGHT, dan isi bracket.
  - Menulis skrip dan tes, lalu menjalankannya pada fixture dan data asli.
  - Memperketat aturan rules dua kali setelah cek sampel.
  - Memperbaiki empat temuan verifikasi: pembulatan rasio cocok dekat, placeholder `[player name]` yang diubah menjadi aksi, `*[…]*` yang menjadi `**…**`, dan fixture yang memuat kalimat dataset.
  - Menulis laporan, progres, dan log ini.
- File repo yang diubah:
  - `data/scripts/card_v2.py` (baru): render dan parse kartu v2 dalam 3 varian, pemilihan varian dari hash, dan kartu contoh fiktif.
  - `data/scripts/validate_v2.py` (baru): skema v2 (`language`, `loss`, kartu, `template_variant`, `card_source`) dan CLI dengan exit 1 tanpa traceback untuk berkas kosong, rusak, atau hilang.
  - `data/scripts/normalize_v2.py` (baru): pemetaan `Generated_info`, ekstraksi peran/rules/knowledge, peringkasan ekstraktif, aksi `*…*`, `loss` per alasan, cek 2.048 token, statistik, dan tulis atomik memakai `atomic.py`.
  - `data/tests/test_card_v2.py`, `test_validate_v2.py`, `test_normalize_v2.py` (baru): 41 tes dengan fixture sintetis.
  - `data/.gitignore`: tambah `processed_v2/`.
  - `data/audit/DATA-05-normalisasi-v2.md`, `DATA-05-stats.json`, dan `DATA-05-kartu-contoh.json` (baru).
- Tes yang dijalankan:
  - `data/.venv/Scripts/python -I -m unittest discover -s data/tests`: 191 tes OK. Satu tes v2 sempat gagal karena bug pembulatan rasio dan lulus setelah diperbaiki.
  - `normalize_v2.py` dua kali: exit 0, dan kelima keluaran byte-identik.
  - Run pertama pada data asli exit 1 (`light: 15 baris tanpa giliran loss:true`) tanpa mengubah berkas. Perilaku ini lalu diubah menjadi membuang baris tersebut dengan pengaman untuk anggota valid/test v1.0.
  - `validate_v2.py`: 20.967 baris, 0 ditolak.
  - `verify_data.py`: `LULUS`, lingkup all.
  - `check_no_light_text.py`: bersih. Satu temuan (pertanyaan pendek 4 kata di fixture yang sama persis dengan ucapan LIGHT) sudah diganti.
  - Pemindaian shingle NPC ad-hoc: hanya awalan format `Enter roleplay mode. You are`.
- Commit kode terverifikasi: `cd59375767246bf0822a9abd61931566fbbc6f40` (`feat(data): kartu persona kanonik, validator v2, dan normalisasi v2 (DATA-05)`) di branch `dianne/data-05-kartu-v2`. Author dan committer: Dianne. Sudah di-push, PR: [#17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan DATA-05 sesuai checklist dan
ARAHAN-DATA-V2.md. Buat branch dari main terbaru (bukan dari
dianne/data-04-tutup). data-v1.0 dan skrip v1 jangan diubah; buat skrip v2
sebagai berkas baru. Terapkan pelajaran review DATA-02–04 (tulis atomik, input
buruk exit 1 tanpa traceback, tes regresi). Buat rencana dulu.
```

```text
Rencana disetujui dengan tambahan:
1. Branch dianne/data-04-tutup tidak akan di-PR/merge, abaikan saja.
2. Rules: hanya kalimat kebiasaan/larangan yang jelas (bukan fakta masa lalu
   seperti "never knew his father"); kasus ragu tetap di persona. Catat jumlah
   baris yang punya rules dan tampilkan 15 contoh acak di laporan untuk dicek.
3. Laporkan di statistik: kata per giliran target loss:true (p10, median, p90)
   per sumber, jumlah per varian, dan jumlah loss:false per alasan
   (termasuk action_nonconforming).
4. Catatan handoff di laporan: DATA-06 harus menangani baris LIGHT yang hanya
   berisi sapaan bila giliran pertama LIGHT diberi loss:false (validator
   menolak baris tanpa target), dan DATA-09 merender test dengan varian 1 tetap.
Perbarui rencana, lalu lanjutkan.
```

## 2026-12-06 · DATA-01 · Skrip audit dua sumber data

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Membaca aturan repo dan metadata HF.
  - Mengunduh kedua sumber pada revisi terkunci ke `data/raw/` (diabaikan Git).
  - Menulis skrip audit, tes, dan laporan, lalu menjalankan tes dan skrip.
  - Memeriksa lisensi LIGHT dari parl.ai dan repo ParlAI/LIGHT.
- File repo yang diubah:
  - `data/.gitignore`: mengabaikan `raw/`, `samples/`, `.venv/`, dan parquet/arrow.
  - `data/requirements-audit.txt`: pin `huggingface_hub==2.6.0` dan `pyarrow==26.0.1`.
  - `data/scripts/audit_sources.py`: unduh per revisi, verifikasi checksum (SHA-256 LFS atau SHA-1 blob Git), detektor cacat, uji hipotesis persona/pembicara/emote, sampel ber-seed, dan inventaris JSON.
  - `data/tests/test_audit.py`: tes unit dengan fixture sintetis (16 tes pada versi pertama).
  - `data/audit/source_inventory.json`, `data/audit/DATA-01-audit.md`: keluaran dan laporan.
- Tes yang dijalankan:
  - `data/.venv/Scripts/python -I -m unittest discover -s data/tests -v`: 16 tes OK.
  - `data/.venv/Scripts/python -I data/scripts/audit_sources.py`: dijalankan dua kali, exit 0, `checksum: COCOK`, dan inventaris identik byte demi byte.
  - Percobaan pertama gagal (`AttributeError` pada kunci histogram integer), lalu diperbaiki di `strip_private`.
  - `git check-ignore` lulus untuk data mentah, sampel, dan venv.
- Revisi sebelum commit, atas permintaan kedua:
  - `audit_sources.py`: tambah `npc_name` dan `map_to_info` untuk memetakan percakapan NPC ke `Generated_info` (hasilnya 1.689 cocok satu-satu dan 34 baris info tanpa percakapan), serta dokumentasi indeks mulai 0.
  - `test_audit.py`: fixture emote diganti teks sintetis, karena versi pertama memuat satu ucapan asli LIGHT dan satu potongannya. Ditambah tes `map_to_info`.
  - `check_no_light_text.py` (baru): pemeriksa teks LIGHT memakai shingle 6 kata dan kecocokan persis, dengan kontrol positif.
  - Tes setelah revisi: `unittest` 17 tes OK. Audit dua kali menghasilkan exit 0, `checksum: COCOK`, dan inventaris identik. `check_no_light_text.py` tidak menemukan teks LIGHT.
- Commit kode terverifikasi: `8526335783904adf12fa5ed9430c3515420c4146` (`feat(data): audit dua sumber data (DATA-01)`) di branch `dianne/data-01-audit`. Author dan committer: Dianne. Sudah di-push. PR: [#2](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/2).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan DATA-01 saja (Audit dua sumber data)
sesuai docs/tugas/dianne.md. Baca AGENTS.md, docs/KONTRAK.md, dan bagian
dataset di docs/RANCANGAN.md dulu, lalu cocokkan identitas dan lingkupku.

Sumber:
- https://huggingface.co/datasets/chimbiwide/NPC-Dialogue_v2
- https://huggingface.co/datasets/dap-exp/light_dialog

Yang diminta:
1. Inventaris sumber: URL, revisi (commit hash HF), checksum berkas,
   lisensi dan izin berbagi, jumlah awal per split, skema kolom, batas akses.
2. Ambil contoh kecil dari tiap sumber untuk memetakan kolom dan mencatat
   kasus cacat (pesan kosong, dialog 0-1 ucapan, duplikat, role aneh).
3. Catatan awal untuk DATA-02: di NPC v2 persona tampaknya ada di pesan user
   pertama ("Enter roleplay mode. You are ..."), dan dialog LIGHT tidak
   punya label pembicara serta mungkin berisi aksi/emote. Verifikasi dari data,
   jangan berasumsi.

Alasan: format kedua sumber berbeda dan lisensi LIGHT mirror tidak tercantum,
jadi aku perlu bukti struktur dan izin sebelum normalisasi. Jika izin
distribusi LIGHT belum jelas, catat sebagai penghambat.

Jalur tulis: hanya data/** serta docs/progres/dianne.md dan docs/log-ai/dianne.md.
Data mentah jangan di-commit (pastikan .gitignore menanganinya).

Cara kerja: sebelum mulai, sebutkan tes yang akan membuktikan hasil.
Buat rencana dulu dan tunggu persetujuanku. Setelah itu kerjakan, jalankan,
tunjukkan hasilnya, lalu perbarui progres (dan log AI jika ada kode
yang ditambah/diubah) sesuai aturan repo.
```

```text
Jangan commit dulu. Sebelum commit DATA-01, perbaiki ini:
1. Laporan menyebut Generated_info.jsonl 1.723 baris "karena 35 generasi gagal",
   padahal 1.723 − 35 = 1.688, sedangkan percakapan = 1.689. Verifikasi dari data
   berapa selisih sebenarnya dan alasannya, lalu perbaiki kalimatnya.
2. Di bagian heuristik pembicara LIGHT, tulis eksplisit indeks mulai dari 0 atau 1,
   dan contoh posisi mana yang milik self_name dan partner_name.
3. Samakan status DATA-01 di laporan dan progres memakai istilah resmi dari
   docs/progres/README.md.
4. Di bagian Reproduksi, tambahkan catatan jalur Mac/Linux/Colab
   (data/.venv/bin/python) selain Windows.
5. Pastikan tidak ada teks asli LIGHT (kutipan dialog/persona) di berkas yang
   akan di-commit; tunjukkan cara kamu mengeceknya.
Setelah itu jalankan ulang tes dan audit, tunjukkan hasilnya, lalu tunggu
persetujuanku sebelum commit.
```

## 2026-12-06 · DATA-02 · Normalisasi dialog dan validator

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Membaca aturan repo, rancangan, dan audit DATA-01.
  - Membuat branch `dianne/data-02-normalisasi` dari `main` (`aa51ae6`).
  - Memeriksa 3 percakapan NPC dengan pesan kosong.
  - Menampilkan 10 dialog LIGHT di sesi lokal untuk cek manual pembicara.
  - Memeriksa 6 pasangan dialog dua perspektif.
  - Menulis validator, normalisasi, tes, dan laporan, lalu menjalankan semuanya.
- File repo yang diubah:
  - `data/scripts/validate.py` (baru): validator skema JSONL dan CLI.
  - `data/scripts/normalize.py` (baru): normalisasi NPC v2 dan LIGHT dengan checksum mentah, `provenance`, statistik emote, dan deteksi pasangan dua perspektif.
  - `data/tests/test_validate.py`, `data/tests/test_normalize.py`, `data/tests/fixtures/valid_rows.jsonl` (baru): tes dengan fixture sintetis.
  - `data/.gitignore`: mengabaikan `processed/`.
  - `data/audit/DATA-02-stats.json`, `data/audit/DATA-02-normalisasi.md` (baru): statistik tanpa teks data dan laporan.
  - `data/audit/DATA-01-audit.md`: status DATA-01 diubah menjadi Selesai, dan penghambat LIGHT ditandai sudah diputuskan.
- Tes yang dijalankan:
  - `data/.venv/Scripts/python -I -m unittest discover -s data/tests`: 41 tes OK. Run sebelumnya: 34 tes saat tahap NPC, 39 tes setelah LIGHT ditambahkan, dan 40 tes setelah deteksi pasangan dua perspektif.
  - `normalize.py`: dijalankan dua kali, exit 0, SHA-256 keluaran identik, dan checksum mentah cocok.
  - `validate.py`: 20.982 baris diperiksa, 0 ditolak.
  - `check_no_light_text.py`: semua berkas yang akan dikomit bersih, kontrol positif terdeteksi.
  - `git check-ignore data/processed/` lulus.
  - Template `system` LIGHT diganti ke format berlabel atas permintaan keempat, lalu semua pemeriksaan di atas dijalankan ulang.
  - Atas permintaan kelima, baris kedua dari 6 pasangan dua perspektif dibuang (`rotated_perspective_duplicate`), lalu semua pemeriksaan dijalankan ulang.
- Commit kode terverifikasi: `0b9cbfc5e22dd79e644f3dd96d13a715ae80d528` (`feat(data): normalisasi dialog dan validator (DATA-02)`) di branch `dianne/data-02-normalisasi`. Author dan committer: Dianne. Sudah di-push. PR: [#3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan DATA-02 saja (Normalisasi dialog dan buat
validator) sesuai docs/tugas/dianne.md. Baca AGENTS.md, docs/KONTRAK.md, bagian
data di docs/RANCANGAN.md, dan data/audit/DATA-01-audit.md dulu.
Status PR #2 (DATA-01): sudah di-merge ke main. Siapkan branch sesuai aturan repo.

Keputusan Darel (ketua) yang perlu dicatat di progres:
1. NPC v2: pesan user pertama (persona) dipindah ke system. NPC boleh bicara
   duluan, jadi urutannya system → assistant (sapaan) → user → ... Tanpa pesan
   pembuka buatan.
2. Nama karakter ber-merek/ber-hak cipta (Bugs Bunny, Thor, dll.) boleh dipakai,
   tidak perlu disaring.

Yang diminta:
- Skrip normalisasi kedua sumber ke JSONL dengan field example_id, source,
  conversation_id, split, messages (role system/user/assistant). ID harus stabil
  dan asal tiap baris dicatat (sumber, revisi, indeks baris asli).
- NPC v2: tetapkan perlakuan 4 pesan user kosong (3 percakapan) dan catat alasannya.
- LIGHT: buang dialog kosong; pilih satu karakter target sebagai assistant;
  susun system dari self_persona, setting, dan nama lawan bicara; pastikan pesan
  terakhir assistant; usulkan aturan aksi/emote (*...*, (...), [...], tag
  _partner_*/_self_*). Sebelum menetapkan urutan pembicara, tampilkan ke aku
  10 contoh dialog LIGHT dengan dugaan pembicara per ucapan supaya aku cek
  manual dulu.
- Tetapkan isi field split sebelum DATA-03 (misalnya split resmi untuk LIGHT,
  "unassigned" untuk NPC) dan jelaskan.
- Validator + tes: menerima contoh valid dari kedua sumber, menolak role salah,
  ID duplikat, pesan kosong, atau baris tanpa target assistant.
- Laporan data/audit/DATA-02-normalisasi.md: jumlah sebelum/sesudah per sumber,
  yang dibuang beserta alasannya, aturan emote, dan keputusan di atas.

Jalur tulis: data/** serta docs/progres/dianne.md dan docs/log-ai/dianne.md.
Hasil JSONL (data olahan) ditulis ke folder yang diabaikan Git; yang di-commit
hanya skrip, tes, laporan, dan fixture sintetis.

Cara kerja: sebutkan tes yang akan membuktikan hasil, buat rencana dulu dan tunggu
persetujuanku. Kerjakan NPC v2 dulu, lalu LIGHT setelah aku cek 10 contoh tadi.
Jalankan, tunjukkan hasil/statistiknya, dan jangan commit sebelum aku setujui.
```

```text
1. Izin LIGHT: Darel (ketua) sudah memutuskan LIGHT dicoba digabung; kalau
   ternyata tidak layak, kita pakai NPC v2 saja. Jadi olah LIGHT hanya lokal
   (opsi b): keluaran di folder yang diabaikan Git, fixture sintetis. Catat ini
   sebagai keputusan ketiga Darel di progres.
2. Pesan user kosong: setuju, dipotong sebelum pesan kosong pertama.
3. Rencana disetujui, dengan dua catatan:
   a. Simpan percakapan utuh di messages. Jangan menetapkan bahwa hanya
      assistant terakhir yang menjadi target. Token assistant mana yang dihitung
      loss saat training ditentukan Darel. "Satu target per unit" di rancangan
      berlaku untuk test/evaluasi. Tulis ini di laporan sebagai catatan serah
      terima untuk Darel dan Yasser.
   b. Di laporan, jelaskan perbedaan format system NPC v2 ("Enter roleplay
      mode. You are ...") dan LIGHT ("You are ..."), serta field tambahan
      provenance, supaya Darel, Yasser, dan Debby tahu.
Pastikan folder .claude/ tidak ikut di-commit. Silakan mulai dari NPC v2.
```

```text
1. Pemetaan benar. Aku sudah cek ke-10 contoh: genap = self_name (assistant),
   ganjil = partner_name (user) konsisten di semuanya (misalnya "[DISANITASI: kutipan
   LIGHT]" di indeks ganjil, "[DISANITASI: kutipan LIGHT]" di indeks ganjil).
   Catat hasil cek manual ini di laporan.
2. Tag ParlAI: tetap buang dialog utuh sesuai usulan awal.
Silakan kerjakan normalisasi LIGHT. Setelah selesai, tunjukkan statistiknya dan
1 contoh baris JSONL hasil dari masing-masing sumber (boleh dipotong) supaya aku
bisa cek formatnya.
```

```text
Format sudah sesuai. Keputusanku:
1. 430 dialog tanpa user: pertahankan (opsi a), catat di laporan sebagai catatan
   untuk Darel dan DATA-03.
2. Jangan pakai "You are {self_name}." Ganti template system LIGHT memakai label
   supaya tidak perlu menebak artikel:
   "Character: {self_name}.\n{self_persona}\nSetting: {name}. {description}\n
   Talking to: {partner_name}."
   Jalankan ulang tes, validator, dan determinisme setelah perubahan ini.
3. Di laporan, catat juga 6 dialog yang sama dari dua perspektif (5 train,
   1 valid) dan bagaimana keduanya muncul setelah normalisasi, supaya DATA-03
   menempatkannya di split yang sama.
Setelah itu tulis data/audit/DATA-02-normalisasi.md, perbarui progres dan log AI,
lalu tunjukkan diff dan daftar berkas yang akan di-commit. Jangan commit dulu.
```

```text
1. Pasangan dua perspektif: buang baris kedua (yang urutannya bergeser) dari 6
   pasangan itu sekarang di DATA-02, dengan alasan "urutan keliru, duplikat
   perspektif". Catat ID-nya di laporan dan perbarui jumlah keluaran, tes,
   validator, dan determinisme.
2. DATA-01 sudah di-merge dan ditinjau Darel, dan keputusan LIGHT sudah ada.
   Ubah statusnya ke istilah resmi untuk selesai dari docs/progres/README.md,
   dan tandai penghambat LIGHT sudah diputuskan (keputusan Darel).
3. Email Git benar, itu emailku.
Setelah itu tunjukkan ringkasan perubahannya, lalu silakan commit sesuai rencana
(feat lalu docs). Jangan push dulu.
```

## 2026-12-06 · DATA-02 · Revisi setelah review Darel di PR #3

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Menyusun rencana dalam plan mode dan menunggu persetujuan.
  - Menulis tes reproduksi lebih dulu dan menjalankannya pada skrip lama.
  - Memperbaiki `normalize.py` dan `validate.py`.
  - Menjalankan ulang semua pemeriksaan.
  - Memperbarui laporan, progres, dan log.
- File repo yang diubah:
  - `data/scripts/normalize.py`:
    - `write_jsonl_atomic` menulis ke berkas sementara, memvalidasi isi di disk, lalu `os.replace`. Hasil 0 baris dianggap gagal.
    - `finish` dipakai bersama oleh `run_npc` dan `run_light`.
    - `main()` tidak menulis `DATA-02-stats.json` saat gagal, dan menulisnya secara atomik saat berhasil.
  - `data/scripts/validate.py`: cek tipe untuk semua field (`provenance_ok`, `message_ok`) dan exit 1 untuk berkas kosong.
  - `data/tests/test_validate.py`: kelas `WrongTypes` (2 tes, 14 varian tipe salah).
  - `data/tests/test_normalize.py`: kelas `AtomicWrite` (3 tes).
  - `data/audit/DATA-02-normalisasi.md`: bagian "Revisi setelah review PR #3".
- Tes yang dijalankan:
  - Tes final pada skrip sebelum perbaikan (lewat `git stash` pada kedua skrip): 46 tes, `FAILED (failures=6, errors=6)`. Error berupa `TypeError: unhashable type` dan `write_jsonl_atomic` yang belum ada.
  - Setelah perbaikan, `unittest` 46 tes OK. Run pertama sempat 1 error karena tes sendiri mengisi berkas statistik dengan teks non-JSON. Tes itu diperbaiki memakai JSON valid.
  - `normalize.py` dijalankan dua kali: exit 0, SHA-256 `npc_v2.jsonl`, `light.jsonl`, dan `DATA-02-stats.json` sama dengan sebelum revisi, dan `git diff` statistik kosong.
  - `validate.py`: keluaran 20.982 baris dengan 0 ditolak (exit 0), dan berkas kosong menghasilkan exit 1.
  - `check_no_light_text.py`: bersih.
- Commit kode terverifikasi: `5046d80e6d05987b5fc35b27421d7441dc048584` (`fix(data): validasi atomik dan cek tipe validator (DATA-02)`) di branch `dianne/data-02-normalisasi`. Author dan committer: Dianne. Sudah di-push, [PR #3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan revisi DATA-02 berdasarkan review Darel di
PR #3, di branch dianne/data-02-normalisasi (jangan buat branch baru).

Review Darel:
1. [P2] normalize.py menulis JSONL sebelum validasi, sehingga file lama tertimpa
   hasil invalid meski perintah keluar dengan kode 1. Validasi dulu, lalu ganti
   file hasil secara atomik (tulis ke file sementara, validasi, baru replace)
   hanya kalau lolos.
2. [P2] validate.py meloloskan file 0 baris, dan crash (TypeError) untuk tipe JSON
   yang salah, misalnya source: [], split: {}, role: []. Tambahkan pengecekan tipe
   untuk semua field dan isi messages, supaya input salah dilaporkan sebagai baris
   ditolak, bukan crash. File kosong harus gagal.

Tambahkan tes yang mereproduksi kedua masalah itu: gagal sebelum diperbaiki,
lulus sesudahnya. Jalankan ulang semua tes, validator, determinisme, dan
check_no_light_text.py. Pastikan SHA-256 keluaran tidak berubah (hanya perilaku
error yang diperbaiki).

Catat revisi ini di laporan DATA-02, progres, dan log AI (sebutkan review Darel
di PR #3). Buat rencana dulu dan tunggu persetujuanku. Jangan push sebelum aku
setujui.
```

## 2026-12-06 · DATA-02 · Commit atomik semua sumber (review akhir Darel di PR #3)

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Menyusun rencana dalam plan mode dan menunggu persetujuan.
  - Memperbarui `main` lokal dan membuat branch `dianne/data-03-split`.
  - Menulis tes reproduksi lebih dulu dan menjalankannya pada skrip lama.
  - Memperbaiki `normalize.py` dan menambah `atomic.py`.
  - Menjalankan ulang semua pemeriksaan.
  - Memperbarui laporan, progres, dan log.
- File repo yang diubah:
  - `data/scripts/atomic.py` (baru):
    - `stage_jsonl` menulis `.tmp`, membaca ulang, dan memvalidasi. Hasil kosong dianggap gagal. Fungsi ini juga menerima `extra_check` opsional.
    - `stage_text`, `dump_json`, `discard`.
    - `commit_all` mengganti semua berkas dengan backup `.bak`, dan melakukan rollback jika ada yang gagal.
  - `data/scripts/normalize.py`:
    - `run_npc`/`run_light` mengembalikan `(stats, records)` tanpa menulis.
    - `main` men-stage semua JSONL dan statistik, lalu baru menjalankan `commit_all` setelah semua lolos.
    - Pesan CLI menyebut sumber yang gagal dan menyatakan "tidak ada berkas yang diubah". Exception menghasilkan exit 1 dengan pesan.
    - `write_jsonl_atomic` dan `finish` dihapus.
  - `data/tests/test_normalize.py`:
    - Kelas `MultiSourceAtomic` (5 tes) dengan fixture mentah sintetis, termasuk parquet LIGHT sintetis di tempdir.
    - `AtomicWrite` disesuaikan dengan `atomic.stage_jsonl`/`commit_all`, dan ditambah tes `extra_check`.
  - `data/audit/DATA-02-normalisasi.md`: status Selesai dan bagian "Temuan 3".
- Tes yang dijalankan:
  - `MultiSourceAtomic` pada skrip lama (tes ditulis sebelum perbaikan): `Ran 20 tests … FAILED (failures=4)`. Kasus yang gagal: `test_npc_ok_light_fails`, `test_npc_fails_light_ok`, `test_raw_checksum_fails_for_one_source`, dan `test_replace_failure_rolls_back`. `test_both_ok_stats_match_files` sudah lulus di kode lama.
  - Sesudah perbaikan, `python -I -m unittest discover -s data/tests`: `Ran 52 tests … OK`.
  - `normalize.py` dua kali: exit 0. SHA-256 `light.jsonl` `8c052c04…28d0`, `npc_v2.jsonl` `92005db8…ad7e`, dan `DATA-02-stats.json` `d57ff6cc…7f2c` sama pada kedua run dan sama dengan sebelum perbaikan. Blob Git statistik sama dengan `HEAD`.
  - `validate.py` pada keluaran: 20.982 baris, 0 ditolak, exit 0.
  - `check_no_light_text.py` pada berkas yang diubah: bersih, dan kontrol positif terdeteksi.
- Commit kode terverifikasi: `f5c4e8cce2407f6e3f988b36e98fa6b43be04fbc` (`fix(data): commit atomik semua keluaran normalize (DATA-02)`) di branch `dianne/data-03-split`. Author dan committer: Dianne. Sudah di-push, [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan DATA-03 (Bersihkan kebocoran dan bentuk
split) sesuai docs/tugas/dianne.md, ditambah satu perbaikan DATA-02 yang diminta
Darel.

Baca AGENTS.md, docs/KONTRAK.md, docs/log-ai/README.md, bagian data di
docs/RANCANGAN.md, docs/tugas/darel.md, docs/tugas/yasser.md,
data/audit/DATA-01-audit.md, dan data/audit/DATA-02-normalisasi.md.
Jika kebutuhan Darel atau Yasser memengaruhi cara split dibuat, sebutkan di rencana.

Sebelum mulai, cek git status, branch aktif, dan isi folder data/.
PR #3 (DATA-02) sudah di-merge ke main. Perbarui main lokal, lalu buat branch
DATA-03 dari main sesuai aturan repo.

BAGIAN A · Perbaikan DATA-02 (diminta Darel di review akhir PR #3, dikerjakan
di branch DATA-03 sebagai commit terpisah dengan ID DATA-02):
- Masalah: perintah default normalize.py yang memproses dua sumber sekaligus tidak
  atomik sebagai satu kesatuan. Jika NPC v2 lolos lalu LIGHT gagal, npc_v2.jsonl
  sudah terganti, tapi DATA-02-stats.json masih memuat checksum lama, dan pesan
  CLI salah (sekitar baris 274–296).
- Perbaikan: siapkan dan validasi semua keluaran sementara (JSONL tiap sumber +
  statistik). Ganti file lama hanya setelah semuanya lolos. Jika satu gagal,
  tidak ada file yang berubah. Pesan CLI harus sesuai kenyataan.
- Tes (gagal di kode sekarang, lulus setelah perbaikan): NPC lolos/LIGHT gagal,
  NPC gagal/LIGHT lolos, keduanya lolos. Cek juga jalur lain yang bisa membuat
  hasil dan statistik tidak cocok. SHA-256 keluaran yang sah tidak boleh berubah.
- Catat di laporan DATA-02 (revisi setelah review PR #3). Di progres, ubah status
  DATA-02 menjadi selesai (istilah resmi) dan catat perbaikan ini.

BAGIAN B · DATA-03
[bagian B dicatat lengkap di entri DATA-03]

Cara kerja: kerjakan Bagian A dulu, tunjukkan hasilnya, baru Bagian B. Sebutkan
tes yang akan membuktikan hasil, buat rencana dulu dan tunggu persetujuanku.
Jalankan, tunjukkan hasil dan statistiknya, dan jangan commit sebelum aku setujui.
```

## 2026-12-06 · DATA-03 · Split bebas kebocoran

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Analisis kelayakan baca-saja di plan mode, yang menemukan perspektif ganda LIGHT dan nama NPC yang terpotong.
  - Menyusun rencana, menanyakan penanganan +1 baris NPC, dan menunggu persetujuan.
  - Memasang `tokenizers` di `data/.venv` dan mengambil revisi Qwen dari HF.
  - Menulis skrip, tes, dan laporan, lalu menjalankan split dua kali dan semua pemeriksaan.
  - Setelah run pertama, prioritas setting juga diterapkan ke valid, karena overlap setting valid–test (28) ternyata mudah dihindari.
  - Atas permintaan lanjutan, tiga hal ditambahkan:
    - Hitungan token pasti per percakapan dengan chat template Qwen (`render_chat`) dan jumlah percakapan di atas 2.048 token.
    - Klasifikasi 46 pasangan dialog mirip lainnya (`other_dialog_pairs`).
    - Catatan proporsi token untuk Darel di serah terima.
  - Kecocokan `render_chat` diverifikasi dengan template Jinja asli. Jinja2 dipasang sementara di `data/.venv` lalu dicopot, dan tidak masuk requirements.
- File repo yang diubah:
  - `data/scripts/split.py` (baru):
    - Verifikasi input (SHA DATA-02, validator, tipe, dan format `system`).
    - Fitur persona, dialog, dan ucapan, serta kriteria K1–K6.
    - Kelompok karakter NPC dengan subset-sum, dan seleksi LIGHT di dalam split resmi dengan dedup serta pemblokiran.
    - Audit ulang atas keluaran final.
    - Token Qwen pada `QWEN_REVISION` yang dikunci.
    - Manifest dan statistik ditulis semua atau tidak sama sekali melalui `atomic.py`.
  - `data/scripts/validate.py`: `expected_split`, `final_split_errors`, dan opsi `--final`. Skema tidak berubah.
  - `data/tests/test_split.py` (baru): 24 tes dengan fixture sintetis.
  - `data/.gitignore`: `splits/`.
  - `data/requirements-audit.txt`: `tokenizers==0.23.3`.
  - `data/audit/DATA-03-split.md`, `DATA-03-manifest.json`, `DATA-03-stats.json`: laporan dan keluaran tanpa teks data.
  - `data/audit/DATA-02-normalisasi.md`: catatan silang tentang 9.318 pasangan perspektif ganda.
- Tes yang dijalankan:
  - `python -I -m unittest discover -s data/tests`: `Ran 76 tests … OK`. Sebelum tambahan lanjutan hasilnya 75 tes OK.
  - `split.py` dua kali: exit 0, dan SHA-256 6 JSONL, manifest `efd9e127…`, serta statistik `d64196ff…` identik (`diff` kosong). Keenam JSONL sama dengan run sebelum tambahan, yang menghasilkan manifest `162bd8b0…`.
  - Verifikasi `render_chat` terhadap `chat_template` Jinja di `tokenizer_config.json` (revisi `cdbee75f…`): 4.726 baris, 0 berbeda.
  - Token: 0 percakapan melebihi 2.048 token di setiap sumber dan split, dengan maksimum 1.700.
  - `validate.py --final data/splits/*.jsonl`: 4.726 baris, 0 ditolak, exit 0.
  - `check_no_light_text.py` pada `data/audit/*`, `data/scripts/*.py`, dan `data/tests/*`: bersih, dan kontrol positif terdeteksi.
  - `git check-ignore data/splits/npc_v2_train.jsonl`: diabaikan oleh `data/.gitignore`.
- Commit kode terverifikasi: `582260069ce426fe879544fd208817b742afb46b` (`feat(data): bentuk split bebas kebocoran (DATA-03)`) di branch `dianne/data-03-split`. Author dan committer: Dianne. Sudah di-push, [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4).

### Prompt asli tersanitasi

Prompt pertama sama dengan entri DATA-02 di atas. Bagian B yang di sana diganti penanda dicatat di bawah ini, diikuti jawaban dan prompt lanjutan.

```text
BAGIAN B · DATA-03
Catatan review Darel di PR #3:
- Membuang enam pasangan LIGHT di DATA-02 belum membuktikan split bebas
  kebocoran. Cek lagi persona berulang dan dialog mirip antarsplit sebelum
  mengunci data.
- 430 baris LIGHT yang hanya berisi system → assistant (pembuka NPC): jangan
  dibuang dan jangan tambahkan pesan pemain palsu. Tandai supaya bisa dipisahkan
  dari evaluasi yang mengharuskan pemain sudah bicara.

Pelajaran dari review DATA-02 yang harus diterapkan sejak awal:
- Semua keluaran (JSONL split tiap sumber, manifest, statistik) disiapkan dan
  divalidasi sebagai file sementara, lalu file lama diganti hanya setelah SEMUA
  lolos (semua atau tidak sama sekali). Buat tes untuk kasus satu bagian gagal.
- Input kosong, salah tipe, atau tidak lengkap harus gagal dengan pesan jelas dan
  exit 1, bukan crash. Buat tes untuk kasus-kasus ini.

Batasan skema (validate.py):
- Setiap baris wajib berisi tepat 6 field (example_id, source, conversation_id,
  split, messages, provenance), dan provenance tepat 6 key. Jangan menambah field
  atau key baru. Simpan penanda tambahan (misalnya baris pembuka NPC) di manifest
  berdasarkan example_id. Jika menurutmu skema memang harus diubah, berhenti dan
  tanya aku dulu, karena skema dipakai Darel dan Yasser.
- Nilai split final: train / valid / test. Setelah DATA-03 tidak boleh ada baris
  "unassigned", dan setiap file split hanya berisi baris split-nya sendiri.
  Tambahkan pengecekan dan tes untuk ini. Validasi semua file split bersamaan
  supaya example_id yang sama di dua split terdeteksi.

Yang diminta:
- Input: data/processed/ dari DATA-02. Verifikasi SHA-256-nya cocok dengan
  DATA-02 (npc_v2.jsonl 92005db8…, light.jsonl 8c052c04…) sebelum membagi.
  Jika tidak cocok, buat ulang dengan normalize.py lalu cek lagi.
- NPC v2: kelompokkan per nama karakter yang dinormalisasi (perbaiki nama terpotong
  seperti "Rocky (K"), lalu bagi per kelompok supaya satu karakter hanya ada di
  satu split. Target 1.350/169/169. Kelebihan dari kelompok yang dipilih untuk
  test/valid dibuang, tidak boleh dipindah ke train.
- LIGHT: jaga batas split resmi, jadi split final sama dengan split asalnya
  (nyatakan ini di manifest). Pilih sampel di dalam batas itu supaya teks persona
  yang sama atau mirip tidak muncul di lebih dari satu split. Overlap setting
  cukup diukur dan dilaporkan (bukan syarat mutlak), kecuali mudah dihindari
  tanpa mengorbankan target. Target 2.700/169/169.
- Periksa duplikat dan dialog mirip (duplikat dekat), di dalam satu sumber maupun
  lintas sumber, termasuk persona mirip. Catat metode, kriteria, dan ambangnya.
- Seed tercatat. Menjalankan ulang dengan input dan seed yang sama harus
  menghasilkan split yang byte-identik.
- Manifest: SHA-256 input dan output, angka aktual per sumber dan split, seed,
  daftar ID per split, daftar ID baris pembuka NPC, kriteria overlap yang dicek,
  dan alasan setiap deviasi dari target.
- Jika memungkinkan, hitung token assistant per sumber dan split dengan tokenizer
  Qwen/Qwen3-4B-Instruct-2507 pada revisi yang dikunci, untuk bahan anggaran token
  Darel. Jika tidak memungkinkan, jelaskan alasannya dan laporkan ukuran pengganti.
- Audit overlap: buktikan tidak ada overlap untuk kriteria yang dicatat.
- Laporan data/audit/DATA-03-split.md.

Jika target tidak bisa tercapai tepat, jelaskan deviasinya dan berhenti untuk
konfirmasiku sebelum melanjutkan.

Jalur tulis: data/** serta docs/progres/dianne.md dan docs/log-ai/dianne.md.
File split JSONL ditulis ke folder yang diabaikan Git. Yang di-commit hanya skrip,
tes, manifest/statistik tanpa teks data, dan laporan. Pastikan
check_no_light_text.py bersih.

Commit: satu commit fix untuk Bagian A (ID DATA-02), satu commit feat untuk
Bagian B (ID DATA-03). Setelah aku setujui: push, buat PR, lalu satu commit docs
yang mencatat hash dan tautan PR sekaligus, sesuai docs/log-ai/README.md.
```

```text
[Jawaban pilihan atas pertanyaan NPC +1] Buang 1, train 1.350
```

```text
Rencana disetujui dengan dua tambahan:
1. Laporan DATA-02 masih menyebut 6 duplikat perspektif. Tambahkan catatan di
   DATA-02-normalisasi.md (bagian revisi) bahwa DATA-03 menemukan 9.104 pasangan
   perspektif ganda di dalam split dan menanganinya dengan dedup, supaya kedua
   laporan konsisten.
2. Kunci revisi tokenizer Qwen: setelah diambil pertama kali, tulis SHA revisinya
   sebagai konstanta di skrip dan catat di manifest/stats, supaya angka token
   tetap sama saat dijalankan ulang. Catat juga bahwa Darel perlu mencocokkannya
   dengan revisi model di ML-01.
Perbarui rencananya, lalu lanjutkan.
```

```text
Bagian A oke. Silakan buat commit A, lalu lanjut ke Bagian B sesuai rencana.
Pastikan DATA-02-stats.json yang hanya beda akhir baris tidak ikut di-commit.
```

```text
Laporan DATA-03 sudah bagus. Sebelum commit B, tambahkan:
1. Hitung pasti jumlah percakapan yang total tokennya (semua pesan + template chat
   Qwen) melebihi 2.048 token, per sumber dan split, karena rancangan training
   memakai max sequence 2.048. Tulis hasilnya eksplisit di laporan.
2. Di bagian "Serah terima", tulis jelas untuk Darel bahwa NPC menyumbang sekitar
   73% token assistant train walau barisnya 33%, dan bahwa anggaran/proporsi token
   adalah keputusan training (ML-02), bukan diubah di DATA-03.
3. Laporan menyebut 9.318 pasangan dialog mirip di LIGHT dan 9.364 di kedua sumber.
   Jelaskan 46 pasangan sisanya (di NPC v2?): di mana, kenapa mirip, dan bagaimana
   ditangani (misalnya berada di kelompok karakter yang sama).
Jalankan ulang pemeriksaan yang terdampak, tunjukkan hasilnya, lalu tunggu
persetujuanku sebelum commit B.
```

## 2026-12-06 · DATA-03 · Audit akhir K4/K5 lengkap (review Darel di PR #4)

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Mengukur audit lengkap pada split final secara baca-saja.
  - Menyusun rencana dan menunggu persetujuan.
  - Menulis tes regresi lebih dulu dan menjalankannya pada audit lama.
  - Mengimplementasikan audit lengkap, menjalankan ulang semua pemeriksaan, dan memperbarui laporan, progres, dan log.
- File repo yang diubah:
  - `data/scripts/split.py`:
    - `exhaustive_pairs` (baru) menghitung Jaccard semua shingle dengan batas rasio ukuran yang eksak.
    - `audit` memakainya untuk K4/K5, termasuk pasangan di dalam split dan daftar ID pasangan di dalam split.
    - `CRITERIA` diperbarui: `candidate_search` hanya untuk seleksi, `final_audit` baru, dan `K5_dialog_near` diperjelas.
  - `data/tests/test_split.py`: kelas `ExhaustiveAudit` (4 tes, fixture sintetis).
  - `data/audit/DATA-03-manifest.json`: hanya teks kriteria yang berubah.
  - `data/audit/DATA-03-stats.json`: hanya bagian `audit` yang berubah.
  - `data/audit/DATA-03-split.md`: kriteria, dua tahap pengecekan, hasil audit lengkap, dan koreksi klaim "0 di dalam split".
- Tes yang dijalankan:
  - `ExhaustiveAudit` pada audit lama (tes ditulis sebelum perbaikan): `Ran 27 tests … FAILED (failures=3)`, `AssertionError: 0 != 1` untuk pasangan dialog, persona, dan di dalam split.
  - Setelah perbaikan: `python -I -m unittest discover -s data/tests` menghasilkan `Ran 80 tests … OK`.
  - `split.py` dua kali: exit 0, dan SHA-256 6 JSONL, manifest `ff7450f2…`, serta statistik `c3f895fc…` identik. Keenam JSONL sama dengan run sebelum revisi.
  - Audit lengkap: 0 pasangan K4/K5 antarsplit, dan 1 pasangan K5 di dalam valid (`light:valid:00044` ↔ `00045`, Jaccard 0,507). Pada pasangan itu, pencarian cepat melewatkan 1 dari 37 shingle bersama, sehingga Jaccard terhitung 0,486.
  - `validate.py --final data/splits/*.jsonl`: 4.726 baris, 0 ditolak.
  - `check_no_light_text.py`: bersih.
- Commit kode terverifikasi: `f7039908b369008ba15460bfb4c75fd50c024ee7` (`fix(data): audit K4/K5 lengkap tanpa melewati shingle (DATA-03)`) di branch `dianne/data-03-split`. Author dan committer: Dianne. Sudah di-push, [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Revisi DATA-03 berdasarkan review Darel di PR #4,
di branch dianne/data-03-split (jangan buat branch baru).

Review Darel: satu revisi wajib, yaitu audit kemiripan persona dan dialog
antarsplit (K4–K5). Indeks terbalik yang melewati shingle yang muncul di lebih
dari 50 dokumen bisa melewatkan pasangan mirip yang shingle-nya sebagian besar
umum. Darel menemukan pasangan dengan Jaccard 0,67 yang lolos.

Yang diminta:
1. Audit final K4 dan K5 menghitung Jaccard dari SEMUA shingle (tanpa ada yang
   dilewati) untuk setiap pasangan baris yang berada di split berbeda, termasuk
   lintas sumber. Pencarian cepat boleh tetap dipakai saat memilih sampel, tapi
   tidak boleh menjadi satu-satunya pengecekan akhir.
2. Tes regresi: buat pasangan sintetis dengan Jaccard sekitar 0,67 yang shingle-
   nya sebagian besar umum (muncul di banyak dokumen), sehingga lolos dari indeks
   lama. Audit baru harus menandainya jika berada di split berbeda. Tes ini harus
   gagal di kode sekarang dan lulus setelah perbaikan.
3. Jalankan ulang audit pada split final. Jika ada benturan, perbaiki split
   (tetap deterministik dan tetap memenuhi target), lalu perbarui manifest,
   checksum, statistik, dan laporan. Jika tidak ada, jangan ubah split; cukup
   catat hasil audit baru.
4. Laporkan juga (tanpa wajib mengubah) apakah audit lengkap menemukan pasangan
   mirip di dalam split yang sama yang terlewat oleh dedup.
5. Perbaikan penulisan file (atomic.py, normalize.py) jangan diubah.

Perbarui bagian kriteria dan bukti di DATA-03-split.md (jelaskan bahwa audit
akhir kini lengkap), progres, dan log AI (sebutkan review Darel di PR #4).
Jalankan semua tes, split.py dua kali (determinisme), validate.py --final, dan
check_no_light_text.py.

Commit: satu commit fix (ID DATA-03). Setelah aku setujui: push, lalu satu commit
docs yang mencatat hash-nya. Buat rencana dulu dan tunggu persetujuanku. Jangan
push sebelum aku setujui.
```

```text
Rencana disetujui, dengan catatan:
1. Jangan ubah split. Pasangan light:valid:00044 ↔ 00045 cukup dilaporkan,
   sesuai instruksi Darel (split hanya diubah jika ada benturan antarsplit).
2. Laporan DATA-03 sebelumnya menulis K5 "0 di dalam split". Koreksi semua
   tempat yang menyatakan itu (laporan, statistik, manifest jika ada) supaya
   sesuai hasil audit lengkap: 1 pasangan di dalam valid, dilaporkan, tidak
   diubah. Jelaskan juga bahwa dedup di dalam split memakai pencarian cepat,
   sedangkan audit akhir lengkap.
3. Jalan pintas rasio ukuran boleh dipakai, dan catat alasannya di kriteria.
Silakan jalankan.
```

## 2026-12-06 · DATA-04 · Kunci data-v1.0 dan serahkan dua paket

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Membaca aturan repo, kontrak, rancangan, tugas ML-02/QA-02/QA-03, dan laporan DATA-01 sampai DATA-03.
  - Memperbarui `main` lokal ke `fbfd17d` dan membuat branch `dianne/data-04-kunci`.
  - Mengukur secara baca-saja bahwa substring ketat akan menolak `light:test:00655`, lalu menyusun rencana dan menunggu persetujuan beserta keputusan aturan kebocoran.
  - Menulis skrip dan tes, membangun paket test, membuat lock, dan menguji reproduksi dari folder kosong sementara di luar repo.
- File repo yang diubah:
  - `data/.gitattributes` (baru): `*.json`, `*.jsonl`, `*.md` → `text eol=lf`. Berkas tracked di-checkout ulang ke LF tanpa perubahan isi.
  - `data/.gitignore`: tambah `packages/`.
  - `data/scripts/test_pack.py` (baru): membangun dan memvalidasi paket test `test-pack/1` secara atomik, dengan aturan kebocoran (sama persis, atau ≥ 4 kata sebagai substring).
  - `data/scripts/lock_data.py` (baru): membuat `data-v1.0.lock.json` dengan pemeriksaan silang, lalu memverifikasi ulang sebelum commit atomik.
  - `data/scripts/verify_data.py` (baru): verifikasi SHA-256, jumlah, dan blob skrip terhadap lock, dengan `--scope darel|yasser|all`.
  - `data/tests/test_test_pack.py` (35 tes) dan `data/tests/test_lock_verify.py` (21 tes), keduanya memakai fixture sintetis.
  - `data/audit/data-v1.0.lock.json` dan `data/audit/DATA-04-serah-terima.md`: lock dan dokumen serah terima.
- Tes yang dijalankan:
  - `python -I -m unittest discover -s data/tests`: `Ran 136 tests … OK`.
  - Percobaan pertama `test_lock_verify.py` gagal 2 tes karena desain tes: baris kosong yang ditambahkan ditolak lebih dulu sebagai JSON rusak. Tes diganti dengan perubahan 1 byte dan ditambah tes JSON rusak tersendiri.
  - `test_pack.py` dua kali: SHA `3647ea50…` identik. `test_pack.py --check`: `LULUS`, 338 unit, 0 bocor. Dengan substring ketat, temuannya tepat `light:test:00655`.
  - `lock_data.py`: exit 0, lock `cb292ec9…`. `verify_data.py` exit 0 untuk darel (21), yasser (19), dan all (31). Blob skrip di lock sama dengan `git hash-object`.
  - Reproduksi dari folder kosong (Windows, Python 3.13.9, raw diunduh ulang): pipeline exit 0, `verify_data` 31/31, `validate --final` 4.726/0, berkas audit byte-identik dengan Git, dan 9 artefak dengan SHA yang sama. Langkah Linux/Colab belum diuji.
  - `check_no_light_text.py`: bersih. `git check-ignore` memastikan `data/packages/` diabaikan.
- Commit kode terverifikasi: `551327227731b6a853caecdfb7a85cac7de9432a` (`feat(data): kunci data-v1.0 dan serahkan dua paket (DATA-04)`) di branch `dianne/data-04-kunci`. Author dan committer: Dianne. Sudah di-push, [PR #5](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/5).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan DATA-04 saja (Kunci versi dan serahkan dua
paket) sesuai docs/tugas/dianne.md. Baca AGENTS.md, docs/KONTRAK.md,
docs/log-ai/README.md, docs/RANCANGAN.md (data, evaluasi, serah terima artefak),
docs/tugas/darel.md (ML-02), docs/tugas/yasser.md (QA-02, QA-03), dan laporan
data/audit/DATA-01 sampai DATA-03. Sebelum mulai, cek git status, branch aktif,
dan isi folder data/. PR #4 (DATA-03) sudah di-merge ke main. Perbarui main lokal,
lalu buat branch DATA-04 dari main sesuai aturan repo.

Kebutuhan penerima:
- Darel (ML-02) memverifikasi manifest, checksum, dan skema train/validasi
  sebelum training. Test tidak boleh dipakai untuk tuning.
- Yasser (QA-02/QA-03): saat generasi hanya messages yang dikirim ke model; saat
  loss, token target assistant dari referensi yang dinilai; referensi tidak boleh
  bocor ke prompt; pencocokan hasil memakai test_id.

Yang diminta:
1. Paket test untuk Yasser (338 unit, dari data/splits/*_test.jsonl), satu baris
   per unit dengan field: test_id (= example_id), source, messages (percakapan
   sampai sebelum pesan assistant terakhir), reference (isi pesan assistant
   terakhir), opening_only (true untuk baris pembuka, sesuai opening_only_ids).
   Ini artefak baru dengan skema sendiri; file split DATA-03 jangan diubah.
   Buat validator dan tes untuk paket ini:
   - messages + [assistant: reference] harus sama persis dengan baris test asli;
   - reference tidak boleh muncul di dalam messages (tidak bocor);
   - messages tidak diakhiri assistant; untuk opening_only, messages hanya system;
   - test_id unik, jumlah 169 per sumber, reference tidak kosong.
2. Paket untuk Darel: train 4.050 dan validasi 338 dari data/splits/ (per sumber,
   tanpa diubah), dengan dokumentasi skema.
3. Kunci versi data (misalnya data-v1.0): satu file lock berisi versi, commit
   kode, revisi sumber HF, seed, revisi tokenizer, jumlah per sumber dan split,
   SHA-256 semua artefak (processed, splits, paket test), versi skema, dan
   ringkasan audit.
4. Skrip verifikasi yang bisa dijalankan Darel dan Yasser: menghitung ulang
   checksum dan jumlah, membandingkannya dengan file lock, lalu exit 1 jika ada
   yang tidak cocok, dengan pesan jelas.
5. Instruksi akses tim: karena LIGHT hanya boleh dipakai lokal (keputusan Darel),
   data tidak di-commit. Tulis langkah membuat ulang semua artefak dari awal
   (audit_sources → normalize → split → paket test) di Windows dan
   Linux/Colab/GPU, lalu verifikasi dengan file lock. Uji langkah ini dari
   folder kosong sementara (selain data/raw yang boleh diunduh ulang) dan
   pastikan checksum sama.
6. Akhir baris: tambahkan data/.gitattributes supaya berkas teks data (json,
   jsonl, md) memakai LF di semua OS, sehingga checksum sama di Windows dan
   Linux. Pastikan DATA-02-stats.json tidak lagi tampil berubah.
7. Dokumen serah terima data/audit/DATA-04-serah-terima.md sesuai format
   KONTRAK.md: dua bagian (paket Darel, paket Yasser), masing-masing berisi
   versi, skema, jumlah, checksum, cara akses, batas lisensi (LIGHT lokal saja +
   sitasi Urbanek et al. 2019; NPC Apache-2.0, dihasilkan Gemini), ringkasan
   audit, catatan (revisi tokenizer cdbee75f… untuk dicocokkan di ML-01, 73%
   token NPC, 1 pasangan mirip di dalam valid, opening_only), dan daftar cek
   yang harus mereka konfirmasi.
8. Semua keluaran ditulis atomik (semua atau tidak sama sekali) memakai
   atomic.py; input buruk menghasilkan exit 1 tanpa traceback; ada tesnya.

Status DATA-04 di progres: "Siap ditinjau" sampai Darel dan Yasser mengonfirmasi.
Jangan tandai selesai sebelum ada konfirmasi mereka.

Jalur tulis: data/** serta docs/progres/dianne.md dan docs/log-ai/dianne.md.
Data teks (splits, paket test) tidak di-commit. Pastikan check_no_light_text.py
bersih.

Commit: satu commit feat (ID DATA-04). Setelah aku setujui: push, buat PR, lalu
satu commit docs yang mencatat hash dan tautan PR sekaligus.

Cara kerja: sebutkan tes yang akan membuktikan hasil, buat rencana dulu dan tunggu
persetujuanku. Jika ada keputusan yang memengaruhi Darel atau Yasser di luar
yang tertulis di sini, berhenti dan tanya. Jalankan, tunjukkan hasil, dan jangan
commit sebelum aku setujui.
```

```text
Rencana disetujui. Aturan kebocoran: pakai usulanmu (sama persis dengan salah
satu pesan, atau referensi ≥ 4 kata yang muncul sebagai substring), sehingga
338 unit tetap utuh. Tulis aturan ini beserta kasus light:test:00655 di dokumen
serah terima bagian Yasser, karena QA-02 juga membuktikan referensi tidak bocor.
Catat juga bahwa langkah Linux/Colab belum diuji dan akan terbukti saat Darel
menjalankan verify_data.py di mesin GPU. Silakan jalankan.
```

## 2026-12-06 · DATA-04 · Revisi 1: daftar artefak wajib dan checkout bersih (review Darel di PR #5)

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Mengukur secara baca-saja perilaku `verify_data.py` lama terhadap skenario regresi (lock salinan di folder temp).
  - Menyusun rencana dan menunggu persetujuan.
  - Menulis tes regresi lebih dulu dan menjalankannya pada kode lama.
  - Memperbaiki skrip, membuat ulang lock, menjalankan semua pemeriksaan, dan memperbarui dokumen serah terima, progres, dan log.
- File repo yang diubah:
  - `data/scripts/verify_data.py`:
    - `REQUIRED` (baru) berisi daftar berkas wajib dan jumlah per sumber untuk keempat grup;
    - `verify` memeriksa daftar wajib, bukan daftar dari lock, dan menolak daftar lock yang kurang, berlebih, atau duplikat, entri `artifacts` yang hilang atau berlebih, serta jumlah yang berbeda dari `REQUIRED`;
    - `load_lock` menolak `packages` yang bukan daftar str.
  - `data/scripts/lock_data.py`: `packages` diambil dari `verify_data.REQUIRED`, dan `check_required` (baru) menolak `REQUIRED` yang berbeda dari target split atau artefak.
  - `data/tests/test_lock_verify.py`:
    - fixture memasang `REQUIRED` versi fixture;
    - `VerifyBase` dipisah agar tes tidak berjalan ganda;
    - kelas `RequiredList` (11 tes) dan `RealRequired` (1 tes) baru;
    - 2 tes `lock_data` baru;
    - fragmen pesan satu tes lama disesuaikan.
  - `data/audit/data-v1.0.lock.json`: dibuat ulang. Hanya blob `verify_data.py` dan `lock_data.py` yang berubah, dan `base_commit` tetap `fbfd17d`.
  - `data/audit/DATA-04-serah-terima.md`: riwayat Revisi 1, patokan rilis, checkout bersih, daftar cek, dan hasil tes.
- Tes yang dijalankan:
  - `RequiredList` pada `verify_data.py`/`lock_data.py` versi `17fbc28`: `Ran 11 tests … FAILED (failures=10)`. Hanya kasus "berkas dihapus, lock utuh" yang sudah lulus di kode lama.
  - Percobaan pertama setelah perbaikan menghasilkan 1 kegagalan (`test_count_differs_from_target`), karena pemeriksaan baru menangkap target lebih awal dengan pesan lain. Fragmen pesan disesuaikan.
  - Hitungan 160 menunjukkan tes `Verify` berjalan ganda lewat pewarisan, lalu kelas dasar dipisah.
  - Hasil akhir `python -I -m unittest discover -s data/tests`: `Ran 150 tests … OK`.
  - `lock_data.py` pertama kali mencatat `base_commit` = HEAD (`17fbc28`). Setelah dipastikan `git diff fbfd17d` untuk skrip pembangkit dan audit kosong, lock dibuat ulang dengan `base_commit` `fbfd17d` (pemeriksaan bersih terhadap HEAD tetap dijalankan). Lock `760a41d7…` hanya berbeda di dua blob.
  - `verify_data.py` exit 0 untuk darel, yasser, dan all (21/19/31). `test_pack.py --check` `LULUS`. `validate.py --final` 4.726/0.
  - `check_no_light_text.py` bersih.
  - Langkah checkout baru diuji pada `5c9ccbc` di clone folder baru: `rev-parse` cocok, `status --porcelain` kosong, SHA lock `760a41d7…`, `git clone` menolak folder yang sudah berisi, dan `verify_data` mencocokkan 9 blob skrip dengan 0 yang berbeda.
- Commit kode terverifikasi: `5c9ccbc45a00f6d034b8a400364359cd288e7dd3` (`fix(data): wajibkan daftar artefak lengkap di verify_data (DATA-04)`) di branch `dianne/data-04-kunci`. Author dan committer: Dianne. Sudah di-push, [PR #5](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/5).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Revisi DATA-04 berdasarkan review Darel di PR #5
(commit 17fbc28), di branch dianne/data-04-kunci (jangan buat branch baru).
Isi dataset tidak boleh berubah.

Review Darel:
1. Panduan Windows di DATA-04-serah-terima.md (sekitar baris 175–180) memakai
   Remove-Item lalu git checkout -- data, yang bisa menimpa perubahan lokal yang
   belum di-commit. Ganti dengan instruksi checkout bersih: clone ke folder baru,
   lalu checkout ke commit rilis yang dipatok. Hapus semua instruksi yang bisa
   menghapus atau menimpa berkas pengguna. Karena dokumen tidak bisa memuat hash
   commit tempat dirinya sendiri, jelaskan di mana hash rilis dicatat (misalnya
   progres atau PR) dan bagaimana penerima memastikannya.
2. verify_data.py mengambil daftar berkas yang diperiksa langsung dari lock, jadi
   jika packages.darel dikosongkan, --scope darel tetap exit 0 walau keempat
   berkas train/valid tidak ada. Wajibkan daftar artefak yang lengkap:
   daftar berkas wajib per scope (darel: 4 berkas train/valid beserta jumlah
   1.350/2.700/169/169; yasser: paket test + 2 berkas test beserta jumlahnya)
   ditulis tetap di skrip, bukan diambil dari lock. Lock harus memuat tepat
   daftar itu. Lock yang daftarnya kurang, berlebih, atau rusak, serta berkas
   yang hilang, harus menghasilkan exit 1 dengan pesan jelas.

Tes regresi (gagal di kode sekarang, lulus setelah perbaikan):
- lock dengan packages.darel kosong → --scope darel exit 1;
- hal yang sama untuk yasser;
- satu berkas wajib dihapus → exit 1;
- daftar di lock kurang satu berkas → exit 1.

Karena verify_data.py berubah, buat ulang lock. Data dan checksum artefak harus
tetap sama; yang berubah hanya blob skrip. Versi tetap data-v1.0 karena PR #5
belum di-merge dan paket belum diterima siapa pun; catat revisi ini di dokumen
serah terima. Jalankan semua tes, verify_data.py untuk ketiga scope,
test_pack.py --check, dan check_no_light_text.py.

Catat revisi di DATA-04-serah-terima.md, progres, dan log AI (sebutkan review
Darel di PR #5). Commit: satu commit fix (ID DATA-04), lalu setelah push satu
commit docs yang mencatat hash-nya. Buat rencana dulu dan tunggu persetujuanku.
Jangan push sebelum aku setujui.
```

```text
Rencana disetujui, dengan jawaban:
1. Ya, shared_audit dan regenerate_only ikut dibuat tetap.
2. Sesuaikan definisi commit rilis supaya tetap berlaku setelah merge (squash
   atau branch dihapus): commit fix ini dicatat sebagai kandidat rilis selama
   review. Commit rilis resmi adalah commit merge PR #5 di main, yang hash-nya
   dicatat di progres saat DATA-04 ditutup. Di dokumen, jelaskan bahwa patokan
   utama adalah SHA-256 lock (tertulis di dokumen) plus cek blob skrip oleh
   verify_data.py, dan instruksikan penerima memakai commit rilis dari progres
   (setelah merge) atau kandidat rilis (selama review).
Silakan jalankan.
```

[Checklist Dianne](../tugas/dianne.md) · [Progres Dianne](../progres/dianne.md)
