# Progres Yasser · Evaluation & QA

Baseline 5 Desember 2026. Susun matriks skenario EN/ID dan 10 NPC baru.

| ID tugas | Status | Bukti atau commit | Handoff atau penghambat |
| --- | --- | --- | --- |
| QA-01 | Selesai | `26334fa` kasus dan rubrik, `83e3e57` revisi memory | Checklist QA-01 terpenuhi. Sebanyak 200 kasus khusus dipakai dalam batch ML-04. |
| QA-02 | Selesai | Paket `qa-02-v2.1` (`07eed7a`), penerimaan Darel dan smoke GPU di `b45d506` | Verifikasi DATA-04 oleh Yasser lulus. Darel menerima dan menjalankan paket untuk ML-04. |
| QA-03 | Selesai | [Audit ML-04](../../evaluation/QA-03.md), `7dd546b` | Yasser menerima paket Darel. Pada seed 42, 17/17 pemeriksaan lulus dan 1.076/1.076 keluaran lengkap. Daftar rerun kosong. |
| QA-04 | Siap ditinjau | [Laporan kandidat](../../evaluation/QA-04.md) dan [skor A/B](../../evaluation/QA-04-skor.csv), `4899250` | Yasser telah meninjau temuan persona. E3 langkah 508 direkomendasikan untuk uji deployment. Menunggu konfirmasi penerimaan dari Darel dan Debby. |
| QA-05 | Siap ditinjau | [Manifest dan instruksi ML-07](../../evaluation/QA-05.md) | DATA-09 terverifikasi, judge dan ambang terkunci. Uji GPU dan server Ollama masih perlu dijalankan. |
| QA-06 | Siap ditinjau | [Audit ML-07](../../evaluation/QA-06.md) dan [skrip](../../evaluation/qa06_audit.py), `275d37b` | 13 Desember 2026 · Paket ML-07 lulus 29/29 pemeriksaan. Seluruh 1.614 keluaran lengkap. Satu respons LIGHT terpotong. Daftar rerun kosong untuk tim ML. Paket siap untuk QA-07. |
| QA-07 | Siap ditinjau | [Keputusan setelah ML-12](../../evaluation/QA-07.md), [evaluasi awal](../../evaluation/qa07_evaluation.ipynb) | 13 Desember 2026. E4 lulus QA-05 (85% vs 82%). Untuk deployment gunakan E4 sebagai model utama dan E0 sebagai pembanding. McNemar per seed belum signifikan. Paket final ml08-e4-final. |
| QA-08 | Siap ditinjau | [Tutorial terpadu](../tutorial/README.md) · [Evaluasi](../tutorial/03-evaluasi.md) · [Verifikasi](#verifikasi-qa-08) | Tutorial terpadu dan audit lokal siap ditinjau. Uji oleh anggota lain dikecualikan dari cakupan QA-08. |

Perbarui tabel ketika status berubah. Untuk riwayat penting, tambahkan tanggal, ID tugas, hasil tes, tautan commit/PR atau versi artefak, dan langkah berikut. Catat siapa pengirim dan penerima untuk serah terima. Gunakan status dari [progres proyek](README.md).

[Checklist Yasser](../tugas/yasser.md) · [Log AI Yasser](../log-ai/yasser.md)

### 7 Desember 2026 — Revisi QA-01 dan QA-02

- QA-01, `83e3e57`: kedua pertanyaan memory menggunakan sepuluh lokasi yang sama dengan frekuensi seimbang pada EN dan ID. Empat tes lokal lulus.
- QA-02, `9bba4ea`: paket `qa-02-v2` menambahkan dua fixture sintetis dan smoke GPU E0/E3. Kedua fixture lulus pemeriksaan batas prompt dan referensi menggunakan tokenizer.json dan chat template Qwen asli pada revisi terkunci. DATA-04 tetap memakai lock yang telah diverifikasi.
- Eksekusi model GPU masih menunggu environment ML-01 dan adapter E3 Darel. Percobaan lokal berhenti sebelum inferensi karena torch belum terpasang. Instruksi dan kriteria lulus tersedia di evaluation/README.md.

- QA-02, `07eed7a`: versi qa-02-v2.1 memilih interpreter training/.venv untuk smoke dan panduan batch. Empat unit test lulus. Uji wrapper dengan venv sementara dan runner sintetis mengonfirmasi interpreter E0/E3 saat python global diblokir. Pesan saat venv hilang juga teruji. Smoke model GPU tetap menunggu Darel.

### 9 Desember 2026 — Tinjauan QA-04

Yasser mengonfirmasi bahwa pada dua kasus persona, skor rata-rata E3 lebih rendah daripada E0 (2,5 vs 3,5 dari 5). Hasil tersebut menjadi catatan untuk uji deployment.

### 2026-12-12 · Finalisasi QA-05

Kontrak DATA-09 test-pack/2 diterima untuk implementasi. Finalisasi QA-05 memverifikasi dua split test dan paket held-out terhadap lock DATA-09, memeriksa potongan referensi NLL terakhir, lalu mengunci judge dan kriteria sebelum ML-07. Paket test dan judge produksi masih diperlukan untuk menerbitkan manifest final.

### 2026-12-13 - Penguncian QA-05

PR #31 memuat manifest qa-05-v1. Verifikasi dua split dan paket DATA-09 lulus untuk 338 dialog. Runner menyiapkan 538 prediksi per model. Sepuluh tes QA-05 dan seluruh 14 tes evaluasi lulus. Pemeriksaan server memakai simulasi.

### Verifikasi QA-08

16 Desember 2026 · Acuan `49918f0` ditambah draf QA-08. Tindak lanjut training [#64](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/64), [review data #62](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/62#issuecomment-7757770481) dan [review deployment #60](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/60#issuecomment-7757773158) sudah masuk ke main. Tim QA menyatukan empat bab dalam Markdown dan menyiapkan [langkah penerimaan](../tutorial/README.md#uji-penerimaan-qa-08).

**Hasil dari salinan bersih** menggunakan arsip Git dan draf tutorial di Windows, Python 3.14.7. Paket ML-07 dan tiga masukan DATA-09 dibaca dari Downloads. Mesin dan interpreter masih sama dengan lingkungan kerja QA.

- 140 rujukan lokal pada kelima Markdown tersedia, termasuk 34 tautan berjangkar dan 16 PNG dengan checksum blok valid. Empat tautan PR dan dua tautan web eksternal dapat dibuka.
- `python -B -m unittest discover -s evaluation` lulus 14 tes. `python -B -m unittest training.tests.test_ml07 training.tests.test_ml08 training.tests.test_ml12 deployment.test_deployment app.test_presets` lulus 34 tes.
- [Bukti audit](../tutorial/img/yasser/audit-qa08.png) mencakup 1.614 keluaran, 29 pemeriksaan dan nol rerun. Mode `check` ML-12 mengonfirmasi E0, held-out dan metrik QA-07. [Grafik](../tutorial/img/yasser/hasil-e4.png) memakai rekap ML-12 tersimpan. Training, batch E4 dan penilaian Gemma tidak diulang.

**Batas verifikasi.** Pada 16 Desember 2026, pemilik QA-08 memutuskan untuk melewati replikasi oleh anggota lain. Catatan ini memperbarui cakupan uji pada checklist awal.

- Verifikasi data dengan `--scope all` belum lulus pada arsip tanpa hasil build. Ada 13 artefak v2 dan 9 artefak v1 yang tidak tersedia.
- Ollama dan model GGUF tidak tersedia di lingkungan QA. Bukti demo pada bab 4 berasal dari pengujian deployment.

### 2026-12-16 · Tinjauan ML-09 untuk QA-08

Tim QA meninjau [tutorial training](../tutorial/02-training.md) pada `17e67b2` setelah PR [#52](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/52), #54 dan #55 masuk ke `main`. Tim ML diminta menindaklanjuti tiga temuan berikut.

1. **Cegah pengemasan hasil training yang gagal.** Pada simulasi sel terakhir [notebook ML-11](../../training/notebooks/colab_ml11.ipynb), kode keluar 1 dengan checkpoint terpilih masih menghasilkan pesan “Selesai”. Dalam uji terpisah, `check_adapter()` di [skrip ML-08](../../training/scripts/ml08_package.py) menerima laporan berstatus `failed` dengan pemeriksaan muat ulang gagal saat hash cocok. Tambahkan tes regresi untuk hasil baru dan lama. Tampilkan kegagalan, cegah pengemasan, dan pertahankan larangan mengulang training demi skor lain. Laporan yang lulus dengan hash cocok harus tetap diterima.
2. **Perbarui bagian 8.** [QA-07](../../evaluation/QA-07.md) sudah melaporkan uji McNemar eksak dua sisi. Selisih E4 dan E0 belum signifikan pada taraf 5% untuk seed 42 (p = 0,1460) maupun 43 (p = 1,0000). Pemilihan E4 mengikuti kriteria QA-05.
3. **Bedakan folder paket uji di bagian 7.** Beri contoh akhiran unik pada `PACKAGE` sebelum membentuk `LOCAL_OUT` dan `DRIVE_OUT` di [notebook ML-08](../../training/notebooks/colab_ml08.ipynb). Dua anggota harus bisa membuat paket sementara masing-masing tanpa menimpa paket yang sudah ada.

Sebanyak 130 tes training lulus dan 3 dilewati karena tokenizer Qwen dan Matplotlib belum tersedia. SHA-256 empat berkas data di Drive cocok dengan audit ML-11. Run resmi E4 berstatus `ok`, dengan checkpoint 121 dan NLL 1,8736. Hash konfigurasi dan bobot adapter cocok dengan manifest ML-08. Tinjauan ini tidak mencakup pelatihan ulang di GPU.
