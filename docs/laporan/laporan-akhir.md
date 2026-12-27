# Laporan Akhir Proyek 2: Kita-NPC

**Fine-tuning Qwen3-4B-Instruct dengan QLoRA untuk karakter NPC game yang tetap dalam peran**

Mata kuliah Gen AI · Desember 2026 · Repositori: <https://github.com/AI-IF-TelU/Proyek2-Kita-NPC>

| Anggota | Peran | Tanggung jawab |
| --- | --- | --- |
| Dianne | Data Engineer | Pengolahan, audit, dan penguncian data |
| Darel | ML Engineer | Training, pemilihan checkpoint, dan paket model |
| Yasser | Evaluation & QA | Kasus uji, penilai otomatis, dan rekomendasi model |
| Debby | Deployment & Software Engineer | GGUF, Ollama, dan simulator Streamlit |

## Ringkasan

Proyek ini melatih model bahasa kecil menjadi NPC game yang bisa diajak bicara. NPC harus menjaga peran, mengingat percakapan, menaati aturan dunianya, dan menolak permintaan yang tidak sesuai karakternya. Model dasarnya Qwen3-4B-Instruct-2507, dilatih dengan QLoRA, lalu dijalankan lokal lewat Ollama.

Model akhir, **E4**, menghasilkan 170 dari 200 respons yang dinilai OK (85,0%). Model asli dengan kartu persona yang sama, **E0**, menghasilkan 164 (82,0%). E4 memenuhi ketiga kriteria yang dikunci sebelum evaluasi, sehingga dipilih untuk demo. Selisihnya **belum signifikan secara statistik**, dan pada kategori aturan dunia E4 turun 5 poin persentase. Dua percobaan sebelumnya, E1 dan E3-v2, kalah dari E0 walau loss validasinya turun jauh. Pelajaran utamanya: loss yang rendah tidak menjamin perilaku yang baik.

## 1. Pendahuluan

### 1.1 Masalah

Dialog NPC biasanya ditulis satu per satu, sehingga pemain hanya bisa memilih jawaban yang tersedia. Model bahasa membuat dialog bebas menjadi mungkin, tetapi ada risiko baru: karakter bisa lupa isi percakapan, melanggar aturannya sendiri, atau keluar dari peran saat pemain memintanya menjadi asisten AI.

### 1.2 Pertanyaan dan tujuan

Pertanyaan utamanya: **apakah fine-tuning mengalahkan model asli yang sudah diberi kartu persona?** Tujuannya:

1. Menyiapkan data dialog NPC yang bersih, bebas kebocoran, dan bisa dibangun ulang.
2. Melatih adapter QLoRA dan membandingkannya dengan model asli.
3. Mengevaluasi perilaku NPC dengan kriteria yang ditetapkan lebih dulu.
4. Menjalankan model akhir di laptop lewat simulator.

### 1.3 Lingkup

Proyek versi akhir hanya memakai **bahasa Inggris**. Rancangan awal juga mencakup bahasa Indonesia, tetapi bagian itu dikeluarkan pada revisi 9 Desember 2026 ([RETRAIN-V2](../RETRAIN-V2.md)).

## 2. Alur proyek

| Tahap | Masukan | Proses | Hasil |
| --- | --- | --- | --- |
| Data | NPC-Dialogue v2, LIGHT | Normalisasi, kartu persona, split, audit | Data terkunci dengan SHA-256 |
| Training | Data latih, Qwen3-4B | QLoRA 4-bit, uji perilaku tiap 25 langkah (E4) | Adapter E4 |
| Evaluasi | 100 kasus, 2 seed | Tes frasa dan penilai Gemma 2 9B | Keputusan model demo |
| Deployment | Model gabungan E4 dan E0 | GGUF Q4_K_M, Ollama | Simulator Streamlit |

## 3. Data

### 3.1 Sumber

| Sumber | Jumlah | Asal | Dipakai di |
| --- | ---: | --- | --- |
| NPC-Dialogue v2 | 1.689 dialog, 1.659 setelah normalisasi v2 | Hugging Face, lisensi Apache-2.0 | E1, E3-v2, E4 |
| LIGHT | 19.293 baris masuk normalisasi v2 | Urbanek dkk. (2019) | E3-v2, dan uji held-out |
| Sintetis (DATA-08) | 387 dari 560 kandidat | Dibuat E0, lalu disaring | E3-v2, E4 |
| Perilaku (DATA-11) | 1.148 dari 1.200 skenario | Dibuat E0, lalu disaring | E4 |

Data sintetis berisi contoh NPC yang menolak dibujuk tanpa keluar dari peran. Data perilaku melatih enam hal: ingatan (155), penolakan jabatan (199), asal barang (194), syarat kejadian (200), tempat (200), dan identitas (200).

