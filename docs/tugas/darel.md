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

## Tugas v2: training ulang E3 dan eksperimen E1

Ditambahkan atas [keputusan ketua 9 Desember 2026](../RETRAIN-V2.md). E3 v1 (ML-03, `481b342b…`) diarsipkan sebagai **E3-v1** dan tidak diserahkan untuk deploy. Training ulang dikerjakan lebih dulu. Serah terima kandidat dipindah ke ML-08, setelah evaluasi ulang selesai. Darel juga menjalankan skrip generasi DATA-08 milik Dianne di PC GPU sebagai bagian dari DATA-08, karena PC itulah yang memegang GPU tim.

- [ ] **ML-05 · Dukungan `data-v2.0`, E1, masking per giliran, dan probe perilaku**
  - **Mulai saat** Gunakan `data-v2.0` yang sudah dikunci di DATA-09. Alurnya DATA dulu, baru ML ([alur pengerjaan](../RETRAIN-V2.md)). Tes tetap memakai fixture sintetis.
  - **Kerjakan**
    - Buat sumber data dapat dikonfigurasi agar E1 berjalan dengan satu sumber.
    - Hormati penanda `loss` per giliran pada masking.
    - Hitung NLL valid per sumber.
    - Tambahkan probe perilaku otomatis untuk setiap evaluasi checkpoint, memakai dev set QA-05 (bukan test dan bukan kasus QA-01): panjang jawaban, jawaban berbahasa Inggris, frasa keluar peran, dan kata kunci aturan.
    - Siapkan konfigurasi `e1.json` dan `e3v2.json`.
  - **Selesai jika** Tes tanpa GPU membuktikan:
    - giliran `loss: false` tidak ikut loss;
    - E1 menolak data LIGHT dan `synthetic`;
    - metrik per sumber terhitung;
    - test tetap ditolak.

    Konfigurasi E3 v1 juga tetap dapat dijalankan ulang.

- [ ] **ML-06 · Rencana token, pilot, lalu pelatihan E1 dan E3-v2**
  - **Mulai saat** Gunakan `data-v2.0` yang lulus DATA-09, kode ML-05, dan dev set QA-05.
  - **Kerjakan**
    - Tetapkan potongan LIGHT dari peringkat DATA-06, dengan batas maksimal 30% giliran dan 30% token target.
    - Jalankan **pilot E1 sekitar 150 langkah** dengan dua kandidat hiperparameter, misalnya lr 1e-4 dan 2e-4. Nilai keduanya otomatis pada dev set dan pilih salah satu.
    - Kunci anggaran token, seed, dan hiperparameter sebelum training penuh.
    - Latih E1 dan E3-v2 di PC GPU yang sama.
    - Pilih checkpoint dari NLL valid. Tolak checkpoint yang median panjang jawaban probe-nya di bawah setengah median referensi valid, atau yang jawabannya tidak berbahasa Inggris.
  - **Selesai jika**
    - Pilot lulus ambang go/no-go QA-05. Jika tidak lulus, data atau hiperparameter diperbaiki dulu sebelum training penuh.
    - Kedua adapter tersimpan dengan checksum dan dapat dimuat bersama base yang sama.
    - Laporan memuat token per sumber, NLL valid, hasil probe dan pilot, alasan pemilihan checkpoint, dan penyimpangan anggaran.
    - **Kurva loss** train dan valid (per sumber) untuk E1, E3-v2, dan pilot disimpan sebagai PNG dari `log_history`, ditambah kurva E3-v1 sebagai studi kasus kegagalan.
    - Artefak tersimpan di penyimpanan tim dengan checksum. Screenshot run GPU dan potongan log disimpan untuk tutorial.

- [ ] **ML-07 · Batch evaluasi GPU E0/E1/E3-v2**
  - **Mulai saat** Gunakan adapter ML-06 dan paket evaluasi terkunci QA-05.
  - **Kerjakan** Jalankan smoke, lalu batch untuk ketiga model dengan pengaturan yang sama: seed 42 untuk 438 unit EN (100 kasus khusus + 338 held-out), dan seed kedua untuk 100 kasus khusus EN. Buat paket rekonsiliasi.
  - **Selesai jika** Targetnya 438 × 3 + 100 × 3 = 1.614 keluaran, atau angka aktual dari QA-05. Kegagalan tercatat, dan Yasser mengonfirmasi paket dapat diaudit.

- [ ] **ML-08 · Serahkan artefak kandidat demo**
  - **Mulai saat** Gunakan rekomendasi QA-07. Rekomendasi QA-04 dibatalkan.
  - **Kerjakan**
    - Serahkan kepada Debby: revisi model dasar, template/tokenizer, contoh kartu persona v2, konfigurasi inferensi, checksum, dan lokasi akses tim.
    - Sertakan adapter terbaik (E1 atau E3-v2) **dan model merged 16-bit-nya**. Merge dikerjakan di PC GPU karena butuh memori besar, supaya Debby cukup mengurus kuantisasi dan Ollama.
    - Sertakan juga **base 16-bit revisi `cdbee75f…`** untuk GGUF E0, beserta checksum. Debby tidak perlu mengunduh model dari luar, sehingga E0 dan adapter dipastikan berasal dari base yang sama.
    - Paket tetap disertakan walaupun rencana cadangan E0 berlaku, karena demo selalu menampilkan E0 dan adapter berdampingan. E3-v1 tidak pernah diserahkan.
  - **Selesai jika** Debby mengonfirmasi paket bisa diakses dan versinya cocok dengan rekomendasi.

- [ ] **ML-09 · Bagian tutorial training**
  - **Mulai saat** Draf boleh mulai sejak ML-05. Selesaikan setelah ML-08.
  - **Kerjakan** Tulis `docs/tutorial/02-training.md` sesuai [keputusan](../RETRAIN-V2.md) bagian "Tutorial dan bukti". Isinya:
    - lingkungan GPU, instalasi, dan unduhan model;
    - konfigurasi QLoRA (rank, alpha, lr) beserta alasannya;
    - perintah training;
    - kurva loss;
    - pilot dan pemilihan checkpoint;
    - studi kasus kegagalan E3-v1;
    - merge adapter;
    - error yang pernah muncul dan cara mengatasinya.
  - **Selesai jika** Anggota lain bisa menjalankan ulang training dari bagian ini tanpa bertanya, dan Yasser menerimanya di QA-08.

[rancangan teknis](../RANCANGAN.md) · [kontrak dan format handoff](../KONTRAK.md) · [progres Darel](../progres/darel.md) · [log AI Darel](../log-ai/darel.md)

Catat status dan bukti di progres. Isi log AI jika AI benar-benar menambah atau mengubah kode.
