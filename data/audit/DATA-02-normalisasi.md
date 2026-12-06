# DATA-02 · Normalisasi dialog dan validator

Pemilik: Dianne (Data Engineer). Tanggal: 6 Desember 2026. Masukan: [audit DATA-01](DATA-01-audit.md).

Semua angka di dokumen ini berasal dari [`DATA-02-stats.json`](DATA-02-stats.json), yang ditulis oleh [`../scripts/normalize.py`](../scripts/normalize.py). Keluaran JSONL ada di `data/processed/` dan diabaikan Git karena berisi teks data. Tidak ada teks LIGHT di berkas yang di-commit.

## Status

**Selesai** (istilah status mengikuti [progres proyek](../../docs/progres/README.md)). [PR #3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3) sudah ditinjau Darel dan di-merge ke `main` (`0629d73`). Kedua sumber sudah dinormalisasi, validator menerima semua 20.982 baris keluaran, dan normalisasi bersifat deterministik. Perbaikan atomik dari review akhir PR #3 dikerjakan di branch DATA-03 (lihat temuan 3 di [revisi](#revisi-setelah-review-pr-3)).

## Keputusan yang dipakai

| # | Keputusan | Oleh |
| --- | --- | --- |
| 1 | NPC v2: pesan `user` pertama (persona) dipindah ke `system`. NPC boleh bicara duluan, sehingga urutannya `system → assistant → user → …`, tanpa pesan pembuka buatan. | Darel (ketua) |
| 2 | Nama karakter ber-merek atau ber-hak cipta di NPC v2 (misalnya Bugs Bunny, Thor) boleh dipakai dan tidak disaring. | Darel (ketua) |
| 3 | LIGHT dicoba digabung. Jika ternyata tidak layak, proyek memakai NPC v2 saja. LIGHT hanya diolah lokal (opsi b di DATA-01): keluaran di folder yang diabaikan Git, dan fixture memakai teks sintetis. | Darel (ketua) |
| 4 | NPC v2: percakapan dengan pesan `user` kosong dipotong sebelum pesan kosong pertama. | Dianne |
| 5 | LIGHT: dialog yang memuat tag ParlAI dibuang utuh. | Dianne |
| 6 | LIGHT: 430 dialog yang hasilnya hanya `system` + satu `assistant` tetap dipertahankan. | Dianne |
| 7 | LIGHT: `system` memakai format berlabel (`Character:` …), bukan kalimat "You are …". | Dianne |
| 8 | LIGHT: dari 6 pasangan dialog dua perspektif, baris kedua (urutan bergeser) dibuang dengan alasan "urutan keliru, duplikat perspektif". | Dianne |

## Skema JSONL

Satu baris = satu percakapan sumber. Field wajib persis seperti berikut, dan field lain ditolak validator.

| Field | Isi |
| --- | --- |
| `example_id` | ID stabil, untuk saat ini sama dengan `conversation_id` (satu baris per percakapan) |
| `source` | `npc_v2` atau `light` |
| `conversation_id` | `npc_v2:<baris 5 digit>` atau `light:<split resmi>:<baris 5 digit>`. Indeks mulai 0 dan mengikuti urutan berkas pada revisi yang dikunci. |
| `split` | `train`, `valid`, atau `test` (split resmi LIGHT) dan `unassigned` (NPC v2). Lihat [Field split](#field-split). |
| `messages` | `[{role, content}]`. Satu `system` di posisi 0, lalu `assistant` dan `user` berselang-seling, dan pesan terakhir `assistant`. |
| `provenance` | Asal baris, lihat di bawah |

**Field `provenance`** adalah tambahan dari lima field di rancangan. Field ini ditambahkan agar setiap baris bisa dilacak ke sumbernya:

| Subfield | Isi |
| --- | --- |
| `repo`, `revision` | Repo dan commit HF yang dikunci di DATA-01 |
| `file`, `row_index` | Berkas sumber dan indeks baris aslinya (mulai 0) |
| `content_sha256` | Hash baris mentah dalam JSON kanonik (`sort_keys`), untuk mendeteksi perubahan sumber |
| `transforms` | Daftar transformasi yang diterapkan pada baris tersebut |

Pengguna hilir yang hanya membutuhkan lima field rancangan cukup mengabaikan `provenance`. Field ini tidak perlu diteruskan ke tokenizer.

## Perbedaan format `system` antarsumber

Darel, Yasser, dan Debby perlu mengetahui perbedaan ini, misalnya untuk template inferensi dan analisis per sumber.

| | NPC v2 | LIGHT |
| --- | --- | --- |
| Asal | Pesan `user` pertama di sumber, disalin tanpa diubah | Disusun dari `characters` dan `setting` |
| Bentuk | Kalimat dari sumber: `Enter roleplay mode. You are <nama>. Background: …` dan seterusnya | Template berlabel 4 baris, lihat di bawah |
| Bahasa | Inggris | Inggris |

Template `system` LIGHT:

```text
Character: {self_name}.
{self_persona}
Setting: {setting.name}. {setting.description}
Talking to: {partner_name}.
```

Template berlabel dipilih karena `self_name` di LIGHT sering berupa kata benda peran tanpa artikel, misalnya nama peran seperti "knight". Kalimat "You are {self_name}." menjadi janggal, dan menambahkan artikel otomatis berisiko salah untuk nama diri.

## Jumlah sebelum dan sesudah

### NPC-Dialogue v2

| | Angka |
| --- | ---: |
| Percakapan masuk | 1.689 |
| Dibuang | 0 |
| Dipotong sebelum pesan `user` kosong | 3 |
| **Percakapan keluar** | **1.689** |
| Pesan `system` / `assistant` / `user` | 1.689 / 13.504 / 11.815 |
| Panjang termasuk `system` (16 / 12 / 10 pesan) | 1.686 / 1 / 2 |

**Pesan `user` kosong.** Ada 4 pesan kosong di 3 percakapan.
- Balasan NPC setelah pesan kosong menanggapi ucapan pemain yang tidak ada di data. Jika dipertahankan, model belajar menjawab hal yang tidak pernah diucapkan.
- Karena itu percakapan dipotong sebelum pesan kosong pertama. Pesan sebelum titik itu tetap valid dan tidak ada teks yang dikarang.
- Baris 542 dan 623 menjadi 10 pesan, baris 956 menjadi 12 pesan. Total yang terbuang 8 pesan `assistant` dan 8 pesan `user`.

**Rekonsiliasi pesan.** Pesan sumber berjumlah 13.512 `user` dan 13.512 `assistant`.
- Sebanyak 1.689 pesan `user` pertama menjadi `system`, dan 8 pesan `user` terpotong. Sisa `user`: 13.512 − 1.689 − 8 = 11.815.
- Sebanyak 8 pesan `assistant` terpotong. Sisa `assistant`: 13.512 − 8 = 13.504.

### LIGHT (mirror `dap-exp`, hanya lokal)

| Split resmi | Masuk | Dibuang: < 2 ucapan | Dibuang: tag ParlAI | Dibuang: duplikat perspektif | Keluar |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 17.075 | 703 | 16 | 5 | 16.351 |
| valid | 1.000 | 22 | 0 | 1 | 977 |
| test | 2.000 | 31 | 4 | 0 | 1.965 |
| **Total** | **20.075** | **756** | **20** | **6** | **19.293** |

- Dialog yang kurang dari 2 ucapan semuanya berisi 0 ucapan, sesuai temuan DATA-01. Tidak ada dialog yang dibuang karena ucapan kosong.
- Dialog yang dibuang karena duplikat perspektif tercatat dengan alasan `rotated_perspective_duplicate`. Lihat [Pasangan dialog dua perspektif](#pasangan-dialog-dua-perspektif).
- Jumlah pesan per role: `system` 19.293, `assistant` 110.541, `user` 91.248.
- Panjang termasuk `system`:

  | Jumlah pesan | 12 | 10 | 8 | 6 | 4 | 2 |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: |
  | Dialog | 17.677 | 258 | 285 | 333 | 310 | 430 |

- Transformasi:
  - `speaker_by_parity_even_self`: 19.293 dialog.
  - `dropped_final_partner_turn`: 19.293 dialog. Semua dialog berpanjang genap, sehingga ucapan terakhir selalu milik partner.
  - `stripped_whitespace`: 11.418 dialog. Hanya spasi di awal dan akhir ucapan yang dibuang.

### Pasangan dialog dua perspektif

DATA-01 menemukan 6 dialog yang sama dari dua perspektif (5 train, 1 valid). Kriterianya: kumpulan ucapan sama dan `self_name`/`partner_name` tertukar.

| Split | Dipertahankan | Dibuang |
| --- | --- | --- |
| train | `light:train:07061` | `light:train:07062` |
| train | `light:train:07553` | `light:train:07554` |
| train | `light:train:10873` | `light:train:10874` |
| train | `light:train:10933` | `light:train:10934` |
| train | `light:train:15087` | `light:train:15088` |
| valid | `light:valid:00564` | `light:valid:00565` |

- **Bentuknya.** Pada keenam pasangan, dialog kedua sama dengan dialog pertama yang digeser satu posisi: ucapan terakhir dialog pertama dipindah ke depan. Setting sama dan persona berbeda.
- **Jika baris kedua dipertahankan,**
  - label pembicaranya tetap benar,
  - tetapi pesan `assistant` pertamanya adalah ucapan penutup percakapan, sehingga urutan waktunya keliru,
  - dan baris itu berbagi 10 ucapan dengan baris pertama dengan peran berlawanan.
- **Karena itu baris kedua dibuang** dengan alasan "urutan keliru, duplikat perspektif" (keputusan 8).
- Setiap dialog dalam pasangan ini juga memuat 1–4 ucapan yang berulang persis. Baris pertama tetap dipertahankan.
- Daftar pasangan tercatat di `two_perspective_pairs` pada berkas statistik.

## Pemetaan pembicara LIGHT

**Aturan.** Indeks ucapan mulai dari 0. Indeks genap adalah `self_name` dan menjadi `assistant`. Indeks ganjil adalah `partner_name` dan menjadi `user`.
- `self_name` dipilih sebagai karakter target karena hanya karakter ini yang punya persona (`self_persona`), sehingga `system` bisa disusun untuknya.
- Ucapan partner terakhir dibuang agar pesan terakhir `assistant`.

**Bukti.**
1. **Heuristik penyebutan nama DATA-01.** Ucapan yang menyebut `partner_name` lebih sering ada di indeks genap, dengan rasio sekitar 2:1.
2. **Cek manual Dianne pada 10 dialog**, diambil dengan seed `20261206`: train 1180, 4528, 9912, 12609, 13887, 16516; valid 685, 907; test 659, 1127.
   - Pemetaan genap = self dan ganjil = partner konsisten di **10 dari 10** dialog.
   - Contoh bukti:
     - Di valid 685, partner menyapa self dengan nama perannya di indeks ganjil.
     - Di train 9912, partner menyebut perannya sendiri dan memanggil self dengan nama perannya, juga di indeks ganjil.
     - Di test 1127, self memanggil partner "anak" dan partner memanggil self "ibu", sesuai persona masing-masing.
   - Dialog test 659 adalah salah satu dari 20 dialog yang dibuang karena tag ParlAI.
   - Teks dialog hanya ditampilkan di sesi lokal dan tidak disalin ke repo.

## Aturan aksi dan emote

| Pola | Perlakuan | Alasan |
| --- | --- | --- |
| `*…*` | Dipertahankan apa adanya | Bisa berupa aksi atau penekanan kata, dan tidak aman dibedakan otomatis. NPC v2 memakai gaya yang sama. |
| `(…)`, `[…]`, awalan `action:` | Dipertahankan apa adanya | Aksi inline yang menjadi bagian gaya bicara karakter |
| Tag ParlAI `_partner_*` / `_self_*` | **Dialog dibuang utuh** (20 dialog: 16 train, 4 test) | Artefak format ParlAI. Menebak maknanya lebih berisiko daripada kehilangan sebagian kecil data. |
| Penanda tidak seimbang (`[` tanpa `]`, `(` tanpa `)`, jumlah `*` ganjil) | Dipertahankan dan dihitung | Ada di 81 pesan `assistant` dan 67 pesan `user` LIGHT, dan tidak ada di NPC v2 |
| Spasi di awal dan akhir ucapan | Dibuang (LIGHT) | Rapi tanpa mengubah isi. Teks NPC v2 disalin tanpa diubah. |

Jumlah pesan yang memuat kandidat emote setelah normalisasi. Satu pesan bisa memuat lebih dari satu pola.

| Pola | LIGHT `assistant` | LIGHT `user` | NPC v2 `assistant` | NPC v2 `user` |
| --- | ---: | ---: | ---: | ---: |
| `*…*` | 1.020 | 835 | 1.604 | 137 |
| `(…)` | 168 | 139 | 130 | 9 |
| `[…]` | 28 | 21 | 155 | 66 |
| `action:` | 1 | 1 | 0 | 0 |

## Field split

Nilai `split` pada tahap ini hanya menandai asal untuk DATA-03, **bukan split final**.

- **LIGHT** memakai nama split resmi apa adanya: `train`, `valid`, `test`. Rancangan meminta batas split resmi dipertahankan, sehingga DATA-03 perlu mengetahui asal setiap baris.
- **NPC v2** memakai `unassigned` karena sumbernya tidak punya split. Nilai ini mencegah NPC dikira sudah masuk train.
- DATA-03 akan menetapkan nilai final dan boleh memperluas atau mengganti daftar nilai yang diterima validator, misalnya untuk nama validasi final.

## Catatan untuk DATA-03

1. **Pasangan dialog dua perspektif (6 pasangan multiset persis) sudah ditangani di DATA-02.** DATA-03 kemudian menemukan 9.318 pasangan perspektif ganda yang hampir sama dan menanganinya dengan dedup (lihat [catatan dari DATA-03](#catatan-dari-data-03-perspektif-ganda-light)). Hanya baris pertama dari setiap pasangan yang tersisa, jadi tidak ada lagi pasangan yang perlu dijaga di split yang sama. DATA-03 tetap perlu memeriksa duplikat dekat lainnya. Rinciannya ada di [Pasangan dialog dua perspektif](#pasangan-dialog-dua-perspektif).
2. **430 dialog LIGHT hanya berisi `system` + satu `assistant`**, tanpa giliran `user`. Dialog ini berasal dari dialog sumber 2 ucapan setelah ucapan partner dibuang.
   - Format ini valid, mirip NPC yang membuka obrolan, dan dipertahankan sesuai keputusan 6.
   - Darel dan DATA-03 dapat memfilternya dengan `len(messages) == 2` jika tidak diinginkan, misalnya untuk test yang membutuhkan ucapan pemain.
3. Risiko kebocoran dari DATA-01 tetap berlaku.
   - Split NPC v2 dikelompokkan per nama karakter.
   - Persona dan setting LIGHT tumpang tindih di antara split resmi.
4. **Jumlah setelah normalisasi dibanding target rancangan.**
   - NPC v2 keluar 1.689, sedangkan target 1.350 + 169 + 169 = 1.688. Selisih satu baris harus diputuskan di DATA-03.
   - LIGHT keluar 16.351 / 977 / 1.965, jauh di atas target 2.700 / 169 / 169, sehingga DATA-03 perlu subsampel dengan seed tercatat.

## Catatan serah terima untuk Darel dan Yasser

- **Percakapan disimpan utuh di `messages`.** DATA-02 tidak menetapkan bahwa hanya `assistant` terakhir yang menjadi target. Darel menentukan token `assistant` mana yang dihitung loss saat training.
- **"Satu target per unit" di rancangan berlaku untuk test dan evaluasi.** Yasser menentukan giliran `assistant` mana yang dijadikan target evaluasi. `example_id` dapat diturunkan per target bila diperlukan, misalnya dengan menambahkan indeks pesan.
- **Untuk Debby:** format `system` saat inferensi perlu mengikuti format sumber yang dipakai saat training (lihat [Perbedaan format `system`](#perbedaan-format-system-antarsumber)).
- **LIGHT hanya boleh dipakai secara lokal** sesuai keputusan 3. Keluaran LIGHT tidak dibagikan lewat repo, dan akses lintas anggota mengikuti ketentuan DATA-04.

## Validator dan tes

[`../scripts/validate.py`](../scripts/validate.py) menolak baris dengan kondisi berikut:
- field hilang atau tidak dikenal;
- `source` atau `split` di luar daftar yang diterima;
- `provenance` tidak lengkap;
- role di luar `system/user/assistant`;
- pesan kosong atau hanya berisi spasi;
- `system` tidak tunggal atau tidak di posisi 0;
- role tidak berselang-seling;
- tidak ada `assistant`, atau pesan terakhir bukan `assistant`;
- key pesan selain `role` dan `content`;
- `example_id` duplikat di semua berkas yang diperiksa bersama.

Hasil pada 6 Desember 2026:
- **`unittest`: 46/46 lulus.** Rinciannya 17 tes audit DATA-01, 14 tes validator, 15 tes normalisasi. Semua tes memakai fixture sintetis. Lima tes di antaranya ditambahkan pada [revisi setelah review PR #3](#revisi-setelah-review-pr-3).
- **Validator pada berkas kosong:** exit 1.
- **Validator pada keluaran asli:** 20.982 baris (1.689 NPC v2 + 19.293 LIGHT), 0 ditolak, exit 0.
- **Determinisme:** dua kali menjalankan skrip menghasilkan SHA-256 yang identik.

  | Berkas | SHA-256 |
  | --- | --- |
  | `npc_v2.jsonl` | `92005db8cc4a076ccc4c34adb7021f7102c8d03675b6d957e21ecfd33f13ad7e` |
  | `light.jsonl` | `8c052c04e6c3a9487cdaeb8cc94d0b371b84da9454893208fa3fc33ff07a28d0` |
  | `DATA-02-stats.json` | Sama pada kedua run |

- **Checksum data mentah** dicek ulang terhadap [`source_inventory.json`](source_inventory.json) sebelum normalisasi, dan semuanya cocok.
- **`check_no_light_text.py`:** semua berkas yang di-commit bersih, dan kontrol positifnya terdeteksi.
- **`git check-ignore`:** memastikan `data/processed/` diabaikan Git.

## Revisi setelah review PR #3

Darel meninjau [PR #3](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/3) dan menemukan dua masalah P2. Di review akhir, Darel menemukan satu masalah lagi (temuan 3, di bawah). Ketiganya hanya menyangkut perilaku saat terjadi error. Format keluaran tidak berubah.

| # | Temuan | Perbaikan |
| --- | --- | --- |
| 1 | `normalize.py` menulis JSONL sebelum validasi, sehingga file lama tertimpa hasil tidak valid walaupun perintah keluar dengan kode 1. `DATA-02-stats.json` juga tetap ditulis saat gagal. | `write_jsonl_atomic`: tulis ke `<nama>.jsonl.tmp`, validasi isi yang ada di disk, lalu `os.replace` hanya jika lolos. Hasil 0 baris dianggap gagal. Jika gagal, file sementara dihapus, sedangkan keluaran lama dan berkas statistik tidak diubah. Berkas statistik juga diganti secara atomik. |
| 2 | `validate.py` meloloskan berkas 0 baris dan crash (`TypeError: unhashable`) untuk tipe JSON yang salah, misalnya `source: []`, `split: {}`, `role: []`. | Tipe dicek sebelum isi untuk semua field: `source`/`split` harus `str`, `messages` harus list, setiap pesan harus dict `{role: str, content: str}`, dan subfield `provenance` harus bertipe benar (`row_index` berupa `int`, bukan `bool`, dan ≥ 0). Pesan yang salah tipe ditolak sebagai `malformed_message` tanpa memanggil `message_defects` DATA-01. Berkas kosong membuat exit 1. |

**Bukti:**
- **Tes baru:**
  - `test_validate.WrongTypes`: 14 varian tipe salah dan berkas kosong.
  - `test_normalize.AtomicWrite`: file lama tetap utuh, file valid diganti, dan statistik tidak ditulis saat gagal.
- **Pada skrip sebelum perbaikan:** 46 tes, `FAILED (failures=6, errors=6)`. Error berupa `TypeError: unhashable type` untuk `source`, `split`, dan `role`, ditambah `write_jsonl_atomic` yang belum ada. Kegagalan berupa berkas kosong yang lolos dengan exit 0 dan berkas statistik yang tetap ditulis.
- **Sesudah perbaikan:** 46/46 lulus.
- **SHA-256 tidak berubah:** `npc_v2.jsonl` `92005db8…ad7e`, `light.jsonl` `8c052c04…28d0`, dan `DATA-02-stats.json` `d57ff6cc…7f2c`, tanpa diff terhadap commit sebelumnya. Dua kali run tetap identik.
- **Validator** menerima 20.982 baris keluaran (exit 0) dan menolak berkas kosong (exit 1).
- **`check_no_light_text.py`** bersih.

### Temuan 3: atomik untuk semua sumber sekaligus (review akhir PR #3)

Darel menemukan masalah ini di review akhir. Perbaikannya dikerjakan di branch `dianne/data-03-split` sebagai commit terpisah dengan ID DATA-02 (`f5c4e8c`, [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4)).

| # | Temuan | Perbaikan |
| --- | --- | --- |
| 3 | Perintah default (dua sumber) tidak atomik sebagai satu kesatuan. `finish()` langsung mengganti `<sumber>.jsonl` per sumber. Jika NPC v2 lolos lalu LIGHT gagal, `npc_v2.jsonl` sudah terganti, sedangkan `DATA-02-stats.json` masih memuat checksum lama, dan CLI tetap mencetak "keluaran … tidak diubah". | Modul baru [`atomic.py`](../scripts/atomic.py). `stage_jsonl` menulis dan memvalidasi `<nama>.tmp`. `commit_all` memindahkan berkas lama ke `.bak`, lalu mengganti semuanya. Jika satu penggantian gagal, semua berkas dikembalikan. `normalize.main` men-stage semua JSONL dan statistik (dengan SHA dari berkas sementara), dan baru memanggil `commit_all` setelah **semua** lolos. Jika satu gagal, semua berkas sementara dibuang dan tidak ada berkas yang berubah. CLI menyebut sumber yang gagal dan menyatakan "tidak ada berkas yang diubah". Jika berhasil, CLI mencetak daftar berkas yang diganti. Exception (misalnya parquet rusak) juga menghasilkan pesan dan exit 1, tanpa berkas setengah jadi. |

Jalur lain yang diperiksa:
- (a) Exception saat membaca atau menormalisasi sumber kedua. Tidak ada yang ditulis sebelum semua sumber selesai.
- (b) Penggantian berkas gagal di tengah commit, misalnya berkas terkunci di Windows. Semua berkas di-rollback dari `.bak`.
- (c) Checksum mentah gagal untuk satu sumber. Tidak ada yang diubah.
- (d) Menjalankan satu sumber saja (`normalize.py light`). Statistik sumber lain disalin dari berkas lama, dan berkas sumber itu tidak disentuh, sehingga tetap konsisten.

**Bukti:**
- **Tes baru `test_normalize.MultiSourceAtomic`** memakai NPC JSONL dan parquet LIGHT sintetis di tempdir. Tes mencakup lima kasus: NPC lolos/LIGHT gagal, NPC gagal/LIGHT lolos, keduanya lolos, checksum mentah gagal untuk satu sumber, dan penggantian gagal di berkas kedua. Pada kasus gagal, tes memeriksa bahwa kedua JSONL dan statistik byte-identik dengan sebelumnya dan tidak ada `.tmp`/`.bak` tersisa. Pada kasus lolos, tes memeriksa bahwa SHA di statistik sama dengan SHA berkas di disk.
- **Pada skrip sebelum perbaikan:** `FAILED (failures=4)`.
  - Empat kasus gagal (keduanya selain "keduanya lolos"): berkas sumber yang lolos sudah tertimpa, dan penggantian yang gagal menghasilkan exception tanpa rollback.
  - Kasus "keduanya lolos" sudah lulus di kode lama karena jalur itu memang benar. Kasus ini dipertahankan sebagai tes regresi.
- **Sesudah perbaikan:** `unittest` 52/52 lulus. Rinciannya: 17 tes audit, 14 tes validator, dan 21 tes normalisasi. Tes `AtomicWrite` lama disesuaikan dengan API baru, dan ditambah tes `extra_check`.
- **SHA-256 tidak berubah setelah dua kali run:** `npc_v2.jsonl` `92005db8…ad7e`, `light.jsonl` `8c052c04…28d0`, dan `DATA-02-stats.json` `d57ff6cc…7f2c`. Blob Git statistik sama dengan `HEAD`.
- **Validator:** 20.982 baris, 0 ditolak.
- **`check_no_light_text.py`:** bersih.

### Catatan dari DATA-03: perspektif ganda LIGHT

Bagian [Pasangan dialog dua perspektif](#pasangan-dialog-dua-perspektif) menyebut 6 pasangan. Angka itu hanya mencakup pasangan dengan multiset ucapan yang persis sama.
- Audit DATA-03 dengan kriteria dialog mirip (Jaccard 5-gram kata ≥ 0,5) menemukan **9.318 pasangan perspektif ganda**. Pada analisis awal dengan ambang ≥ 0,7 ditemukan 9.104 pasangan.
- Ciri pasangannya: kedua baris bersebelahan, berada di split resmi yang sama, nama self/partner tertukar, dan dialognya hampir sama.
- Sebagian besar episode LIGHT di mirror ini tersimpan dua kali. Pasangan yang tidak tertangkap DATA-02 berbeda satu ucapan di awal atau akhir.
- Keluaran DATA-02 **tidak diubah**. Duplikat ini ditangani di DATA-03 dengan mengambil satu baris per kelompok di dalam split. Karena semua pasangan berada di split resmi yang sama, duplikat ini tidak menimbulkan kebocoran antarsplit. Rinciannya ada di [laporan DATA-03](DATA-03-split.md#temuan-light-memuat-episode-yang-sama-dari-dua-perspektif).

## Reproduksi

Gunakan venv dan `PY` seperti di [DATA-01](DATA-01-audit.md#reproduksi). Data mentah harus sudah ada di `data/raw/`, lewat `audit_sources.py`.

```bash
$PY -I -m unittest discover -s data/tests -v
$PY -I data/scripts/normalize.py                 # keduanya; atau: normalize.py npc_v2 / normalize.py light
$PY -I data/scripts/validate.py data/processed/npc_v2.jsonl data/processed/light.jsonl
$PY -I data/scripts/check_no_light_text.py data/audit/*.md data/audit/*.json data/scripts/*.py data/tests/*.py data/tests/fixtures/*.jsonl
```
