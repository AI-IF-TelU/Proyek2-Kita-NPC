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

## 2026-12-06 · DATA-02 · Normalisasi dialog dan validator

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Membaca aturan repo, rancangan, dan audit DATA-01.
  - Membuat branch `dianne/data-02-normalisasi` dari `main` (`aa51ae6`).
  - Memeriksa 3 percakapan NPC dengan pesan kosong.
  - Menampilkan 10 dialog LIGHT di sesi lokal untuk cek manual pembicara.
  - Memeriksa 6 pasangan dialog dua perspektif.
  - Menulis validator, normalisasi, tes, dan laporan, lalu menjalankan semuanya.
- File repo yang diubah:
  - `data/scripts/validate.py` (baru): validator skema JSONL dan CLI.
  - `data/scripts/normalize.py` (baru): normalisasi NPC v2 dan LIGHT dengan checksum mentah, `provenance`, statistik emote, dan deteksi pasangan dua perspektif.
  - `data/tests/test_validate.py`, `data/tests/test_normalize.py`, `data/tests/fixtures/valid_rows.jsonl` (baru): tes dengan fixture sintetis.
  - `data/.gitignore`: mengabaikan `processed/`.
  - `data/audit/DATA-02-stats.json`, `data/audit/DATA-02-normalisasi.md` (baru): statistik tanpa teks data dan laporan.
  - `data/audit/DATA-01-audit.md`: status DATA-01 diubah menjadi Selesai, dan penghambat LIGHT ditandai sudah diputuskan.
- Tes yang dijalankan:
  - `data/.venv/Scripts/python -I -m unittest discover -s data/tests`: 41 tes OK. Run sebelumnya: 34 tes saat tahap NPC, 39 tes setelah LIGHT ditambahkan, dan 40 tes setelah deteksi pasangan dua perspektif.
  - `normalize.py`: dijalankan dua kali, exit 0, SHA-256 keluaran identik, dan checksum mentah cocok.
  - `validate.py`: 20.982 baris diperiksa, 0 ditolak.
  - `check_no_light_text.py`: semua berkas yang akan dikomit bersih, kontrol positif terdeteksi.
  - `git check-ignore data/processed/` lulus.
  - Template `system` LIGHT diganti ke format berlabel atas permintaan keempat, lalu semua pemeriksaan di atas dijalankan ulang.
  - Atas permintaan kelima, baris kedua dari 6 pasangan dua perspektif dibuang (`rotated_perspective_duplicate`), lalu semua pemeriksaan dijalankan ulang.
- Commit kode terverifikasi: `0b9cbfc5e22dd79e644f3dd96d13a715ae80d528` (`feat(data): normalisasi dialog dan validator (DATA-02)`) di branch `dianne/data-02-normalisasi`. Author dan committer: Dianne. Sudah di-push. PR: [#3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan DATA-02 saja (Normalisasi dialog dan buat
validator) sesuai docs/tugas/dianne.md. Baca AGENTS.md, docs/KONTRAK.md, bagian
data di docs/RANCANGAN.md, dan data/audit/DATA-01-audit.md dulu.
Status PR #2 (DATA-01): sudah di-merge ke main. Siapkan branch sesuai aturan repo.

Keputusan Darel (ketua) yang perlu dicatat di progres:
1. NPC v2: pesan user pertama (persona) dipindah ke system. NPC boleh bicara
   duluan, jadi urutannya system → assistant (sapaan) → user → ... Tanpa pesan
   pembuka buatan.
2. Nama karakter ber-merek/ber-hak cipta (Bugs Bunny, Thor, dll.) boleh dipakai,
   tidak perlu disaring.

Yang diminta:
- Skrip normalisasi kedua sumber ke JSONL dengan field example_id, source,
  conversation_id, split, messages (role system/user/assistant). ID harus stabil
  dan asal tiap baris dicatat (sumber, revisi, indeks baris asli).
- NPC v2: tetapkan perlakuan 4 pesan user kosong (3 percakapan) dan catat alasannya.
- LIGHT: buang dialog kosong; pilih satu karakter target sebagai assistant;
  susun system dari self_persona, setting, dan nama lawan bicara; pastikan pesan
  terakhir assistant; usulkan aturan aksi/emote (*...*, (...), [...], tag
  _partner_*/_self_*). Sebelum menetapkan urutan pembicara, tampilkan ke aku
  10 contoh dialog LIGHT dengan dugaan pembicara per ucapan supaya aku cek
  manual dulu.
- Tetapkan isi field split sebelum DATA-03 (misalnya split resmi untuk LIGHT,
  "unassigned" untuk NPC) dan jelaskan.
- Validator + tes: menerima contoh valid dari kedua sumber, menolak role salah,
  ID duplikat, pesan kosong, atau baris tanpa target assistant.
