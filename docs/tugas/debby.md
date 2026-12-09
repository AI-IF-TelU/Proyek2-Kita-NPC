# Checklist Debby · Deployment & Software Engineer

Siapkan GGUF dan Ollama lokal untuk kandidat yang direkomendasikan, lalu buat simulator web dan panduan demo.

**Jalur tulis** `deployment/**` dan `app/**` dan dokumen pribadi yang terdaftar di [AGENTS.md](../../AGENTS.md). Deployment menggunakan Ollama lokal. Benchmark tetap milik Yasser dan eksekusi batch GPU tetap milik Darel.

## Brief untuk AI

Nyatakan anggota aktif, satu ID tugas, jalur yang boleh ditulis, dan tes yang akan membuktikan hasil sebelum mulai. Cocokkan identitas dan lingkup dengan aturan agen. Periksa masukan dan dependensi tugas. Jika belum tersedia, catat penghambat dan hubungi pemilik masukan melalui handoff tim.

> Saya Debby, Deployment & Software Engineer. Kerjakan DEP-01 saja sesuai checklist ini. Baca AGENTS.md dan rancangan proyek, periksa masukan, lalu ubah hanya jalur yang diizinkan untuk tugas ini. Laporkan keluaran, hasil tes, dan serah terima.

## Tugas dan kriteria selesai

- [ ] **DEP-01 · Terima dan verifikasi kandidat**
  - **Mulai saat** Gunakan rekomendasi QA-07 dan artefak paket ML-08. Rekomendasi QA-04 dibatalkan oleh [keputusan ketua](../RETRAIN-V2.md).
  - **Kerjakan** Cocokkan kandidat, revisi base, adapter dan model merged dari ML-08, tokenizer/template, checksum, dan lisensi. Tentukan kecocokan artefak dengan mesin demo dan alat ekspor.
  - **Selesai jika** Paket dapat diakses dan versinya cocok dengan laporan. Jika tidak cocok, kirim detail ke pemilik artefak sebelum ekspor.

- [ ] **DEP-02 · Ekspor GGUF dan muat di Ollama lokal**
  - **Mulai saat** Gunakan paket yang lulus DEP-01.
  - **Kerjakan** Ekspor kandidat ke GGUF sesuai perlakuannya, catat kuantisasi, versi alat, ukuran dan checksum, lalu buat Modelfile yang menjaga template yang benar. Coba pemuatan dan prompt singkat di Ollama lokal.
    - Buat GGUF untuk **E0 (dari base 16-bit ML-08) dan adapter terbaik (dari model merged ML-08)**. Jangan memakai `ollama pull` atau unduhan Hugging Face untuk E0, karena revisinya belum tentu `cdbee75f…`. Catat checksum sumber dan GGUF.
    - **Validasi setelah kuantisasi:** jalankan dev set perilaku QA-05 lewat Ollama (Q4_K_M) dengan penilai otomatis QA-05, lalu bandingkan skornya dengan hasil GPU. Penurunan besar dilaporkan ke Darel dan Yasser sebelum demo.
  - **Selesai jika** GGUF dapat dimuat dan merespons prompt berbahasa Inggris. Artefak dan Modelfile cocok dengan revisi kandidat. Catat perintah, versi, dan bukti smoke test.

- [ ] **DEP-03 · Bangun simulator web**
  - **Mulai saat** Gunakan model lokal yang lulus DEP-02 dan contoh persona yang ditetapkan untuk demo.
  - **Kerjakan** Hubungkan web ke Ollama lokal. Buat pilihan/persona NPC, input pemain, tampilan respons/riwayat, reset sesi, dan pesan galat saat Ollama berhenti. Pastikan reset membuat riwayat baru. Tampilkan **respons E0 dan adapter terbaik berdampingan** untuk pesan yang sama (sebelum dan sesudah fine-tuning). Model default mengikuti rekomendasi QA-07.
  - **Selesai jika** Lulus smoke test dialog berbahasa Inggris, persona, multi-turn, reset, dan penanganan Ollama berhenti. Catat pengujian pada mesin demo.

- [ ] **DEP-04 · Siapkan serah terima demo**
  - **Mulai saat** Gunakan hasil DEP-02 dan DEP-03.
  - **Kerjakan** Dokumentasikan kebutuhan mesin, versi, akses GGUF, cara menjalankan Ollama dan web, cara memeriksa koneksi, serta skenario demo singkat. Ukur latensi dan memori di laptop demo, dan siapkan perangkat cadangan jika terlalu lambat.
  - **Selesai jika** Anggota lain dapat mengikuti panduan di mesin demo dan mereproduksi alur dialog serta reset. Serahkan lokasi panduan, metadata GGUF, dan bukti uji ke tim.

## Tugas v2: training ulang E3 dan eksperimen E1

Ditambahkan atas [keputusan ketua 9 Desember 2026](../RETRAIN-V2.md). Kandidat demo dipilih ulang dari E0, E1, dan E3-v2 di QA-07. Model harus menerima `system` dengan bentuk yang sama seperti saat dilatih.

- [ ] **DEP-05 · Selaraskan template persona simulator dengan kartu persona v2**
  - **Mulai saat** Dikerjakan dalam blok Debby, setelah DEP-02 dan sebelum DEP-03 (langkah 14 di [alur pengerjaan](../RETRAIN-V2.md)). Gunakan contoh kartu dan validator v2 dari paket DATA-09, serta [arahan data v2](../ARAHAN-DATA-V2.md) bagian 1.
  - **Kerjakan** Susun persona demo di simulator dalam bentuk kartu kanonik: nama, peran, persona, aturan, pengetahuan, dunia, lawan bicara, instruksi bahasa (Inggris), dan gaya. Simulator v2 hanya berbahasa Inggris. Persona demo tidak boleh memakai NPC dari `evaluation/cases.jsonl`. Pastikan Modelfile tidak menimpa `system` dari simulator.
  - **Selesai jika** Kartu yang dikirim simulator lolos validator kartu v2 dari paket DATA-09, tanpa perlu konfirmasi terpisah dari Dianne. Contoh persona demo tercatat di jalur Debby.

- [ ] **DEP-06 · Bagian tutorial deployment**
  - **Mulai saat** Draf boleh mulai sejak DEP-05. Selesaikan setelah DEP-04.
  - **Kerjakan** Tulis `docs/tutorial/04-deployment.md` sesuai [keputusan](../RETRAIN-V2.md) bagian "Tutorial dan bukti". Isinya:
    - ekspor dan kuantisasi GGUF;
    - Modelfile;
    - instalasi Ollama;
    - menjalankan simulator;
    - screenshot demo sebelum dan sesudah fine-tuning;
    - hasil validasi kuantisasi dan latensi;
    - error yang pernah muncul dan cara mengatasinya.
  - **Selesai jika** Anggota lain bisa menjalankan demo dari bagian ini di mesinnya, dan Yasser menerimanya di QA-08.

[rancangan teknis](../RANCANGAN.md) · [kontrak dan format handoff](../KONTRAK.md) · [progres Debby](../progres/debby.md) · [log AI Debby](../log-ai/debby.md)

Catat status dan bukti di progres. Isi log AI jika AI benar-benar menambah atau mengubah kode.
