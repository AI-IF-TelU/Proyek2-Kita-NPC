# Checklist Dianne · Data Engineer

Siapkan dataset gabungan NPC-Dialogue v2 + LIGHT agar Darel dapat melatih E3 dan Yasser mendapat test terkunci.

**Jalur tulis** `data/**` dan dokumen pribadi yang terdaftar di [AGENTS.md](../../AGENTS.md). Jika hasil perlu ditangani di kode training atau evaluasi, serahkan temuan ke Darel atau Yasser.

## Brief untuk AI

Nyatakan anggota aktif, satu ID tugas, jalur yang boleh ditulis, dan tes yang akan membuktikan hasil sebelum mulai. Cocokkan identitas dan lingkup dengan aturan agen. Periksa masukan dan dependensi tugas. Jika belum tersedia, catat penghambat dan hubungi pemilik masukan melalui handoff tim.

> Saya Dianne, Data Engineer. Kerjakan DATA-01 saja sesuai checklist ini. Baca AGENTS.md dan rancangan proyek, periksa masukan, lalu ubah hanya jalur yang diizinkan untuk tugas ini. Laporkan keluaran, hasil tes, dan serah terima.

## Tugas dan kriteria selesai

- [ ] **DATA-01 · Audit dua sumber data**
  - **Mulai saat** Mulai dari rujukan dataset di rancangan teknis.
  - **Kerjakan** Identifikasi berkas dan split asli, periksa revisi, lisensi dan izin berbagi, lalu ambil contoh kecil untuk memetakan kolom dan kasus cacat.
  - **Selesai jika** Inventaris sumber berisi URL, revisi/checksum, lisensi, jumlah awal per split, skema sumber, dan batas akses. Jika izin distribusi belum jelas, catat penghambat.

- [ ] **DATA-02 · Normalisasi dialog dan buat validator**
  - **Mulai saat** Gunakan hasil DATA-01 dan contoh kecil dari kedua sumber.
  - **Kerjakan** Petakan persona dan konteks dunia ke `system`, dialog pemain ke `user`, serta respons NPC target ke `assistant`. Pertahankan riwayat dan tetapkan aturan untuk aksi/emote LIGHT. Buat ID yang stabil dan simpan asal setiap baris.
  - **Selesai jika** JSONL mengikuti `example_id`, `source`, `conversation_id`, `split`, dan `messages`. Validator menerima contoh valid dari kedua sumber dan menolak role salah, ID duplikat, pesan kosong, atau baris tanpa target assistant.

- [ ] **DATA-03 · Bersihkan kebocoran dan bentuk split**
  - **Mulai saat** Gunakan hasil normalisasi DATA-02.
  - **Kerjakan** Kelompokkan percakapan, persona berulang, dan duplikat dekat sebelum membagi. Periksa overlap antarsplit dan lintas sumber. Jaga batas split resmi LIGHT jika tersedia. Dengan seed tercatat, targetkan NPC 1.350/169/169 dan LIGHT 2.700/169/169 untuk train/validasi/test.
  - **Selesai jika** Manifest mencatat angka aktual dan alasan deviasi. Pengulangan dengan input dan seed yang sama menghasilkan split yang sama. Audit menunjukkan tidak ada overlap terdeteksi untuk kriteria yang dicatat. Sepakati deviasi material sebelum penguncian.

- [ ] **DATA-04 · Kunci versi dan serahkan dua paket**
  - **Mulai saat** Gunakan split yang lulus DATA-03.
  - **Kerjakan** Bekukan manifest dan checksum. Serahkan 4.050 train dan 338 validasi sebagai target kepada Darel. Serahkan 338 test held-out sebagai target, beserta referensi jawaban, kepada Yasser. Sediakan skema, instruksi akses tim, batas lisensi, dan audit.
  - **Selesai jika** Darel dan Yasser mengonfirmasi versi, skema, jumlah aktual, checksum dan akses sesuai paket masing-masing. Simpan bukti pada progres.

## Tugas v2: training ulang E3 dan eksperimen E1

Ditambahkan atas [keputusan ketua 9 Desember 2026](../RETRAIN-V2.md). Bentuk data yang dituju dan kriteria penerimaannya ada di [arahan data v2](../ARAHAN-DATA-V2.md). `data-v1.0` tetap dikunci dan tidak diubah; semua keluaran v2 diberi versi baru.

