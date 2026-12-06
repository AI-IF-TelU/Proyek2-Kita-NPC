# DATA-04 · Kunci versi dan serah terima dua paket

Pemilik: Dianne (Data Engineer). Tanggal: 6 Desember 2026. Masukan: split [DATA-03](DATA-03-split.md) yang sudah di-merge ke `main` (`fbfd17d`, PR #4).

## Status

**Siap ditinjau.** DATA-04 dinyatakan selesai setelah Darel dan Yasser mengonfirmasi daftar cek di bagian masing-masing dan mencatat penerimaan di progres mereka (format [KONTRAK.md](../../docs/KONTRAK.md#serah-terima)).

## Ringkasan versi

| | Nilai |
| --- | --- |
| Versi data | **`data-v1.0`** |
| File lock | [`data-v1.0.lock.json`](data-v1.0.lock.json), SHA-256 `cb292ec9aec2eca3149eb71675cac662b251bfc7e97e32dc5a850d17c0248604` |
| Commit kode | `base_commit` `fbfd17d23ff34d835d666136d9b9cf4247cfa875` (kode pembangkit processed dan splits). Skrip DATA-04 dikunci lewat SHA-1 blob Git di lock. Hash commit DATA-04 dicatat di [progres Dianne](../../docs/progres/dianne.md). |
| Revisi sumber HF | NPC-Dialogue v2 `098599c78366d56e15ba49db0b0484fc0931f302` · LIGHT (`dap-exp/light_dialog`) `71a32a9923578c08c93821aaa645d5dbe87531eb` |
| Seed | sampel DATA-01 `20261205` · split DATA-03 `20261206` |
| Tokenizer | `Qwen/Qwen3-4B-Instruct-2507` revisi `cdbee75f17c01a7cc42f958dc650907174af0554` (`tokenizer.json` `aeb13307…2dae4`) |
| Versi skema | split dan processed `dialog-jsonl/1` · paket test `test-pack/1` |
| Audit | K1–K6 antarsplit = 0, termasuk lintas sumber (audit lengkap K4/K5). Ada 1 pasangan dialog mirip **di dalam** valid yang dilaporkan dan tidak diubah. |

Lock mencatat SHA-256 dan jumlah baris untuk 13 artefak: 2 processed, 6 split, 1 paket test, dan 4 berkas audit yang di-commit. Isinya bisa diperiksa dengan [`verify_data.py`](../scripts/verify_data.py), yang hanya memakai pustaka standar Python. Skrip menghitung ulang SHA-256, jumlah baris, jumlah per sumber, dan blob skrip. Jika ada yang tidak cocok, skrip keluar dengan kode 1 dan menyebut berkas beserta nilai yang dihitung dan nilai di lock.

```bash
python -I data/scripts/verify_data.py --scope darel    # train/valid + berkas audit
python -I data/scripts/verify_data.py --scope yasser   # test + paket test + berkas audit
```

## Batas lisensi (berlaku untuk kedua paket)

- **LIGHT** (`dap-exp/light_dialog`): lisensi data tidak dinyatakan, baik di mirror maupun di sumber resmi ([DATA-01](DATA-01-audit.md)). Sesuai keputusan Darel (6 Desember 2026), LIGHT **hanya dipakai dan diolah lokal**. Teksnya tidak di-commit, tidak dibagikan sebagai berkas, dan tidak dikutip di laporan. Setiap anggota membuat ulang data di mesinnya sendiri (lihat [Akses tim](#akses-tim-buat-ulang-lalu-verifikasi)). Laporan yang memakai LIGHT wajib menyitir **Urbanek et al. 2019** (*Learning to Speak and Act in a Fantasy Text Adventure Game*, arXiv:1903.03094).
- **NPC-Dialogue v2**: Apache-2.0 (card HF). Isinya dihasilkan Gemini 2.0 Flash menurut card. Ketentuan penggunaan keluaran Gemini dicatat sebagai pertimbangan, bukan penghambat.
- Keluaran model yang memuat teks LIGHT (misalnya `predictions.jsonl`) juga berisi turunan teks LIGHT. Simpan di jalur yang diabaikan Git atau di penyimpanan tim yang terbatas.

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
- [ ] Data dibuat ulang dan `verify_data.py --scope yasser` exit 0 dengan versi `data-v1.0`.
- [ ] `test_pack.py --check` menghasilkan `LULUS` untuk 338 unit (169 + 169) dan 0 bocor.
- [ ] Skema `test-pack/1` sesuai runner QA-02: generasi hanya memakai `messages`, loss memakai `reference`, pencocokan memakai `test_id`.
- [ ] Aturan kebocoran dan kasus `light:test:00655` diterima untuk bukti QA-02.
- [ ] Perlakuan 3 unit `opening_only` di evaluasi ditetapkan.
- [ ] Batas lisensi LIGHT (lokal saja + sitasi) dan NPC (Apache-2.0, keluaran Gemini) diterima.

## Akses tim: buat ulang, lalu verifikasi

Data teks (`raw/`, `processed/`, `splits/`, `packages/`) diabaikan Git dan tidak dibagikan. Setiap anggota membuat ulang semua artefak dari repo dengan urutan `audit_sources → normalize → split → test_pack`, lalu memeriksanya terhadap lock.

- Kebutuhan: Python 3.13 (yang diuji 3.13.9), jaringan ke Hugging Face, dan ruang disk sekitar 100 MB untuk data ditambah sekitar 135 MB untuk venv.
- Semua sumber publik dan tidak gated, sehingga `HF_TOKEN` tidak wajib (hanya menaikkan batas laju).
- Proses memakan beberapa menit. Audit lengkap K4/K5 di `split.py` saja sekitar 1,5 menit.

**Windows (PowerShell)**

```powershell
git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git
cd Proyek2-Kita-NPC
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
git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git
cd Proyek2-Kita-NPC
python3 -m venv data/.venv && PY=data/.venv/bin/python   # Colab tanpa venv: PY=python3
$PY -m pip install -r data/requirements-audit.txt
$PY -I data/scripts/audit_sources.py
$PY -I data/scripts/normalize.py
$PY -I data/scripts/split.py
$PY -I data/scripts/test_pack.py
$PY -I data/scripts/verify_data.py --scope darel   # atau --scope yasser
```

- **Clone lama di Windows.** [`data/.gitattributes`](../.gitattributes) memaksa `*.json`, `*.jsonl`, dan `*.md` di `data/` memakai LF, sehingga SHA berkas audit sama di Windows dan Linux. Clone yang dibuat sebelum berkas ini ada bisa masih menyimpan CRLF, dan `verify_data.py` akan melaporkan `SHA-256 TIDAK COCOK data/audit/…`. Checkout ulang berkas tersebut (isinya sama, hanya akhir baris yang berubah):

  ```powershell
  git ls-files -- 'data/*.json' 'data/*.jsonl' 'data/*.md' | ForEach-Object { Remove-Item $_ }
  git checkout -- data
  ```
- **Jika verifikasi gagal,** pesan menyebut berkas dan nilai yang berbeda. Jangan pakai data yang tidak cocok. Kirim keluaran `verify_data.py` ke Dianne. Perubahan setelah penguncian diterbitkan sebagai versi baru (misalnya `data-v1.1`), sesuai kontrak.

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
| [`verify_data.py`](../scripts/verify_data.py) | Verifikasi oleh penerima (pustaka standar saja) |

Input buruk (berkas hilang, JSON rusak, SHA atau jumlah tidak cocok, manifest tidak lengkap, validasi gagal, penggantian berkas gagal) menghasilkan `GAGAL: …`, exit 1, tanpa traceback, dan tanpa berkas yang berubah.

Hasil pada 6 Desember 2026:
- **`unittest`: 136/136 lulus** (80 lama + 56 baru, fixture sintetis tanpa teks LIGHT).
  - `test_test_pack.py` (35): roundtrip, flag `opening_only`, determinisme, split tidak berubah, aturan kebocoran termasuk kasus 1 kata, semua penolakan validator, 8 input buruk, dan dua kegagalan atomik.
  - `test_lock_verify.py` (21): isi lock lengkap dan deterministik, blob skrip sama dengan `git hash-object`, tiga lingkup lulus, ubah 1 byte, CRLF, berkas hilang, jumlah dan counts tidak cocok, skrip berubah, lock rusak, serta 9 kegagalan `lock_data` yang membiarkan lock lama utuh.
- **Data nyata:**
  - dua kali `test_pack.py` menghasilkan SHA identik (`3647ea50…`);
  - `test_pack.py --check` `LULUS`;
  - `verify_data.py` exit 0 untuk lingkup darel (21 cocok), yasser (19 cocok), dan all (31 cocok);
  - blob skrip di lock sama dengan indeks Git dan `git hash-object`.
- **Kontrol aturan kebocoran:** dengan substring ketat, validator menolak tepat `light:test:00655`. Dengan aturan yang disetujui, temuannya 0.
- **`check_no_light_text.py`:** semua berkas yang akan di-commit bersih, dan kontrol positif terdeteksi.
- **`git check-ignore`:** memastikan `data/packages/` diabaikan Git. `DATA-02-stats.json` tidak lagi tampil berubah.