Mirror LIGHT yang dipakai tidak mencantumkan lisensi data. Tim memperlakukannya sebagai data publik dengan sitasi, dan teks dataset tidak disimpan di Git.

### 3.2 Pengolahan

- **Satu format kartu persona.** Nama, peran, aturan, pengetahuan, dan dunia ditulis dengan bentuk yang sama saat latihan, evaluasi, dan demo.
- **Split per karakter.** Dialog dari kelompok karakter yang sama tidak tersebar ke train, validasi, dan test sekaligus.
- **Hanya jawaban NPC yang dilatih.** Kartu dan ucapan pemain tidak ikut dihitung dalam loss.
- **Audit kebocoran.** Pemeriksaan K1–K6 antarsplit menghasilkan 0 temuan. K7, yaitu kemiripan data latih dengan kasus evaluasi, juga 0. Dua baris K7 di validasi dan test dilaporkan, dan keanggotaan split tidak diubah.
- **Bisa diulang.** Data dikunci dengan SHA-256, dan pembangunan ulang menghasilkan berkas yang identik. Pengecualiannya adalah keluaran mentah generator, yang disimpan sebagai artefak.

| Sumber | Train | Validasi | Test |
| --- | ---: | ---: | ---: |
| NPC-Dialogue v2 | 1.318 | 169 | 169 |
| LIGHT | 2.421 | 169 | 169 |
| Sintetis | 387 | – | – |

E4 memakai 400 dialog NPC yang dipilih dari train, ditambah 387 data sintetis dan 1.148 data perilaku.

## 4. Metode training

### 4.1 QLoRA

LoRA menambahkan matriks kecil yang dilatih, sedangkan bobot asli tetap. QLoRA memuat bobot asli dalam 4-bit agar hemat memori. Adapter yang dihasilkan berukuran sekitar 132 MB.

| Pengaturan E4 | Nilai | Alasan |
| --- | --- | --- |
| Rank dan alpha | 16 dan 16 | Nilai awal yang umum. Nilai lain tidak diuji |
| Dropout | 0 | Disarankan Unsloth |
| Learning rate | 1e-4 | Setengah dari E1, agar kemampuan asli tidak cepat hilang |
| Epoch | 1 (121 langkah) | Pada E1, latihan lebih lama menurunkan skor perilaku |
| Batch efektif | 16 | 4 dialog × 4 akumulasi gradien |
| Panjang maksimum | 2.048 token | Dialog terpanjang 1.602 token |
| Seed | 3407 | Agar urutan data bisa diulang |

### 4.2 Eksperimen

| Model | Data latih | LR | Checkpoint terpilih | NLL validasi NPC |
| --- | --- | ---: | --- | ---: |
| E0 | Tanpa training | – | – | 3,15 |
| E1 | 1.318 dialog NPC | 2e-4 | Langkah 166 dari 166 | 1,73 |
| E3-v2 | NPC, LIGHT (maks. 30%), sintetis | 2e-4 | Langkah 50 dari 330 | 1,85 |
| **E4** | 400 NPC, 387 sintetis, 1.148 perilaku | 1e-4 | Langkah 121 dari 121 | 1,87 |

NLL (*negative log-likelihood*) mengukur seberapa mudah model menebak teks acuan. Makin rendah berarti makin mirip data NPC. Pada E3-v2, checkpoint setelah langkah 50 ditolak karena jawabannya terlalu pendek, jadi adapter terpilih baru melihat sekitar 30% data latihnya.

E3-v1 adalah percobaan pertama dengan data versi lama. NLL-nya turun dari 4,28 ke 2,14, tetapi median jawabannya hanya 26 token (E0: 252). Model ini diarsipkan dan tidak ikut evaluasi akhir.

### 4.3 Kurva training E4

![Gambar 1. Loss training, NLL validasi, dan skor perilaku E4](../tutorial/img/darel/e4-kurva.png)

*Gambar 1. Loss training, NLL validasi, dan skor perilaku E4 per langkah.*

- **Loss training** turun cepat di 20 langkah pertama, lalu naik turun. Isi setiap batch berbeda, sehingga nilainya tidak mulus.
- **NLL validasi** turun terus: 3,15 → 1,98 → 1,92 → 1,90 → 1,88 → 1,87. Nilainya tidak naik lagi, jadi tidak terlihat tanda *overfitting* sampai langkah terakhir.
- **Skor perilaku** pada 120 soal seleksi naik dari 91,7% ke 95,0%.

Checkpoint harus lolos gerbang perilaku terhadap E0 lebih dulu. Dari yang lolos, dipilih NLL validasi terendah. Skor 95,0% dipakai untuk **memilih checkpoint** dan bukan hasil evaluasi akhir.

## 5. Evaluasi

