# Checklist Darel · ML Engineer

Jalur tulis `training/**` dan dokumen pribadi yang terdaftar di [AGENTS.md](../../AGENTS.md). Catat bukti di [progres Darel](../progres/darel.md) dan gunakan [log AI Darel](../log-ai/darel.md) bila kode berubah dengan bantuan AI.

- [ ] **ML-01 · Verifikasi GPU dan lingkungan.** Catat revisi Qwen3-4B-Instruct-2507, versi Unsloth/TRL dan perangkat, serta uji SFT QLoRA 4-bit pada GPU 16 GB. Selesai jika konfigurasi smoke run dapat diulang dan puncak VRAM tercatat.
- [ ] **ML-02 · Kunci protokol E0 dan E3.** Validasi handoff train/validasi Dianne. Tetapkan cara menghitung token target, anggaran pelatihan E3, aturan sampling sumber, batas inferensi yang sama untuk dua model, serta aturan pemilihan checkpoint dari validasi. Selesai jika konfigurasi dan anggaran dapat ditinjau sebelum latihan penuh.
- [ ] **ML-03 · Latih dan verifikasi adapter gabungan.** Siapkan E0 tanpa training dan latih E3 dengan gabungan NPC-Dialogue v2 + LIGHT. Selesai jika adapter E3 dapat dimuat, konfigurasi dan revisinya tercatat, beserta log loss validasi, token aktual, dan komposisi data per sumber.
- [ ] **ML-04 · Jalankan batch GPU.** Terima commit dan paket uji versi terkunci dari Yasser. Jalankan inferensi E0 dan E3 serta test loss/perplexity dengan pengaturan yang sama. Selesai jika `predictions.jsonl`, `test_loss_results.csv`, metadata, dan kegagalan lengkap serta diterima Yasser.
- [ ] **ML-05 · Serahkan model terpilih.** Setelah rekomendasi Yasser, berikan Debby versi model dasar, adapter bila relevan, template, dan checksum. Selesai jika Debby mengonfirmasi paket dapat diakses dan versinya cocok.

Darel menjalankan skrip `evaluation/**` versi yang diserahkan. Jika eksekusi mengungkap masalah di skrip, buat handoff ke Yasser. Format hasil ada di [rancangan teknis](../RANCANGAN.md).
