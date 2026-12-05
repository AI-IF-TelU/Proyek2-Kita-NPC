# Checklist Yasser · Evaluation & QA

Jalur tulis `evaluation/**` dan dokumen pribadi yang terdaftar di [AGENTS.md](../../AGENTS.md). Catat bukti di [progres Yasser](../progres/yasser.md) dan gunakan [log AI Yasser](../log-ai/yasser.md) bila kode berubah dengan bantuan AI.

- [ ] **QA-01 · Rancang benchmark.** Siapkan 10 NPC baru dan peta cakupan untuk 100 kasus EN + 100 kasus ID. Gunakan lima kategori dan dokumentasikan expected behavior, format pesan, dan contoh per kategori. Selesai jika ID unik, cakupan terhitung, dan kriteria skor bisa diterapkan.
- [ ] **QA-02 · Siapkan skrip dan kunci protokol.** Buat skrip batch inference dan test loss/perplexity, rubrik, konfigurasi decoding, versi manifest, dan skema output. Verifikasi pemisahan jawaban referensi dan expected behavior dari prompt generasi serta pembobotan loss per token assistant. Uji dengan fixture atau validasi. Selesai jika paket mencakup test Dianne dan diserahkan ke Darel dengan instruksi eksekusi.
- [ ] **QA-03 · Audit kelengkapan hasil GPU.** Cocokkan ID kasus, E0 dan E3, seed, jumlah prediksi, kegagalan, dan ringkasan loss dengan paket yang dikunci. Selesai jika keluaran dapat direkonsiliasi dan rerun yang diperlukan tercatat sebagai handoff ke Darel.
- [ ] **QA-04 · Nilai dan rekomendasikan model.** Nilai hasil di laptop biasa. Laporkan metrik teks, rubrik per bahasa/kategori, loss/perplexity, cakupan, trade-off, dan keterbatasan. Selesai jika tabel bisa ditelusuri ke run dan rekomendasi beserta alasannya diterima Debby.

Darel menjalankan batch GPU. Evaluasi hasil tidak memerlukan remote Ollama API. Lihat konfigurasi dan skema di [rancangan teknis](../RANCANGAN.md).
