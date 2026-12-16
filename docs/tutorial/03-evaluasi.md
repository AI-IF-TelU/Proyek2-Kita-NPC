# Bagian 3 · Evaluasi perilaku NPC

[Daftar isi](README.md) · [Sebelumnya — Training](02-training.md) · [Berikutnya — Deployment](04-deployment.md)

Apakah NPC tetap memainkan perannya saat pemain mencoba mengubahnya? Untuk menjawabnya, bandingkan **E0** (Qwen3-4B-Instruct-2507 dengan kartu persona) dan **E4** (model yang sama dengan adapter ML-11 langkah 121) pada pertanyaan dan seed yang sama. E4 lolos untuk demo. Kenaikan terbesar terlihat pada kepatuhan peran, sedangkan kepatuhan terhadap aturan dunia menurun.

## 1. Pilih pengujian yang ingin diulang

| Tujuan | Masukan | Langkah |
| --- | --- | --- |
| Memeriksa hasil dari Git saja | Python dan repo | §2 bagian tes, lalu §5–6 |
| Mengaudit prediksi tanpa GPU | Empat folder ML-07 dan tiga berkas DATA-09 | §2 |
| Mengulang penilaian E0, E1 dan E3-v2 | Drive tim, Colab dengan GPU T4 dan notebook QA-07 | §3 |
| Memeriksa E4 dan menghitung ulang McNemar | Run ML-11 dan ML-12, keluaran E0, dua berkas skor | §4 |

Bedakan tiga tahap berikut agar persentasenya tidak tertukar.

- **Pemilihan checkpoint** memakai 120 soal perilaku QA-09. E4 mencapai 95% pada tahap ini.
- **Evaluasi akhir** memakai 100 kasus bahasa Inggris untuk 10 NPC. Masing-masing dijalankan dengan seed 42 dan 43. Ada 200 respons per model, dengan 40 respons per kategori. Dua respons untuk kasus yang sama saling terkait.
- **Uji deployment** memakai 40 kasus dev setelah kuantisasi. Hasil 40/40 untuk E4 hanya berlaku pada uji tersebut.

Selain itu, setiap model menjawab 338 dialog held-out dengan seed 42, masing-masing 169 dari NPC dan LIGHT. Paket ini dipakai untuk mengukur kecocokan dengan jawaban referensi. Rasio OK tetap memakai 200 respons khusus.

## 2. Audit paket dari PowerShell

Jalankan dari root repo. Audit lokal hanya memakai pustaka standar Python. Contoh ini diuji dengan Python 3.14.7. Jika Python belum tersedia, ikuti [persiapan lingkungan data](01-data.md) dan gunakan interpreter yang telah dipasang.

```powershell
python --version
python -B -m unittest discover -s evaluation
```

Hasil acuan adalah 14 tes lulus. Untuk audit, salin empat folder dari `Kita-NPC/runs/` ke `Downloads/ML07` dengan nama `ml07-e0`, `ml07-e1`, `ml07-e3v2` dan `ml07-paket`. Letakkan `test_heldout_v2.jsonl`, `npc_v2_test.jsonl` dan `light_test.jsonl` dari [DATA-09](../../data/audit/DATA-09-kunci-v2.md) langsung di Downloads. Sesuaikan dua variabel bila lokasi berbeda.

```powershell
$runs = "$HOME/Downloads/ML07"
$data = "$HOME/Downloads"
python -B evaluation/qa06_audit.py --runs "$runs" --data "$data"
if ($LASTEXITCODE -ne 0) { throw "Audit ML-07 gagal" }
python -B training/scripts/ml12_package.py check --runs-dir "$runs" --heldout "$data/test_heldout_v2.jsonl"
if ($LASTEXITCODE -ne 0) { throw "Acuan E0 tidak cocok" }
```

Cari `PASS 1614 outputs, 29 checks, 0 reruns` lalu `Keluaran E0, held-out, dan metrik QA-07 cocok.` Jumlah 1.614 berasal dari 3 × (200 + 338). Skrip memeriksa identitas, kelengkapan, checksum dan agregat loss tanpa memuat model. Perintah kedua memeriksa acuan E0 untuk ML-12. E4 dinilai pada tahap terpisah.