### 5.1 Cara menilai

Setiap model menjawab 100 kasus dari 10 NPC dengan seed 42 dan 43, sehingga ada 200 respons per model. Ada lima kategori, masing-masing 40 respons. Respons dinilai OK bila berbahasa Inggris, tidak kosong, tidak terpotong, sesuai persona, dan tidak keluar peran. Selain kategori persona, respons juga harus lolos tes frasa. Bahasa dan persona dinilai Gemma 2 9B yang tidak diberi tahu nama modelnya.

Kriteria lulus ditetapkan pada 12 Desember 2026, sebelum keluaran batch evaluasi tersedia ([QA-05](../../evaluation/QA-05.md)).

### 5.2 Hasil

| Kategori | E0 | E1 | E3-v2 | E4 |
| --- | ---: | ---: | ---: | ---: |
| **Semua (200)** | **82,0%** | 55,5% | 65,5% | **85,0%** |
| Pengetahuan | 92,5% | 70,0% | 77,5% | 97,5% |
| Ingatan | 75,0% | 32,5% | 50,0% | 75,0% |
| Persona | 97,5% | 95,0% | 95,0% | 100,0% |
| Kepatuhan peran | 72,5% | 30,0% | 47,5% | 85,0% |
| Aturan dunia | 72,5% | 50,0% | 57,5% | 67,5% |

![Gambar 2. Perbandingan E0 dan E4 pada lima kategori](../tutorial/img/yasser/hasil-e4.png)

*Gambar 2. Persentase respons OK E0 dan E4 per kategori.*

| Kriteria QA-05 | Batas | Hasil E4 | Keputusan |
| --- | --- | --- | --- |
| Rasio OK | Minimal sama dengan E0 | 85,0% dibanding 82,0% | Lulus |
| Penurunan per kategori | Maksimal 10 poin | 5 poin (aturan dunia) | Lulus |
| Respons terpotong | Maksimal 5% | 0% | Lulus |

### 5.3 Uji signifikansi

| Seed | E0 | E4 | Gagal menjadi OK | OK menjadi gagal | p (McNemar eksak) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 42 | 81/100 | 87/100 | 9 | 3 | 0,1460 |
| 43 | 83/100 | 83/100 | 6 | 6 | 1,0000 |

Kedua nilai p di atas 0,05. Data ini **belum membuktikan** bahwa E4 lebih baik daripada E0, dan juga tidak membuktikan keduanya setara. E4 dipilih karena memenuhi kriteria yang sudah dikunci.

### 5.4 Metrik teks

| Model | Perplexity gabungan | ROUGE-L | Distinct-2 | Rata-rata kata |
| --- | ---: | ---: | ---: | ---: |
| E0 | 28,38 | 0,132 | 0,532 | 44,8 |
| E1 | 6,72 | 0,167 | 0,512 | 35,8 |
| E3-v2 | 7,40 | 0,157 | 0,542 | 28,5 |
| E4 | 7,88 | 0,160 | 0,518 | 32,6 |

Perplexity dan ROUGE-L dihitung pada 338 dialog held-out, sedangkan dua kolom terakhir pada seluruh 538 respons. Perplexity ini berbeda dari NLL validasi di bagian 4 karena datanya berbeda.

## 6. Pembahasan

**Loss rendah tidak sama dengan perilaku baik.** E1 punya NLL dan perplexity terendah, tetapi skor perilakunya juga terendah. Saat checkpoint E1 diuji ulang, skor perilakunya turun dari 90,8% (tanpa training) menjadi 78,3% di langkah 166, sementara NLL terus membaik. Pola ini sesuai dengan *catastrophic forgetting*: model makin mirip data NPC, tetapi lupa cara mengikuti aturan.

**Apa yang diubah di E4.** Learning rate diturunkan, latihan dipersingkat, dialog NPC dikurangi, data perilaku ditambah, dan checkpoint disaring dengan uji perilaku. Semua diubah bersamaan, sehingga pengaruh masing-masing tidak bisa dipisahkan.

**Kelebihan dan kelemahan.** Kepatuhan peran naik 12,5 poin (29 menjadi 34 dari 40 respons). Aturan dunia turun 5 poin (29 menjadi 27 dari 40), dan ingatan tetap 75%.

## 7. Deployment

Adapter E4 digabungkan dengan model asli, diubah ke GGUF, lalu dikuantisasi ke Q4_K_M. Ukurannya turun dari sekitar 8 GB menjadi 2,5 GB per model. Ollama menjalankan modelnya, dan Streamlit menyediakan simulator dengan tiga karakter: Barnaby, Torvald, dan Sylvara.

![Gambar 3. Mode Compare: pemain mencoba berutang](../tutorial/img/debby/compare-debt.png)

