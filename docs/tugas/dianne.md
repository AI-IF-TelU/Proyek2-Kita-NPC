# Checklist Dianne · Data Engineer

Jalur tulis `data/**` dan dokumen pribadi yang terdaftar di [AGENTS.md](../../AGENTS.md). Catat bukti di [progres Dianne](../progres/dianne.md) dan gunakan [log AI Dianne](../log-ai/dianne.md) bila kode berubah dengan bantuan AI.

- [ ] **DATA-01 · Verifikasi sumber dan izin.** Catat sumber, revisi, lisensi, batas redistribusi, jumlah asli, dan skema untuk NPC-Dialogue v2 serta LIGHT. Selesai jika manifest dapat ditelusuri ke dua sumber dan batas akses jelas.
- [ ] **DATA-02 · Seragamkan percakapan.** Bentuk `messages` system/user/assistant dan ID stabil. Pertahankan konteks persona, dunia, dan urutan turn. Dokumentasikan pemilihan target dialog LIGHT serta perlakuan atas aksi dan emote. Selesai jika validator lulus pada contoh valid dan menolak contoh cacat.
- [ ] **DATA-03 · Siapkan split dan cegah kebocoran.** Deduplicate percakapan dan cek kelompok persona serta duplikat dekat antarsplit dan lintas sumber. Target train NPC 1.350 dan LIGHT 2.700. Target validasi 169 + 169 dan test 169 + 169. Selesai jika split dapat diulang dari seed dan revisi, angka aktual tercatat, serta hasil audit dilampirkan.
- [ ] **DATA-04 · Kunci dan serahkan versi.** Berikan train/validasi dan manifest kepada Darel. Berikan test terkunci dengan referensi dan manifest kepada Yasser. Selesai jika kedua penerima mengonfirmasi versi, skema, jumlah, dan akses.

Lihat [rancangan teknis](../RANCANGAN.md) untuk kontrak skema dan artefak. Skrip training dikerjakan Darel dan skrip evaluasi dikerjakan Yasser.