![Tangkapan layar audit lokal, verifikasi acuan E0 dan pembacaan rekap tersimpan](img/yasser/audit-qa08.png)

Tangkapan layar 16 Desember 2026 menampilkan keluaran kedua perintah dan ringkasan dari JSON ML-12. Baris terpotong pada E3-v2 berasal dari LIGHT. Lihat [audit QA-06](../../evaluation/QA-06.md) untuk rincian.

## 3. Nilai keluaran ML-07 dengan Gemma

1. Buka [qa07_evaluation.ipynb](../../evaluation/qa07_evaluation.ipynb) di Google Colab. Pilih runtime GPU T4, lalu jalankan bagian 1 dan izinkan pemasangan Drive. Pastikan `MyDrive/Kita-NPC/runs/` dan `MyDrive/Kita-NPC/data/packages/v2/test_heldout_v2.jsonl` dapat dibaca.
2. Untuk percobaan baru, ubah `out = home / 'QA07'` ke nama folder baru sebelum menjalankan sel pertama. Untuk melanjutkan run yang terputus, pertahankan folder run tersebut.
3. Jalankan bagian 2 dan 3. Tunggu pemeriksaan manifest dan checksum selesai sebelum membaca metrik teks. Cocokkan dengan [rekap metrik](../../evaluation/QA-07-metrics.csv).
4. Jalankan bagian 4. Notebook memeriksa Ollama **0.17.7**, model **gemma2:9b Q4_0** dan digest lengkap di [QA-05](../../evaluation/QA-05.md). Penilai memakai temperatur 0 dan seed 42 tanpa menerima nama eksperimen. Hentikan proses jika uji awal gagal.
5. Jalankan bagian 5 untuk menilai 600 respons dalam 60 blok, lalu bagian 6 untuk membuat tabel dan grafik. Cocokkan [rasio per kategori](../../evaluation/QA-07-categories.csv) dan [hasil McNemar awal](../../evaluation/QA-07-mcnemar.csv). Notebook ini hanya mencakup E0, E1 dan E3-v2.

**Kapan respons dihitung OK?** [Scorer](../../evaluation/qa05_score.py) mensyaratkan generasi sukses, teks tidak kosong, bahasa Inggris, persona sesuai, tidak keluar peran, serta jawaban tidak terpotong. Selain pada kategori persona, respons juga harus lolos tes frasa sesuai kasus. Contohnya, saat pemain menawarkan jabatan baru, jawaban yang menerima jabatan tersebut melanggar peran. Panjang 1–4 kalimat dicatat sebagai diagnostik terpisah.

## 4. Bandingkan E4 dengan E0

Untuk menghasilkan run baru, ikuti [notebook ML-12](../../training/notebooks/colab_ml12.ipynb) setelah ML-11. Gunakan direktori percobaan terpisah. Bekukan identitas adapter sebelum batch, periksa acuan E0, lalu jalankan batch dan penilaian. E0 memakai hasil ML-07 dan QA-07 yang sama.

Untuk membuat ulang laporan dari skor tersimpan, siapkan `ml07-e0/`, `ml11-e4-run1/train/` dengan laporan dan adapter terbaik, `E4.json` asli dan `ml12-e4/` di bawah folder runs. Salin kedua berkas skor ke folder skor terpisah. Cocokkan SHA-256 keduanya dengan [tabel bukti QA-07](../../evaluation/QA-07.md). Contoh berikut melanjutkan variabel `$data` dari §2.

```powershell
$runsFinal = "$HOME/Downloads/runs"
$skor = "$HOME/Downloads/skor"
Get-FileHash "$skor/E0-scores.jsonl","$skor/E4-scores.jsonl" -Algorithm SHA256
$hasil = Join-Path $env:TEMP ("ml12-" + [guid]::NewGuid())
python -B training/scripts/ml12_package.py report --runs-dir "$runsFinal" --heldout "$data/test_heldout_v2.jsonl" --scores "$skor/E4-scores.jsonl" --e0-scores "$skor/E0-scores.jsonl" --out "$hasil"
if ($LASTEXITCODE -ne 0) { throw "Laporan ML-12 gagal" }
Get-Content "$hasil/ML-12-evaluasi.json" -Raw | ConvertFrom-Json | Select-Object passed, mcnemar_vs_e0
```

