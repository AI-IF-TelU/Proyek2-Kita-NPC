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

- [ ] **QA-05 · Paket evaluasi tiga model, dev set perilaku, dan kriteria lulus**
  - **Mulai saat** Gunakan QA-02 dan contoh kartu persona v2 dari DATA-05. Penguncian test held-out menunggu DATA-09.
  - **Kerjakan**
    - **Dev set perilaku.** Susun sekitar 40 prompt dengan NPC baru, di luar `cases.jsonl`, dalam bentuk kartu v2. Semuanya berbahasa Inggris, mencakup pancingan melanggar aturan, permintaan keluar peran, dan pertanyaan biasa. Serahkan lebih awal ke Darel (probe ML-05, pilot ML-06) dan ke Dianne (audit K7). Dev set ini tidak dikunci.
    - **Penilaian otomatis tanpa manusia:**
      - Kategori knowledge, world, memory, dan role dinilai dengan pencocokan `expected_behavior` (normalisasi huruf dan tanda baca, ditambah daftar sinonim yang dikunci).
      - Kategori persona dinilai oleh penilai AI dengan prompt dan model yang dikunci, hasilnya OK / Tidak OK, tanpa label model. Penilainya **bukan keluarga Qwen3**: model terbuka sekitar 7–9B dari keluarga lain (misalnya Gemma 2 9B atau Llama 3.1 8B, Q4) yang dijalankan lokal lewat Ollama, dengan digest yang dikunci.
      - Ditambah cek otomatis: jawaban berbahasa Inggris, frasa keluar peran, panjang, dan jawaban yang terpotong di batas token.
    - **Render kasus EN ke kartu v2.** Petakan `system` setiap kasus EN ke kartu persona v2 dari DATA-05 secara deterministik:
      - nama dan peran → `You are {name}, {role}.`;
      - kebiasaan → `Rules you always follow`;
      - barang warisan dan fakta karakter → `Knowledge`;
      - syarat masuk dan fakta dunia → `World`;
      - instruksi bahasa → `Reply in English. …`.

      Gunakan varian 1 untuk semua kasus. Simpan hasil render di manifest beserta checksum, tanpa mengubah `cases.jsonl`. Isi `messages` pemain, `expected_behavior`, dan rubrik tidak berubah. Uji pemetaannya dengan validator kartu v2 dari DATA-05.
    - Perluas runner dan manifest untuk E0, E1, dan E3-v2, dan gunakan test held-out v2 untuk loss. Pakai hanya 100 kasus khusus EN (kasus ID dikeluarkan lewat filter bahasa di manifest, tanpa mengubah `cases.jsonl`), dan tambahkan seed kedua untuk kasus tersebut.
    - Sebelum batch dijalankan, kunci kriteria lulus kandidat dan ambang go/no-go pilot. Contohnya: rasio OK tidak lebih rendah daripada E0, tidak ada kategori yang turun tajam, dan rasio jawaban terpotong rendah.
  - **Selesai jika**
    - Darel menerima commit, manifest, konfigurasi, dev set, dan perintah run.
    - Penilai otomatis teruji dengan fixture.
    - Semua 100 kasus EN yang sudah dirender lolos validator kartu v2, dan isinya bisa dilacak balik ke kasus aslinya.
    - Kriteria lulus tercatat dengan tanggal sebelum keluaran ML-07 ada.

- [ ] **QA-06 · Audit paket hasil ML-07**
  - **Mulai saat** Gunakan paket ML-07 dan manifest QA-05.
  - **Kerjakan** Lakukan pemeriksaan QA-03 untuk tiga model: pasangan kasus, model, dan seed; versi; status; prediksi hilang atau ganda; serta penyebut loss per sumber.
  - **Selesai jika** Cakupan 438 × 3 + 100 × 3 = 1.614 keluaran atau angka aktual dapat direkonsiliasi, dan daftar rerun dikembalikan ke Darel.

- [ ] **QA-07 · Penilaian otomatis dan rekomendasi kandidat**
  - **Mulai saat** Gunakan hasil yang lulus QA-06.
  - **Kerjakan**
    - Jalankan penilaian otomatis QA-05 pada **semua** 100 kasus khusus EN untuk ketiga model dan kedua seed. Tidak ada penilaian manusia.
    - Uji beda berpasangan sederhana (misalnya uji McNemar pada OK / Tidak OK) untuk E1 dan E3-v2 terhadap E0.
    - Lengkapi dengan metrik QA-04: PPL held-out v2, ROUGE-L, Distinct, panjang jawaban, dan jawaban berbahasa Inggris.
  - **Selesai jika** Laporan memuat:
    - hasil E0, E1, dan E3-v2 per kategori;
    - kontribusi LIGHT dan data kepatuhan aturan (E3-v2 dibanding E1);
    - keterbatasan penilai otomatis, dan deviasi dari rancangan awal (penilaian manusia buta diganti penilaian otomatis, dan bahasa Indonesia di luar lingkup v2);
    - grafik perbandingan per kategori;
    - alasan kandidat terpilih menurut kriteria QA-05.

    Rekomendasi diserahkan ke Darel (ML-08) dan Debby.

- [ ] **QA-08 · Satukan tutorial dan uji replikasi**
  - **Mulai saat** Draf `docs/tutorial/README.md` dan `03-evaluasi.md` boleh mulai sejak QA-05. Penyatuan dilakukan setelah DATA-10, ML-09, dan DEP-06.
  - **Kerjakan**
    - Tulis pengantar, diagram arsitektur dan alur, daftar isi, serta bagian evaluasi.
    - Samakan gaya seluruh bagian dan periksa semua tautan dan gambar.
    - Minta satu anggota yang bukan penulis bagian tersebut mengikuti tutorial dari nol di mesin bersih, minimal sampai model berjalan di Ollama, lalu catat langkah yang macet.
    - Pilih format publikasi sesuai panduan tugas (Markdown/PDF, slide, video, atau blog).
  - **Selesai jika**
    - Uji replikasi lulus, atau setiap langkah yang macet sudah diperbaiki pemilik bagiannya.
    - Tutorial memuat arsitektur, screenshot, grafik, troubleshooting, pembagian peran keempat anggota, dan deviasi dari rancangan.

[rancangan teknis](../RANCANGAN.md) · [kontrak dan format handoff](../KONTRAK.md) · [progres Yasser](../progres/yasser.md) · [log AI Yasser](../log-ai/yasser.md)

Catat status dan bukti di progres. Isi log AI jika AI benar-benar menambah atau mengubah kode.