- Laporan data/audit/DATA-02-normalisasi.md: jumlah sebelum/sesudah per sumber,
  yang dibuang beserta alasannya, aturan emote, dan keputusan di atas.

Jalur tulis: data/** serta docs/progres/dianne.md dan docs/log-ai/dianne.md.
Hasil JSONL (data olahan) ditulis ke folder yang diabaikan Git; yang di-commit
hanya skrip, tes, laporan, dan fixture sintetis.

Cara kerja: sebutkan tes yang akan membuktikan hasil, buat rencana dulu dan tunggu
persetujuanku. Kerjakan NPC v2 dulu, lalu LIGHT setelah aku cek 10 contoh tadi.
Jalankan, tunjukkan hasil/statistiknya, dan jangan commit sebelum aku setujui.
```

```text
1. Izin LIGHT: Darel (ketua) sudah memutuskan LIGHT dicoba digabung; kalau
   ternyata tidak layak, kita pakai NPC v2 saja. Jadi olah LIGHT hanya lokal
   (opsi b): keluaran di folder yang diabaikan Git, fixture sintetis. Catat ini
   sebagai keputusan ketiga Darel di progres.
2. Pesan user kosong: setuju, dipotong sebelum pesan kosong pertama.
3. Rencana disetujui, dengan dua catatan:
   a. Simpan percakapan utuh di messages. Jangan menetapkan bahwa hanya
      assistant terakhir yang menjadi target. Token assistant mana yang dihitung
      loss saat training ditentukan Darel. "Satu target per unit" di rancangan
      berlaku untuk test/evaluasi. Tulis ini di laporan sebagai catatan serah
      terima untuk Darel dan Yasser.
   b. Di laporan, jelaskan perbedaan format system NPC v2 ("Enter roleplay
      mode. You are ...") dan LIGHT ("You are ..."), serta field tambahan
      provenance, supaya Darel, Yasser, dan Debby tahu.
Pastikan folder .claude/ tidak ikut di-commit. Silakan mulai dari NPC v2.
```

```text
1. Pemetaan benar. Aku sudah cek ke-10 contoh: genap = self_name (assistant),
   ganjil = partner_name (user) konsisten di semuanya (misalnya "[DISANITASI: kutipan
   LIGHT]" di indeks ganjil, "[DISANITASI: kutipan LIGHT]" di indeks ganjil).
   Catat hasil cek manual ini di laporan.
2. Tag ParlAI: tetap buang dialog utuh sesuai usulan awal.
Silakan kerjakan normalisasi LIGHT. Setelah selesai, tunjukkan statistiknya dan
1 contoh baris JSONL hasil dari masing-masing sumber (boleh dipotong) supaya aku
bisa cek formatnya.
```

```text
Format sudah sesuai. Keputusanku:
1. 430 dialog tanpa user: pertahankan (opsi a), catat di laporan sebagai catatan
   untuk Darel dan DATA-03.
2. Jangan pakai "You are {self_name}." Ganti template system LIGHT memakai label
   supaya tidak perlu menebak artikel:
   "Character: {self_name}.\n{self_persona}\nSetting: {name}. {description}\n
   Talking to: {partner_name}."
   Jalankan ulang tes, validator, dan determinisme setelah perubahan ini.
3. Di laporan, catat juga 6 dialog yang sama dari dua perspektif (5 train,
   1 valid) dan bagaimana keduanya muncul setelah normalisasi, supaya DATA-03
   menempatkannya di split yang sama.
Setelah itu tulis data/audit/DATA-02-normalisasi.md, perbarui progres dan log AI,
lalu tunjukkan diff dan daftar berkas yang akan di-commit. Jangan commit dulu.
```

```text
1. Pasangan dua perspektif: buang baris kedua (yang urutannya bergeser) dari 6
   pasangan itu sekarang di DATA-02, dengan alasan "urutan keliru, duplikat
   perspektif". Catat ID-nya di laporan dan perbarui jumlah keluaran, tes,
   validator, dan determinisme.
2. DATA-01 sudah di-merge dan ditinjau Darel, dan keputusan LIGHT sudah ada.
   Ubah statusnya ke istilah resmi untuk selesai dari docs/progres/README.md,
   dan tandai penghambat LIGHT sudah diputuskan (keputusan Darel).
3. Email Git benar, itu emailku.
Setelah itu tunjukkan ringkasan perubahannya, lalu silakan commit sesuai rencana
(feat lalu docs). Jangan push dulu.
```

## 2026-12-06 · DATA-02 · Revisi setelah review Darel di PR #3

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Menyusun rencana dalam plan mode dan menunggu persetujuan.
  - Menulis tes reproduksi lebih dulu dan menjalankannya pada skrip lama.
  - Memperbaiki `normalize.py` dan `validate.py`.
  - Menjalankan ulang semua pemeriksaan.
  - Memperbarui laporan, progres, dan log.
- File repo yang diubah:
  - `data/scripts/normalize.py`:
    - `write_jsonl_atomic` menulis ke berkas sementara, memvalidasi isi di disk, lalu `os.replace`. Hasil 0 baris dianggap gagal.
    - `finish` dipakai bersama oleh `run_npc` dan `run_light`.
    - `main()` tidak menulis `DATA-02-stats.json` saat gagal, dan menulisnya secara atomik saat berhasil.
  - `data/scripts/validate.py`: cek tipe untuk semua field (`provenance_ok`, `message_ok`) dan exit 1 untuk berkas kosong.
  - `data/tests/test_validate.py`: kelas `WrongTypes` (2 tes, 14 varian tipe salah).
  - `data/tests/test_normalize.py`: kelas `AtomicWrite` (3 tes).
  - `data/audit/DATA-02-normalisasi.md`: bagian "Revisi setelah review PR #3".
- Tes yang dijalankan:
  - Tes final pada skrip sebelum perbaikan (lewat `git stash` pada kedua skrip): 46 tes, `FAILED (failures=6, errors=6)`. Error berupa `TypeError: unhashable type` dan `write_jsonl_atomic` yang belum ada.
  - Setelah perbaikan, `unittest` 46 tes OK. Run pertama sempat 1 error karena tes sendiri mengisi berkas statistik dengan teks non-JSON. Tes itu diperbaiki memakai JSON valid.
  - `normalize.py` dijalankan dua kali: exit 0, SHA-256 `npc_v2.jsonl`, `light.jsonl`, dan `DATA-02-stats.json` sama dengan sebelum revisi, dan `git diff` statistik kosong.
  - `validate.py`: keluaran 20.982 baris dengan 0 ditolak (exit 0), dan berkas kosong menghasilkan exit 1.
  - `check_no_light_text.py`: bersih.
- Commit kode terverifikasi: `5046d80e6d05987b5fc35b27421d7441dc048584` (`fix(data): validasi atomik dan cek tipe validator (DATA-02)`) di branch `dianne/data-02-normalisasi`. Author dan committer: Dianne. Sudah di-push, [PR #3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3).

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan revisi DATA-02 berdasarkan review Darel di
PR #3, di branch dianne/data-02-normalisasi (jangan buat branch baru).

Review Darel:
1. [P2] normalize.py menulis JSONL sebelum validasi, sehingga file lama tertimpa
   hasil invalid meski perintah keluar dengan kode 1. Validasi dulu, lalu ganti
   file hasil secara atomik (tulis ke file sementara, validasi, baru replace)
   hanya kalau lolos.
2. [P2] validate.py meloloskan file 0 baris, dan crash (TypeError) untuk tipe JSON
   yang salah, misalnya source: [], split: {}, role: []. Tambahkan pengecekan tipe
   untuk semua field dan isi messages, supaya input salah dilaporkan sebagai baris
   ditolak, bukan crash. File kosong harus gagal.

Tambahkan tes yang mereproduksi kedua masalah itu: gagal sebelum diperbaiki,
lulus sesudahnya. Jalankan ulang semua tes, validator, determinisme, dan
check_no_light_text.py. Pastikan SHA-256 keluaran tidak berubah (hanya perilaku
error yang diperbaiki).

Catat revisi ini di laporan DATA-02, progres, dan log AI (sebutkan review Darel
di PR #3). Buat rencana dulu dan tunggu persetujuanku. Jangan push sebelum aku
setujui.
```

## 2026-12-06 · DATA-02 · Commit atomik semua sumber (review akhir Darel di PR #3)

- Anggota aktif dan peran: Dianne, Data Engineer
- Agen atau alat yang digunakan: Claude Code (ekstensi VS Code). Model Claude Opus 5.5.
- Tindakan AI yang benar-benar dilakukan:
  - Menyusun rencana dalam plan mode dan menunggu persetujuan.
  - Memperbarui `main` lokal dan membuat branch `dianne/data-03-split`.
  - Menulis tes reproduksi lebih dulu dan menjalankannya pada skrip lama.
  - Memperbaiki `normalize.py` dan menambah `atomic.py`.
  - Menjalankan ulang semua pemeriksaan.
  - Memperbarui laporan, progres, dan log.
- File repo yang diubah:
  - `data/scripts/atomic.py` (baru):
    - `stage_jsonl` menulis `.tmp`, membaca ulang, dan memvalidasi. Hasil kosong dianggap gagal. Fungsi ini juga menerima `extra_check` opsional.
    - `stage_text`, `dump_json`, `discard`.
    - `commit_all` mengganti semua berkas dengan backup `.bak`, dan melakukan rollback jika ada yang gagal.
  - `data/scripts/normalize.py`:
    - `run_npc`/`run_light` mengembalikan `(stats, records)` tanpa menulis.
    - `main` men-stage semua JSONL dan statistik, lalu baru menjalankan `commit_all` setelah semua lolos.
    - Pesan CLI menyebut sumber yang gagal dan menyatakan "tidak ada berkas yang diubah". Exception menghasilkan exit 1 dengan pesan.
    - `write_jsonl_atomic` dan `finish` dihapus.
  - `data/tests/test_normalize.py`:
    - Kelas `MultiSourceAtomic` (5 tes) dengan fixture mentah sintetis, termasuk parquet LIGHT sintetis di tempdir.
    - `AtomicWrite` disesuaikan dengan `atomic.stage_jsonl`/`commit_all`, dan ditambah tes `extra_check`.
  - `data/audit/DATA-02-normalisasi.md`: status Selesai dan bagian "Temuan 3".
- Tes yang dijalankan:
  - `MultiSourceAtomic` pada skrip lama (tes ditulis sebelum perbaikan): `Ran 20 tests … FAILED (failures=4)`. Kasus yang gagal: `test_npc_ok_light_fails`, `test_npc_fails_light_ok`, `test_raw_checksum_fails_for_one_source`, dan `test_replace_failure_rolls_back`. `test_both_ok_stats_match_files` sudah lulus di kode lama.
  - Sesudah perbaikan, `python -I -m unittest discover -s data/tests`: `Ran 52 tests … OK`.
  - `normalize.py` dua kali: exit 0. SHA-256 `light.jsonl` `8c052c04…28d0`, `npc_v2.jsonl` `92005db8…ad7e`, dan `DATA-02-stats.json` `d57ff6cc…7f2c` sama pada kedua run dan sama dengan sebelum perbaikan. Blob Git statistik sama dengan `HEAD`.
  - `validate.py` pada keluaran: 20.982 baris, 0 ditolak, exit 0.
  - `check_no_light_text.py` pada berkas yang diubah: bersih, dan kontrol positif terdeteksi.
- Commit kode terverifikasi: **Belum dikomit**.

### Prompt asli tersanitasi

```text
Saya Dianne, Data Engineer. Kerjakan DATA-03 (Bersihkan kebocoran dan bentuk
split) sesuai docs/tugas/dianne.md, ditambah satu perbaikan DATA-02 yang diminta
Darel.

Baca AGENTS.md, docs/KONTRAK.md, docs/log-ai/README.md, bagian data di
docs/RANCANGAN.md, docs/tugas/darel.md, docs/tugas/yasser.md,
data/audit/DATA-01-audit.md, dan data/audit/DATA-02-normalisasi.md.
Jika kebutuhan Darel atau Yasser memengaruhi cara split dibuat, sebutkan di rencana.

Sebelum mulai, cek git status, branch aktif, dan isi folder data/.
PR #3 (DATA-02) sudah di-merge ke main. Perbarui main lokal, lalu buat branch
DATA-03 dari main sesuai aturan repo.

BAGIAN A · Perbaikan DATA-02 (diminta Darel di review akhir PR #3, dikerjakan
di branch DATA-03 sebagai commit terpisah dengan ID DATA-02):
- Masalah: perintah default normalize.py yang memproses dua sumber sekaligus tidak
  atomik sebagai satu kesatuan. Jika NPC v2 lolos lalu LIGHT gagal, npc_v2.jsonl
  sudah terganti, tapi DATA-02-stats.json masih memuat checksum lama, dan pesan
  CLI salah (sekitar baris 274–296).
- Perbaikan: siapkan dan validasi semua keluaran sementara (JSONL tiap sumber +
  statistik). Ganti file lama hanya setelah semuanya lolos. Jika satu gagal,
  tidak ada file yang berubah. Pesan CLI harus sesuai kenyataan.
- Tes (gagal di kode sekarang, lulus setelah perbaikan): NPC lolos/LIGHT gagal,
  NPC gagal/LIGHT lolos, keduanya lolos. Cek juga jalur lain yang bisa membuat
  hasil dan statistik tidak cocok. SHA-256 keluaran yang sah tidak boleh berubah.
- Catat di laporan DATA-02 (revisi setelah review PR #3). Di progres, ubah status
  DATA-02 menjadi selesai (istilah resmi) dan catat perbaikan ini.

BAGIAN B · DATA-03
[bagian B dicatat lengkap di entri DATA-03]

Cara kerja: kerjakan Bagian A dulu, tunjukkan hasilnya, baru Bagian B. Sebutkan
tes yang akan membuktikan hasil, buat rencana dulu dan tunggu persetujuanku.
Jalankan, tunjukkan hasil dan statistiknya, dan jangan commit sebelum aku setujui.
```

[Checklist Dianne](../tugas/dianne.md) · [Progres Dianne](../progres/dianne.md)
