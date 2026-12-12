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
| QA-07 | Siap ditinjau | [Laporan](../../evaluation/QA-07.md), [notebook](../../evaluation/qa07_evaluation.ipynb), `40d5b07` | 13 Desember 2026. Gemma menilai 600/600 respons. Rekomendasi untuk ML-08 dan deployment adalah E0 (82%) sebagai model utama dan E3-v2 (65,5%) sebagai pembanding demo. E1 mendapat 55,5%. Kedua adapter gagal ambang. Menunggu tinjauan. |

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
