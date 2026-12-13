# Log AI Yasser · Evaluation & QA

Belum ada entri perubahan kode pada baseline inisialisasi.

Gunakan [format log dan aturan sanitasi](README.md) ketika AI menambah atau mengubah kode untuk tugas Yasser.

[Checklist Yasser](../tugas/yasser.md) · [Progres Yasser](../progres/yasser.md)

## 2026-12-07 — QA-01 dan QA-02

- Yasser, Evaluation & QA. Agen Codex.
- QA-01, commit `26334fa`. evaluation/cases.jsonl memuat 200 kasus bilingual untuk 10 NPC. evaluation/rubrik.md memuat kriteria dan contoh skor. evaluation/.gitattributes mengunci LF.
- QA-02, commit `bbcc597`. evaluation/run.py menjalankan generasi dan loss token target. evaluation/manifest.json mengikat checksum, evaluation/test_runner.py menguji batas input, agregasi dan cakupan, evaluation/README.md mencatat perintah, konfigurasi dan cara penilaian buta.
- Tiga tes lulus melalui python -B -m unittest discover -s evaluation -p test_runner.py -v. CLI --help berhasil. Verifikasi DATA-04 lingkup Yasser gagal karena tiga artefak lokal belum ada. GPU belum dijalankan. Commit lokal, belum push atau PR.

### Prompt asli tersanitasi

```text
untuk sekarang, kerjakan QA-01 dan QA-02
ya saya Yasser mengonfirmasi anggota yang bertugas dalam mengevaluasi model, silahkan kerjakan
```

## 2026-12-07 — QA-01 dan QA-02 — revisi memory dan smoke GPU

- Yasser, Evaluation & QA. Codex memperbarui evaluation/cases.jsonl dan test_runner.py untuk pemerataan lokasi. runner run.py, smoke.jsonl dan smoke.ps1 menjalankan pemeriksaan integrasi dua model. README.md dan manifest.json mengunci paket baru.
- Commit `83e3e57` dan `9bba4ea`, lokal. Empat unit test lulus. Dua fixture diuji memakai tokenizer dan Jinja Qwen dari cache DATA-04. Parser PowerShell lulus. Percobaan smoke E0 lokal berhenti saat import torch, E3 belum dijalankan.
- Prompt asli tersanitasi

```text
Yang perlu Yasser revisi:

1. Variasikan lokasi di kasus memory. Sekarang pola pertanyaannya bisa membocorkan jawaban: variasi 1 selalu rak barat, variasi 2 selalu bangku timur.

2. Tambahkan smoke test kecil E0/ E3 dengan tokenizer Qwen asli, termasuk kasus NPC menyapa duluan. Tiga tes lokal di commit ini lulus, tapi belum menguji runner dengan model asli di GPU.
```

## 2026-12-07 — QA-02 — interpreter ML-01

- Yasser, Evaluation & QA, Codex. evaluation/smoke.ps1 memakai interpreter relatif ke root checkout. evaluation/README.md memakai interpreter venv untuk seluruh perintah Python. evaluation/manifest.json mengunci revisi v2.1.
- Commit kode lokal `07eed7a`. Empat unit test lulus, pemilihan interpreter teruji untuk E0/E3 dengan runner sintetis dan venv sementara. Jalur kegagalan venv hilang teruji. Inferensi GPU belum dijalankan.
- Prompt asli tersanitasi

```text
Satu catatan kecil sebelum merge: smoke. ps1 dan panduan batch masih memanggil python biasa. Minta Yasser pakai training\.venv\Scripts\pyt hon. exe secara eksplisit, atau tulis langkah aktivasi venv. Kalau PowerShell baru masih memilih Python global, tes bisa berhenti karena Torch tidak ditemukan, padahal ML-01 sudah lulus.
```

### 11 Desember 2026 - QA-05

Permintaan melanjutkan QA-05 dari kartu DATA-05 yang tersedia menghasilkan generator manifest, 40 prompt dev, runner tiga model, dan penilai otomatis. Jalur perubahan ada di evaluation/ dan progres QA. Tes lokal mencakup pemetaan 100 kasus EN, rencana batch dua seed, serta penilaian dengan fixture. Inferensi GPU dan penilai Ollama belum dijalankan.

