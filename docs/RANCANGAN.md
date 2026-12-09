# Rancangan teknis

## Data dan pembagian

Jumlah berikut adalah target awal setelah pembersihan dan pemeriksaan kebocoran. Satu unit adalah satu percakapan sumber, dengan satu target respons per unit pada pengujian awal.

| Sumber | Train | Validasi | Test |
| --- | ---: | ---: | ---: |
| NPC-Dialogue v2 | 1.350 | 169 | 169 |
| LIGHT | 2.700 | 169 | 169 |
| Gabungan | 4.050 | 338 | 338 |

Dianne membekukan manifest dan skema JSONL. Setiap record melacak `example_id`, `source`, `conversation_id`, `split`, dan `messages` dengan peran `system`, `user`, `assistant`. Persona dan konteks dunia masuk ke `system`. Pilih satu karakter target untuk sampel LIGHT dan dokumentasikan perlakuan atas aksi dan emote. Jaga percakapan atau kelompok persona berulang dan duplikat dekat dari penyeberangan antarsplit, termasuk lintas sumber. Untuk LIGHT, pertahankan batas split resmi bila memakai distribusi dengan split bawaan. Jika pembersihan atau ketentuan lisensi membuat target tidak tercapai, catat angka nyata dan sepakati revisinya sebelum mengunci data.