- [ ] **DATA-05 · Kartu persona kanonik dan normalisasi v2**
  - **Mulai saat** Gunakan keluaran DATA-02 v1.0, `Generated_info.jsonl` NPC v2, dan arahan data v2 bagian 1–2.
  - **Kerjakan** Render kedua sumber ke kartu persona kanonik bahasa Inggris dengan 3 varian. Buang boilerplate NPC v2, tambahkan field `language` dan penanda `loss`, seragamkan aksi ke `*…*`, lalu perbarui validator ke skema v2. Kirim kartu final sebagai contoh JSON ke Yasser untuk QA-05. Debby menerimanya nanti dalam paket DATA-09.
  - **Selesai jika** Validator v2 menerima semua baris dan menolak `loss` pada role selain assistant, baris tanpa target `loss: true`, dan `language` selain `en`. Render ulang menghasilkan berkas yang byte-identik. Yasser mengonfirmasi bentuk kartu.

- [ ] **DATA-06 · Seleksi mutu LIGHT dan penanda target**
  - **Mulai saat** Gunakan keluaran DATA-05.
  - **Kerjakan** Tandai giliran LIGHT yang tidak layak menjadi target sesuai arahan bagian 2–3. Hitung skor grounding per dialog dan urutkan train LIGHT. Terapkan aturan penanda yang sama pada valid dan test LIGHT tanpa mengubah keanggotaannya.
  - **Selesai jika** Peringkat lengkap dan statistik porsi LIGHT per giliran dan token untuk setiap potongan diserahkan ke Darel. Jumlah giliran `loss: false` tercatat per alasan.

- [x] **DATA-07 · Dibatalkan**
  - Proyek v2 difokuskan pada bahasa Inggris ([keputusan](../RETRAIN-V2.md) nomor 7), sehingga terjemahan ke bahasa Indonesia tidak dikerjakan. ID tugas ini tetap dipakai agar rujukan lama tidak bergeser.

- [ ] **DATA-08 · Data kepatuhan aturan (untuk E3-v2)**
  - **Mulai saat** Gunakan keluaran DATA-05 dan dev set perilaku QA-05 untuk audit K7.
  - **Kerjakan**
    - Tulis skrip dan prompt generator di `data/**` sesuai arahan bagian 5, dengan generator Qwen3-4B-Instruct-2507 @ `cdbee75f…`.
    - Darel menjalankan skrip itu di PC GPU, lalu mengembalikan keluaran mentahnya.
    - Terapkan filter otomatis dan render hasilnya ke kartu kanonik.
  - **Selesai jika**
    - Jumlahnya paling banyak 15% giliran `loss: true` train E3-v2, dan semuanya berbahasa Inggris.
    - Filter otomatis tercatat per alasan.
    - Audit K7 terhadap `evaluation/cases.jsonl` dan dev set bernilai 0.
    - Generator, revisi, prompt, dan seed tercatat.

- [ ] **DATA-09 · Split v2, audit kebocoran, dan kunci `data-v2.0`**
  - **Mulai saat** Gunakan DATA-06 dan DATA-08.
  - **Kerjakan**
    - Pertahankan `conversation_id` valid dan test v1.0.
    - Jalankan K1–K6 dan K7 untuk semua sumber.
    - Bekukan manifest, checksum, dan statistik wajib arahan bagian 7.
    - Siapkan paket E1 (NPC v2 saja), paket E3-v2, test held-out v2, dan contoh kartu.
    - Buat **grafik analisis data** (PNG): distribusi panjang giliran per sumber, porsi sumber, serta jumlah data yang dibuang per alasan di DATA-06 dan DATA-08.
    - Simpan paket dan keluaran DATA-08 di penyimpanan tim dengan checksum.
  - **Selesai jika** K1–K7 bernilai 0 antarsplit dan kriteria penerimaan arahan terpenuhi. Darel menerima train/valid E1 dan E3-v2, Yasser menerima test v2, dan contoh kartu beserta validator v2 disimpan di paket untuk DEP-05. Penerimaan dicatat di progres masing-masing.

- [ ] **DATA-10 · Bagian tutorial data**
  - **Mulai saat** Draf boleh mulai sejak DATA-05. Selesaikan setelah DATA-09.
  - **Kerjakan** Tulis `docs/tutorial/01-data.md` sesuai [keputusan](../RETRAIN-V2.md) bagian "Tutorial dan bukti". Isinya:
    - sumber data dan sitasinya;
    - skema dan kartu persona;
    - langkah normalisasi;
    - seleksi LIGHT;
    - DATA-08;
    - split dan audit kebocoran;
    - grafik DATA-09;
    - error yang pernah muncul dan cara mengatasinya.
  - **Selesai jika** Anggota lain bisa membangun ulang `data-v2.0` dari bagian ini, checksum-nya cocok (kecuali keluaran model yang diambil dari penyimpanan tim), dan Yasser menerimanya di QA-08.

[rancangan teknis](../RANCANGAN.md) · [kontrak dan format handoff](../KONTRAK.md) · [progres Dianne](../progres/dianne.md) · [log AI Dianne](../log-ai/dianne.md)

Catat status dan bukti di progres. Isi log AI jika AI benar-benar menambah atau mengubah kode.
