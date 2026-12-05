# Checklist Debby · Deployment & Software Engineer

Jalur tulis `deployment/**` dan `app/**` serta dokumen pribadi yang terdaftar di [AGENTS.md](../../AGENTS.md). Catat bukti di [progres Debby](../progres/debby.md) dan gunakan [log AI Debby](../log-ai/debby.md) bila kode berubah dengan bantuan AI.

- [ ] **DEP-01 · Verifikasi handoff kandidat.** Periksa rekomendasi Yasser, revisi model dasar, adapter bila relevan, template, checksum, dan lisensi. Selesai jika sumber yang akan diekspor dapat diakses dan versinya cocok dengan evaluasi.
- [ ] **DEP-02 · Ekspor GGUF dan verifikasi Ollama lokal.** Ikuti prosedur ekspor untuk kandidat terpilih, catat kuantisasi serta versi alat, dan siapkan Modelfile. Selesai jika GGUF dapat dimuat dan smoke test lokal menghasilkan respons dengan template yang benar.
- [ ] **DEP-03 · Buat simulator web.** Hubungkan simulator ke Ollama lokal dan tampilkan persona NPC, riwayat percakapan, serta reset sesi. Tangani kegagalan karena Ollama berhenti. Selesai jika alur EN/ID dan multi-turn berfungsi di mesin demo.
- [ ] **DEP-04 · Serahkan panduan demo.** Dokumentasikan kebutuhan mesin, versi, langkah menjalankan, contoh demo, dan bukti smoke test. Selesai jika anggota lain dapat menjalankan demo mengikuti panduan.

Ollama dipakai untuk demo lokal. Yasser memegang benchmark dan Darel menjalankan batch GPU sesuai [rancangan teknis](../RANCANGAN.md).
