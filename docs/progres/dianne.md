# Progres Dianne · Data Engineer

Baseline 5 Desember 2026. Periksa sumber, versi, dan izin penggunaan data.

| ID tugas | Status | Bukti atau commit | Handoff atau penghambat |
| --- | --- | --- | --- |
| DATA-01 | Selesai | [Laporan audit](../../data/audit/DATA-01-audit.md) · [inventaris](../../data/audit/source_inventory.json) · commit `8526335` · [PR #2](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/2) ditinjau Darel dan di-merge ke `main` (`aa51ae6`) | Penghambat izin LIGHT **sudah diputuskan** (keputusan Darel, 2026-12-06): LIGHT dicoba digabung dan diolah lokal saja. Lihat riwayat DATA-02. |
| DATA-02 | Siap ditinjau | [Laporan normalisasi](../../data/audit/DATA-02-normalisasi.md) · [statistik](../../data/audit/DATA-02-stats.json) · commit `0b9cbfc` di branch `dianne/data-02-normalisasi` · [PR #3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3) | Catatan untuk Darel, Yasser, Debby, dan DATA-03 ada di laporan. |
| DATA-03 | Belum mulai | — | — |
| DATA-04 | Belum mulai | — | — |

Perbarui tabel ketika status berubah. Untuk riwayat penting, tambahkan tanggal, ID tugas, hasil tes, tautan commit/PR atau versi artefak, dan langkah berikut. Catat siapa pengirim dan penerima untuk serah terima. Gunakan status dari [progres proyek](README.md).

## Riwayat

### 2026-12-06 · DATA-02 · Revisi setelah review Darel di PR #3

- **Masukan:** review Darel di [PR #3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3) berisi dua temuan P2:
  1. `normalize.py` menulis JSONL sebelum validasi.
  2. `validate.py` meloloskan berkas kosong dan crash untuk tipe JSON yang salah.
- **Perbaikan:**
  - Penulisan atomik: berkas sementara divalidasi dulu, lalu `os.replace`. Jika gagal, keluaran lama dan `DATA-02-stats.json` tidak diubah.
  - Validator mengecek tipe semua field dan isi `messages`. Berkas kosong membuat exit 1.
  - Rincian ada di [laporan](../../data/audit/DATA-02-normalisasi.md#revisi-setelah-review-pr-3).
- **Hasil tes:**
  - Tes baru gagal pada skrip lama (`failures=6, errors=6`) dan lulus setelah perbaikan. Total `unittest` 46/46.
  - Validator menerima 20.982 baris dan menolak berkas kosong.
  - SHA-256 `npc_v2.jsonl`, `light.jsonl`, dan `DATA-02-stats.json` tidak berubah, dan dua kali run tetap identik.
  - `check_no_light_text.py` bersih.
- **Status:** tetap **Siap ditinjau**. Commit: `5046d80e6d05987b5fc35b27421d7441dc048584` (`fix(data): validasi atomik dan cek tipe validator (DATA-02)`). Author dan committer: Dianne. Sudah di-push, [PR #3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3).

### 2026-12-06 · DATA-02 · Normalisasi dialog dan validator

- Keputusan Darel (ketua) yang dipakai:
  1. NPC v2: pesan `user` pertama (persona) dipindah ke `system`. NPC boleh bicara duluan, sehingga urutannya `system → assistant (sapaan) → user → …`, tanpa pesan pembuka buatan.
  2. Nama karakter ber-merek atau ber-hak cipta (Bugs Bunny, Thor, dan lainnya) boleh dipakai dan tidak perlu disaring.
  3. LIGHT dicoba digabung. Jika ternyata tidak layak, proyek memakai NPC v2 saja. LIGHT diolah lokal saja (opsi b di DATA-01): keluaran di folder yang diabaikan Git, dan fixture memakai teks sintetis.
- Keputusan Dianne:
  - Percakapan NPC dengan pesan `user` kosong dipotong sebelum pesan kosong pertama (3 percakapan).
  - Dialog LIGHT bertag ParlAI dibuang utuh.
  - 430 dialog LIGHT yang hanya berisi `system` + `assistant` dipertahankan.
  - `system` LIGHT memakai format berlabel (`Character:` / `Setting:` / `Talking to:`).
  - Dari 6 pasangan dialog LIGHT dua perspektif, baris kedua (urutan bergeser) dibuang dengan alasan "urutan keliru, duplikat perspektif". ID-nya tercatat di laporan.
  - Percakapan disimpan utuh. Pemilihan token loss menjadi wewenang Darel, dan target evaluasi menjadi wewenang Yasser.
- Cek manual 10 dialog LIGHT (seed `20261206`): pemetaan indeks genap = `self_name` (`assistant`) dan ganjil = `partner_name` (`user`) konsisten di 10 dari 10 dialog.
- Hasil:
  - NPC v2: 1.689 masuk, 1.689 keluar (`split = unassigned`).
  - LIGHT: 20.075 masuk, 19.293 keluar (16.351 / 977 / 1.965). Yang dibuang 756 dialog dengan kurang dari 2 ucapan, 20 dialog bertag ParlAI, dan 6 duplikat perspektif.
- Hasil tes:
  - `unittest` 41/41 lulus.
  - Validator menerima 20.982/20.982 baris.
  - Dua kali menjalankan skrip menghasilkan SHA-256 keluaran yang identik.
  - Checksum data mentah cocok.
  - `check_no_light_text.py` bersih.
  - `git check-ignore` memastikan `data/processed/` diabaikan.
- Commit: `0b9cbfc5e22dd79e644f3dd96d13a715ae80d528` (`feat(data): normalisasi dialog dan validator (DATA-02)`) di branch `dianne/data-02-normalisasi`. Author dan committer: Dianne. Sudah di-push.
- PR: [#3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3) ke `main`, menunggu tinjauan.
- Langkah berikut: tinjauan dan merge PR #3, lalu DATA-03.

### 2026-12-06 · DATA-01 · Audit dua sumber data

- Keluaran: inventaris sumber dengan revisi HF terkunci, checksum, lisensi, akses, jumlah per split, dan skema, beserta kasus cacat dan verifikasi hipotesis DATA-02. Rinciannya ada di [laporan audit](../../data/audit/DATA-01-audit.md).
- Hasil tes:
  - `unittest` detektor: 17/17 lulus.
  - Checksum kelima berkas cocok dengan metadata HF.
  - Dua kali menjalankan skrip menghasilkan `source_inventory.json` identik byte demi byte (SHA-256 `f9255f60…d8cf`).
  - `git check-ignore` memastikan `data/raw/`, `data/samples/`, dan `data/.venv/` tidak masuk Git.
  - `check_no_light_text.py`: tidak ada teks asli LIGHT di berkas yang akan dikomit. Kontrol positif terdeteksi.
- Status mengikuti istilah resmi: **Siap ditinjau**, dengan penghambat izin LIGHT tercatat. Status yang sama dipakai di laporan audit.
- Jumlah awal:
  - NPC v2: 1.689 percakapan. Card menyebut 1.688 dan 35 generasi gagal, tetapi data menunjukkan 1.689 baris info terpakai tepat sekali dan 34 baris info tanpa percakapan.
  - LIGHT: 17.075 / 1.000 / 2.000, termasuk 703 / 22 / 31 dialog kosong.
- Catatan DATA-02:
  - Persona NPC terverifikasi ada di pesan `user` pertama (tidak ada role `system`).
  - LIGHT tidak berlabel pembicara. Dengan indeks mulai 0, heuristik menunjukkan indeks genap (0, 2, …) milik `self_name` dan indeks ganjil (1, 3, …) milik `partner_name`, tetapi ini perlu verifikasi manual.
  - Emote LIGHT muncul inline (`*…*`, `(…)`, `[…]`) dan ada sisa tag ParlAI.
- Catatan DATA-03:
  - Nama karakter NPC berulang sekitar 20× per karakter (101 nama unik), sehingga split perlu dikelompokkan per karakter.
  - Persona LIGHT tumpang tindih di antara split resmi.
- Commit: `8526335783904adf12fa5ed9430c3515420c4146` di branch `dianne/data-01-audit`, sudah di-push.
- PR: [#2](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/2) ke `main`, menunggu tinjauan.
- Pembaruan 2026-12-06: PR #2 ditinjau Darel dan di-merge ke `main` (`aa51ae6`). Penghambat izin LIGHT sudah diputuskan oleh Darel, sehingga status menjadi **Selesai**.
- Langkah berikut: tinjauan dan merge PR #2, keputusan tim soal sumber dan izin LIGHT, lalu DATA-02.

[Checklist Dianne](../tugas/dianne.md) · [Log AI Dianne](../log-ai/dianne.md)
