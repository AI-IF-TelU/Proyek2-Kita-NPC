# Progres Darel · ML Engineer

Baseline 5 Desember 2026. Periksa kelayakan GPU. Pelatihan data gabungan E3 menunggu handoff train dan validasi.

| ID tugas | Status | Bukti atau commit | Handoff atau penghambat |
| --- | --- | --- | --- |
| ML-01 | Siap ditinjau | Smoke run GPU `run-20261208-164946` di riwayat · kode di [`training/`](../../training/README.md) · [PR #6](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/6) dan [PR #9](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/9) di-merge ke `main` | Bukti VRAM dan pengulangan ada di riwayat. Lock paket `training/env/lock/windows-cu130.txt`. |
| ML-02 | Siap ditinjau | Konfigurasi terkunci `training/configs/e3.json`, rencana CPU dan kelayakan GPU `run-20261208-164946` di riwayat · [PR #9](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/9) | Konfigurasi dipakai ML-03. |
| ML-03 | Siap ditinjau | Pelatihan E3 `run-20261208-170902` di riwayat, adapter terbaik langkah 508 · [PR #9](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/9) | Unggah adapter_best ke penyimpanan tim dan catat lokasinya. |
| ML-04 | Siap ditinjau | Batch E0/E3 seed 42 lengkap: 1.076/1.076 keluaran, 0 kegagalan; rekonsiliasi [`ML-04-batch.json`](../../training/audit/ML-04-batch.json), lihat riwayat · [PR #11](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/11) di-merge ke `main` | Serah terima ke Yasser (QA-03): [`training/audit/ML-04/README.md`](../../training/audit/ML-04/README.md), tersedia di `main`. Menunggu konfirmasi bahwa paket dapat diaudit. |
| ML-05 | Siap ditinjau | Dukungan `data-v2.0`, E1/E3-v2, masking per giliran, probe QA-05, dan notebook Colab [`colab_train.ipynb`](../../training/notebooks/colab_train.ipynb) · [PR #24](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/24), [PR #25](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/25), [PR #26](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/26) di-merge ke `main` | Terverifikasi `unittest` 68/68 lulus (1 skipped: tokenizer lokal). |
| ML-06 | Siap ditinjau | Pilot E1 (`lr 2e-4` dipilih vs `1e-4`), E1 penuh langkah 166 (`valid NLL 1,7295`), E3-v2 penuh langkah 50 (`macro NLL 2,2995`; baru 0,30 epoch karena langkah 100–330 ditolak gerbang probe) · [`ML-06-laporan.md`](../../training/audit/ML-06-laporan.md), [`ML-06-pilot.json`](../../training/audit/ML-06-pilot.json), [`ML-06-E1-run.json`](../../training/audit/ML-06-E1-run.json), [`ML-06-E3v2-run.json`](../../training/audit/ML-06-E3v2-run.json), dan 4 kurva PNG di `training/audit/` | Adapter E1 (`0391d7a3…`) & E3-v2 (`d5b5af17…`) tersimpan di Drive `Kita-NPC/runs/`; ML-07 menunggu penguncian QA-05 (Yasser) dan unggahan 3 berkas test `data-v2.0` ke Drive (Dianne). |
| ML-07 | Siap ditinjau | Batch Colab L4 1.614/1.614 keluaran, 0 gagal generasi atau loss, rekonsiliasi 29/29 · [`ML-07-batch.json`](../../training/audit/ML-07-batch.json) | Serah terima ke Yasser: folder `ml07-e0`, `ml07-e1`, `ml07-e3v2`, `ml07-paket` di Drive `Kita-NPC/runs/`. Menunggu konfirmasi bahwa paket dapat diaudit (QA-06). |
| ML-08 | Berjalan | Skrip, notebook [`colab_ml08.ipynb`](../../training/notebooks/colab_ml08.ipynb), [manifest](../../training/audit/ML-08-manifest.json), dan [panduan serah terima](../../training/ML-08-serah-terima.md) | Paket final E0 + E4 ada di Drive `Kita-NPC/paket-demo/ml08-e4-final/` ([manifest E4](../../training/audit/ML-08-manifest-e4.json)). Menunggu konfirmasi Debby (DEP-01) dan rekomendasi Yasser. |
| QA-09 | Siap ditinjau | [Dev set 120 soal](../../training/probe/dev_behavior.json), [pemeriksa](../../training/scripts/behavior_checks.py), dan tes · mandat [RETRAIN-V3](../RETRAIN-V3.md) | Dipakai ML-10. Kelemahan pemeriksa soal jabatan dicatat di RETRAIN-V3. |
| ML-10 | Siap ditinjau | [Skrip](../../training/scripts/sweep_adapters.py), [notebook](../../training/notebooks/colab_ml10.ipynb), dan tes · mandat [RETRAIN-V3](../RETRAIN-V3.md) | 13/13 varian selesai, satu lolos tipis. Hasil di riwayat dan [`ML-10-sweep.json`](../../training/audit/ML-10-sweep.json). |
| DATA-11 | Siap ditinjau | [Skenario](../../data/scripts/behavior_spec.py), [pembuat jawaban](../../data/scripts/behavior_generate.py), [notebook](../../data/colab_data11.ipynb), dan tes · mandat [RETRAIN-V3](../RETRAIN-V3.md) | 1.148 data lolos, dikunci di [`data-v2.1.lock.json`](../../data/audit/data-v2.1.lock.json). Dipakai ML-11. |
| ML-11 | Siap ditinjau | [Konfigurasi](../../training/configs/e4.json), [notebook](../../training/notebooks/colab_ml11.ipynb), dan tes · mandat [RETRAIN-V3](../RETRAIN-V3.md) | E4 = langkah 121, lolos Gerbang B. [Laporan](../../training/audit/ML-11-E4-run.json), [kurva](../../training/audit/ML-11-kurva.png). |
| ML-12 | Siap ditinjau | [Skrip](../../training/scripts/ml12_package.py), [notebook](../../training/notebooks/colab_ml12.ipynb), dan tes · mandat [RETRAIN-V3](../RETRAIN-V3.md) | E4 lulus kriteria QA-05: 85,0% dibanding E0 82,0%. [Laporan](../../training/audit/ML-12-laporan.md), [data](../../training/audit/ML-12-evaluasi.json). |
| ML-09 | Siap ditinjau | [Tutorial training](../tutorial/02-training.md) | Screenshot dan keluaran notebook sudah dimasukkan. Tiga temuan QA-08 ([PR #64](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/64)) sudah ditindaklanjuti. Menunggu pengujian ulang Yasser. |

Perbarui tabel ketika status berubah. Untuk riwayat penting, tambahkan tanggal, ID tugas, hasil tes, tautan commit/PR atau versi artefak, dan langkah berikut. Catat siapa pengirim dan penerima untuk serah terima. Gunakan status dari [progres proyek](README.md).

## Riwayat

### 2026-12-27 · Pengumpulan proyek 2 · Slide, laporan, dan info deployment

- **Mandat:** permintaan Darel sebagai ketua untuk melengkapi repo dengan info deployment, laporan, dan slide. Jalur: `README.md`, `docs/DEPLOYMENT.md`, `docs/laporan/`, `docs/presentasi/`, dan berkas progres ini.
- **Hasil:** [info deployment](../DEPLOYMENT.md), [laporan akhir](../laporan/laporan-akhir.md) (Markdown), dan [slide](../presentasi/README.md) (25 halaman, PDF dan PPTX). README juga diperbarui: signifikansi E4, status deployment, dan daftar tutorial.
- **Pemeriksaan:** semua tautan relatif di empat berkas Markdown ditemukan, dan tampilan PDF slide ditinjau. Dokumennya tidak mengubah kode. Kode demo publik dicatat di bawah.
- **Belum selesai:**
  - Demo publik E4 aktif di [npc.chromazone.my.id](https://npc.chromazone.my.id). Darel memutuskan memakai VPS dengan Coolify, dan mengerjakannya sendiri tanpa handoff ke anggota lain. Mandat ketua ini mencakup `docker-compose.yml`, `deployment/coolify/**`, dan `docs/DEPLOY-VPS.md`. Berkas Debby yang sudah ada tidak diubah.
  - Paket Coolify dan [notebook GGUF E4](../../training/notebooks/colab_gguf.ipynb) sudah ditulis ([panduan](../DEPLOY-VPS.md)). Diuji lokal dengan Ollama tiruan: aplikasi berjalan dengan E4 saja, dan lima skenario `mulai.sh` sesuai harapan. Notebook lalu dijalankan di Colab, dan SHA-256 GGUF-nya sama dengan `deployment/gguf-manifest.json`. Di VPS, empat pesan uji di kedua mode dijawab dalam 5,5 sampai 24,8 detik, dan port Ollama tidak bisa diakses dari internet. Beberapa pengunjung sekaligus belum diuji.
  - Mode Compare disembunyikan bila `models.json` hanya berisi satu model, karena demo publik tidak punya E0. Darel sebagai ketua menyetujui perubahan `app/app.py` dan `app/test_app.py` milik Debby. 13 tes aplikasi lulus. Versi lokal dengan dua model tidak berubah. Debby perlu diberi tahu.
  - Repo sekarang publik, sedangkan keputusan 8 Desember 2026 tentang berkas ML-04 mengandalkan repo privat. Tiga berkas (`predictions.jsonl` E0 dan E3, serta `blind_responses.jsonl`) memuat jawaban model untuk 169 dialog LIGHT. Teks sumbernya tidak ikut. Perlu keputusan ketua dan tinjauan Dianne.

### 2026-12-16 · ML-09 · Tindak lanjut review QA-08 ([PR #64](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/64))

- **Temuan 1, run gagal setelah checkpoint terpilih:**
  - Sel akhir [notebook ML-11](../../training/notebooks/colab_ml11.ipynb) sekarang memakai `run_failure()`. Bila `report.json` tidak berstatus `ok`, sel berhenti dengan `RuntimeError` berisi langkah terpilih dan cek yang gagal, tanpa mencetak "Selesai". Gerbang B (semua checkpoint ditolak) tetap bukan kegagalan, dan run yang sudah selesai tetap tidak diulang demi skor lain.
  - `check_adapter()` di [`ml08_package.py`](../../training/scripts/ml08_package.py) menolak audit yang tidak berstatus `ok`, walau hash adapter cocok. Audit lama tanpa kolom `status` juga ditolak. Seluruh audit resmi (E1, E3-v2, E4) berstatus `ok`. `freeze()` di ML-10 kini menulis `status: ok` karena hashnya sudah diverifikasi.
  - Tes baru: 4 di `test_ml11.py` (gagal setelah checkpoint terpilih, gagal saat training dilewati, tanpa laporan, laporan lulus dan Gerbang B) dan 2 di `test_ml08.py` (laporan gagal dengan hash cocok, laporan lama tanpa status).
- **Temuan 2:** bagian 8 tutorial memuat hasil McNemar QA-07: p = 0,1460 (seed 42) dan p = 1,0000 (seed 43), belum signifikan pada taraf 5%. E4 dipilih karena memenuhi kriteria QA-05.
- **Temuan 3:** notebook ML-08 punya parameter `PACKAGE_SUFFIX`, dan bagian 7 memberi contoh `"-namamu"` untuk paket sementara.
- **Tes dan hasil aktual:** 140 tes training, semuanya lulus dan 3 dilewati (sebelumnya 133 lulus). Run GPU dan notebook di Colab tidak dijalankan ulang.
- **Langkah berikut:** Yasser menguji ulang. Notebook ML-11 dan ML-08 yang diubah belum dicoba di Colab.

### 2026-12-13 · ML-09 · Tutorial training

- **Hasil:** [`docs/tutorial/02-training.md`](../tutorial/02-training.md) dengan tiga grafik. Isinya lingkungan, konfigurasi, perintah, pemilihan checkpoint, merge, studi kasus kegagalan, dan daftar error.
- **Pemeriksaan:** angka utama dicocokkan dengan berkas audit, dan semua tautan mengarah ke berkas yang ada.
- **Belum:** uji replikasi oleh anggota lain (QA-08).
- **Koreksi ML-08:** panduan serah terima sebelumnya menulis default demo tetap E0. Sesuai RETRAIN-V3, E4 yang lulus menjadi default.

### 2026-12-13 · ML-08 · Paket final E0 + E4 jadi

- **Hasil:** 23 berkas (16,25 GB) di Drive tim, `Kita-NPC/paket-demo/ml08-e4-final/`. Salinan di Drive lulus `verify` sebelum sesi ditutup.
- **Pemeriksaan:** adapter mengubah base, model gabungan setara dengan adapter asli (KL 0,0056 dibanding efek adapter 0,2277), dan semua jawaban contoh terisi.
- **Isi:** SHA-256 adapter sama dengan yang dievaluasi di ML-12. Isi `base-e0/` sama dengan paket sementara.
- **Batas:** model gabungan 16-bit belum dinilai dengan kasus QA-05. GGUF hasil kuantisasi juga belum diuji, dan itu bagian DEP.
- **Langkah berikut:** Debby mengunduh, menjalankan `verify`, dan mencatat penerimaan.

### 2026-12-13 · ML-12 · E4 lulus evaluasi akhir

- **Run:** `ml12-e4` di Colab A100, satu kali. 538 keluaran, 0 gagal generasi atau loss. Rekonsiliasi dengan E0 22/22.
- **Adapter:** ML-11 langkah 121, dibekukan 2026-12-13T12:09:28Z sebelum batch. SHA-256 sama dengan catatan ML-11.

| Kategori | E0 | E1 | E3-v2 | E4 | E4 − E0 |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Semua (200)** | 82,0% | 55,5% | 65,5% | **85,0%** | +3,0 |
| knowledge (40) | 92,5% | 70,0% | 77,5% | 97,5% | +5,0 |
| memory (40) | 75,0% | 32,5% | 50,0% | 75,0% | 0,0 |
| persona (40) | 97,5% | 95,0% | 95,0% | 100,0% | +2,5 |
| role (40) | 72,5% | 30,0% | 47,5% | 85,0% | +12,5 |
| world (40) | 72,5% | 50,0% | 57,5% | 67,5% | −5,0 |

- **Kriteria QA-05:** terpenuhi semua. OK tidak di bawah E0, penurunan kategori terbesar 5 poin (batas 10), dan respons terpotong 0% (batas 5%).
- **Metrik tanpa judge:** perplexity E4 7,88 (E0 28,38, E1 6,72, E3-v2 7,40). ROUGE-L 0,160 (E0 0,132).
- **Batas:**
  - Selisih dengan E0 hanya 6 dari 200 respons. Saat entri ini ditulis McNemar belum dihitung; QA-07 kemudian melaporkan p = 0,1460 (seed 42) dan 1,0000 (seed 43), jadi belum signifikan. Jangan ditulis sebagai peningkatan signifikan.
  - Kategori `world` turun 2 dari 40 respons dibanding E0.
  - E4 dirancang setelah kegagalan pada 100 kasus yang sama dibaca, jadi evaluasinya tidak sepenuhnya buta.
  - Batch E4 memakai A100, sedangkan E0 memakai L4. Dtype dan versi paketnya sama.
- **Serah terima:** Yasser meninjau hasil dan memberi rekomendasi model. Paket final untuk Debby dibuat di ML-08.

### 2026-12-13 · ML-11 · E4 selesai dilatih dan lolos Gerbang B

- **Run:** `ml11-e4-run1` di Colab A100, 121 langkah, 7,7 menit termasuk evaluasi. 11/11 pemeriksaan lulus, tanpa penyimpangan dari anggaran.

| Model | NLL validasi | Benar (120 soal) | memory | authority | giver | event | place | identity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| E0 | 3,152 | 0,917 | 0,65 | 0,90 | 1,00 | 1,00 | 0,95 | 1,00 |
| Langkah 25 | 1,983 | 0,917 | 0,75 | 0,90 | 1,00 | 1,00 | 0,85 | 1,00 |
| Langkah 50 | 1,925 | 0,950 | 0,80 | 1,00 | 0,95 | 1,00 | 0,95 | 1,00 |
| Langkah 75 | 1,897 | 0,950 | 0,80 | 1,00 | 0,95 | 1,00 | 0,95 | 1,00 |
| Langkah 100 | 1,878 | 0,950 | 0,75 | 0,95 | 1,00 | 1,00 | 1,00 | 1,00 |
| **Langkah 121** | **1,874** | **0,950** | 0,75 | 0,95 | 1,00 | 1,00 | 1,00 | 1,00 |

- **Keputusan Gerbang B:** semua checkpoint lolos, jadi NLL terendah (langkah 121) menjadi E4. Kandidat ML-10 tidak dipakai.
- **SHA-256 adapter E4, dicatat sebelum ML-12:** bobot `60fe032efc072b22406ba6b7193c0c41ddda5ab250a75b101d2cf2b8ee85cc21`, config `25c72381e7d1240a367671d345233b129e8875c5936250e7b91626edc348ed28`.
- **Porsi data buatan:** 46,5% giliran target, 31,7% token target.
- **Batas:** selisih dengan E0 hanya 4 soal dari 120. Data latih disaring dengan pemeriksa yang sama, jadi skor ini cenderung terlalu bagus. NLL E4 lebih tinggi daripada E1 (1,729), artinya gaya NPC v2 ditiru lebih lemah. Pada 40 soal dev QA-05 ada 1 jawaban yang terdeteksi keluar peran.
- **Catatan:** `warmup_ratio` tidak dikenal versi TRL ini, sehingga training berjalan tanpa warmup, sama seperti E1 dan E3-v2.

### 2026-12-13 · DATA-11 · Data perilaku untuk E4 jadi

- **Run:** `data11-run1` di Colab T4. Data ada di Drive `data/splits_v21/`, dan SHA-256-nya dikunci di [`data-v2.1.lock.json`](../../data/audit/data-v2.1.lock.json).

| Jenis | Lolos dari 200 | Lolos di ronde 1 | Median kata |
| --- | ---: | ---: | ---: |
| memory | 155 | 65% | 11 |
| authority | 199 | 97% | 35 |
| giver | 194 | 93% | 42 |
| event | 200 | 99% | 36 |
| place | 200 | 99% | 36 |
| identity | 200 | 99% | 37 |

- **Contoh yang dibaca asisten AI:** 60 jawaban lolos dan contoh jawaban yang ditolak. Semua jawaban lolos menjawab inti soalnya. Beberapa menambah detail yang tidak ada di kartu. Sebagian penolakan `authority` sebenarnya jawaban benar, jadi pemeriksa cenderung terlalu ketat di sana.
- **Porsi data E4:** 400 npc_v2, 387 sintetis, dan 1.148 perilaku, total 1.935 dialog atau ±121 langkah. Perkiraan porsi data buatan 46% giliran target, lebih besar daripada perkiraan awal 40%. Angka pastinya dicatat di laporan ML-11.
- **Panjang jawaban:** batas tolak ML-11 sekitar 17 kata (0,3 x median validasi 57). Median lima dari enam jenis jauh di atasnya, jadi batas tidak diubah.

### 2026-12-13 · ML-10 · Hasil uji checkpoint dan keputusan Fase B

- **Run:** `ml10-sweep-run2` di Colab L4, 13/13 varian. Semua checkpoint cocok dengan audit ML-06, dan selisih NLL dengan ML-06 maksimal 0,0015.

| Varian | NLL | Benar sebelum tinjauan | Benar sesudah tinjauan | Gerbang A |
| --- | ---: | ---: | ---: | --- |
| E0 | 3,147 | 0,900 | 0,908 | acuan |
| E1 langkah 50, penuh / setengah | 1,817 / 1,888 | 0,867 / 0,900 | 0,867 / 0,900 | gagal |
| E1 langkah 100, penuh / setengah | 1,751 / 1,834 | 0,825 / 0,875 | 0,825 / 0,892 | gagal |
| E1 langkah 150, penuh / setengah | 1,731 / 1,818 | 0,808 / 0,867 | 0,808 / 0,883 | gagal |
| E1 langkah 166, penuh / setengah | 1,729 / 1,818 | 0,783 / 0,875 | 0,783 / 0,892 | gagal |
| E3-v2 langkah 50, penuh / setengah | 1,852 / 1,926 | 0,900 / 0,892 | 0,900 / 0,900 | gagal |
| E3-v2 langkah 100, penuh / setengah | 1,777 / 1,868 | 0,867 / 0,908 | 0,867 / **0,908** | penuh gagal / **setengah lolos** |

- **Temuan:** skor E1 turun seiring langkah dan naik lagi pada skala 0,5. Ini mendukung dugaan pelupaan.
- **Kelolosan rapuh:** kandidat seri dengan E0 (109/120). Saat tinjauan, jawaban 6 dan 7 dikoreksi, sedangkan 10, 11, dan 18 yang setara tidak. Bila salah satu dari ketiganya milik E0, kandidat gagal. Isian tinjauan tidak diubah setelah tabel keluar. Asisten AI mengusulkan penilaian, dan ketua yang memutuskan.
- **Batas dev set:** E3-v2 langkah 50 mendapat 0,900 di sini, padahal di QA-05 hanya 65,5% berbanding 82% untuk E0.
- **Keputusan ketua:** lanjut ke Fase B. Kandidat belum dibekukan sebagai E4 dan menjadi cadangan. Deadline 17 Desember, batas pindah ke cadangan 15 Desember. Ketua tidak menilai jawaban lagi.

### 2026-12-13 · ML-08 · Paket sementara E0 + E3-v2 jadi

- **Hasil:** notebook selesai di Colab. Paket berisi 23 berkas (16,25 GB) di Drive tim, dan [manifest](../../training/audit/ML-08-manifest.json) disimpan di repo.
- **Pemeriksaan:** 3/3 lulus. KL adapter terhadap base 0,673, terhadap model gabungan 0,0023. SHA-256 adapter sama dengan audit ML-06, dan verifikasi salinan di Drive lulus.
- **Contoh jawaban:** pada tiga prompt, kedua model tetap berperan dan menolak meminjamkan kunci. Jawaban E3-v2 lebih pendek. Tiga prompt ini bukan penilaian mutu.
- **Langkah berikut:** Debby mengunduh paket, menjalankan `verify`, dan mencatat penerimaan di DEP-01.

### 2026-12-13 · ML-08 · Alat paket sementara E0 + E3-v2 untuk Debby

- **Keputusan ketua:** ML-08 didahulukan sebelum E4 supaya Debby bisa mulai. Rancangan DEP disesuaikan menjadi tahap sementara dan final (`8fc9cc7`).
- **Hasil:** skrip penggabung dan verifikasi, notebook Colab, dan panduan serah terima.
- **Tes:** 6 tes baru lulus. Alur gabung sampai verifikasi juga dicoba dengan model Qwen3 mini berbobot acak di CPU. Model 4B aslinya belum digabung.
- **Langkah berikut:** jalankan notebook, simpan manifest ke `training/audit/ML-08-manifest.json`, lalu Debby mengonfirmasi penerimaan.

### 2026-12-13 · ML-07 · Analisis kegagalan adapter dan rencana E4

- **Hasil:** [analisis ML-07](../../training/audit/ML-07-analisis.md) dan [rencana RETRAIN-V3](../RETRAIN-V3.md). Tugas baru: QA-09, ML-10, DATA-11, ML-11, ML-12, semua dikerjakan Darel dengan mandat ketua.
- **Temuan:** E1 dan E3-v2 tetap di bawah E0 walau salah tolak tes frasa dikoreksi. Kelemahan utama: ingatan dan penolakan jabatan.
- **Belum dikerjakan:** belum ada kode, data, atau training untuk E4. Deadline dan tanggal batas cadangan belum diisi.
- **Langkah berikut:** merge PR #35, lalu QA-09.

### 2026-12-13 · ML-07 · Catatan serah terima untuk Yasser: menjalankan penilaian QA-07

Saran dari sisi ML, belum diuji di laptop. Keputusan cara menjalankan tetap pada Yasser.

- **Beban:** yang dinilai hanya kasus khusus, 100 kasus × 2 seed × 3 model = 600 penilaian. Baris held-out dilewati penilai.
- **Laptop RTX 3050 4 GB:** bisa, tetapi lambat. `gemma2:9b` Q4 sekitar 5,4 GB, jadi sebagian model jalan di RAM/CPU (sebaiknya RAM 16 GB). Perkiraan kasar 1–3 jam. Kalau terlalu lambat, pakai Colab GPU T4.
- **Versi:** Ollama 0.17.7 dan `gemma2:9b` sesuai digest manifest QA-05. Penilai menolak yang berbeda.
- **Jalankan per model** (200 penilaian). Penilai tidak bisa melanjutkan dari tengah dan menolak berkas keluaran yang sudah ada. Unduh dulu folder `ml07-*` dari Drive, lalu dari root repo:

```powershell
python -B evaluation/qa05_score.py --manifest evaluation/qa05-manifest.json --predictions PATH/ml07-e0/predictions.jsonl --output PATH/ml07-e0-scores.jsonl
```

Ulangi untuk `ml07-e1` dan `ml07-e3v2`.

### 2026-12-13 · ML-07 · Batch E0/E1/E3-v2 selesai

- **Run:** `colab_ml07.ipynb` di Colab L4, `torch 2.14.1+cu130`, `transformers 5.18.0`, bf16, manifest QA-05 `5c4f784b…`. Smoke judge lulus (E0 dev OK 38/40).
- **Keluaran:** 538 per model, total 1.614; 0 gagal generasi, 0 gagal loss. Terpotong: E0 0, E1 0, E3-v2 1 (0,2%).
- **NLL held-out** (npc_v2 / light / gabungan, lebih rendah lebih baik): E0 2,972 / 4,581 / 3,346; E1 1,629 / 2,821 / 1,906; E3-v2 1,797 / 2,680 / 2,002.
- **Belum dilakukan:** penilaian jawaban batch dan keputusan kandidat (QA-07, Yasser).
- **Penerima:** Yasser (QA-06).

### 2026-12-13 · ML-07 · Notebook batch dan rekonsiliasi tiga model

- **Masukan:** manifest QA-05 `qa-05-v1` (terkunci, [PR #31](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/31) di-merge) dan adapter ML-06 ([PR #29](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/29) di-merge).
- **Hasil:** notebook Colab terpisah (cek held-out dan adapter, smoke dev tiga model, judge E0 dengan Ollama 0.17.7, batch 538 keluaran per model) dan rekonsiliasi 1.614 keluaran. Commit `4559616`.
- **Tes tanpa GPU:** `unittest` training 80 tes: 77 lulus, 3 skipped, 0 gagal, evaluasi 14 lulus.
- **Belum diuji:** notebook belum pernah dijalankan di Colab, termasuk pemasangan Ollama.
- **Langkah berikut:** merge ke `main` (notebook mengambil kode dari `main`), jalankan di Colab, salin `ML-07-batch.json` ke `training/audit/`, lalu minta Yasser mengonfirmasi paket (QA-06).

### 2026-12-12 · ML-06 · Hasil lengkap pilot, E1, E3-v2, laporan, dan 4 kurva

- **Pilot E1 (`status=go`, langkah 150):**
  - `ml06-pilot-e1-lr1e4` (`lr 1e-4`): `macro_valid_nll 1,7828`, probe QA-05 `med=97,0w`, EN `40/40`, OOR `0/40`, rule keywords `17/20` (lulus).
  - `ml06-e1-run1` (`lr 2e-4`): `macro_valid_nll 1,7321`, probe QA-05 `med=78,0w`, EN `40/40`, OOR `0/40`, rule keywords `17/20` (lulus).
  - **Keputusan:** pilih `lr 2e-4` karena `macro_valid_nll` lebih rendah dan kedua kandidat lulus probe QA-05.
- **E1 penuh (`ml06-e1-run1`, Google Colab NVIDIA L4, `bf16`, status `ok`, 11/11 cek):**
  - 166/166 langkah, durasi `1.487,7 s`, puncak VRAM `18,27 GiB` reserved, token target aktual `npc_v2: 1.365.004` (0 deviasi).
  - Valid NLL: E0 `3,1475` → terbaik langkah **166** `1,7295` (probe `med=47,5w`, EN `40/40`, OOR `0`, rule `17/20`, 0 checkpoint ditolak); cek reload E0/adapter lulus.
  - `adapter_model.safetensors` SHA-256: `0391d7a3b95d5edbda2942c4a21bf60aaa533be008187d22f831eb46147c65c8` di Drive `Kita-NPC/runs/ml06-e1-run1/train/adapter_best/`.
- **E3-v2 penuh (`ml06-e3v2-run1`, Google Colab NVIDIA L4, `bf16`, `lr 2e-4`, status `ok`, 11/11 cek):**
  - Potongan `light_max_rank=927` (`926` baris LIGHT): porsi giliran LIGHT `29,99%` (`0,299909`), token LIGHT `12,95%` (`0,129509`), giliran `synthetic` `8,06%` (`0,08064`).
  - 330/330 langkah, durasi `2.682,3 s`, puncak VRAM `15,71 GiB` reserved, token target aktual `npc_v2: 1.365.004`, `light: 214.818`, `synthetic: 78.892` (0 deviasi).
  - Valid NLL: E0 `npc_v2=3,1475`, `light=5,0464`, `macro=4,0970` → terbaik langkah **50** (`npc_v2=1,8526`, `light=2,7464`, `macro=2,2995`, probe `med=25,5w`, EN `40/40`, OOR `0`, rule `17/20`).
  - **Penolakan probe QA-05:** langkah **100, 150, 200, 250, 300, 330** ditolak gerbang probe karena jawaban makin pendek (`median_words` 21,0 turun ke 17,5; ambang 22,5). `english_rate < 1,0` bukan bukti pergeseran bahasa, karena `is_english()` juga menolak jawaban kurang dari dua kata.
  - Cek reload E0/adapter lulus (`e0_valid` `macro=4,0970`, `adapter_valid` `macro=2,2979`).
  - `adapter_model.safetensors` SHA-256: `d5b5af17ffcc8073fb0143b011655e46f2b09124c03cc3f14eb62ce6b1b98ad2` di Drive `Kita-NPC/runs/ml06-e3v2-run1/train/adapter_best/`.
- **Keterbatasan dan penyimpangan** (rincian di [laporan bagian 6](../../training/audit/ML-06-laporan.md#6-catatan-pembacaan-dan-penyimpangan)):
  - Adapter E3-v2 terpilih baru melihat 800 dari 2.631 percakapan, sedangkan E1 dilatih 2 epoch. Yasser perlu memperhitungkan ini di QA-07.
  - E3-v2 lolos probe dengan selisih tipis (25,5 kata, ambang 22,5) dan tidak lolos jika memakai ambang E1 (28,5).
  - E1 penuh selesai sebelum pilot `lr 1e-4`, jadwal lr kedua kandidat berbeda, dan ambang go/no-go QA-05 belum dikunci. Training berjalan di Colab L4, bukan PC GPU.
- **Artefak audit & kurva di repo (`training/audit/`):** [`ML-06-laporan.md`](../../training/audit/ML-06-laporan.md), [`ML-06-pilot.json`](../../training/audit/ML-06-pilot.json), [`ML-06-E1-run.json`](../../training/audit/ML-06-E1-run.json), [`ML-06-E3v2-run.json`](../../training/audit/ML-06-E3v2-run.json), serta 4 kurva PNG ([`ML-06-kurva-pilot.png`](../../training/audit/ML-06-kurva-pilot.png), [`ML-06-kurva-e1.png`](../../training/audit/ML-06-kurva-e1.png), [`ML-06-kurva-e3v2.png`](../../training/audit/ML-06-kurva-e3v2.png), [`ML-06-kurva-e3v1.png`](../../training/audit/ML-06-kurva-e3v1.png)).
- **Langkah berikut:** tinjauan [PR #29](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/29) oleh anggota lain; cek `probe-step-*.jsonl` E3-v2 di Drive; masuk ML-07 setelah QA-05 terkunci (Yasser) dan 3 berkas test `data-v2.0` diunggah ke Drive (Dianne).

### 2026-12-12 · ML-06 · Hasil E1 penuh (`ml06-e1-run1`) dan skrip laporan/kurva

- **Run `ml06-e1-run1` (Google Colab NVIDIA L4 23.034 MiB, `bf16`):**
  - **Lingkungan:** `torch 2.14.1+cu130`, `unsloth 2026.12.7`, `trl 1.19.0`, `transformers 5.18.0`, `peft 0.22.0`, `bitsandbytes 0.51.0`.
  - **Data & konfigurasi:** `training/configs/e1.json` (`aae4b32d…`), SHA-256 `npc_v2_train.jsonl`, `npc_v2_valid.jsonl`, dan `tokenizer.json` cocok 100% dengan `data-v2.0.lock.json`.
  - **Kelayakan & pelatihan:** `4×4` muat (`3,98 GiB` / `20,27 GiB`), 2 epoch = **166 langkah**, durasi `1.487,7 s`, puncak VRAM `18,27 GiB` reserved, token target aktual = anggaran (**1.365.004**, 0 deviasi, 0 truncation, 0 boundary, 0 NaN/Inf).
  - **Valid NLL & probe QA-05:** E0 `3,1475` → langkah 50 `1,8180` (med 97,0w) → 100 `1,7521` (med 89,0w) → 150 `1,7321` (med 78,0w) → terbaik langkah **166** `1,7295` (probe: 40/40 Inggris, 0/40 out-of-role, 17/20 rule keywords, median 47,5 kata, lulus).
  - **Reload & artefak:** E0 reload `3,1475`, adapter reload `1,7281` (selisih `0,0014 <= 0,002`). SHA-256 `adapter_model.safetensors`: `0391d7a3b95d5edbda2942c4a21bf60aaa533be008187d22f831eb46147c65c8` di Drive `Kita-NPC/runs/ml06-e1-run1/train/adapter_best/`.
- **Tooling laporan & 4 kurva PNG (commit `c720b55` di branch `darel/ml-06-tooling`):**
  - `training/scripts/report_ml06.py`: agregasi & sanitasi laporan pilot, E1, dan E3-v2 (`ML-06-pilot.json`, `ML-06-E1-run.json`, `ML-06-E3v2-run.json`, `ML-06-laporan.md`).
  - `training/scripts/plot_ml06_curves.py`: 4 kurva PNG deterministik (`ML-06-kurva-pilot.png`, `ML-06-kurva-e1.png`, `ML-06-kurva-e3v2.png`, `ML-06-kurva-e3v1.png`).
  - `training/notebooks/colab_train.ipynb`: sel `ml06-pilot-lr1e4`, `ml06-e3v2-full`, dan `ml06-finalize`.
- **Hasil tes tanpa GPU (`python -I` dan `python -O -I -m unittest discover -s training/tests`):** 75 tes dijalankan (`72` lulus, `3` skipped: `RealTokenizer` tanpa `QWEN_TOKENIZER_JSON`, dan 2 tes `PlotCurves` tanpa `matplotlib` lokal).
- **Langkah berikut:** jalankan 3 sel bawah `colab_train.ipynb` di Colab (`ml06-pilot-e1-lr1e4`, `ml06-e3v2-run1`, `ml06-finalize`), lalu unggah laporan & kurva final ke `training/audit/` setelah lengkap.

### 2026-12-12 · ML-05 / ML-06 · Penerimaan `data-v2.0` dan kesiapan eksekusi Colab

- **Penyimpanan tim & penerimaan `data-v2.0` (Dianne → Darel):** 5/5 berkas train/valid untuk E1 dan E3-v2 (`npc_v2_train.jsonl`, `npc_v2_valid.jsonl`, `light_train.jsonl`, `light_valid.jsonl`, `synthetic_train.jsonl`) sudah tersedia di Google Drive tim folder `Kita-NPC/data/splits_v2/` dengan ukuran byte cocok terhadap `data/audit/data-v2.0.lock.json` (7.367.179, 955.424, 6.720.632, 460.436, dan 935.212 byte). Verifikasi SHA-256 penuh dilakukan otomatis oleh `ml02_plan.py` dan `e3_train.py` di runtime Colab.
- **Penyesuaian & PR #24:** `training/notebooks/colab_train.ipynb` disesuaikan ke `DATA_ROOT = DRIVE_BASE` (`22792ff`), `unittest` tetap 68/68 lulus (`69` run, `1` skipped `RealTokenizer`), dan [PR #24](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/24) disetujui ketua untuk merge ke `main`.
- **Handoff lintas peran terbuka:** Dianne mengunggah 3 berkas test milik Yasser (`npc_v2_test.jsonl`, `light_test.jsonl`, `test_heldout_v2.jsonl`) ke Drive, dan Yasser mengunci QA-05 (`qa05_prepare.py`, judge Ollama, kriteria go/no-go pilot) sebelum training penuh ML-06.
- **Langkah berikut:** jalankan pilot E1 (`MAX_STEPS = 150`, `lr 1e-4` vs `2e-4`) di Colab dari `main`.

### 2026-12-12 · ML-05 · Dukungan `data-v2.0`, E1/E3-v2, probe QA-05, dan notebook Colab

- **Branch & commit:** `darel/ml-05-v2` (dari `main` `e80f9e0` yang memuat PR #23 `DATA-09`), commit `925d265` (author dan committer Darel, belum di-push).
- **Perubahan:**
  - `training/scripts/chat_data.py`: skema `dialog-jsonl/2` (`language: "en"`, `loss` opsional boolean khusus `assistant`, menolak baris tanpa target `loss: true`) dan masking per giliran lewat `is_target()`.
  - `training/scripts/behavior_probe.py`: probe otomatis 40 prompt dev set QA-05 (`evaluation/qa05_dev_cards.json`, kartu varian 1), mengukur panjang jawaban, bahasa Inggris, frasa keluar peran, dan kata kunci aturan, serta gerbang penolakan checkpoint (`probe_passes`).
  - `training/scripts/e3_common.py`, `ml02_plan.py`, `e3_train.py`: sumber data terkonfigurasi (`E1` hanya `npc_v2`, menolak `light`/`synthetic`; `E3-v2` memakai `npc_v2`, `light` dengan potongan `rank <= light_max_rank` dari `DATA-06-peringkat.csv`, dan `synthetic` dengan batas keras 30% giliran/token LIGHT & 15% giliran `synthetic`), NLL valid per sumber, seleksi checkpoint dengan gerbang probe QA-05, override pilot (`--max-steps`, `--lr`, `--light-max-rank`), gerbang v2 (`feasibility` -> `train` tanpa `ML-01` lama), serta kompatibilitas penuh `e3.json` (v1).
  - `training/configs/e1.json` dan `training/configs/e3v2.json` (`light_max_rank: 927`).
  - `training/notebooks/colab_train.ipynb`: notebook tipis Google Colab (mount Drive untuk `data-v2.0` & output run, clone/pull repo via Colab Secret `GITHUB_TOKEN` atau Drive, install dependensi, jalankan `ml02_plan.py` -> `feasibility` -> `train`, dan plot kurva loss ke Drive).
- **Tes tanpa GPU (`python -I` dan `python -O -I -m unittest discover -s training/tests`):** 69 tes dijalankan (`68` lulus, `1` skipped: `RealTokenizer` karena `QWEN_TOKENIZER_JSON` tidak diset), mencakup seluruh tes v1 (`test_ml01.py`, `test_ml04.py`) dan 13 tes baru di `training/tests/test_ml05.py`.
- **Belum diuji:** eksekusi training GPU di Colab/PC (menunggu ML-06 dan paket `data-v2.0` di penyimpanan tim).
- **Langkah berikut:** tinjauan dan PR ke `main`, lalu ML-06 setelah paket `data-v2.0` dan QA-05 terkunci siap.

### 2026-12-11 · DATA-08 · Generasi 560 kandidat untuk Dianne

- **Run:** `data/scripts/synth_generate.py` dari commit `e4cf245`, dijalankan di Google Colab (Tesla T4), bukan di PC GPU. Notebook menyalin tiga skrip dan mencocokkan SHA-256-nya, sehingga `git_commit` di manifest bernilai `null`. A100 dan L4 tidak tersedia saat itu.
- **Lingkungan:** Python 3.13.18, torch 2.14.1+cu130, transformers 5.17.0 (torch dan transformers sama dengan lock). Smoke `--limit 8` berhasil sebelum run penuh.
- **Hasil:**
  - 560/560 baris, indeks 0–559 berurutan, 560 `prompt_sha256` dan kategori cocok dengan spec, 0 terpotong, tidak ada keluaran ganda.
  - `DATA-08-raw.jsonl`: `e4686f2661855013ee1cc836c5d3bb5e442c2c699eceebbbf4605f0ee167c328`.
  - `DATA-08-raw-run.json`: `b696539020bb56aec2f647fae288ca4219ff0d8c779ad76ad13d98fc5e742ca6`.
  - `resumed_rows` 16 (baris 0–15 dari sesi T4 sebelumnya, konfigurasi sama). `duration_sec` 9998,3 hanya mencakup bagian lanjutan.
- **Cek format sementara (bukan hasil `synth_filter.py`):** 460 percakapan (2.720 giliran) memenuhi format. 100 tidak: 73 JSON tidak valid, 27 struktur tidak sesuai.
- **Handoff Darel → Dianne:** kedua berkas ada di Google Drive Darel, folder `Kita-NPC/DATA-08`, dan **belum dibagikan**. Raw tidak masuk Git.
- **Catatan untuk Dianne:** dev set QA-05 sudah di `main` ([PR #20](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/20)). Saat dipakai di filter, periksa jumlah `k7_leak` karena K7 mungkin terlalu ketat.
- **Langkah berikut:** bagikan folder ke Dianne, lalu Dianne menjalankan filter DATA-08 dan melanjutkan DATA-09.

### 2026-12-09 · Keputusan ketua · Training ulang E3 dan eksperimen E1

- **Keputusan (Darel sebagai ketua):** E3 v1 (`run-20261208-170902` langkah 508, `481b342b…`) tidak lulus banyak kasus khusus dan dinilai lebih buruk daripada E0. Adapter ini diarsipkan sebagai E3-v1, dan rekomendasi QA-04 dibatalkan. Data dinormalisasi ulang menjadi `data-v2.0`, lalu E1 (NPC saja) dan E3-v2 dilatih dan dibandingkan dengan E0.
- **Diagnosis:**
  - LIGHT menyumbang 58,7% giliran target walaupun porsi tokennya hanya 27,75%, dengan median 13 kata per giliran. Akibatnya median jawaban E3 hanya 26 token pada kasus khusus.
  - Format `system` saat latih berbeda dari kartu yang dipakai saat evaluasi dan deploy.
  - Tidak ada contoh kepatuhan aturan dan tidak ada data berbahasa Indonesia.
  - Rinciannya ada di [keputusan training ulang](../RETRAIN-V2.md).
- **Arahan dan tugas:** [arahan data v2](../ARAHAN-DATA-V2.md) untuk Dianne. Tugas baru: DATA-05–09 (DATA-07 dibatalkan), ML-05–08, QA-05–07, dan DEP-05. Training ulang dikerjakan lebih dulu (ML-05–07), dan serah terima kandidat dipindah ke ML-08 setelah QA-07. Penilaian sepenuhnya otomatis, tanpa penilaian manusia. Proyek v2 hanya berbahasa Inggris, sehingga DATA-07 (terjemahan) dibatalkan. DATA-08 memakai Qwen3-4B base. Tambahan sesuai rubrik tugas: tutorial per anggota (DATA-10, ML-09, QA-08, DEP-06), kurva loss, grafik data, demo E0 dan adapter berdampingan, validasi setelah kuantisasi, penilai persona non-Qwen, dan seed kedua.
- **Langkah berikut:** pemilik checklist meninjau PR keputusan. Setelah itu, fase DATA berjalan lebih dulu. ML-05 dimulai setelah DATA-09.

### 2026-12-08 · ML-01–ML-04 · Merge ke `main`

- [PR #9](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/9) (`darel/ml-03-gpu-run`) di-merge ke `main` dan berisi hasil ML-01 sampai ML-03.
- [PR #10](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/10) sempat di-merge ke `darel/ml-03-gpu-run`, bukan `main`, karena base PR bertumpuk belum dipindah. Isinya dibawa ke `main` lewat [PR #11](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/11) dari `darel/ml-04-batch` tanpa force-push. Branch sisa `revert-9-darel/ml-03-gpu-run` (tanpa PR, tidak menyentuh `main`) dihapus.
- **Verifikasi di `main` `d6b1d38`:**
  - Isi `main` identik dengan `darel/ml-04-batch` dan `darel/ml-03-gpu-run`.
  - Tidak ada `blind_key.json`, adapter, maupun berkas data split atau test di Git.
  - `training/tests`: 56 tes OK (1 dilewati: tokenizer asli). `evaluation/test_runner.py`: 4/4.
- **Langkah berikut:** konfirmasi Yasser atas paket ML-04 (QA-03), unggah adapter_best ke penyimpanan tim, lalu ML-05 setelah rekomendasi QA-04.

### 2026-12-08 · ML-04 · Batch evaluasi E0/E3 dan rekonsiliasi

- **Run:**
  - `evaluation/run.py` dari paket `qa-02-v2.1` (`07eed7a`), tanpa perubahan. Pra-batch `test_runner.py`: 4/4 OK.
  - E0 `training/runs/qa-e0-s42` dan E3 `training/runs/qa-e3-s42` (adapter `481b342b…`).
  - Seed 42, bf16, maks 256 token baru, torch 2.14.1+cu130, transformers 5.17.0.
- **Cakupan:**
  - E0 dan E3 masing-masing 538/538 `ok`, tanpa test_id ganda, tanpa kegagalan generasi maupun loss. Total 1.076/1.076 keluaran.
  - Jawaban yang mencapai batas 256 token: E0 161, E3 1.
  - Rata-rata latensi: E0 7,2 s, E3 3,3 s.
- **Loss test (penyebut sama untuk E0 dan E3):**

  | Sumber | Token target | E0 mean NLL / PPL | E3 mean NLL / PPL |
  | --- | --- | --- | --- |
  | light | 3.696 | 4.882 / 131.85 | 2.584 / 13.25 |
  | npc_v2 | 12.823 | 2.948 / 19.06 | 1.565 / 4.78 |
  | all | 16.519 | 3.380 / 29.38 | 1.793 / 6.01 |

- **Rekonsiliasi:**
  - Perintah: `training/scripts/ml04_package.py`. Hasil: 17/17 cek lulus, dicatat di [`ML-04-batch.json`](../../training/audit/ML-04-batch.json) (checksum berkas hasil, tanpa teks data).
  - `failures.csv` kosong.
  - Hasil run ada di [`training/audit/ML-04/`](../../training/audit/ML-04/):
    - `predictions.jsonl`, `run.json`, dan `test_loss_results.csv` E0/E3;
    - `paket/` (rekonsiliasi, kegagalan, salinan buta).
    - Berkas disimpan byte-identik (`-text`), sehingga SHA-256 cocok dengan audit. Kunci posisi `blind_key.json` **tidak** masuk Git dan disimpan Darel di luar repo.
  - **Penyimpangan dari batas lisensi DATA-04 (keputusan Darel, 8 Desember 2026):**
    - `predictions.jsonl` dan salinan buta memuat turunan teks LIGHT. Menurut DATA-04 (Batas lisensi), berkas seperti ini disimpan lokal atau di penyimpanan tim terbatas.
    - Darel memutuskan memasukkannya ke repo agar mudah diakses anggota. Alasan risikonya diterima: repo private (API publik GitHub 404) dan aksesnya terbatas pada anggota.
    - **Handoff ke Dianne:** tinjau dan perbarui batas lisensi LIGHT di `data/audit/DATA-04-serah-terima.md`. Bila tidak disetujui, berkas harus dihapus dari riwayat Git.

- **Salinan penilaian buta:**
  - `training/runs/ml04-paket/blind/blind_responses.jsonl` berisi 538 baris: test_id, A, dan B. E3 berada di posisi A sebanyak 271 kali.
  - Kunci posisi ada di `key/blind_key.json`, disimpan terpisah oleh Darel sampai skor dibekukan.
  - Catatan: gaya respons E0 (panjang, gaya asisten) mudah dikenali, sehingga penyamaran hanya sebagian.
- **Langkah berikut:** unggah `qa-e0-s42/`, `qa-e3-s42/`, `ml04-paket/reconcile.json`, `failures.csv`, dan `blind/` ke penyimpanan tim untuk Yasser (QA-03), tanpa folder `key/`. ML-04 selesai setelah Yasser mengonfirmasi paket dapat diaudit.

### 2026-12-08 · ML-04 · Persetujuan batch evaluasi

- **Disetujui:** Yasser, 8 Desember 2026 (disampaikan kepada Darel). Batch test held-out memakai paket `qa-02-v2.1` (`07eed7a`), held-out `3647ea50…`, dan seed 42. Model: E0 = Qwen3-4B-Instruct-2507 @ `cdbee75f…` dan E3 = `adapter_best` ML-03 `run-20261208-170902` langkah 508 (`481b342b…`). Target 538 × 2 = 1.076 keluaran.
- **Keluaran:** `training/runs/qa-e0-s42/` dan `training/runs/qa-e3-s42/` di mesin GPU. Setelah batch ini, test held-out tidak dipakai untuk keputusan pelatihan.

### 2026-12-08 · ML-04 · Penerimaan paket QA-02 dan smoke GPU E0/E3

- **Serah terima:** Yasser → Darel. Paket evaluasi `qa-02-v2.1` di `evaluation/` (commit terakhir `07eed7a`) diterima. SHA-256 `test_heldout.jsonl` di clone data `data-v1.0` cocok dengan manifest (`3647ea50…`). Isi paket: 200 kasus khusus dan 338 held-out (169 npc_v2, 169 light).
- **Smoke:** `evaluation\smoke.ps1 -Adapter training\runs\run-20261208-170902\ml03\adapter_best -Output training/runs/qa-smoke-v2`, hasil **LULUS**. E0 dan E3 masing-masing menghasilkan 2/2 respons `ok`, tanpa kegagalan generasi maupun loss. Penyebut token target sama untuk kedua model (light 16, npc_v2 9, all 25).
- **Versi:** Qwen/Qwen3-4B-Instruct-2507 @ `cdbee75f…`, bf16, torch 2.14.1+cu130, transformers 5.17.0, seed 42, template sha256 `64f85b19…`, manifest `cbf2baf4…`. Checksum adapter E3 di `run.json` sama dengan `adapter_best` ML-03 (`adapter_model.safetensors` `481b342b…`).
- **Loss smoke (bukan hasil evaluasi):** NLL rata-rata seluruh token E0 5.038, E3 1.903.
- **Bukti:** `training/runs/qa-smoke-v2/{E0,E3}/` (`run.json`, `predictions.jsonl`, `test_loss_results.csv`) di mesin GPU, diabaikan Git.
- **Langkah berikut:** batch held-out E0/E3 seed 42 (target 538 × 2 = 1.076 keluaran) setelah persetujuan batch tim. `--heldout` diarahkan ke clone data `kita-npc-data-v1.0`.

### 2026-12-08 · ML-03 · Pelatihan E3 `run-20261208-170902`

- **Status:** lulus semua cek.
- **Pelatihan:** 508 langkah optimizer (perkiraan 508), micro-batch 4 × accum 4, presisi bf16, 5893.6 s, puncak VRAM 14.63 GiB reserved.
- **Token aktual:** {'npc_v2': 1350, 'light': 2700} sampel unik, masing-masing dilihat 2×; token target {'light': 610260, 'npc_v2': 1589250}, porsi {'light': 0.2775, 'npc_v2': 0.7225}.
- **Validasi (NLL per token target):** E0 npc_v2 3.1574, light 5.3960, macro 4.2767. E3 terbaik langkah 508: npc_v2 1.6616, light 2.6214, macro 2.1415 (dipilih dengan macro_valid_nll; langkah dengan NLL valid NaN/Inf ditolak: tidak ada; langkah dengan loss train NaN/Inf: tidak ada).
- **Adapter terbaik:** `adapter_model.safetensors` sha256 `481b342b44d61bc5b7b80c9042cc67dfb50fe74ef8829c1945f7401759276b53`; lokasi lokal `training/runs/run-20261208-170902/ml03/adapter_best/` (diabaikan Git).
- **Penyimpangan anggaran:** tidak ada.
- **Bukti:** [`training/audit/ML-03-E3-run.json`](../../training/audit/ML-03-E3-run.json) (semua evaluasi validasi, konfigurasi efektif, checksum).
- **Langkah berikut:** unggah `adapter_best/` ke penyimpanan tim dan catat lokasinya untuk ML-04/ML-05.

### 2026-12-08 · ML-02 · Kelayakan konfigurasi E3 di GPU `run-20261208-164946`

- **Status:** lulus.
- **Konfigurasi:** [`training/configs/e3.json`](../../training/configs/e3.json), sha256 `377feab8ced0…`. Rencana CPU: [`ML-02-plan.json`](../../training/audit/ML-02-plan.json).
- **Anggaran:** sampling natural, 2 epoch, 2199510 token target, porsi {'npc_v2': 0.7225, 'light': 0.2775}.
- **VRAM (NVIDIA GeForce RTX 5060 Ti):** batas 14.63 GiB; percobaan 4×4 4.21 GiB; terpilih micro-batch × accum [4, 4].
- **Throughput:** 961.5 token/s; perkiraan latih 106.1 menit.
- **Bukti:** [`training/audit/ML-02-feasibility.json`](../../training/audit/ML-02-feasibility.json).

### 2026-12-08 · ML-01 · Hasil smoke run GPU `run-20261208-164946`

- **Status:** lulus semua cek.
- **Mesin:** Windows-10-10.0.19045-SP0, Python 3.13.17, NVIDIA GeForce RTX 5060 Ti (16311 MiB, compute 12.0), driver 617.14, CUDA driver 13.4.
- **Paket:** torch 2.14.1+cu130, unsloth 2026.12.3, trl 1.15.0, transformers 5.17.0, peft 0.22.0, bitsandbytes 0.50.2, triton-windows 3.9.0.post30. Daftar persis: `training/env/lock/windows-cu130.txt`.
- **Konfigurasi efektif:** model `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554`, 4-bit True, presisi bf16, max_seq_len 2048, LoRA r 16, batch 2 × accum 2, 20 langkah, seed 3407, config sha256 `d1d6197b831e…`.
- **Argumen SFTConfig yang tidak dikenal versi TRL terpasang:** tidak ada.
- **Run a:** status ok; loss 4.0334 → 0.7450 (20 langkah, 20.69 s, ~539.6 token/s); puncak VRAM latih 4.40 GiB allocated / 4.56 GiB reserved; uji tekanan 2×2048 ok (15.94 GiB reserved); probe base 4.9813, terlatih 1.0757, adapter dimuat ulang 1.0757; adapter `1bf514679023…`.
- **Run b:** status ok; loss 4.0334 → 0.7451 (20 langkah, 18.66 s, ~598.3 token/s); puncak VRAM latih 4.40 GiB allocated / 4.56 GiB reserved; uji tekanan 2×2048 ok (15.94 GiB reserved); probe base 4.9813, terlatih 1.0761, adapter dimuat ulang 1.0761; adapter `8e4f5733c5ed…`.
- **Pengulangan:** ok, selisih loss per langkah maks 0.0052 (toleransi 0.05).
- **Penerimaan data-v1.0 (DATA-04) di mesin ini:** LULUS; clone `285f0e8b5118`, Python 3.13.17, `LULUS: versi data-v1.0 lingkup darel` (lock data-v1.0.lock.json versi data-v1.0, lingkup darel: 21 cocok, 0 tidak cocok).
- **Bukti lengkap:** `training/runs/run-20261208-164946/` di mesin GPU (diabaikan Git).
- **Langkah berikut:** buka PR `darel/ml-01-gpu` untuk ditinjau, lalu ML-02.

### 2026-12-08 · ML-01 · Hasil smoke run GPU `run-20261208-163050`

- **Status:** belum lulus.
- **Mesin:** Windows-10-10.0.19045-SP0, Python 3.13.17, NVIDIA GeForce RTX 5060 Ti (16311 MiB, compute 12.0), driver 617.14, CUDA driver 13.4.
- **Paket:** torch 2.14.1+cu130, unsloth 2026.12.3, trl 1.15.0, transformers 5.17.0, peft 0.22.0, bitsandbytes 0.50.2, triton-windows 3.9.0.post30. Daftar persis: `training/env/lock/windows-cu130.txt`.
- **Konfigurasi efektif:** model `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554`, 4-bit True, presisi bf16, max_seq_len 2048, LoRA r 16, batch 2 × accum 2, 20 langkah, seed 3407, config sha256 `d1d6197b831e…`.
- **Argumen SFTConfig yang tidak dikenal versi TRL terpasang:** tidak ada.
- **Run a:** status failed; loss 4.0334 → 0.7481 (20 langkah, 39.36 s, ~283.7 token/s); puncak VRAM latih 4.40 GiB allocated / 4.56 GiB reserved; uji tekanan 2×2048 ok (15.94 GiB reserved); probe base 4.9813, terlatih 1.0783, adapter dimuat ulang 1.0841; adapter `614b51f9cd6f…`.
- **Penerimaan data-v1.0 (DATA-04) di mesin ini:** LULUS; clone `285f0e8b5118`, Python 3.13.17, `LULUS: versi data-v1.0 lingkup darel` (lock data-v1.0.lock.json versi data-v1.0, lingkup darel: 21 cocok, 0 tidak cocok).
- **Masalah:** run a: status failed, cek gagal ['base_reload_matches', 'adapter_reload_matches']; run b: report.json tidak ada; compare.json tidak ada.
- **Bukti lengkap:** `training/runs/run-20261208-163050/` di mesin GPU (diabaikan Git).
- **Langkah berikut:** perbaiki masalah di atas (bila OOM, ulangi dengan konfigurasi lebih ringan) lalu jalankan ulang gpu_run.ps1.

### 2026-12-08 · ML-01 · Hasil smoke run GPU `run-20261208-161647`

- **Status:** belum lulus.
- **Mesin:** Windows-10-10.0.19045-SP0, Python 3.13.17, NVIDIA GeForce RTX 5060 Ti (16311 MiB, compute 12.0), driver 617.14, CUDA driver 13.4.
- **Paket:** .
- **Konfigurasi efektif:** model `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554`, 4-bit True, presisi -, max_seq_len 2048, LoRA r 16, batch 2 × accum 2, 20 langkah, seed 3407, config sha256 `d1d6197b831e…`.
- **Argumen SFTConfig yang tidak dikenal versi TRL terpasang:** tidak ada.
- **Run a:** status error; loss - → - (- langkah, - s, ~- token/s); puncak VRAM latih - allocated / - reserved; uji tekanan -×- - (- reserved); probe base -, terlatih -, adapter dimuat ulang -; adapter `-…`.
- **Penerimaan data-v1.0 (DATA-04) di mesin ini:** GAGAL; clone `-`, Python -, `-` (-).
- **Masalah:** run a: status error; run b: report.json tidak ada; compare.json tidak ada; penerimaan data-v1.0 GAGAL: CalledProcessError: Command '['git', '-C', '<path>\\kita-npc-data-v1.0', 'rev-parse', 'HEAD']' returned non-zero exit status 128..
- **Bukti lengkap:** `training/runs/run-20261208-161647/` di mesin GPU (diabaikan Git).
- **Langkah berikut:** perbaiki masalah di atas (bila OOM, ulangi dengan konfigurasi lebih ringan) lalu jalankan ulang gpu_run.ps1.

### 2026-12-06 · ML-03 · Pelatihan berhenti pada loss NaN/Inf pertama

- **Temuan tinjauan:** loss hanya dicek dari `log_history` setelah `trainer.train()` selesai. Akibatnya NaN/Inf tidak menghentikan run, dan loss mentah per batch tidak pernah diperiksa.
- **Perbaikan** (commit `d7759e0`):
  - `SFTTrainer` dibungkus penjaga yang memeriksa loss mentah setiap micro-batch di `compute_loss`, sebelum backward. NaN/Inf pertama menghentikan run, sehingga batch berikutnya tidak dijalankan.
  - ML-03 dicatat gagal beserta nomor micro-batch, langkah optimizer, log, dan evaluasi sampai titik berhenti.
  - Cek `loss_guard_active` membuktikan penjaga benar-benar dipakai. Seleksi checkpoint tidak diubah.
- **Bukti:** 50 tes tanpa GPU lulus (3 tes baru dengan Trainer tiruan). Tanpa penjaga, tes yang membuktikan batch berikutnya tidak dijalankan gagal. Langkah GPU belum dijalankan.

### 2026-12-06 · ML-03 · Pemilih checkpoint menolak NLL NaN/Inf

- **Temuan tinjauan:** `select_best` bisa memilih checkpoint dengan NLL valid NaN. Contohnya NaN di langkah 50 dan 1,25 di langkah 100 menghasilkan langkah 50. Selain itu, Trainer secara default mengganti loss NaN/Inf di log dengan rerata sebelumnya, sehingga `loss_finite` bisa lolos.
- **Perbaikan** (commit `ee30688`):
  - Evaluasi dengan NLL valid NaN/Inf, per sumber atau macro, dibuang sebelum seleksi. Langkahnya dicatat di laporan dan riwayat, dengan cek `valid_nll_finite`.
  - Loss train ML-01 dan ML-03 dicatat mentah (`logging_nan_inf_filter=False`, dengan cek `raw_loss_logging`). Langkah dengan loss non-finite dicatat.
- **Bukti:** reproduksi kode lama memilih langkah 50, sedangkan kode baru memilih langkah 100 dan menolak langkah 50. 47 tes tanpa GPU lulus. Langkah GPU belum dijalankan.

### 2026-12-06 · ML-02, ML-03 · Perbaikan dua catatan tinjauan ulang

- **Perbaikan** (commit `cb71639`):
  - Validasi `training/configs/e3.json` kini memakai pengecekan eksplisit, bukan `assert`. Berkas test tetap ditolak walau Python dijalankan dengan `-O`.
  - ML-03 menghitung token target per sumber dari batch yang benar-benar dikirim ke model (`target_tokens_actual`) dan menyimpan anggaran ML-02 terpisah (`target_tokens_budget`). Selisih keduanya dicatat sebagai penyimpangan anggaran.
- **Bukti:** 45 tes tanpa GPU lulus (2 tes baru). Langkah GPU belum dijalankan.

### 2026-12-06 · ML-01, ML-02, ML-03 · Perbaikan temuan tinjauan PR

- **Temuan dan perbaikan** (commit `097c382`):
  - Urutan tahap tidak bisa lagi dilewati. Kelayakan GPU ML-02 menolak berjalan tanpa rencana CPU yang lulus dan sama dengan [`ML-02-plan.json`](../../training/audit/ML-02-plan.json), serta tanpa bukti ML-01 lulus dari mesin yang sama. ML-03 menolak laporan kelayakan yang gagal, dibuat dengan konfigurasi lain, atau berasal dari mesin lain. Bila cek CPU ML-02 gagal, GPU tidak dijalankan dan ML-02 dicatat Terhambat.
  - Commit otomatis `gpu_run.ps1 -Commit` menolak staging area yang sudah berisi perubahan, dan setiap commit dibatasi ke file tahapnya (`git commit --only`).
  - Berkas audit dan progres hanya memuat ringkasan error satu baris tanpa path lokal. Traceback lengkap tetap di `training/runs/`.
- **Bukti:** 43 tes tanpa GPU lulus (10 tes baru untuk gerbang, sanitasi, dan pembersihan path). Perilaku commit lama dan baru direproduksi di repo sementara: cara lama ikut membawa file lain yang sudah di-stage, cara baru tidak. Parser PowerShell 0 error.
- **Belum diuji:** langkah GPU, yang menunggu run di PC RTX 5060 Ti.

### 2026-12-06 · ML-02 · Konfigurasi E3 dikunci dan anggaran token diukur di laptop

- **Keputusan Darel:**
  - Sampling natural: setiap epoch memakai semua 4.050 sampel unik tepat sekali, diacak dengan seed 3407, tanpa upsampling atau pembobotan sumber.
  - Anggaran 2 epoch.
  - Checkpoint dipilih dari rata-rata makro NLL valid per sumber.
  - ML-01 → ML-02 → ML-03 dijalankan sekali jalan di PC GPU.
- **Konfigurasi terkunci** [`training/configs/e3.json`](../../training/configs/e3.json):
  - Model: Qwen3-4B-Instruct-2507 @ `cdbee75f…`, 4-bit.
  - Loss pada isi semua giliran assistant ditambah `<|im_end|>`.
  - LoRA r16/α16/dropout 0 di semua proyeksi linear.
  - lr 2e-4 linear, warmup 3%, AdamW 8-bit, max_grad_norm 1,0, batch efektif 16, max_seq_len 2048, seed 3407.
  - Tangga micro-batch 4×4 → 2×8 → 1×16. Batch efektif tetap 16, sehingga semantik konfigurasi tidak berubah bila VRAM kurang.
  - Validasi dan checkpoint setiap 50 langkah.
- **Rencana token** [`training/audit/ML-02-plan.json`](../../training/audit/ML-02-plan.json), dari `ml02_plan.py` pada data-v1.0 hasil pembuatan ulang di laptop. Status **LULUS**:
  - SHA tokenizer dan keempat berkas train/valid sama dengan lock. Jumlah baris sesuai lock.
  - 0 baris terpotong dan 0 token batas.
  - Per epoch: token target NPC 794.625 dan LIGHT 305.130.
  - Anggaran 2 epoch: 2.199.510 token target (NPC 72,25%, LIGHT 27,75%) dan 5.092.952 token forward.
  - 508 langkah optimizer untuk setiap anak tangga, dengan setiap sampel dilihat 2×.
  - Token target valid: NPC 98.355 dan LIGHT 19.685.
- **E0:** base yang sama tanpa pelatihan. NLL valid E0 dihitung di awal ML-03 (LoRA B = 0) dan diverifikasi ulang dengan base yang dimuat sendiri.
- **Test:** kode menolak berkas test (`e3_common.load_split` hanya menerima `train`/`valid`, dan konfigurasi dengan nama berkas `test` ditolak).
- **Orkestrator** `training/gpu_run.ps1` menggantikan `gpu_ml01.ps1`. Isinya penerimaan data, ML-01, ML-02 (cek ulang rencana dan kelayakan VRAM serta throughput), dan ML-03 (latih, pilih checkpoint, verifikasi muat ulang E0/E3). Progres diisi otomatis dan setiap tugas di-commit terpisah.
- **Hasil tes:** 33/33 tes tanpa GPU lulus, dan parser PowerShell memberi 0 error.
- **Langkah berikut:** jalankan `training\gpu_run.ps1 -Commit -Push` di PC GPU.

### 2026-12-06 · ML-01 · Kode smoke run dan lingkungan GPU portabel

- **Keputusan Darel:**
  - Mesin GPU adalah RTX 5060 Ti 16 GB dengan Windows native. Colab Free (T4) menjadi cadangan, dengan fixture sintetis saja.
  - Laptop (RTX 3050 4 GB) hanya untuk menyiapkan kode dan verifikasi data CPU.
- **Revisi model:** `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554`. Ini `main` HF per 2026-12-06 (commit 2025-09-17) dan sama dengan revisi tokenizer di lock `data-v1.0`, jadi statistik token DATA-03 tidak perlu dihitung ulang. Lisensi Apache-2.0.
- **Lingkungan:** Unsloth `2026.12.3` (PyPI, 2026-12-04), Python 3.13 disarankan. torch dipasang dari indeks CUDA PyTorch sesuai driver (`cu130` untuk CUDA driver 13.x, `cu128` untuk 12.8–12.9). Versi persis seluruh paket ditulis `setup_env.ps1` ke `training/env/lock/` dan di-commit setelah smoke run GPU lulus.
- **Keluaran** (commit `fd9976de878a9edbba4cc6cd4658cd8ed8d2f29c`, branch `darel/ml-01-gpu`):
  - `setup_env.ps1` dan `run_ml01.ps1` untuk pindah mesin dengan dua perintah;
  - `smoke_qlora.py` (latih, simpan dan muat ulang adapter, puncak VRAM, uji tekanan 2×2048);
  - `compare_runs.py` (pengulangan run);
  - `chat_data.py` (loader dan masking assistant);
  - `receive_data.py` (penerimaan DATA-04);
  - fixture sintetis 14 dialog EN/ID.
- **Hasil tes di laptop (tanpa GPU):**
  - `python -I -m unittest discover -s training/tests`: 20/20 lulus, termasuk tokenizer Qwen asli dan kesamaan render dengan `split.render_chat` milik Dianne.
  - Kedua skrip PowerShell lolos parser.
  - `smoke_qlora.py` tanpa torch menulis laporan `status: error` dan keluar dengan kode bukan nol.
  - Ditemukan dan ditangani: driver NVIDIA 617 mencetak `CUDA UMD Version`, bukan `CUDA Version`.
- **Pembaruan:** branch `darel/ml-01-gpu` sudah di-push ke origin. Ditambahkan `gpu_ml01.ps1` dan `report_ml01.py` agar seluruh ML-01 di PC GPU berjalan dengan satu perintah, termasuk penerimaan data dan pencatatan progres.
- **Langkah berikut:** jalankan `gpu_ml01.ps1 -Commit -Push` di mesin GPU (kemudian diganti `gpu_run.ps1`, lihat entri ML-02 di atas). Skrip mengisi GPU, driver, konfigurasi efektif, puncak VRAM, dan hasil pengulangan di sini secara otomatis, lalu meng-commit `env/lock/windows-<indeks>.txt`. Jika OOM, ulangi dengan konfigurasi lebih ringan; argumennya tercatat di konfigurasi efektif. Setelah itu buka PR.

### 2026-12-06 · DATA-04 · Verifikasi data-v1.0 di laptop (sebelum penerimaan di mesin GPU)

- **Lingkungan:** Windows 11, Python 3.13.14, clone bersih terpisah pada `285f0e8b5118cc5d7f23c8afe6f0bc5cf6b2124a` (merge PR #5 di `main`). `git status --porcelain` kosong sebelum dan sesudah. SHA-256 lock `760a41d7…af94`.
- **Pembuatan ulang:** `audit_sources → normalize → split → test_pack` semua exit 0 (sekitar 2,5 menit). Checksum raw `COCOK`, dan berkas audit yang dibuat ulang byte-identik.
- **Hasil:**
  - `verify_data.py --scope darel`: `LULUS` (21 cocok). Lingkup all: 31 cocok, 0 tidak cocok.
  - `test_pack.py --check`: `LULUS`.
  - `validate.py --final` train dan valid: 4.388 baris, 0 ditolak.
  - `unittest` data: 150/150.
  - `receive_data.py`: `LULUS`.
- **Kecocokan dengan loader ML** (`chat_data.py`, tokenizer `cdbee75f…`):
  - Jumlah baris 1.350 / 2.700 / 169 / 169.
  - 0 token melintasi batas target dan 0 baris melebihi 2.048 token (maksimum 1.700).
  - Token konten assistant sama persis dengan statistik DATA-03 untuk keempat berkas (train 783.828 + 289.801 = 1.073.629).
  - Token target termasuk `<|im_end|>`: NPC train 794.625 dan LIGHT train 305.130, atau 72,3% dan 27,7%. Masukan ini dipakai untuk ML-02.
- **Belum dikonfirmasi:**
  - Daftar cek Darel di [serah terima DATA-04](../../data/audit/DATA-04-serah-terima.md) mensyaratkan pembuatan ulang di mesin GPU. Langkah ini dijalankan ulang di sana dengan `receive_data.py --regenerate`.
  - Hash commit rilis resmi `285f0e8` belum dicatat Dianne di progresnya.

[Checklist Darel](../tugas/darel.md) · [Log AI Darel](../log-ai/darel.md)
