# Progres Dianne · Data Engineer

Baseline 5 Desember 2026. Periksa sumber, versi, dan izin penggunaan data.

| ID tugas | Status | Bukti atau commit | Handoff atau penghambat |
| --- | --- | --- | --- |
| DATA-01 | Siap ditinjau | [Laporan audit](../../data/audit/DATA-01-audit.md) · [inventaris](../../data/audit/source_inventory.json) · commit `8526335` di branch `dianne/data-01-audit` · [PR #2](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/2) | **Penghambat:** izin distribusi data LIGHT belum jelas (mirror tanpa lisensi, MIT resmi hanya untuk kode). Perlu keputusan tim sebelum DATA-02 memakai LIGHT. |
| DATA-02 | Belum mulai | — | — |
| DATA-03 | Belum mulai | — | — |
| DATA-04 | Belum mulai | — | — |

Perbarui tabel ketika status berubah. Untuk riwayat penting, tambahkan tanggal, ID tugas, hasil tes, tautan commit/PR atau versi artefak, dan langkah berikut. Catat siapa pengirim dan penerima untuk serah terima. Gunakan status dari [progres proyek](README.md).

## Riwayat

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
- Langkah berikut: tinjauan dan merge PR #2, keputusan tim soal sumber dan izin LIGHT, lalu DATA-02.

[Checklist Dianne](../tugas/dianne.md) · [Log AI Dianne](../log-ai/dianne.md)
