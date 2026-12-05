# Checklist Darel · ML Engineer

Siapkan E0 sebagai baseline, latih satu adapter E3 dari dataset gabungan, dan jalankan batch evaluasi GPU untuk Yasser.

**Jalur tulis** `training/**` dan dokumen pribadi yang terdaftar di [AGENTS.md](../../AGENTS.md). Jalankan skrip Yasser dari `evaluation/**` sesuai versi serah terima. Jika skrip perlu diperbaiki, serahkan reproduksi masalah kepada Yasser. Skor dan rekomendasi model dikerjakan Yasser.

## Brief untuk AI

Nyatakan anggota aktif, satu ID tugas, jalur yang boleh ditulis, dan tes yang akan membuktikan hasil sebelum mulai. Cocokkan identitas dan lingkup dengan aturan agen. Periksa masukan dan dependensi tugas. Jika belum tersedia, catat penghambat dan hubungi pemilik masukan melalui handoff tim.

> Saya Darel, ML Engineer. Kerjakan ML-01 saja sesuai checklist ini. Baca AGENTS.md dan rancangan proyek, periksa masukan, lalu ubah hanya jalur yang diizinkan untuk tugas ini. Laporkan keluaran, hasil tes, dan serah terima.

## Tugas dan kriteria selesai

- [ ] **ML-01 · Buktikan lingkungan GPU siap**
  - **Mulai saat** Gunakan GPU 16 GB dan fixture atau data uji kecil yang berizin.
  - **Kerjakan** Pin revisi Qwen3-4B-Instruct-2507 dan versi lingkungan Unsloth/TRL. Jalankan satu smoke run SFT QLoRA 4-bit dan uji simpan-muat adapter. Catat GPU, driver, konfigurasi efektif, VRAM puncak dan kendala.
  - **Selesai jika** Run pendek berhasil diulang, adapter terpasang kembali, dan puncak VRAM tercatat. Jika terjadi OOM, uji konfigurasi yang lebih ringan dan dokumentasikan perubahan sebelum latihan penuh.

- [ ] **ML-02 · Siapkan konfigurasi pelatihan E3**
  - **Mulai saat** Gunakan hasil ML-01 dan train/validasi terkunci dari DATA-04.
  - **Kerjakan** Verifikasi manifest, checksum, dan skema. Ukur token target assistant yang ikut loss setelah template, masking dan truncation. Tetapkan anggaran token, aturan sampling deterministik dua sumber, seed, dan kriteria pemilihan checkpoint dari validasi per sumber.
  - **Selesai jika** Konfigurasi dan estimasi token per sumber bisa ditinjau dan dijalankan ulang. E0 memakai base yang sama tanpa training. Dataset test tidak dipakai untuk tuning maupun pemilihan checkpoint.

- [ ] **ML-03 · Latih E3 dan verifikasi artefak**
  - **Mulai saat** Gunakan konfigurasi terkunci ML-02 dan train gabungan NPC-Dialogue v2 + LIGHT.
  - **Kerjakan** Jalankan satu eksperimen pelatihan E3. Simpan konfigurasi efektif, revisi, log train/validasi, jumlah token aktual, proporsi tiap sumber, checksum adapter, dan alasan pemilihan checkpoint dari validasi.
  - **Selesai jika** Base E0 dapat dimuat sendiri dan adapter E3 dapat dimuat bersama revisi base yang sama. Hasil validasi per sumber dan setiap penyimpangan anggaran tercatat.

- [ ] **ML-04 · Eksekusi batch GPU dan kembalikan hasil**
  - **Mulai saat** Gunakan E0/E3 dari ML-03 dan commit, manifest test, serta konfigurasi dari QA-02.
  - **Kerjakan** Lakukan dry run sesuai instruksi Yasser, lalu jalankan generasi serta test loss/perplexity pada GPU dengan pengaturan evaluasi yang sama. Simpan `predictions.jsonl`, `test_loss_results.csv`, metadata versi/run, dan daftar kegagalan di jalur Darel atau penyimpanan tim yang dikelolanya.
  - **Selesai jika** Pasangan kasus, model, dan seed dapat direkonsiliasi. Target satu seed adalah 1.076 keluaran untuk 538 kasus. Catat hasil gagal dan penyebabnya. Yasser mengonfirmasi paket dapat diaudit.

- [ ] **ML-05 · Serahkan artefak kandidat demo**
  - **Mulai saat** Gunakan rekomendasi QA-04.
  - **Kerjakan** Serahkan revisi model dasar, adapter bila kandidatnya E3, template/tokenizer yang dipakai, konfigurasi, checksum, dan lokasi akses tim kepada Debby.
  - **Selesai jika** Debby mengonfirmasi paket bisa diakses dan versi cocok dengan rekomendasi.

[rancangan teknis](../RANCANGAN.md) · [kontrak dan format handoff](../KONTRAK.md) · [progres Darel](../progres/darel.md) · [log AI Darel](../log-ai/darel.md)

Catat status dan bukti di progres. Isi log AI jika AI benar-benar menambah atau mengubah kode.