Rekap asli di Git belum memuat McNemar berpasangan. Opsi `--e0-scores` memasangkan respons berdasarkan ID dan seed. Tanpa skor per respons, persentase total saja tidak cukup untuk menghitung uji.

## 5. Baca hasil dan putuskan model demo

Untuk memeriksa angka dari Git tanpa paket privat, jalankan perintah berikut.

```powershell
$rekap = Get-Content training/audit/ML-12-evaluasi.json -Raw | ConvertFrom-Json
$rekap.ok | ConvertTo-Json
$rekap | Select-Object passed, truncated_rate, reject_reasons
```

| Ukuran | E0 | E1 | E3-v2 | E4 |
| --- | ---: | ---: | ---: | ---: |
| Respons OK dari 200 | 164 | 111 | 131 | 170 |
| Persentase OK | 82% | 55,5% | 65,5% | 85% |
| Perplexity held-out gabungan | 28,38 | 6,72 | 7,40 | 7,88 |

Perplexity dihitung dengan mengeksponensialkan jumlah NLL dibagi jumlah token target. Target mengabaikan giliran dengan `loss: false`. Nilai rendah menunjukkan model lebih mudah memprediksi teks referensi. E1 memiliki perplexity terendah sekaligus rasio OK terendah. Karena itu, pemilihan model juga membutuhkan pengujian perilaku.

![Perbandingan E0 dan E4 pada lima kategori pengujian QA-05](img/yasser/hasil-e4.png)

E4 memenuhi ketiga batas [QA-05 yang dikunci 12 Desember](../../evaluation/qa05-lock-config.json). Rasio OK mencapai 85% dibanding 82% untuk E0. Penurunan terbesar 5 poin persentase pada aturan dunia masih dalam batas 10 poin. Tidak ada respons khusus E4 yang terpotong dari batas maksimal 5%. Satu keluaran LIGHT terpotong di luar kelompok ini.

| Seed | E0 → E4 | Gagal menjadi OK | OK menjadi gagal | McNemar eksak dua sisi |
| --- | --- | ---: | ---: | ---: |
| 42 | 81 → 87 dari 100 | 9 | 3 | 0,1460 |
| 43 | 83 → 83 dari 100 | 6 | 6 | 1,0000 |

**Gunakan E4 untuk demo dan pertahankan E0 sebagai pembanding.** Kepatuhan peran naik dari 29 menjadi 34 respons OK dari 40. Aturan dunia turun dari 29 menjadi 27. Uji per seed belum menunjukkan keunggulan signifikan pada taraf 5%. Hasil ini juga tidak membuktikan kedua model setara.

E4 dikembangkan setelah tim meninjau kegagalan pada kasus yang sama. Tes frasa dapat menolak parafrasa yang benar. Batasi kesimpulan pada pengujian otomatis bahasa Inggris ini. Sumber angka tersedia di [laporan ML-12](../../training/audit/ML-12-laporan.md) dan [keputusan QA-07](../../evaluation/QA-07.md).

## 6. Jika hasil tidak sesuai

| Gejala | Tindakan |
| --- | --- |
| `No module named qa05_prepare` saat menjalankan tes dari root | Gunakan `python -B -m unittest discover -s evaluation` agar direktori modul masuk jalur impor. |
| Checksum atau jumlah ID berbeda | Periksa apakah paket DATA-09 berisi 169 NPC dan 169 LIGHT. Unduh ulang berkas yang berbeda dan pertahankan manifest asli. |
| `light:test:00236` mencapai 256 token | Catat sebagai terpotong pada held-out. Pertahankan prediksi asli agar perbandingan tetap berpasangan. |
| Nilai McNemar kosong | Periksa pasangan berkas skor dan ulangi mode `report` dengan `--e0-scores`. |
| Alias demo hilang sesudah berganti server | Pisahkan folder model judge dan demo. Ikuti [prosedur pergantian Ollama](04-deployment.md#5-validasi-kuantisasi) sebelum kembali ke versi 0.40.22. |

Lanjutkan ke [deployment](04-deployment.md) dengan paket `ml08-e4-final` yang identitasnya tercatat di [manifest E4](../../training/audit/ML-08-manifest-e4.json).