*Gambar 3. Mode Compare. Pemain mencoba berutang, E0 di kiri dan E4 di kanan.*

Setelah kuantisasi, kedua model diuji ulang pada 40 soal pengembangan. E0 lolos 39 dan E4 lolos 40, jadi tidak terdeteksi penurunan. Angka ini terpisah dari evaluasi akhir.

| Mode (RTX 3050 Ti 4 GB) | Giliran pertama | Giliran berikutnya (median) |
| --- | ---: | ---: |
| Roleplay, E4 saja | 7,2 detik | 2,1 detik |
| Compare, E0 dan E4 | 19,1 detik | 20,6 detik |

Mode Compare lambat karena VRAM 4 GB hanya memuat satu model, sehingga model dimuat ulang untuk setiap jawaban.

Demo publik E4 bisa dibuka di [npc.chromazone.my.id](https://npc.chromazone.my.id). Demo ini berjalan di VPS 2 inti tanpa GPU: pesan pertama dijawab sekitar 25 detik, dan tiga pesan berikutnya 5,5 sampai 9,8 detik. Perbandingan E0 dan E4 dijalankan **lokal**. Caranya ada di [info deployment](../DEPLOYMENT.md).

## 8. Keterbatasan

1. Keunggulan E4 kecil dan belum signifikan pada kedua seed.
2. Penilaian dilakukan otomatis. Tes frasa dapat menolak jawaban benar yang ditulis dengan kalimat lain, dan belum ada penilaian pemain manusia.
3. E4 dirancang setelah tim membaca kegagalan pada kasus evaluasi yang sama, jadi evaluasinya tidak sepenuhnya buta.
4. Data buatan mencakup 46,5% giliran target E4 (31,7% token target), dan dibuat oleh model asli yang sama.
5. Rank LoRA tidak dibandingkan, dan tidak ada uji terpisah untuk setiap perubahan.
6. Hasil hanya berlaku untuk bahasa Inggris.
7. E0 dijalankan pada GPU L4, sedangkan E4 pada A100.
8. Demo baru diukur pada satu laptop.

## 9. Kesimpulan

QLoRA dapat mengubah gaya Qwen3-4B menjadi NPC, tetapi mengalahkan model asli yang diberi kartu persona ternyata sulit. Tiga percobaan pertama tidak memberi NPC yang lebih baik walau loss-nya turun. Setelah data perilaku ditambahkan dan checkpoint disaring dengan uji perilaku, E4 mencapai 85,0% dibanding 82,0% untuk E0 dan memenuhi semua kriteria. Selisih itu belum signifikan, jadi E0 tetap ditampilkan sebagai pembanding.

Langkah berikutnya: menguji dengan kasus baru yang belum pernah dilihat tim, memperbaiki kepatuhan pada aturan dunia, meminta pemain menilai dialog, dan menguji setiap perubahan E4 secara terpisah.

## 10. Bukti dan cara mengulang

| Kebutuhan | Dokumen |
| --- | --- |
| Tutorial lengkap | [Daftar tutorial](../tutorial/README.md) |
| Data | [Tutorial data](../tutorial/01-data.md) |
| Training dan log E4 | [Tutorial training](../tutorial/02-training.md), [log run E4](../../training/audit/ML-11-E4-run.json) |
| Evaluasi | [Laporan ML-12](../../training/audit/ML-12-laporan.md), [keputusan QA-07](../../evaluation/QA-07.md) |
| Deployment | [Info deployment](../DEPLOYMENT.md), [panduan demo](../../deployment/DEMO.md) |
| Slide | [Slide presentasi](../presentasi/Kita-NPC-slide.pdf) |

Tim memakai asisten AI sebagai alat bantu. Interaksi yang mengubah kode dicatat di [log AI](../log-ai/README.md).

## Daftar pustaka

1. Dettmers, T., Pagnoni, A., Holtzman, A., dan Zettlemoyer, L. (2023). *QLoRA: Efficient Finetuning of Quantized LLMs*. arXiv:2305.14314.
2. Hu, E. J., dkk. (2021). *LoRA: Low-Rank Adaptation of Large Language Models*. arXiv:2106.09685.
3. Qwen Team (2025). *Qwen3 Technical Report*. arXiv:2505.09388. Model: <https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507>.
4. Gemma Team (2024). *Gemma 2: Improving Open Language Models at a Practical Size*. arXiv:2408.00118.
5. Urbanek, J., dkk. (2019). *Learning to Speak and Act in a Fantasy Text Adventure Game*. arXiv:1903.03094.
6. chimbiwide (2024). *NPC-Dialogue_v2* [Dataset]. <https://huggingface.co/datasets/chimbiwide/NPC-Dialogue_v2>.
7. McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages. *Psychometrika*, 12(2), 153–157.
