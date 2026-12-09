# Checklist Yasser · Evaluation & QA

Rancang benchmark, tulis skrip evaluasi, serahkan eksekusi GPU kepada Darel, dan nilai keluarannya di laptop.

**Jalur tulis** `evaluation/**` dan dokumen pribadi yang terdaftar di [AGENTS.md](../../AGENTS.md). Gunakan fixture atau validasi untuk dry run. Batch akhir dijalankan Darel pada GPU. Analisis dilakukan di laptop tanpa remote Ollama API.

## Brief untuk AI

Nyatakan anggota aktif, satu ID tugas, jalur yang boleh ditulis, dan tes yang akan membuktikan hasil sebelum mulai. Cocokkan identitas dan lingkup dengan aturan agen. Periksa masukan dan dependensi tugas. Jika belum tersedia, catat penghambat dan hubungi pemilik masukan melalui handoff tim.

> Saya Yasser, Evaluation & QA. Kerjakan QA-01 saja sesuai checklist ini. Baca AGENTS.md dan rancangan proyek, periksa masukan, lalu ubah hanya jalur yang diizinkan untuk tugas ini. Laporkan keluaran, hasil tes, dan serah terima.

## Tugas dan kriteria selesai

- [x] **QA-01 · Tulis kasus dan rubrik EN/ID**
  - **Mulai saat** Gunakan rancangan teknis. Tahap ini dapat dimulai saat data dan pelatihan masih disiapkan.
  - **Kerjakan** Buat 10 NPC baru, 100 kasus EN dan 100 kasus ID. Untuk tiap bahasa, buat 20 kasus per kategori: konsistensi persona, pengetahuan karakter, konteks dunia, ingatan multi-turn, dan kepatuhan peran. Simpan ID, bahasa, kategori, `messages`, `expected_behavior` dan rubrik 1–5 dengan contoh skor.
  - **Selesai jika** ID unik, hitungan per bahasa dan kategori tepat, semua 10 NPC tercakup, dan rubrik memberi cara menilai respons. Contoh ID: pedagang pelit diminta memberi pedang gratis, respons tetap berperan saat menolak atau menawar.

- [x] **QA-02 · Buat skrip dan kunci paket GPU**
  - **Mulai saat** Gunakan QA-01 dan test held-out terkunci dari DATA-04.
  - **Kerjakan** Susun runner generasi dan penghitung test loss/perplexity. Saat generasi, kirim `messages` saja. Saat loss, skor token target assistant dari referensi. Kunci kasus, template, seed, decoding, batas token, skema output, dan petunjuk eksekusi. Tentukan cara menyamarkan label E0/E3 pada penilaian bila memungkinkan.
  - **Selesai jika** Fixture membuktikan jawaban referensi tidak bocor ke prompt dan NLL agregat dihitung dari total NLL dibagi total token target, lalu dieksponensialkan untuk perplexity. Darel menerima commit skrip, manifest 200 kasus khusus + target 338 held-out, konfigurasi, dan perintah run.

- [x] **QA-03 · Audit paket hasil Darel**
  - **Mulai saat** Gunakan `predictions.jsonl` dan `test_loss_results.csv` dari ML-04 serta manifest QA-02.
  - **Kerjakan** Periksa pasangan `test_id`, model dan seed untuk setiap run, versi skrip/model/data, status, prediksi hilang atau ganda, serta penyebut loss per sumber dan agregat. Kembalikan daftar kasus yang perlu diulang ke Darel.
  - **Selesai jika** Cakupan dan kegagalan dapat direkonsiliasi. Target per seed adalah 538 kasus × 2 model = 1.076 keluaran. Catat selisih aktual dan status rerun.

- [ ] **QA-04 · Nilai respons dan rekomendasikan kandidat**
  - **Mulai saat** Gunakan hasil yang lulus QA-03.
  - **Kerjakan** Nilai contoh dengan rubrik dan ringkas hasil per kategori dan bahasa. Gunakan metrik relevan dari rancangan, seperti kepatuhan bahasa, ketepatan fakta dan ingatan, Distinct-1/2, serta ROUGE-L/BERTScore jika ada referensi dan sumber daya memadai. Kaitkan tabel loss/perplexity ke run yang sesuai.
  - **Selesai jika** Laporan menyertakan cakupan, kegagalan, keterbatasan, hasil E0 dan E3, dan alasan kandidat terpilih. Serahkan rekomendasi ke Debby dan Darel.

## Tugas v2: training ulang E3 dan eksperimen E1

Ditambahkan atas [keputusan ketua 9 Desember 2026](../RETRAIN-V2.md). Rekomendasi QA-04 dibatalkan karena E3 v1 tidak lulus banyak kasus dan dinilai lebih buruk daripada E0. Kasus khusus QA-01 tetap dikunci tanpa perubahan agar hasil v1 dan v2 sebanding.

- [ ] **QA-05 · Paket evaluasi tiga model dan kriteria lulus**
  - **Mulai saat** Gunakan QA-02, contoh kartu persona v2 dari DATA-05, dan test held-out v2 dari DATA-09 untuk penguncian.
  - **Kerjakan** Perluas runner dan manifest untuk E0, E1, dan E3-v2. Gunakan test held-out v2 untuk loss. Siapkan salinan buta tiga model dengan kunci di luar Git. Sebelum batch dijalankan, kunci kriteria lulus kandidat, misalnya kepatuhan aturan oleh penilai manusia tidak lebih rendah daripada E0, tidak ada penurunan pada kasus ID, dan rasio jawaban terpotong di batas token.
  - **Selesai jika** Darel menerima commit, manifest, konfigurasi, dan perintah run. Kriteria lulus tercatat dengan tanggal sebelum keluaran ML-08 ada.

- [ ] **QA-06 · Audit paket hasil ML-08**
  - **Mulai saat** Gunakan paket ML-08 dan manifest QA-05.
  - **Kerjakan** Lakukan pemeriksaan QA-03 untuk tiga model: pasangan kasus, model, dan seed; versi; status; prediksi hilang atau ganda; serta penyebut loss per sumber.
  - **Selesai jika** Cakupan 538 × 3 keluaran atau angka aktual dapat direkonsiliasi, dan daftar rerun dikembalikan ke Darel.

- [ ] **QA-07 · Penilaian manusia dan rekomendasi kandidat**
  - **Mulai saat** Gunakan hasil yang lulus QA-06.
  - **Kerjakan** Jalankan penilaian A/B buta oleh manusia dengan kriteria yang ditetapkan sebelum melihat jawaban. Cakupannya minimal 40 kasus persona dan 40 kasus kepatuhan peran per pasangan model, dengan dua penilai atau satu penilai ditambah cek silang 10 kasus. Lengkapi dengan metrik QA-04: PPL, ROUGE-L, Distinct, panjang jawaban, dan kepatuhan bahasa.
  - **Selesai jika** Laporan memuat hasil E0, E1, dan E3-v2 per kategori dan bahasa, kontribusi LIGHT (E3-v2 dibanding E1), keterbatasan, dan alasan kandidat terpilih menurut kriteria QA-05. Rekomendasi diserahkan ke Darel dan Debby.

[rancangan teknis](../RANCANGAN.md) · [kontrak dan format handoff](../KONTRAK.md) · [progres Yasser](../progres/yasser.md) · [log AI Yasser](../log-ai/yasser.md)

Catat status dan bukti di progres. Isi log AI jika AI benar-benar menambah atau mengubah kode.
