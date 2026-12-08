# Progres Yasser · Evaluation & QA

Baseline 5 Desember 2026. Susun matriks skenario EN/ID dan 10 NPC baru.

| ID tugas | Status | Bukti atau commit | Handoff atau penghambat |
| --- | --- | --- | --- |
| QA-01 | Siap ditinjau | `26334fa` kasus dan rubrik | 200 ID unik, 100 kombinasi NPC, bahasa dan kategori dengan dua kasus masing-masing. |
| QA-02 | Siap ditinjau | `bbcc597` runner, manifest dan panduan. Tiga tes lokal lulus. | 7 Desember 2026: Yasser menerima DATA-04. Verifikasi `data-v1.0` lingkup Yasser lulus (19 cocok, 0 berbeda). Paket berisi 338 kasus, masing-masing 169 NPC-Dialogue v2 dan LIGHT. Menunggu konfirmasi penerimaan paket evaluasi oleh Darel. |
| QA-03 | Siap ditinjau | [Audit ML-04](../../evaluation/QA-03.md), 17/17 lulus | Paket Darel diterima untuk QA-04. Daftar rerun kosong. |
| QA-04 | Siap ditinjau | [Laporan kandidat](../../evaluation/QA-04.md) dan skor A/B, seed 42 | E3 langkah 508 direkomendasikan untuk Debby dan Darel. Menunggu tinjauan Yasser dan penerimaan tim. |

Perbarui tabel ketika status berubah. Untuk riwayat penting, tambahkan tanggal, ID tugas, hasil tes, tautan commit/PR atau versi artefak, dan langkah berikut. Catat siapa pengirim dan penerima untuk serah terima. Gunakan status dari [progres proyek](README.md).

[Checklist Yasser](../tugas/yasser.md) · [Log AI Yasser](../log-ai/yasser.md)

### 7 Desember 2026 — Revisi QA-01 dan QA-02

- QA-01, `83e3e57`: kedua pertanyaan memory menggunakan sepuluh lokasi yang sama dengan frekuensi seimbang pada EN dan ID. Empat tes lokal lulus.
- QA-02, `9bba4ea`: paket `qa-02-v2` menambahkan dua fixture sintetis dan smoke GPU E0/E3. Kedua fixture lulus pemeriksaan batas prompt dan referensi menggunakan tokenizer.json dan chat template Qwen asli pada revisi terkunci. DATA-04 tetap memakai lock yang telah diverifikasi.
- Eksekusi model GPU masih menunggu environment ML-01 dan adapter E3 Darel. Percobaan lokal berhenti sebelum inferensi karena torch belum terpasang. Instruksi dan kriteria lulus tersedia di evaluation/README.md.

- QA-02, `07eed7a`: versi qa-02-v2.1 memilih interpreter training/.venv untuk smoke dan panduan batch. Empat unit test lulus. Uji wrapper dengan venv sementara dan runner sintetis mengonfirmasi interpreter E0/E3 saat python global diblokir. Pesan saat venv hilang juga teruji. Smoke model GPU tetap menunggu Darel.
