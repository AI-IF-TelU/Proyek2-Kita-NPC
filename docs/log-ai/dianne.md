# Log AI Dianne · Data Engineer

Gunakan [format log dan aturan sanitasi](README.md) ketika AI menambah atau mengubah kode untuk tugas Dianne.

## 2026-12-06 · DATA-01 · Skrip audit dua sumber data

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Membaca aturan repo dan metadata HF.
  - Mengunduh kedua sumber pada revisi terkunci ke `data/raw/` (diabaikan Git).
  - Menulis skrip audit, tes, dan laporan, lalu menjalankan tes dan skrip.
  - Memeriksa lisensi LIGHT dari parl.ai dan repo ParlAI/LIGHT.
- File repo yang diubah:
  - `data/.gitignore`: mengabaikan `raw/`, `samples/`, `.venv/`, dan parquet/arrow.
  - `data/requirements-audit.txt`: pin `huggingface_hub==2.6.0` dan `pyarrow==26.0.1`.
  - `data/scripts/audit_sources.py`: unduh per revisi, verifikasi checksum (SHA-256 LFS atau SHA-1 blob Git), detektor cacat, uji hipotesis persona/pembicara/emote, sampel ber-seed, dan inventaris JSON.
  - `data/tests/test_audit.py`: tes unit dengan fixture sintetis (16 tes pada versi pertama).
  - `data/audit/source_inventory.json`, `data/audit/DATA-01-audit.md`: keluaran dan laporan.
- Tes yang dijalankan:
  - `data/.venv/Scripts/python -I -m unittest discover -s data/tests -v`: 16 tes OK.
  - `data/.venv/Scripts/python -I data/scripts/audit_sources.py`: dijalankan dua kali, exit 0, `checksum: COCOK`, dan inventaris identik byte demi byte.
  - Percobaan pertama gagal (`AttributeError` pada kunci histogram integer), lalu diperbaiki di `strip_private`.
  - `git check-ignore` lulus untuk data mentah, sampel, dan venv.
- Revisi sebelum commit, atas permintaan kedua:
  - `audit_sources.py`: tambah `npc_name` dan `map_to_info` untuk memetakan percakapan NPC ke `Generated_info` (hasilnya 1.689 cocok satu-satu dan 34 baris info tanpa percakapan), serta dokumentasi indeks mulai 0.
  - `test_audit.py`: fixture emote diganti teks sintetis, karena versi pertama memuat satu ucapan asli LIGHT dan satu potongannya. Ditambah tes `map_to_info`.
  - `check_no_light_text.py` (baru): pemeriksa teks LIGHT memakai shingle 6 kata dan kecocokan persis, dengan kontrol positif.
  - Tes setelah revisi: `unittest` 17 tes OK. Audit dua kali menghasilkan exit 0, `checksum: COCOK`, dan inventaris identik. `check_no_light_text.py` tidak menemukan teks LIGHT.
- Commit kode terverifikasi: `8526335783904adf12fa5ed9430c3515420c4146` (`feat(data): audit dua sumber data (DATA-01)`) di branch `dianne/data-01-audit`. Author dan committer: Dianne. Sudah di-push. PR: [#2](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/2).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan DATA-01 saja (Audit dua sumber data)
sesuai docs/tugas/dianne.md. Baca AGENTS.md, docs/KONTRAK.md, dan bagian
dataset di docs/RANCANGAN.md dulu, lalu cocokkan identitas dan lingkupku.

Sumber:
- https://huggingface.co/datasets/chimbiwide/NPC-Dialogue_v2
- https://huggingface.co/datasets/dap-exp/light_dialog

Yang diminta:
1. Inventaris sumber: URL, revisi (commit hash HF), checksum berkas,
   lisensi dan izin berbagi, jumlah awal per split, skema kolom, batas akses.
2. Ambil contoh kecil dari tiap sumber untuk memetakan kolom dan mencatat
   kasus cacat (pesan kosong, dialog 0-1 ucapan, duplikat, role aneh).
3. Catatan awal untuk DATA-02: di NPC v2 persona tampaknya ada di pesan user
   pertama ("Enter roleplay mode. You are ..."), dan dialog LIGHT tidak
   punya label pembicara serta mungkin berisi aksi/emote. Verifikasi dari data,
   jangan berasumsi.

Alasan: format kedua sumber berbeda dan lisensi LIGHT mirror tidak tercantum,
jadi aku perlu bukti struktur dan izin sebelum normalisasi. Jika izin
distribusi LIGHT belum jelas, catat sebagai penghambat.

Jalur tulis: hanya data/** serta docs/progres/dianne.md dan docs/log-ai/dianne.md.
Data mentah jangan di-commit (pastikan .gitignore menanganinya).

Cara kerja: sebelum mulai, sebutkan tes yang akan membuktikan hasil.
Buat rencana dulu dan tunggu persetujuanku. Setelah itu kerjakan, jalankan,
tunjukkan hasilnya, lalu perbarui progres (dan log AI jika ada kode
yang ditambah/diubah) sesuai aturan repo.
```

```text
Jangan commit dulu. Sebelum commit DATA-01, perbaiki ini:
1. Laporan menyebut Generated_info.jsonl 1.723 baris "karena 35 generasi gagal",
   padahal 1.723 − 35 = 1.688, sedangkan percakapan = 1.689. Verifikasi dari data
   berapa selisih sebenarnya dan alasannya, lalu perbaiki kalimatnya.
2. Di bagian heuristik pembicara LIGHT, tulis eksplisit indeks mulai dari 0 atau 1,
   dan contoh posisi mana yang milik self_name dan partner_name.
3. Samakan status DATA-01 di laporan dan progres memakai istilah resmi dari
   docs/progres/README.md.
4. Di bagian Reproduksi, tambahkan catatan jalur Mac/Linux/Colab
   (data/.venv/bin/python) selain Windows.
5. Pastikan tidak ada teks asli LIGHT (kutipan dialog/persona) di berkas yang
   akan di-commit; tunjukkan cara kamu mengeceknya.
Setelah itu jalankan ulang tes dan audit, tunjukkan hasilnya, lalu tunggu
persetujuanku sebelum commit.
```

[Checklist Dianne](../tugas/dianne.md) · [Progres Dianne](../progres/dianne.md)
