# DATA-04 · Kunci versi dan serah terima dua paket

Pemilik: Dianne (Data Engineer). Tanggal: 6 Desember 2026. Masukan: split [DATA-03](DATA-03-split.md) yang sudah di-merge ke `main` (`fbfd17d`, PR #4).

## Status

**Selesai** (ditutup Dianne, 11 Desember 2026).

- **Commit rilis resmi `data-v1.0`:** `285f0e8b5118cc5d7f23c8afe6f0bc5cf6b2124a`, yaitu merge PR #5 di `main`. Hash ini tercatat di [progres Dianne](../../docs/progres/dianne.md).
- **Penerimaan Darel** ([progres Darel](../../docs/progres/darel.md)):
  - Di mesin GPU (RTX 5060 Ti, Python 3.13.17, run ML-01 `run-20261208-164946`), clone `285f0e8b5118` menghasilkan `LULUS: versi data-v1.0 lingkup darel` dengan 21 cocok dan 0 tidak cocok. Ini juga membuktikan langkah pembuatan ulang berjalan di mesin GPU.
  - Di laptop: lingkup all 31 cocok, `validate.py --final` 4.388/0, dan `unittest` 150/150.
  - Revisi tokenizer sama dengan model ML-01 (`cdbee75f…`).
  - Kode ML menolak berkas test (`e3_common.load_split` hanya menerima `train`/`valid`).
- **Penerimaan Yasser** ([progres Yasser](../../docs/progres/yasser.md), QA-02):
  - Verifikasi DATA-04 oleh Yasser lulus.
  - `evaluation/manifest.json` mematok SHA paket held-out `3647ea50…`, sama dengan lock.
  - QA-03 memakai `test_heldout.jsonl` dari clone `data-v1.0` dengan 338 ID (169 + 169).
- **Batas lisensi LIGHT:** diperbarui sesuai keputusan 8 dan 9 RETRAIN-V2 (lihat [Batas lisensi](#batas-lisensi-berlaku-untuk-kedua-paket)).

## Riwayat revisi

**Penutupan (11 Desember 2026):** status menjadi Selesai, dan commit rilis resmi serta bukti penerimaan dicatat. Batas lisensi LIGHT dirujukkan ke keputusan 8 dan 9 RETRAIN-V2, sebagai tanggapan atas handoff Darel di ML-04. Lock, skrip, dan data tidak berubah.

**Revisi 1 (6 Desember 2026), atas review Darel di [PR #5](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/5) pada commit `17fbc28`:**

1. **Panduan akses.** Instruksi lama `Remove-Item` + `git checkout -- data` untuk clone lama dihapus, karena bisa menimpa perubahan lokal yang belum di-commit. Gantinya adalah checkout bersih ke folder baru pada commit rilis yang dipatok (lihat [Akses tim](#akses-tim-buat-ulang-lalu-verifikasi)). Dokumen ini tidak lagi memuat instruksi yang menghapus atau menimpa berkas pengguna.
2. **`verify_data.py`.** Sebelumnya, daftar berkas yang diperiksa diambil dari lock, sehingga `packages.darel` yang dikosongkan tetap lolos dengan exit 0. Sekarang daftar berkas wajib per grup beserta jumlah per sumbernya ditulis tetap di skrip (`REQUIRED`).
   - Lock harus memuat tepat daftar itu.
   - Daftar yang kurang, berlebih, duplikat, atau rusak, entri artefak yang hilang, berkas yang hilang, dan jumlah yang berbeda dari `REQUIRED` menghasilkan exit 1 dengan pesan yang menyebut berkasnya.
   - Aturan yang sama berlaku untuk keempat grup: `darel`, `yasser`, `shared_audit`, dan `regenerate_only`.
3. **Lock dibuat ulang.**
   - Ke-13 artefak beserta SHA-256 dan jumlahnya, `counts`, `packages`, `base_commit`, dan bagian lain **tidak berubah**.
   - Yang berubah hanya blob `verify_data.py` dan `lock_data.py`, sehingga SHA-256 lock berubah dari `cb292ec9…` menjadi `760a41d7…`.
   - **Versi tetap `data-v1.0`**, karena PR #5 belum di-merge dan paket belum diterima siapa pun. Data dan checksumnya tidak berubah.

## Ringkasan versi

| | Nilai |
| --- | --- |
| Versi data | **`data-v1.0`** |
| File lock | [`data-v1.0.lock.json`](data-v1.0.lock.json), SHA-256 **`760a41d7ab518a8228d92a370436d672ae5e6cc1cc4cea21811d79542192af94`** |
| Commit kode | `base_commit` `fbfd17d23ff34d835d666136d9b9cf4247cfa875` adalah kode pembangkit processed dan splits. Skrip pembangkit identik dengan HEAD saat lock dibuat ulang. Semua skrip `data/scripts/*.py` dikunci lewat SHA-1 blob Git di lock. Hash commit rilis dicatat di luar dokumen ini (lihat [Patokan rilis](#patokan-rilis)). |
| Revisi sumber HF | NPC-Dialogue v2 `098599c78366d56e15ba49db0b0484fc0931f302` · LIGHT (`dap-exp/light_dialog`) `71a32a9923578c08c93821aaa645d5dbe87531eb` |
| Seed | sampel DATA-01 `20261205` · split DATA-03 `20261206` |
| Tokenizer | `Qwen/Qwen3-4B-Instruct-2507` revisi `cdbee75f17c01a7cc42f958dc650907174af0554` (`tokenizer.json` `aeb13307…2dae4`) |
| Versi skema | split dan processed `dialog-jsonl/1` · paket test `test-pack/1` |
| Audit | K1–K6 antarsplit = 0, termasuk lintas sumber (audit lengkap K4/K5). Ada 1 pasangan dialog mirip **di dalam** valid yang dilaporkan dan tidak diubah. |

Lock mencatat SHA-256 dan jumlah baris untuk 13 artefak: 2 processed, 6 split, 1 paket test, dan 4 berkas audit yang di-commit. Isinya bisa diperiksa dengan [`verify_data.py`](../scripts/verify_data.py), yang hanya memakai pustaka standar Python.

- Berkas yang diperiksa diambil dari daftar wajib yang ditulis tetap di skrip (`REQUIRED`), bukan dari lock.
  - `darel`: `npc_v2_train` 1.350, `light_train` 2.700, `npc_v2_valid` 169, `light_valid` 169.
  - `yasser`: `npc_v2_test` 169, `light_test` 169, `test_heldout` 169 + 169.
  - `shared_audit`: 4 berkas audit.
  - `regenerate_only`: processed 1.689 dan 19.293.
- Lock harus memuat tepat daftar ini.
- Skrip menghitung ulang SHA-256, jumlah baris, jumlah per sumber, dan blob skrip. Jika ada yang tidak cocok, termasuk daftar lock yang kurang atau berlebih, skrip keluar dengan kode 1 dan menyebut berkas beserta nilai yang dihitung dan nilai yang diharapkan.

```bash
python -I data/scripts/verify_data.py --scope darel    # train/valid + berkas audit
python -I data/scripts/verify_data.py --scope yasser   # test + paket test + berkas audit
```

## Batas lisensi (berlaku untuk kedua paket)

- **LIGHT** (`dap-exp/light_dialog`): lisensi data tidak dinyatakan, baik di mirror maupun di sumber resmi ([DATA-01](DATA-01-audit.md)). Sesuai keputusan Darel (6 Desember 2026), LIGHT **hanya dipakai dan diolah lokal**. Teksnya tidak di-commit, tidak dibagikan sebagai berkas, dan tidak dikutip di laporan. Setiap anggota membuat ulang data di mesinnya sendiri (lihat [Akses tim](#akses-tim-buat-ulang-lalu-verifikasi)). Laporan yang memakai LIGHT wajib menyitir **Urbanek et al. 2019** (*Learning to Speak and Act in a Fantasy Text Adventure Game*, arXiv:1903.03094).
- **NPC-Dialogue v2**: Apache-2.0 (card HF). Isinya dihasilkan Gemini 2.0 Flash menurut card. Ketentuan penggunaan keluaran Gemini dicatat sebagai pertimbangan, bukan penghambat.
- Keluaran model yang memuat teks LIGHT (misalnya `predictions.jsonl`) juga berisi turunan teks LIGHT. Simpan di jalur yang diabaikan Git atau di penyimpanan tim yang terbatas.

### Pembaruan 11 Desember 2026: LIGHT sebagai data publik (RETRAIN-V2)

Batas LIGHT di atas adalah batas saat `data-v1.0` dikunci. Batas tersebut sudah diperbarui oleh keputusan 8 dan 9 di [RETRAIN-V2](../../docs/RETRAIN-V2.md#keputusan) (keputusan ketua, 9 Desember 2026):

- **LIGHT diperlakukan sebagai data publik yang boleh dipakai** (keputusan 9). Sitasi **Urbanek et al. 2019** tetap wajib dicantumkan di laporan.
- **Turunan LIGHT boleh disimpan di penyimpanan tim** dan dipakai di mesin mana pun (keputusan 9).
- **Teks dataset tetap tidak di-commit ke Git** (keputusan 8, aturan AGENTS.md).

Catatan untuk handoff Darel di ML-04:

- Tiga berkas yang memuat turunan teks LIGHT masuk ke repo lewat commit `c0de8b6`, atas **keputusan Darel** (8 Desember 2026, lihat progres Darel):
  - `training/audit/ML-04/qa-e0-s42/predictions.jsonl`
  - `training/audit/ML-04/qa-e3-s42/predictions.jsonl`
  - `training/audit/ML-04/paket/blind/blind_responses.jsonl`
- Penghapusan berkas tersebut dari riwayat Git **hanya dilakukan jika disepakati tim**.

## Paket Darel (ML-02): train dan validasi

**Versi:** `data-v1.0`. **Lokasi:** `data/splits/` setelah dibuat ulang lokal. Berkasnya tidak diubah dari DATA-03.

| Berkas | Baris | SHA-256 |
| --- | ---: | --- |
| `npc_v2_train.jsonl` | 1.350 | `243284e2d65470e6491383b7c4991bd27f7acfcd83fd8de856fa72a3f7266a71` |
| `light_train.jsonl` | 2.700 | `9ab39a87a2209303f36a5147501d11ccfdc2a1e3e781980d49ebf8e05f826915` |
| `npc_v2_valid.jsonl` | 169 | `a9e6a80ea3d58f37a8232b1e097963dadf05db9647a530a57e8f536a1c2284e0` |
| `light_valid.jsonl` | 169 | `b2a0d4b7dc21043418403c55276bbfdf6b88c56921c9afe90c3bb9e3e4d29518` |
| **Total** | **4.050 train + 338 valid** | |

**Skema `dialog-jsonl/1`** (satu objek JSON per baris, UTF-8, LF). Setiap baris berisi tepat 6 field:

| Field | Tipe | Isi |
| --- | --- | --- |
| `example_id` | str | ID stabil dan unik di semua split, misalnya `npc_v2:00012` atau `light:train:01234` |
| `source` | str | `npc_v2` atau `light` |
| `conversation_id` | str | Sama dengan `example_id` (satu baris = satu percakapan) |
| `split` | str | `train` atau `valid`, sesuai nama berkas |
| `messages` | list | `{"role", "content"}`. Pesan pertama adalah satu-satunya `system` (persona dan dunia), lalu `assistant`/`user` bergantian, dan pesan terakhir selalu `assistant`. Tidak ada pesan kosong. |
| `provenance` | dict | `repo`, `revision`, `file`, `row_index`, `content_sha256`, `transforms` (asal setiap baris) |

- NPC v2 berurutan `system → assistant (sapaan) → user → … → assistant`. NPC boleh bicara duluan.
- `system` LIGHT memakai format berlabel `Character:` / persona / `Setting:` / `Talking to:` ([DATA-02](DATA-02-normalisasi.md)).
- Validator: `validate.py --final <berkas…>`.

**Catatan untuk ML-02:**
- **Revisi tokenizer.** Statistik token DATA-03 memakai Qwen revisi `cdbee75f…`. Cocokkan dengan revisi model di ML-01. Jika berbeda, hitung ulang.
- **Proporsi token.** NPC v2 menyumbang sekitar **73% token konten assistant train** (783.828 dari 1.073.629), walaupun barisnya hanya 33%. Aturan sampling, pembobotan, dan giliran yang ikut loss adalah keputusan ML-02.
- **Panjang.** Tidak ada percakapan yang melebihi 2.048 token dengan chat template Qwen. Percakapan terpanjang 1.700 token (NPC train).
- **1 pasangan mirip di dalam valid.** `light:valid:00044` ↔ `light:valid:00045` (Jaccard 0,507) adalah satu episode LIGHT yang dilihat dari dua perspektif. Pasangan ini tidak bocor antarsplit, tetapi validasi LIGHT memuat episode itu dua kali (2 dari 169 baris).
- **`opening_only`.** Baris LIGHT yang hanya berisi `system` + satu `assistant` (NPC membuka percakapan) berjumlah 81 di train dan 5 di valid. ID-nya ada di `opening_only_ids` pada [manifest DATA-03](DATA-03-manifest.json). Barisnya tidak dibuang dan tidak diberi pesan pemain buatan.
- **Test tidak boleh dipakai untuk tuning** maupun pemilihan checkpoint. Membuat ulang data juga menghasilkan berkas test di mesin Darel, karena dibutuhkan saat menjalankan batch Yasser di ML-04. Jangan sertakan berkas test dalam pelatihan atau validasi.

**Daftar cek yang dikonfirmasi Darel** (catat di [progres Darel](../../docs/progres/darel.md)):
- [ ] Clone baru pada commit rilis (atau kandidat rilis selama review): `git rev-parse HEAD` sama dengan [patokan rilis](#patokan-rilis), `git status --porcelain` kosong, dan SHA-256 lock `760a41d7…`.
- [ ] Data dibuat ulang di mesin GPU dan `verify_data.py --scope darel` exit 0 dengan versi `data-v1.0`. Catat OS, versi Python, dan baris `LULUS`.
- [ ] Jumlah 1.350 + 2.700 train dan 169 + 169 valid sesuai lock.
- [ ] Skema `dialog-jsonl/1` dapat dibaca loader ML-02.
- [ ] Revisi tokenizer `cdbee75f…` sama dengan revisi model ML-01, atau tercatat berbeda dan token dihitung ulang.
- [ ] Batas lisensi LIGHT (lokal saja + sitasi) dan NPC (Apache-2.0, keluaran Gemini) diterima.
- [ ] Test tidak dipakai di ML-02 maupun ML-03.

## Paket Yasser (QA-02/QA-03): test held-out dan referensi

**Versi:** `data-v1.0`. **Lokasi:** `data/packages/test_heldout.jsonl` dan `data/splits/*_test.jsonl` setelah dibuat ulang lokal.

| Berkas | Baris | SHA-256 |
| --- | ---: | --- |
| `packages/test_heldout.jsonl` (paket) | 338 (169 NPC v2 + 169 LIGHT) | `3647ea5086a8c4a8900eb90a7fef1b3d8253ea0c1c7f1a6e0afb866dc0f073c6` |
| `splits/npc_v2_test.jsonl` (asal) | 169 | `d9da4ff0b84fabfab7243cd8f70eb5a3c72d52bc4e1460c61ed6d36989854835` |
| `splits/light_test.jsonl` (asal) | 169 | `0498546aa41e83634c6b98a3c5f917a65912ff86b3ea12d59650134202758f19` |

**Skema `test-pack/1`** (satu unit per baris, UTF-8, LF, urut `test_id`). Field berurutan tepat sebagai berikut:

| Field | Tipe | Isi | Dipakai untuk |
| --- | --- | --- | --- |
| `test_id` | str | = `example_id` baris test DATA-03 | Kunci pencocokan hasil (`predictions.jsonl`, CSV loss) |
| `source` | str | `npc_v2` atau `light` | Agregat per sumber |
| `messages` | list | Percakapan sampai **sebelum** pesan assistant terakhir. Pesan pertama `system`. Baris biasa diakhiri `user`. | **Satu-satunya input generasi** |
| `reference` | str | Isi pesan assistant terakhir | Target token loss dan referensi penilai. **Tidak dikirim ke model.** |
| `opening_only` | bool | `true` jika baris pembuka | Filter evaluasi yang mengharuskan pemain sudah bicara |

- **Generasi:** kirim `messages` saja, dengan generation prompt assistant. `reference`, `opening_only`, dan `source` adalah metadata penilai.
- **Loss:** skor token assistant dari `reference` sebagai giliran assistant terakhir setelah `messages`. Pesan assistant sebelumnya di `messages` adalah konteks dan tidak dinilai. Sebagai acuan penyebut, jumlah token **konten** referensi (Qwen `cdbee75f…`, tanpa special token dan tanpa overhead template) adalah NPC v2 12.654 (39–166 per unit) dan LIGHT 3.527 (2–95 per unit). Penyebut akhir mengikuti aturan template dan masking QA-02.
- **Bentuk:** NPC v2 168 unit dengan 15 pesan konteks dan 1 unit dengan 9 pesan (`npc_v2:00623`, terpotong sebelum pesan kosong di DATA-02). LIGHT 150 unit dengan 11 pesan konteks, sisanya lebih pendek.
- **`opening_only`:** 3 unit LIGHT (`light:test:00664`, `light:test:01503`, `light:test:01697`) dengan `messages` hanya berisi `system`. NPC v2: 0.

**Bukti validator** ([`test_pack.py --check`](../scripts/test_pack.py)) untuk setiap unit:
1. `messages + [{"role": "assistant", "content": reference}]` sama persis dengan baris test asli (`test_id` = `example_id`).
2. `reference` tidak bocor ke `messages` (aturan di bawah).
3. `messages` tidak diakhiri `assistant`. Jika `opening_only`, `messages` hanya berisi `system`. Selain itu `messages` diakhiri `user`.
4. `opening_only` sama dengan `opening_only_ids` di manifest DATA-03.
5. `test_id` unik, tidak ada yang hilang atau asing, dan jumlahnya tepat 169 per sumber.
6. `reference` tidak kosong, field dan tipe sesuai skema.

Sebelum membangun paket, SHA-256 dan jumlah baris `*_test.jsonl` dicocokkan dengan manifest DATA-03.

**Aturan kebocoran referensi** (disetujui Dianne, 6 Desember 2026). `reference` dianggap bocor jika:
- **sama persis** (setelah strip) dengan salah satu pesan di `messages`, **atau**
- `reference` berisi **≥ 4 kata** dan muncul sebagai **substring** di salah satu pesan.

Hasil pada paket: **0 bocor** untuk 338 unit.

- **Kasus `light:test:00655`.** Referensinya hanya **1 kata**, dan kata itu kebetulan muncul di dalam salah satu pesan konteks. Ini bukan kebocoran jawaban.
  - Dengan substring ketat (tanpa ambang kata), validator menolak tepat baris ini, sehingga test LIGHT akan berkurang menjadi 168.
  - Dengan aturan di atas, unit ini sah dan 338 unit tetap utuh.
  - Teksnya tidak dikutip karena LIGHT hanya boleh dipakai lokal.
- Ambang 4 kata sama dengan `MIN_EXACT_WORDS` di `check_no_light_text.py`. Tidak ada referensi yang sama persis dengan pesan konteks mana pun, dan semua referensi NPC v2 (minimal 163 karakter) tidak muncul di konteks.
- Fixture QA-02 dapat memakai aturan yang sama: `test_pack.leaks(reference, messages)`.

**Catatan untuk QA-02/QA-03:**
- Kunci logis hasil adalah `test_id`. Paket berisi tepat 338 `test_id` unik, jadi target satu seed adalah 338 unit held-out per model.
- Test ini terpisah dari train/valid menurut audit K1–K6 (0 antarsplit dan lintas sumber).

**Daftar cek yang dikonfirmasi Yasser** (catat di [progres Yasser](../../docs/progres/yasser.md)):
- [ ] Clone baru pada commit rilis (atau kandidat rilis selama review): `git rev-parse HEAD` sama dengan [patokan rilis](#patokan-rilis), `git status --porcelain` kosong, dan SHA-256 lock `760a41d7…`.
- [ ] Data dibuat ulang dan `verify_data.py --scope yasser` exit 0 dengan versi `data-v1.0`.
- [ ] `test_pack.py --check` menghasilkan `LULUS` untuk 338 unit (169 + 169) dan 0 bocor.
- [ ] Skema `test-pack/1` sesuai runner QA-02: generasi hanya memakai `messages`, loss memakai `reference`, pencocokan memakai `test_id`.
- [ ] Aturan kebocoran dan kasus `light:test:00655` diterima untuk bukti QA-02.
- [ ] Perlakuan 3 unit `opening_only` di evaluasi ditetapkan.
- [ ] Batas lisensi LIGHT (lokal saja + sitasi) dan NPC (Apache-2.0, keluaran Gemini) diterima.

## Akses tim: buat ulang, lalu verifikasi

Data teks (`raw/`, `processed/`, `splits/`, `packages/`) diabaikan Git dan tidak dibagikan. Setiap anggota membuat ulang semua artefak di **checkout bersih yang dipatok pada commit rilis**, dengan urutan `audit_sources → normalize → split → test_pack`, lalu memeriksanya terhadap lock.

- Kebutuhan: Python 3.13 (yang diuji 3.13.9), jaringan ke Hugging Face, dan ruang disk sekitar 100 MB untuk data ditambah sekitar 135 MB untuk venv.
- Semua sumber publik dan tidak gated, sehingga `HF_TOKEN` tidak wajib (hanya menaikkan batas laju).
- Proses memakan beberapa menit. Audit lengkap K4/K5 di `split.py` saja sekitar 1,5 menit.
- Kerjakan di **folder baru**, bukan di clone kerja yang sudah ada. Langkah di bawah tidak menghapus atau menimpa berkas yang sudah ada: `git clone` menolak folder tujuan yang sudah berisi, dan skrip hanya menulis ke `data/` di dalam clone baru.

### Patokan rilis

Dokumen ini tidak bisa memuat hash commit tempat dirinya sendiri di-commit. Karena itu, hash rilis dicatat di luar dokumen:

| Kapan | Commit yang di-checkout | Tempat hash dicatat |
| --- | --- | --- |
| Selama review PR #5 | **Kandidat rilis**: commit `fix` revisi terakhir DATA-04 di branch `dianne/data-04-kunci` | Baris DATA-04 dan riwayat di [progres Dianne](../../docs/progres/dianne.md) |
| Setelah PR #5 di-merge | **Commit rilis resmi**: commit merge PR #5 di `main`. Tetap berlaku walaupun PR di-squash atau branch dihapus. | Baris DATA-04 di [progres Dianne](../../docs/progres/dianne.md), dicatat saat DATA-04 ditutup |

**Patokan utama bukan hash commit**, melainkan dua hal berikut:
1. SHA-256 lock sama dengan **`760a41d7ab518a8228d92a370436d672ae5e6cc1cc4cea21811d79542192af94`** (tertulis di dokumen ini; lock tidak memuat dokumen ini, jadi nilainya bisa dicatat di sini).
2. `verify_data.py` exit 0. Skrip ini juga mencocokkan blob semua `data/scripts/*.py` dengan lock, sehingga kode yang dijalankan terbukti sama dengan kode saat penguncian.

Hash commit dipakai untuk memilih apa yang di-checkout. Merge squash menghasilkan isi berkas yang sama, sehingga kedua patokan tetap lulus.

### Langkah

**Windows (PowerShell)**

```powershell
git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git kita-npc-data-v1.0
cd kita-npc-data-v1.0
git checkout --detach <hash-rilis>                    # dari baris DATA-04 di docs/progres/dianne.md
git rev-parse HEAD                                    # harus sama dengan <hash-rilis>
git status --porcelain                                # harus kosong
(Get-FileHash data\audit\data-v1.0.lock.json).Hash    # harus 760A41D7…F94 (huruf besar/kecil tidak berpengaruh)
py -3.13 -m venv data\.venv
$PY = "data\.venv\Scripts\python.exe"
& $PY -m pip install -r data\requirements-audit.txt
& $PY -I data\scripts\audit_sources.py      # unduh raw pada revisi terkunci, checksum harus COCOK
& $PY -I data\scripts\normalize.py          # data/processed/
& $PY -I data\scripts\split.py              # data/splits/
& $PY -I data\scripts\test_pack.py          # data/packages/test_heldout.jsonl
& $PY -I data\scripts\verify_data.py --scope darel    # atau --scope yasser / tanpa argumen untuk semua
```

**Linux, Colab, atau mesin GPU (bash)**

```bash
git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git kita-npc-data-v1.0
cd kita-npc-data-v1.0
git checkout --detach <hash-rilis>                    # dari baris DATA-04 di docs/progres/dianne.md
git rev-parse HEAD                                    # harus sama dengan <hash-rilis>
git status --porcelain                                # harus kosong
sha256sum data/audit/data-v1.0.lock.json              # harus 760a41d7…af94
python3 -m venv data/.venv && PY=data/.venv/bin/python   # Colab tanpa venv: PY=python3
$PY -m pip install -r data/requirements-audit.txt
$PY -I data/scripts/audit_sources.py
$PY -I data/scripts/normalize.py
$PY -I data/scripts/split.py
$PY -I data/scripts/test_pack.py
$PY -I data/scripts/verify_data.py --scope darel   # atau --scope yasser
```

- **Akhir baris.** [`data/.gitattributes`](../.gitattributes) memaksa `*.json`, `*.jsonl`, dan `*.md` di `data/` memakai LF, sehingga SHA berkas audit sama di Windows dan Linux. Clone baru pada commit rilis otomatis memakai LF.
- **Jika verifikasi gagal,** pesan menyebut berkas dan nilai yang berbeda. Jangan pakai data yang tidak cocok, dan jangan memperbaiki berkas di clone yang ada.
  - Pastikan Anda bekerja di clone baru pada commit rilis, dengan `git status --porcelain` kosong. Jika tidak, ulangi langkah di atas di folder baru.
  - Jika clone baru pun gagal, kirim keluaran `verify_data.py` ke Dianne.
  - Perubahan setelah penguncian diterbitkan sebagai versi baru (misalnya `data-v1.1`), sesuai kontrak.

### Uji reproduksi

Pada 6 Desember 2026, langkah Windows diuji dari folder kosong sementara dengan Python 3.13.9:
- folder dibuat dari clone `main` ditambah berkas DATA-04 dan di-checkout ulang dari indeks Git, tanpa `raw/`, `processed/`, `splits/`, `packages/`, maupun venv;
- data mentah diunduh ulang dan checksum-nya cocok dengan metadata HF.

| Pemeriksaan | Hasil |
| --- | --- |
| Akhir baris json/jsonl/md di `data/` setelah checkout | semua `w/lf attr/text eol=lf` |
| `audit_sources → normalize → split → test_pack` | semua exit 0 |
| `verify_data.py` (lingkup all) | **31 cocok, 0 tidak cocok**, `LULUS` |
| `validate.py --final` keenam split | 4.726 baris, 0 ditolak |
| `test_pack.py --check` | `LULUS` |
| Berkas audit yang dibuat ulang (inventaris, DATA-02-stats, manifest dan stats DATA-03) | byte-identik dengan Git (`git diff` kosong) |
| SHA-256 9 artefak data dibandingkan salinan kerja | semua sama |

**Langkah Linux, Colab, dan GPU belum diuji.** Mesin Dianne tidak punya Linux atau WSL. Langkah ini dianggap terbukti saat Darel menjalankan `verify_data.py` di mesin GPU dan mendapat exit 0 (daftar cek Darel). Penulisan berkas memakai UTF-8 dan `newline="\n"` di semua skrip, sehingga SHA tidak bergantung pada OS.

## Skrip, tes, dan pemeriksaan

| Skrip | Fungsi |
| --- | --- |
| [`test_pack.py`](../scripts/test_pack.py) | Membangun paket test (`--check` untuk validasi). Ditulis atomik: tulis `.tmp`, baca ulang dari disk, validasi penuh, lalu `atomic.commit_all`. |
| [`lock_data.py`](../scripts/lock_data.py) | Membuat lock (sekali, oleh Dianne). Memeriksa silang processed terhadap DATA-02, split terhadap manifest dan target, `validate.py --final`, validator paket, serta kesamaan skrip pembangkit dan berkas audit dengan HEAD. Lock baru diverifikasi dengan `verify_data` sebelum mengganti lock lama. |
| [`verify_data.py`](../scripts/verify_data.py) | Verifikasi oleh penerima (pustaka standar saja). Daftar berkas wajib dan jumlahnya ditulis tetap di `REQUIRED`. `lock_data.py` mengambil `packages` dari `REQUIRED` dan menolak jika `REQUIRED` berbeda dari target split atau dari artefak lock. |

Input buruk (berkas hilang, JSON rusak, SHA atau jumlah tidak cocok, manifest tidak lengkap, validasi gagal, penggantian berkas gagal) menghasilkan `GAGAL: …`, exit 1, tanpa traceback, dan tanpa berkas yang berubah.

Hasil pada 6 Desember 2026 (setelah Revisi 1):
- **`unittest`: 150/150 lulus** (80 tes DATA-01 sampai DATA-03 + 70 tes DATA-04, fixture sintetis tanpa teks LIGHT).
  - `test_test_pack.py` (35): roundtrip, flag `opening_only`, determinisme, split tidak berubah, aturan kebocoran termasuk kasus 1 kata, semua penolakan validator, 8 input buruk, dan dua kegagalan atomik.
  - `test_lock_verify.py` (35):
    - isi lock lengkap dan deterministik, dan blob skrip sama dengan `git hash-object`;
    - tiga lingkup lulus;
    - ubah 1 byte, CRLF, berkas hilang, jumlah dan counts tidak cocok, skrip berubah, dan lock rusak;
    - 11 kegagalan `lock_data` yang membiarkan lock lama utuh;
    - 11 tes daftar wajib (Revisi 1) dan 1 tes bahwa `REQUIRED` sama dengan target split.
- **Regresi Revisi 1:** tes ditulis lebih dulu dan dijalankan pada `verify_data.py` dan `lock_data.py` versi `17fbc28`. Hasilnya `FAILED (failures=10)` dari 11 tes daftar wajib.
  - Daftar `darel` kosong, daftar `yasser` kosong, daftar kurang 1 berkas, dan berkas wajib yang dihapus sekaligus dikeluarkan dari daftar semuanya lolos dengan exit 0 di kode lama.
  - Satu-satunya tes yang sudah lulus di kode lama adalah berkas wajib dihapus dengan lock utuh, karena kode lama sudah melaporkan `HILANG`.
  - Setelah perbaikan, semuanya lulus.
- **Data nyata:**
  - dua kali `test_pack.py` menghasilkan SHA identik (`3647ea50…`);
  - `test_pack.py --check` `LULUS`;
  - `validate.py --final` 4.726 baris, 0 ditolak;
  - `verify_data.py` exit 0 untuk lingkup darel (21 cocok), yasser (19 cocok), dan all (31 cocok);
  - pada lock asli, daftar `darel` kosong, daftar `yasser` kosong, dan daftar `darel` kurang 1 berkas masing-masing exit 1 dengan `DAFTAR LOCK TIDAK SESUAI …`;
  - lock lama dan baru hanya berbeda di blob `verify_data.py` dan `lock_data.py`;
  - blob skrip di lock sama dengan indeks Git dan `git hash-object`.
- **Kontrol aturan kebocoran:** dengan substring ketat, validator menolak tepat `light:test:00655`. Dengan aturan yang disetujui, temuannya 0.
- **`check_no_light_text.py`:** semua berkas yang akan di-commit bersih, dan kontrol positif terdeteksi.
- **`git check-ignore`:** memastikan `data/packages/` diabaikan Git. `DATA-02-stats.json` tidak lagi tampil berubah.
