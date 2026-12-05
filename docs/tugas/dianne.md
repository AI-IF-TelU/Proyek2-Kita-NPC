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

[rancangan teknis](../RANCANGAN.md) · [kontrak dan format handoff](../KONTRAK.md) · [progres Dianne](../progres/dianne.md) · [log AI Dianne](../log-ai/dianne.md)

Catat status dan bukti di progres. Isi log AI jika AI benar-benar menambah atau mengubah kode.
