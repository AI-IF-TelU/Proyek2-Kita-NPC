# Checklist Debby · Deployment & Software Engineer

Siapkan GGUF dan Ollama lokal untuk kandidat yang direkomendasikan, lalu buat simulator web dan panduan demo.

**Jalur tulis** `deployment/**` dan `app/**` dan dokumen pribadi yang terdaftar di [AGENTS.md](../../AGENTS.md). Deployment menggunakan Ollama lokal. Benchmark tetap milik Yasser dan eksekusi batch GPU tetap milik Darel.

## Brief untuk AI

Nyatakan anggota aktif, satu ID tugas, jalur yang boleh ditulis, dan tes yang akan membuktikan hasil sebelum mulai. Cocokkan identitas dan lingkup dengan aturan agen. Periksa masukan dan dependensi tugas. Jika belum tersedia, catat penghambat dan hubungi pemilik masukan melalui handoff tim.

> Saya Debby, Deployment & Software Engineer. Kerjakan DEP-01 saja sesuai checklist ini. Baca AGENTS.md dan rancangan proyek, periksa masukan, lalu ubah hanya jalur yang diizinkan untuk tugas ini. Laporkan keluaran, hasil tes, dan serah terima.

## Tugas dan kriteria selesai

- [ ] **DEP-01 · Terima dan verifikasi kandidat**
  - **Mulai saat** Terdiri dari dua tahap:
    - **Tahap sementara (paralel):** Gunakan paket sementara dari Darel (**E0** base 16-bit revisi `cdbee75f…` + adapter **E3-v2** dari ML-06) agar pipeline deployment bisa dikerjakan selagi perbaikan model **E4** ([RETRAIN-V3](../RETRAIN-V3.md)) berjalan.
    - **Tahap final:** Gunakan rekomendasi akhir QA-07/ML-12 (**E4** atau rencana cadangan **E0** Fase C) dan artefak paket final dari Darel.
  - **Kerjakan** Cocokkan kandidat, revisi base, adapter dan model merged, tokenizer/template, checksum, dan lisensi. Tentukan kecocokan artefak dengan mesin demo dan alat ekspor.
  - **Selesai jika** Paket sementara maupun paket final dapat diakses dan versinya cocok dengan laporan. Jika tidak cocok, kirim detail ke pemilik artefak sebelum ekspor.

- [ ] **DEP-02 · Ekspor GGUF dan muat di Ollama lokal (hot-swappable)**
  - **Mulai saat** Gunakan paket yang lulus DEP-01 (boleh mulai dengan paket sementara E0 + E3-v2, lalu ulangi ekspor saat paket final tiba).
  - **Kerjakan** Ekspor kandidat ke GGUF sesuai perlakuannya, catat kuantisasi, versi alat, ukuran dan checksum, lalu buat Modelfile yang menjaga template yang benar (**tidak** menimpa `SYSTEM`).
    - Buat GGUF untuk **E0 (dari base 16-bit Darel)** dan **adapter aktif (sementara E3-v2, lalu final E4/terbaik dari model merged)**. Jangan memakai `ollama pull` atau unduhan Hugging Face untuk E0, karena revisinya belum tentu `cdbee75f…`. Catat checksum sumber dan GGUF.
    - **Rancang konfigurasi model agar hot-swappable:** pisahkan definisi model dari kode simulator (mis. file konfigurasi `deployment/models.json` atau env var dengan alias stabil di Ollama seperti `kita-npc-e0` dan `kita-npc-ft`), sehingga penggantian E3-v2 ke E4 (atau mode cadangan E0) di akhir cukup mengganti GGUF + `ollama create` + metadata/checksum tanpa mengubah kode UI.
    - **Validasi setelah kuantisasi:** jalankan dev set perilaku QA-05 lewat Ollama (Q4_K_M) dengan penilai otomatis QA-05, lalu bandingkan skornya dengan hasil GPU. Boleh diuji coba dulu pada E3-v2 untuk memastikan skrip jalan, dan **wajib dijalankan penuh pada kandidat final** sebelum demo. Penurunan besar dilaporkan ke Darel dan Yasser sebelum demo.
  - **Selesai jika** GGUF dapat dimuat dan merespons prompt berbahasa Inggris, swap model berjalan tanpa ubah kode simulator, serta artefak dan Modelfile cocok dengan revisi kandidat. Catat perintah, versi, dan bukti smoke test.