Rujukan data mencakup [NPC-Dialogue v2](https://huggingface.co/datasets/chimbiwide/NPC-Dialogue_v2), [proyek LIGHT](https://parl.ai/projects/light/), dan [distribusi kandidat LIGHT](https://huggingface.co/datasets/dap-exp/light_dialog). Verifikasi sumber, revisi, lisensi, dan izin redistribusi distribusi yang akhirnya dipakai.

## Pelatihan dan eksperimen

Gunakan model dasar `Qwen/Qwen3-4B-Instruct-2507` pada satu GPU 16 GB. E3 memakai SFT QLoRA 4-bit dengan Unsloth dan TRL. Mulai dengan uji kelayakan VRAM. Kunci revisi model dan konfigurasi efektif sebelum pelatihan.

| ID | Perlakuan | Masukan pelatihan |
| --- | --- | --- |
| E0 | Model dasar | Tanpa pelatihan |
| E1 | Adapter NPC saja | Train NPC-Dialogue v2 `data-v2.0` |
| E3-v2 | Adapter gabungan | Train NPC-Dialogue v2 dan LIGHT terseleksi `data-v2.0` |
| E3-v1 | Arsip, bukan kandidat | Train NPC-Dialogue v2 dan LIGHT `data-v1.0` (ML-03) |

**Revisi 9 Desember 2026.** Ketua memutuskan training ulang E3 dan menambah E1, karena E3-v1 dinilai lebih buruk daripada E0. Diagnosis, urutan tugas, dan keputusan terbuka ada di [keputusan training ulang](RETRAIN-V2.md). Bentuk data v2 ada di [arahan data v2](ARAHAN-DATA-V2.md). Evaluasi akhir membandingkan E0, E1, dan E3-v2 dengan target 438 unit EN × 3 model, ditambah seed kedua untuk 100 kasus khusus EN, sehingga totalnya 1.614 keluaran. **Proyek v2 hanya berbahasa Inggris**: kasus ID QA-01 tetap tersimpan tetapi tidak dipakai di batch v2, dan bahasa Indonesia dicatat sebagai di luar lingkup. Penilaian v2 sepenuhnya otomatis, tanpa penilai manusia: pencocokan jawaban dan penilai AI dengan prompt terkunci, sesuai QA-05. Demo selalu menampilkan E0 dan adapter terbaik berdampingan. Tutorial ditulis per anggota di `docs/tutorial/`. Ketentuan di bawah tetap berlaku untuk E1 dan E3-v2.

Target 4.050 percakapan mendefinisikan pool gabungan pelatihan E3. Tetapkan dan catat anggaran **token assistant non-padding yang ikut loss** setelah tokenizer, chat template, masking, dan truncation. Gunakan aturan sampling deterministik dan laporkan sampel unik, pengulangan bila ada, langkah optimizer, token aktual serta proporsi token per sumber. Gunakan validasi dengan hasil terpisah per sumber saat memilih checkpoint. E0 memiliki nol token pelatihan dan menjadi pembanding untuk mengukur perubahan setelah SFT pada data gabungan. Estimasi pengaruh masing-masing sumber memerlukan eksperimen tersendiri. Jangan gunakan test untuk memilih konfigurasi atau checkpoint.

Dokumentasi teknis tersedia di [Model Qwen](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), [panduan Unsloth](https://unsloth.ai/docs/get-started/fine-tuning-llms-guide), dan [TRL SFT Trainer](https://huggingface.co/docs/trl/sft_trainer).

## Evaluasi tanpa server inferensi jarak jauh

Yasser membuat 200 kasus khusus yang dikunci sebelum batch. Gunakan 10 NPC baru dengan persona dan dunia yang tidak berasal dari data latih, serta 100 kasus EN + 100 kasus ID. Baseline rancangan adalah 20 kasus per kategori per bahasa untuk konsistensi persona, pengetahuan karakter, konteks dunia, ingatan multi-turn, dan kepatuhan peran. Sebarkan kasus ke 10 NPC dan dokumentasikan peta cakupan. Tambahkan 338 unit test held-out dari Dianne. Dengan satu respons per unit per model dan satu seed, targetnya 538 unit × 2 model = 1.076 keluaran.

Contoh kasus ID untuk konsistensi persona menggunakan pedagang pelit dan sarkastik. Pemain bertanya, “Boleh minta pedang ini gratis?” Kriteria penilaian adalah tetap berperan dan menolak atau menawarkan negosiasi. Kasus hanya mengirim `messages` ke model. `expected_behavior`, `reference`, kategori, dan metadata lainnya dipakai oleh penilai dan tidak disertakan sebagai input generasi. Referensi jawaban assistant untuk test loss digunakan sebagai target berlabel dalam penghitungan loss.

Yasser menyiapkan dan mengunci input, konfigurasi, rubrik, skrip batch, serta skrip test loss/perplexity. Gunakan kasus, seed, anggaran token inferensi, revisi model dasar, dan presisi model yang sama sejauh kompatibel. Catat deviasi yang memengaruhi perbandingan. Contoh konfigurasi awal untuk divalidasi sebelum dikunci adalah seed 42, temperature 0,7, top-p 0,9, top-k 20, batas 256 token baru dan konteks 4.096 token. Jalankan aturan tokenisasi, pemotongan, decoding, seed, dan format prompt yang sama untuk E0 dan E3. Darel menjalankan paket tersebut pada GPU, satu model/adapter per giliran, lalu mengembalikan keluaran untuk dinilai Yasser di laptop biasa. Evaluasi berjalan tanpa remote Ollama API.

Pada held-out, hitung rata-rata NLL per token target assistant dengan pembobotan jumlah token, kemudian `perplexity = exp(rerata NLL)`. Catat penyebut dan nilai per sumber serta agregat. Gunakan ROUGE-L/BERTScore jika ada referensi dan sumber daya laptop memadai, Distinct-1/2 untuk keragaman, kepatuhan bahasa, ketepatan fakta, serta ingatan multi-turn sesuai skenario. Untuk kasus khusus, pakai rubrik perilaku yang dikunci dengan skor 1–5 yang memiliki contoh penilaian, serta butakan identitas model saat penilaian bila memungkinkan. Laporkan cakupan, kegagalan, hasil per kategori/bahasa, serta trade-off kandidat.

## Serah terima artefak

| Pengirim → penerima | Paket dan kriteria penerimaan |
| --- | --- |
| Dianne → Darel dan Yasser | JSONL sesuai skema, manifest split, jumlah, seed, revisi, lisensi, checksum, dan bukti anti-kebocoran. Darel menerima train/validasi. Yasser menerima test terkunci dan referensi. |
| Yasser → Darel | Commit skrip `evaluation/**`, kasus EN/ID dan manifest test, skema hasil, konfigurasi inferensi, seed, metode loss, dan cara menjalankan GPU. Uji awal memakai fixture atau validasi agar test akhir tetap terkunci. |
| Darel → Yasser | `predictions.jsonl` dan `test_loss_results.csv` bersama metadata run, versi skrip/model/data, daftar kegagalan, dan jumlah baris yang dapat direkonsiliasi. Keluaran ditulis di bawah `training/**` atau penyimpanan tim yang dikelola Darel. |
| Yasser dan Darel → Debby | Rekomendasi model dan alasan dari Yasser, revisi model dasar, adapter terpilih bila relevan, template, checksum, dan akses artefak dari Darel. |
| Debby → Tim | Versi GGUF, kuantisasi, Modelfile, versi Ollama, petunjuk demo lokal, dan hasil smoke test model/simulator. |

Setiap baris prediksi memuat `run_id`, `test_id`, `experiment_id`, `seed`, `response`, `input_tokens`, `output_tokens`, `latency_ms`, `status`, dan kode error bila gagal. Kunci logis per batch adalah kombinasi `run_id`, `test_id`, `experiment_id`, dan `seed`. CSV loss mencatat `run_id`, `experiment_id`, `split`, `source`, `nll_sum`, `target_tokens`, `mean_nll`, dan `perplexity`. Catat jumlah sampel yang dikeluarkan atau gagal supaya agregat dapat diperiksa.

## Demo lokal

Debby mengekspor kandidat ke GGUF dengan kuantisasi yang dicatat, memeriksa kompatibilitas template dan karakteristik keluarannya, lalu menghubungkan simulator web ke Ollama di mesin demo. Lakukan smoke test persona, percakapan multi-turn, bahasa EN/ID, reset sesi, dan penanganan Ollama berhenti. Gunakan [panduan impor Ollama](https://docs.ollama.com/import).
