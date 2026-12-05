# Checklist Debby · Deployment & Software Engineer

Siapkan GGUF dan Ollama lokal untuk kandidat yang direkomendasikan, lalu buat simulator web dan panduan demo.

**Jalur tulis** `deployment/**` dan `app/**` dan dokumen pribadi yang terdaftar di [AGENTS.md](../../AGENTS.md). Deployment menggunakan Ollama lokal. Benchmark tetap milik Yasser dan eksekusi batch GPU tetap milik Darel.

## Brief untuk AI

Nyatakan anggota aktif, satu ID tugas, jalur yang boleh ditulis, dan tes yang akan membuktikan hasil sebelum mulai. Cocokkan identitas dan lingkup dengan aturan agen. Periksa masukan dan dependensi tugas. Jika belum tersedia, catat penghambat dan hubungi pemilik masukan melalui handoff tim.

> Saya Debby, Deployment & Software Engineer. Kerjakan DEP-01 saja sesuai checklist ini. Baca AGENTS.md dan rancangan proyek, periksa masukan, lalu ubah hanya jalur yang diizinkan untuk tugas ini. Laporkan keluaran, hasil tes, dan serah terima.

## Tugas dan kriteria selesai

- [ ] **DEP-01 · Terima dan verifikasi kandidat**
  - **Mulai saat** Gunakan rekomendasi QA-04 dan artefak paket ML-05.
  - **Kerjakan** Cocokkan kandidat, revisi base, adapter bila kandidat E3, tokenizer/template, checksum, dan lisensi. Tentukan kecocokan artefak dengan mesin demo dan alat ekspor.
  - **Selesai jika** Paket dapat diakses dan versinya cocok dengan laporan. Jika tidak cocok, kirim detail ke pemilik artefak sebelum ekspor.

- [ ] **DEP-02 · Ekspor GGUF dan muat di Ollama lokal**
  - **Mulai saat** Gunakan paket yang lulus DEP-01.
  - **Kerjakan** Ekspor kandidat ke GGUF sesuai perlakuannya, catat kuantisasi, versi alat, ukuran dan checksum, lalu buat Modelfile yang menjaga template yang benar. Coba pemuatan dan prompt singkat di Ollama lokal.
  - **Selesai jika** GGUF dapat dimuat dan merespons prompt EN/ID. Artefak dan Modelfile cocok dengan revisi kandidat. Catat perintah, versi, dan bukti smoke test.

- [ ] **DEP-03 · Bangun simulator web**
  - **Mulai saat** Gunakan model lokal yang lulus DEP-02 dan contoh persona yang ditetapkan untuk demo.
  - **Kerjakan** Hubungkan web ke Ollama lokal. Buat pilihan/persona NPC, input pemain, tampilan respons/riwayat, reset sesi, dan pesan galat saat Ollama berhenti. Pastikan reset membuat riwayat baru.
  - **Selesai jika** Lulus smoke test dialog EN, dialog ID, persona, multi-turn, reset, dan penanganan Ollama berhenti. Catat pengujian pada mesin demo.

- [ ] **DEP-04 · Siapkan serah terima demo**
  - **Mulai saat** Gunakan hasil DEP-02 dan DEP-03.
  - **Kerjakan** Dokumentasikan kebutuhan mesin, versi, akses GGUF, cara menjalankan Ollama dan web, cara memeriksa koneksi, serta skenario demo singkat.
  - **Selesai jika** Anggota lain dapat mengikuti panduan di mesin demo dan mereproduksi alur dialog serta reset. Serahkan lokasi panduan, metadata GGUF, dan bukti uji ke tim.

[rancangan teknis](../RANCANGAN.md) · [kontrak dan format handoff](../KONTRAK.md) · [progres Debby](../progres/debby.md) · [log AI Debby](../log-ai/debby.md)

Catat status dan bukti di progres. Isi log AI jika AI benar-benar menambah atau mengubah kode.