Tindak lanjut review QA-05 memperketat skor untuk penyangkalan fakta dan penerimaan jabatan wali kota, serta memverifikasi cakupan dan ID held-out terhadap manifest DATA-09. Sebanyak 11 tes evaluasi lulus. Format ekspor target NLL dan konfigurasi penilaian final menunggu kesepakatan tim.

### 2026-12-12 · Penguncian QA-05

Permintaan melanjutkan QA-05 diterapkan sebagai verifikasi handoff DATA-09 terhadap split asli dan penguncian konfigurasi judge serta kriteria sebelum ML-07. Pemeriksaan lokal memakai fixture karena berkas test dan server judge produksi belum tersedia.

### 2026-12-12 · Penyusunan PR lock QA-05

Manifest qa-05-v1 kini membawa checksum resmi DATA-09 dan ambang bertanggal. Status awaiting-verification dipertahankan sampai paket test dan smoke judge terverifikasi. Dua belas tes evaluasi lokal lulus.

### 2026-12-13 - Penguncian judge QA-05

Permintaan ringkas: pilih judge non-Qwen, kunci manifest dan siapkan perintah ML-07. AI membantu memisahkan verifikasi paket dari smoke server, mengunci gemma2:9b dan Ollama 0.17.7, serta menambahkan tes manifest dan pemeriksaan server. Verifikasi DATA-09 dan 14 tes lokal lulus. Inferensi GPU dan judge asli belum dijalankan.

## 2026-12-13 - QA-06 - Audit paket ML-07

- Anggota aktif: pemilik log, Evaluation & QA. Alat: Codex.
- AI membuat pemeriksaan paket lokal dengan fungsi rekonsiliasi ML-07 dan validasi QA-05. Tidak mengubah data, prediksi, atau konfigurasi terkunci.
- `evaluation/qa06_audit.py` memeriksa cakupan, metadata, checksum dan loss. `evaluation/QA-06.md` mencatat hasil, batas audit dan daftar rerun kosong. Progres dan log pribadi diperbarui.
- Audit pada empat folder dan tiga berkas DATA-09 lulus 29/29 pemeriksaan untuk 1.614 keluaran. Tujuh simulasi dalam memori ditolak sesuai harapan (duplikat, seed, penyebut, sumber, status, adapter, hash). `python -B -m unittest discover -s evaluation` lulus 14/14.
- Commit kode [275d37b](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/commit/275d37b75bcad988736a8e94251e80dfda8d0f99) pada branch `yasser/qa-06`.

### Prompt asli tersanitasi

```text
saya sudah menyimpan keempat folder di download di dalam folder bernama ML07
```

## 2026-12-13 - QA-07 - Notebook penilaian otomatis

- Anggota aktif: pemilik log, Evaluation & QA. Alat: Codex.
- AI membuat `evaluation/qa07_evaluation.ipynb` untuk memeriksa input, menjalankan penilai QA-05 di runtime Colab, menyimpan checkpoint, membandingkan model dan membuat laporan. `evaluation/QA-07-metrics.csv` berisi agregat dari hasil asli ML-07. Progres dan log pribadi diperbarui.
- Uji lokal membaca tiga run asli, memeriksa checksum dan menghitung metrik teks. Simulasi terpisah dengan 600 skor menguji pemulihan sesi, penolakan checkpoint rusak, McNemar, grafik dan laporan. Skor simulasi tidak dipakai sebagai hasil proyek. Tahap GPU kemudian berhasil di Colab T4.
- Penilaian asli Gemma selesai 600/600. AI memeriksa ID, seed, 54 baris agregat, empat uji McNemar, sensitivitas pencocokan frasa dan checksum grafik. Audit QA-06 serta 14 tes evaluasi lulus.
- `evaluation/QA-07.md` memuat keputusan dan batas analisis. Berkas QA-07-categories (CSV dan PNG), QA-07-mcnemar.csv dan QA-07-provenance.json menyimpan bukti agregat. Atribut Git lokal di evaluation menjaga PNG sebagai berkas biner.
- Commit kode [40d5b07](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/commit/40d5b0700e9d94165133f75c3f979d148f4af765) di branch `yasser/qa-07`.

### Prompt asli tersanitasi

```text
kalau begitu mulai kerjakan
```