- [ ] **DEP-03 · Bangun simulator web (Preset Karakter + Panggung Visual & Bubble Dialog)**
  - **Mulai saat** Gunakan model lokal yang lulus DEP-02 tahap sementara dan preset kartu persona v2 dari DEP-05.
  - **Kerjakan** Hubungkan web ke Ollama lokal melalui konfigurasi model yang bisa diganti (hot-swappable). Stack yang disarankan adalah **Streamlit** (`app/app.py`, panggung visual via HTML/CSS inline, Compare Mode via `st.columns(2)` + `st.chat_message`, Kartu Persona v2 via `st.expander`), namun stack web ringan lain tetap diperbolehkan bila lebih nyaman. Kerjakan berurutan berdasarkan prioritas:
    - **Prioritas 1 (MVP fungsional):** pemilih **preset karakter** (minimal 2 preset awal dari DEP-05), panel *collapsible* **"Lihat Kartu Persona v2"**, input pemain, tampilan percakapan **bubble dialog**, **Mode Bandingkan (default demo: respons E0 dan adapter aktif berdampingan)** untuk pesan yang sama, **Mode Roleplay (1 model aktif)**, dukungan multi-turn, **reset sesi** (membuat riwayat baru), dan **pesan galat** jelas saat Ollama berhenti. Model default mengikuti rekomendasi akhir (atau E0 jika Fase C).
    - **Prioritas 2 (layer visual):** panggung visual di atas area chat berisi **background tempat** sesuai preset dan **sprite/portrait statis NPC & Player** (1 set statis per preset, bebas lisensi/tercatat sumbernya), serta portrait kecil NPC dan info latensi pada bubble dialog.
  - **Selesai jika** Lulus smoke test dialog berbahasa Inggris, preset persona, kedua mode dialog (Bandingkan & Roleplay), multi-turn, reset sesi, swap model E3-v2 → kandidat final, dan penanganan Ollama berhenti. Catat pengujian pada mesin demo.

- [ ] **DEP-04 · Siapkan serah terima demo**
  - **Mulai saat** Gunakan hasil DEP-02 dan DEP-03 (termasuk setelah swap ke model final).
  - **Kerjakan** Dokumentasikan kebutuhan mesin, versi, akses GGUF, cara menjalankan Ollama dan web, **langkah swap model** ke kandidat final, cara memeriksa koneksi, serta skenario demo singkat. Ukur latensi dan memori **final** di laptop demo setelah model final terpasang, dan siapkan perangkat cadangan jika terlalu lambat.
  - **Selesai jika** Anggota lain dapat mengikuti panduan di mesin demo dan mereproduksi alur dialog, swap model, serta reset. Serahkan lokasi panduan, metadata GGUF final, dan bukti uji ke tim.

## Tugas v2 & v3: deployment paralel sementara (E3-v2) dan swap model final

Ditambahkan atas [keputusan ketua 9 Desember 2026](../RETRAIN-V2.md) dan disesuaikan atas **keputusan ketua 13 Desember 2026 (Darel)** seiring perbaikan model **E4** ([RETRAIN-V3](../RETRAIN-V3.md)). Karena waktu terbatas dan model fine-tuning sebelumnya belum memuaskan, deployment dikerjakan paralel memakai **E0 + E3-v2** sebagai model sementara dengan arsitektur **hot-swappable** agar dapat ditukar ke **E4** (atau rencana cadangan **E0** Fase C) di akhir tanpa mengubah kode simulator. Model harus menerima `system` dengan bentuk yang sama seperti saat dilatih.

- [ ] **DEP-05 · Selaraskan preset karakter simulator dengan kartu persona v2**
  - **Mulai saat** Dikerjakan dalam blok Debby, setelah DEP-02 tahap sementara dan sebelum DEP-03. Gunakan contoh kartu dan validator v2 dari paket DATA-09, serta [arahan data v2](../ARAHAN-DATA-V2.md) bagian 1.
  - **Kerjakan** Susun **minimal 2 preset karakter demo awal (Bartender dan Blacksmith)** dengan persona teratur di simulator dalam bentuk kartu kanonik: nama, peran, persona, aturan, pengetahuan, dunia, lawan bicara, instruksi bahasa (Inggris), dan gaya. Simpan di file konfigurasi JSON (mis. `app/presets/characters.json`) beserta metadata lokasi dan aset visualnya (background & sprite) agar penambahan preset baru cukup menambah entri JSON dan gambar tanpa mengubah kode aplikasi. Simulator v2 hanya berbahasa Inggris. Persona demo **tidak boleh** memakai NPC atau entitas dari `evaluation/cases.jsonl`. Pastikan Modelfile tidak menimpa `system` dari simulator.
  - **Selesai jika** Seluruh preset kartu yang dikirim simulator lolos validator kartu v2 (`card_v2.py`) dari paket DATA-09, tanpa perlu konfirmasi terpisah dari Dianne. Contoh preset persona demo tercatat di jalur Debby.

- [ ] **DEP-06 · Bagian tutorial deployment**
  - **Mulai saat** Draf boleh mulai sejak DEP-05. Selesaikan setelah DEP-04 (menggunakan model final).
  - **Kerjakan** Tulis `docs/tutorial/04-deployment.md` sesuai [keputusan](../RETRAIN-V2.md) bagian "Tutorial dan bukti". Isinya:
    - ekspor dan kuantisasi GGUF (termasuk mekanisme swap model sementara ke final);
    - Modelfile (tanpa menimpa `SYSTEM`);
    - instalasi Ollama;
    - menjalankan simulator (preset karakter, panggung visual, dan mode Bandingkan vs Roleplay);
    - **screenshot demo akhir** sebelum (E0) dan sesudah fine-tuning (model final);
    - **hasil validasi kuantisasi dan latensi final**;
    - error yang pernah muncul dan cara mengatasinya.
  - **Selesai jika** Anggota lain bisa menjalankan demo dari bagian ini di mesinnya, dan Yasser menerimanya di QA-08.

[rancangan teknis](../RANCANGAN.md) · [kontrak dan format handoff](../KONTRAK.md) · [progres Debby](../progres/debby.md) · [log AI Debby](../log-ai/debby.md)

Catat status dan bukti di progres. Isi log AI jika AI benar-benar menambah atau mengubah kode.
