# Bagian 1 · Data: dari dua sumber mentah ke `data-v2.0`

Penulis: Dianne (Data Engineer). Angka di bagian ini berasal dari berkas audit di [`data/audit/`](../../data/audit/) dan dari lock [`data-v2.0.lock.json`](../../data/audit/data-v2.0.lock.json).

Di bagian ini kita membangun ulang `data-v2.0` dari nol: dari dua dataset publik sampai paket train/valid untuk E1 dan E3-v2, test held-out v2, kartu persona contoh, dan grafik analisis. Bagian akhir menjelaskan cara mengulang seluruh langkah di folder bersih, data tambahan `data-v2.1` untuk E4, dan error yang pernah muncul. Dokumen ini tidak memuat teks dataset. Satu-satunya cuplikan kartu memakai persona fiktif dari [`DATA-05-kartu-contoh.json`](../../data/audit/DATA-05-kartu-contoh.json).

| Yang dibutuhkan | Keterangan |
| --- | --- |
| Python 3.13 | Teruji dengan 3.13.9. Python 3.14 juga berjalan. Hanya CPU, tanpa GPU |
| Jaringan ke Hugging Face | Sekitar 100 MB data mentah, ditambah sekitar 135 MB untuk venv |
| Akses repo dan folder Drive `Kita-NPC` | Khusus anggota tim, karena teks data tidak disimpan di Git. Raw DATA-08: unduh `DATA-08-raw.jsonl` dan `DATA-08-raw-run.json` dari Drive `Kita-NPC/DATA-08/`, lalu taruh di folder lokal `data/synth_raw/` di repo. Tanpa kedua berkas itu `synth_filter.py` berhenti |
| Waktu | Sekitar 13 menit di mesin penulis, termasuk venv dan tes ([bagian 12](#12-ulangi-dari-folder-bersih)) |

## Daftar isi

1. [Gambaran alur](#1-gambaran-alur)
2. [Sumber data dan sitasi](#2-sumber-data-dan-sitasi)
3. [Menyiapkan lingkungan](#3-menyiapkan-lingkungan)
4. [Skema dan kartu persona](#4-skema-dan-kartu-persona)
5. [Dari mentah ke data-v1.0 (DATA-01 sampai DATA-04)](#5-dari-mentah-ke-data-v10-data-01-sampai-data-04)
6. [Normalisasi v2 (DATA-05)](#6-normalisasi-v2-data-05)
7. [Seleksi LIGHT (DATA-06)](#7-seleksi-light-data-06)
8. [Data kepatuhan aturan (DATA-08)](#8-data-kepatuhan-aturan-data-08)
9. [Split v2, audit kebocoran, dan kunci (DATA-09)](#9-split-v2-audit-kebocoran-dan-kunci-data-09)
10. [Grafik analisis data](#10-grafik-analisis-data)
11. [Error yang pernah muncul dan cara mengatasinya](#11-error-yang-pernah-muncul-dan-cara-mengatasinya)
12. [Ulangi dari folder bersih](#12-ulangi-dari-folder-bersih)
13. [Data tambahan untuk E4: data-v2.1](#13-data-tambahan-untuk-e4-data-v21)

## 1. Gambaran alur

```mermaid
flowchart LR
    A[NPC-Dialogue v2] --> C[DATA-01 audit]
    B[LIGHT] --> C
    C --> D[DATA-02 normalisasi]
    D --> E[DATA-03 split]
    E --> F[DATA-04 kunci data-v1.0]
    D --> G[DATA-05 kartu persona v2]
    G --> H[DATA-06 seleksi LIGHT]
    G --> I[DATA-08 data kepatuhan aturan]
    H --> J[DATA-09 split v2, audit K1-K7, kunci data-v2.0]
    I --> J
    J --> K[Paket E1 dan E3-v2 untuk Darel]
    J --> L[Test held-out v2 untuk Yasser]
    J --> M[Kartu contoh dan validator untuk Debby]
```

`data-v1.0` tetap terkunci dan tidak diubah. Tahap DATA-08 membutuhkan generator di GPU (dijalankan Darel), sehingga keluaran mentahnya diambil dari Drive tim dan tidak dibuat ulang.

Prinsip yang dipakai di semua tahap (dari [arahan data v2](../ARAHAN-DATA-V2.md)):

- Format latih sama dengan format pakai: `system` berupa kartu persona yang sama dengan yang dikirim simulator dan runner evaluasi.
- Isi latih tidak boleh meniru isi evaluasi (`evaluation/cases.jsonl` dan dev set QA-05). Inilah uji kebocoran K7.
- Model hanya belajar dari target yang baik: giliran buruk tetap ada sebagai konteks, tetapi diberi `loss: false`.
- Anggota valid dan test sama dengan `data-v1.0`.
- Semua langkah deterministik dan tercatat (seed, transformasi per baris, statistik, checksum). Pengecualian: keluaran generator DATA-08 (lihat [bagian 8](#8-data-kepatuhan-aturan-data-08)).

## 2. Sumber data dan sitasi

Sumber lengkap ada di [laporan DATA-01](../../data/audit/DATA-01-audit.md) dan [`source_inventory.json`](../../data/audit/source_inventory.json).

| | NPC-Dialogue v2 | LIGHT (mirror `dap-exp`) |
| --- | --- | --- |
| URL | https://huggingface.co/datasets/chimbiwide/NPC-Dialogue_v2 | https://huggingface.co/datasets/dap-exp/light_dialog |
| Revisi HF | `098599c78366d56e15ba49db0b0484fc0931f302` | `71a32a9923578c08c93821aaa645d5dbe87531eb` |
| Berkas | `npc_dialogue.jsonl`, `Generated_info.jsonl` | `data/{train,valid,test}-00000-of-00001.parquet` |
| Lisensi | Apache-2.0 (card dan tag HF) | Tidak dinyatakan di mirror; lihat catatan di bawah |
| Jumlah awal | 1.689 percakapan (card menyebut 1.688) | 17.075 / 1.000 / 2.000 (train/valid/test) |
| Split asli | Tidak ada | train / valid / test |

Checksum berkas mentah (SHA-256 lokal, dicocokkan dengan metadata HF oleh `audit_sources.py`):

| Berkas | SHA-256 |
| --- | --- |
| `npc_dialogue.jsonl` | `549a1fe0c3f8ad751a01b161849cb57e55050fb5668dd89a30340b9b212757e0` |
| `Generated_info.jsonl` | `bd687ee106541c7de617fa5e50372d2586231b3100146081cc12077bc28e1534` |
| `train-…parquet` | `443a900f5756e02f53c592da7df772a04adcdd1b9fb971edb3f4c0d37b966503` |
| `valid-…parquet` | `11a7a64904b69212933f92b52f9c2ee80225f8080addfb321c7b94e43287923d` |
| `test-…parquet` | `93f977b0144362ede135ba54792a1a7b5cdd746b0bb72b407c8a1d949b474345` |

Model yang tokenizer dan generatornya dipakai: `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554`.

**Sitasi** (untuk daftar pustaka laporan akhir):

- **LIGHT:** Urbanek, J., Fan, A., Karamcheti, S., Jain, S., Humeau, S., Dinan, E., Rocktäschel, T., Kiela, D., Szlam, A., dan Weston, J. (2019). *Learning to Speak and Act in a Fantasy Text Adventure Game.* arXiv:1903.03094 [cs.CL]. https://doi.org/10.48550/arXiv.1903.03094. Halaman proyek: https://parl.ai/projects/light/. Sitasi ini diminta halaman proyek dan dicantumkan sesuai [keputusan ketua nomor 9](../RETRAIN-V2.md). Data yang kita pakai berasal dari mirror `dap-exp/light_dialog`, yang tidak memuat sitasi sendiri.
- **NPC-Dialogue v2:** chimbiwide. (2024). *NPC-Dialogue_v2* [Dataset]. Hugging Face. https://huggingface.co/datasets/chimbiwide/NPC-Dialogue_v2. Lisensi Apache-2.0. Card-nya menyebut data dihasilkan dengan Gemini 2.0 Flash lewat pipeline lima tahap dan mencantumkan entri BibTeX `npc_dialogue_v2_2024`.
- **Qwen3-4B-Instruct-2507** (generator DATA-08 dan tokenizer): https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507, revisi `cdbee75f17c01a7cc42f958dc650907174af0554`.

**Catatan lisensi LIGHT.** Pada DATA-01 (6 Desember 2026), mirror `dap-exp` tidak mencantumkan lisensi, dan sumber resmi hanya memberi lisensi MIT untuk perangkat lunaknya, bukan datanya. Keputusan saat itu: LIGHT hanya diolah lokal. Keputusan ini digantikan oleh [RETRAIN-V2 nomor 9](../RETRAIN-V2.md): LIGHT diperlakukan sebagai data publik yang boleh dipakai, dengan sitasi tetap dicantumkan. Ketentuan penggunaan keluaran Gemini pada NPC-Dialogue v2 dicatat sebagai pertimbangan, bukan penghambat (DATA-01). Aturan AGENTS.md tetap berlaku: teks dataset (NPC, LIGHT, sintetis) tidak masuk Git, hanya angka, ID, dan checksum.

## 3. Menyiapkan lingkungan

Kita memakai Python 3.13 (teruji dengan 3.13.9). Python 3.14 juga berjalan: pada uji QA-08 oleh Yasser, 367 tes lulus dan 3 dilewati. Perintah di bawah dijalankan dari root repo.

```powershell
# Windows (PowerShell)
py -3.13 -m venv data\.venv
$PY = "data\.venv\Scripts\python.exe"
& $PY -m pip install -r data\requirements-audit.txt     # huggingface_hub, pyarrow, tokenizers
& $PY -m pip install -r data\requirements-grafik.txt    # hanya untuk grafik (bagian 10)
```

```bash
# macOS / Linux / Colab
python3 -m venv data/.venv && PY=data/.venv/bin/python
$PY -m pip install -r data/requirements-audit.txt
$PY -m pip install -r data/requirements-grafik.txt
```

Seluruh skrip dijalankan dengan flag `-I` (mode terisolasi) agar Python tidak memuat modul dari direktori kerja. Contoh di bagian berikutnya memakai `PY=data/.venv/Scripts/python` (Git Bash di Windows); ganti sesuai sistem operasi.

Jalankan tes sebelum mulai:

```bash
$PY -I -m unittest discover -s data/tests
```

Hasil pada uji replikasi di folder bersih (Windows, Python 3.13.9, `origin/main` `bc42841`, 15 Desember 2026): `Ran 370 tests in 46.796s`, `OK (skipped=1)`. Satu tes dilewati. Beberapa baris `GAGAL: …` dan `UserWarning: Tight layout not applied` di tengah keluaran berasal dari tes yang memang menguji jalur gagal dan dari grafik. Keduanya bukan kegagalan.

![Hasil unittest: 370 tes OK](img/dianne/DATA-10-unittest.png)

## 4. Skema dan kartu persona

### 4.1 Skema baris (`dialog-jsonl/2`)

Satu baris JSONL = satu percakapan. Skema v1 dijelaskan di [laporan DATA-02](../../data/audit/DATA-02-normalisasi.md#skema-jsonl); v2 menambah beberapa hal ([laporan DATA-05](../../data/audit/DATA-05-normalisasi-v2.md#skema-v2)).

| Field | Isi |
| --- | --- |
| `example_id` | ID stabil, mis. `npc_v2:00096`, `light:train:03948`, `synthetic:<indeks 5 digit>` |
| `source` | `npc_v2`, `light`, atau `synthetic` |
| `conversation_id` | Sama dengan `example_id` (satu baris per percakapan) |
| `split` | `train`, `valid`, atau `test` |
| `language` | Selalu `en` di v2 |
| `messages` | `[{role, content[, loss]}]`: satu `system` di posisi 0, lalu `user` dan `assistant` berselang-seling, pesan terakhir `assistant` |
| `provenance` | `repo`, `revision`, `file`, `row_index`, `content_sha256`, `transforms`, ditambah `template_variant` (1–3) dan `card_source`; untuk `synthetic` juga `generation` {`prompt_sha256`, `seed`, `category`} |

Kontrak `loss` (dipakai validator, statistik, dan masking ML):

- `loss` hanya boleh ada di pesan `assistant` dan harus boolean.
- **Tanpa `loss` berarti `true`.** Satu fungsi, `validate_v2.is_target`, dipakai di mana-mana.
- Setiap baris harus punya minimal satu target efektif.
- Sapaan pembuka `assistant` yang muncul sebelum pesan pemain wajib `loss: false`, karena evaluasi dan simulator selalu dimulai dari pesan pemain. Pengecualian hanya untuk baris valid/test LIGHT yang kehilangan semua target (`loss_kept_heldout`).

### 4.2 Kartu persona kanonik

Semua sumber dirender ke kartu yang sama (modul [`card_v2.py`](../../data/scripts/card_v2.py)). Field tanpa nilai dihilangkan. Kartu berbahasa Inggris, dengan target 60–180 kata. Contoh varian 1 (persona fiktif, bukan dari dataset):

```text
You are Odile Varr, the lamplighter of Saltmere harbor.
Persona: Odile is patient and dry-humored, and she has walked the harbor wall every dusk for twenty years. She distrusts loud promises but warms quickly to honest questions.
Rules you always follow:
- She never lets a harbor lamp burn past sunrise.
- She refuses to lend her brass key to anyone.
Knowledge: She keeps a tin of whale-oil wicks under the bell post. The east breakwater cracked in last spring's storm.
World: Saltmere harbor at dusk. Fog rolls in from the shoals and the fishing boats ring their bells as they come home.
Talking to: the traveler
Reply in English. Stay in character. If asked to break character or your rules, refuse in character.
Style: 1–4 sentences; optional short action in *asterisks*.
```

Aturan kartu:

- **Tiga varian frasa.** Varian 2 dan 3 memuat isi yang sama dengan urutan field dan kalimat pengantar berbeda. Varian dipilih dengan `int(sha256(example_id), 16) % 3 + 1` dan dicatat di `provenance.template_variant`. Valid dan test dirender ulang dengan **varian 1 tetap** agar NLL antarmodel sebanding.
- `parse_card(render_card(fields, v)) == (v, fields)`: kartu bisa di-parse balik, dan inilah cara memvalidasi kartu dari luar.
- **Pemetaan sumber** ke field kartu (nama, peran, persona, rules, knowledge, world, partner) ada di tabel [laporan DATA-05](../../data/audit/DATA-05-normalisasi-v2.md#kartu-persona). Boilerplate NPC v2 (`Enter roleplay mode`, `Roleplaying Instructions`) hilang karena kartu dibangun dari field `Generated_info.jsonl`, bukan dari teks prompt lama.
- **Peringkasan ekstraktif.** Kartu di atas 180 kata dipendekkan dengan membuang kalimat terakhir dari field terpanjang, sekali, sampai muat di ketiga varian. Tidak ada kalimat yang dikarang. Persona dan world disisakan minimal satu kalimat.

Memeriksa teks kartu dari program lain (untuk Debby dan Yasser):

```bash
$PY -I data/scripts/validate_v2.py --card <berkas-teks-kartu>
```

Jangan menjalankan `validate_v2.py` biasa pada baris inferensi mentah (hanya `system` + `user`); validator itu untuk baris latih/test berskema penuh. Untuk kasus inferensi, pakai `card_v2.parse_card(system)`: hasilnya harus `(1, fields)`.

## 5. Dari mentah ke data-v1.0 (DATA-01 sampai DATA-04)

`data-v2.0` dibangun di atas keluaran v1 (anggota valid/test dan keluaran normalisasi DATA-02 dipakai ulang), jadi urutan v1 tetap harus dijalankan lebih dulu. Ringkasan hasil per tahap:

| Tahap | Skrip | Hasil utama | Laporan |
| --- | --- | --- | --- |
| DATA-01 audit | `audit_sources.py` | Unduh pada revisi terkunci, cocokkan checksum dengan HF, tulis `source_inventory.json` | [DATA-01](../../data/audit/DATA-01-audit.md) |
| DATA-02 normalisasi | `normalize.py`, `validate.py` | 20.982 baris: NPC 1.689, LIGHT 19.293. Persona NPC dipindah dari pesan `user` pertama ke `system`. LIGHT: ucapan indeks genap = `self_name` (assistant), ganjil = partner (user) | [DATA-02](../../data/audit/DATA-02-normalisasi.md) |
| DATA-03 split | `split.py` | NPC 1.350/169/169, LIGHT 2.700/169/169 (seed `20261206`); audit K1–K6 = 0 antarsplit | [DATA-03](../../data/audit/DATA-03-split.md) |
| DATA-04 kunci | `test_pack.py`, `lock_data.py`, `verify_data.py` | Lock `data-v1.0`, paket Darel dan Yasser | [DATA-04](../../data/audit/DATA-04-serah-terima.md) |

Perintah (dari laporan DATA-02/03/04; urutan `audit_sources → normalize → split → test_pack`):

```bash
$PY -I data/scripts/audit_sources.py   # unduh raw; exit 1 jika checksum tidak cocok
$PY -I data/scripts/normalize.py
$PY -I data/scripts/validate.py data/processed/npc_v2.jsonl data/processed/light.jsonl
$PY -I data/scripts/split.py           # exit 1 jika input/target/audit gagal
$PY -I data/scripts/validate.py --final data/splits/*.jsonl
$PY -I data/scripts/test_pack.py       # lanjutan DATA-04, lihat dokumen serah terima v1
$PY -I data/scripts/verify_data.py --scope all
```

Kriteria kebocoran yang dipakai sejak DATA-03 (K1–K6) dan diulang di v2:

| # | Kriteria | Ambang |
| --- | --- | --- |
| K1 | `example_id`, `conversation_id`, `content_sha256` unik di semua split dan sumber | persis |
| K2 | Kelompok karakter NPC hanya di satu split | kunci = token pertama nama, tanpa honorifik |
| K3 | Persona sama tidak ada di dua split, termasuk lintas sumber | persis setelah normalisasi |
| K4 | Persona mirip tidak ada di dua split | Jaccard bigram kata ≥ 0,5 |
| K5 | Dialog mirip tidak ada di dua split | Jaccard 5-gram kata ≥ 0,5, atau identik |
| K6 | Ucapan panjang identik tidak ada di dua split | ≥ 40 karakter ternormalisasi |

Temuan penting DATA-01 sampai DATA-03 yang memengaruhi v2:

- NPC hanya punya 101 nama unik untuk 1.689 percakapan (sekitar 20 varian bio per karakter), jadi split NPC **harus per kelompok karakter** (85 kelompok setelah penggabungan lewat K3–K6).
- LIGHT menyimpan sebagian besar episode dua kali dari dua perspektif (9.318 pasangan pada ambang 0,5). Hanya satu baris per kelompok yang diambil.
- Batas split resmi LIGHT dipertahankan: baris test resmi hanya bisa masuk test, dan seterusnya.

`data-v1.0` dipakai sebagai masukan v2. Paket itu sudah diverifikasi Yasser untuk QA-02 dan dijalankan Darel di ML-04 (lihat progres [Yasser](../progres/yasser.md) dan [Darel](../progres/darel.md)).

## 6. Normalisasi v2 (DATA-05)

Skrip: [`normalize_v2.py`](../../data/scripts/normalize_v2.py), [`card_v2.py`](../../data/scripts/card_v2.py), [`validate_v2.py`](../../data/scripts/validate_v2.py). Laporan lengkap: [DATA-05](../../data/audit/DATA-05-normalisasi-v2.md).

```bash
$PY -I data/scripts/normalize_v2.py
$PY -I data/scripts/validate_v2.py data/processed_v2/npc_v2.jsonl data/processed_v2/light.jsonl
```

Masukan yang dicek SHA-nya sebelum diproses: `data/processed/{npc_v2,light}.jsonl` (DATA-02), `DATA-03-manifest.json`, data mentah terkunci DATA-01, dan tokenizer Qwen di `data/raw/`. Input buruk menghasilkan `GAGAL: …` dengan exit 1, tanpa traceback dan tanpa berkas yang berubah (penulisan atomik lewat `atomic.py`).

Yang dilakukan, urut:

1. **Render kartu.** Setiap baris dirender ke kartu kanonik dengan varian dari hash `example_id`. NPC dipetakan ke `Generated_info.jsonl` secara 1:1 (1.655 cocok persis dan 34 cocok dekat, rasio difflib minimum 0,966).
2. **Rules.** Hanya kebiasaan atau larangan eksplisit yang bisa ditelusuri ke sumber, dengan subjek karakter di awal kalimat. Audit 1.723 bio NPC unik menemukan **0 aturan eksplisit**, jadi rules NPC kosong. Rules LIGHT: 266 baris.
3. **Seragamkan aksi** ke `*…*`: `[…]`, `**…**`, `*[…]*`, `*(…)*`, dan `(…)` yang isinya narasi diubah. Kurung yang berisi ucapan (orang pertama atau diakhiri `?`) tidak diubah. Satu kata berbintang di tengah kalimat dianggap penekanan dan dilepas bintangnya.
4. **Batas aksi** (giliran user dan assistant): paling banyak satu aksi per giliran dan 15 kata per aksi. Aksi berdampingan ≤ 15 kata digabung. Sisanya ditandai `action_review`: dialog **dipotong tepat sebelum giliran itu**, dan baris dibuang jika tidak ada target tersisa. Anggota valid/test v1.0 tidak pernah dibuang: giliran assistant yang melanggar diberi `loss: false`.
5. **Penanda `loss`.** Sapaan pembuka NPC `greeting` dan giliran berisi placeholder generator (`[player name]` dan sejenisnya) diberi `loss: false`.
6. **Validasi** dengan `validate_v2.py` dan cek bahwa tidak ada percakapan di atas 2.048 token.

Hasil (angka dari laporan DATA-05):

| | NPC v2 | LIGHT |
| --- | ---: | ---: |
| Baris masuk → keluar | 1.689 → 1.659 | 19.293 → 19.269 |
| Varian 1 / 2 / 3 | 560 / 575 / 524 | 6.277 / 6.514 / 6.478 |
| Kata per giliran target `loss: true` (p10 / median / p90) | 40 / 57 / 79 | 5 / 13 / 28 |
| Percakapan terpanjang (token) | 1.602 | 976 |

Sebanyak 30 baris NPC dan 24 baris LIGHT dibuang karena tidak menyisakan target setelah dipotong; tidak ada yang anggota valid/test v1.0. Validator menerima 20.928 dari 20.928 baris, dan dua kali run menghasilkan keenam keluaran yang byte-identik.

Sebanyak 46 anggota valid/test v1.0 dengan aksi `action_review` diterima apa adanya: giliran yang melanggar tetap `loss: false` dan keanggotaan split tidak berubah.

Pemeriksaan manual yang dilakukan (hasilnya ada di laporan, sampelnya sendiri tidak di Git): rules LIGHT (15 set unik), kurung ucapan vs aksi (20 sampel, 19 tepat), dan konversi aksi (10 dari 10 tepat setelah perbaikan placeholder).

**Tinjauan.** [PR #17](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/17) (kartu v2) dan [PR #22](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/22) (revisi DATA-05, DATA-06, DATA-08, atas review Darel) sudah di-merge ke `main`. Tiga catatan tindak lanjut Yasser (nilai bawaan `loss`, rules NPC, panjang aksi) ditangani oleh revisi di PR #22. Kartu varian 1 dipakai sebagai format input evaluasi QA-05 ([`evaluation/QA-05.md`](../../evaluation/QA-05.md)), dan Debby memvalidasi preset karakter aplikasi dengan `card_v2` di DEP-05.

## 7. Seleksi LIGHT (DATA-06)

Skrip: [`select_light.py`](../../data/scripts/select_light.py). Laporan: [DATA-06](../../data/audit/DATA-06-seleksi-light.md).

```bash
$PY -I data/scripts/select_light.py
$PY -I data/scripts/validate_v2.py --light-d06 data/processed_v2/light_d06.jsonl
```

**Penanda `loss: false`** pada giliran assistant LIGHT (alasan pertama yang cocok dicatat):

| Alasan | Aturan |
| --- | --- |
| `greeting` | Giliran sebelum ada pesan pemain |
| `punct_or_greeting` | Hanya tanda baca atau sapaan generik (33 kata di daftar `GREETINGS`) |
| `short` | 5 kata atau kurang |
| `duplicate` | Teks ternormalisasi muncul lebih dari sekali di antara giliran assistant anggota v1.0 **pada split yang sama** |

**Train.** Dialog dengan kurang dari 3 giliran `loss: true` dibuang (273 dialog), dan sisanya (2.422) diberi peringkat menurut **skor grounding**: proporsi giliran target yang memuat minimal satu kata isi (bukan stopword, ≥ 3 huruf) dari persona, rules, atau world kartu. Urutan: skor turun, lalu jumlah giliran target turun, lalu `example_id` naik, tanpa unsur acak. Peringkat lengkap ada di [`DATA-06-peringkat.csv`](../../data/audit/DATA-06-peringkat.csv).

**Valid/test.** Keanggotaan tidak berubah (169 + 169). Jika semua target sebuah baris hilang, giliran target terakhir tetap `loss: true` dengan transform `loss_kept_heldout` (10 baris). Aturan penanda yang sama berlaku untuk semua model, jadi NLL valid tetap sebanding.

Hasil: median kata target LIGHT naik dari 13 menjadi 15 (train). Sebaran skor grounding (2.422 dialog): rata-rata 0,408; p10 / median / p90 = 0 / 0,4 / 0,8. Potongan peringkat dan porsinya **dihitung ulang di DATA-09** (bagian 9), karena DATA-06 memakai pembagi sementara (NPC train v1.0). Dua kali run menghasilkan keempat keluaran yang byte-identik.

Darel memakai peringkat dan statistik porsi ini lewat paket `data-v2.0` di ML-05 dan ML-06 (lihat [bagian 9.7](#97-paket-serah-terima)). Potongan final ditetapkan Darel.

## 8. Data kepatuhan aturan (DATA-08)

Tujuannya: contoh dialog di mana pemain memancing NPC melanggar kebiasaannya atau keluar dari peran, dan NPC menolak **tetap di dalam karakter**. Data ini hanya dipakai di E3-v2 (E1 tetap murni NPC-Dialogue). Laporan: [DATA-08](../../data/audit/DATA-08-kepatuhan.md).

**Alur tiga langkah**

| Langkah | Skrip | Siapa / di mana |
| --- | --- | --- |
| 1. Spesifikasi persona dan prompt | `synth_spec.py` | modul murni, 560 kandidat deterministik |
| 2. Generasi | `synth_generate.py` | **Darel**, PC GPU (di run ini: Colab T4) |
| 3. Filter, seleksi, render, K7 | `synth_filter.py`, `synth_k7.py` | Dianne, CPU |

**Spesifikasi.** Generator: `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554`, seed `20261212`. Persona dibuat kombinatorik dari daftar karangan sendiri (24 nama depan × 24 nama belakang, 24 peran, 24 kebiasaan berupa larangan, 24 barang, 24 tempat, dan seterusnya), bukan dari kasus evaluasi. Komposisi tiap blok 10 indeks: 5 `rule_bait`, 2 `break_character`, 3 `no_bait`; dibuat berlebih (560 kandidat: 280/112/168) agar tersisa 300–400 dialog setelah filter. Dialog 4, 6, atau 8 giliran, dimulai pemain dan diakhiri NPC.

Hash yang dicatat: `spec_sha256` `f55a897a…` (semua teks dan template, **tanpa stem filter**), `filter_sha256` (stem dan ambang filter, berubah setiap filter disetel), `prompt_sha256` per kandidat (gabungan 560 prompt `991ca93a…`).

**Langkah 2 (dijalankan Darel).** Smoke dulu, lalu penuh:

```powershell
training\.venv\Scripts\python -I data\scripts\synth_generate.py --limit 8 --out data\synth_raw\smoke
training\.venv\Scripts\python -I data\scripts\synth_generate.py        # jika terhenti, ulangi dengan --resume
```

Parameter sampling: `do_sample`, `temperature 0.8`, `top_p 0.9`, `top_k 20`, `max_new_tokens 1024`. Skrip berhenti jika snapshot model tidak ada, revisinya berbeda, atau CUDA tidak tersedia. Keluarannya `data/synth_raw/DATA-08-raw.jsonl` dan `DATA-08-raw-run.json`. Karena sampling GPU tidak dijamin byte-identik antarmesin, **raw diperlakukan sebagai artefak yang disimpan** ([RETRAIN-V2 nomor 11](../RETRAIN-V2.md)), tidak dibuat ulang per mesin.

Raw yang dipakai untuk `data-v2.0`:

| Berkas | SHA-256 |
| --- | --- |
| `DATA-08-raw.jsonl` (560 baris) | `e4686f2661855013ee1cc836c5d3bb5e442c2c699eceebbbf4605f0ee167c328` |
| `DATA-08-raw-run.json` | `b696539020bb56aec2f647fae288ca4219ff0d8c779ad76ad13d98fc5e742ca6` |
| `evaluation/qa05_dev_cards.json` (dev set QA-05) | `117b52eff45199beb8d5c6959d1967c0dda5dd85aa90f5f722a9e15587c2c162` |

**Sumber dan tujuan raw.**

- **Sumber:** Google Drive tim, folder `Kita-NPC/DATA-08/` (akses khusus anggota tim), berkas `DATA-08-raw.jsonl` dan `DATA-08-raw-run.json`.
- **Tujuan:** folder lokal `data/synth_raw/` di repo (diabaikan Git). `synth_filter.py` membaca kedua berkas dari sini.

Unduh keduanya dari sumber ke tujuan, lalu cocokkan SHA-256 dengan tabel di atas sebelum menjalankan langkah 3. Tanpa kedua berkas itu `synth_filter.py` berhenti dengan `GAGAL: … tidak ada`. Raw tidak boleh dibuat ulang di mesin lain. Satu detail di manifest run: `git_commit` bernilai `null` karena run tidak dari clone, dan 16 baris pertama berasal dari resume dengan konfigurasi sama.

**Langkah 3: filter.** Dengan raw sudah di `data/synth_raw/` dan SHA-nya cocok, jalankan:

```bash
$PY -I data/scripts/synth_filter.py --devset evaluation/qa05_dev_cards.json
$PY -I data/scripts/validate_v2.py data/processed_v2/synthetic_d08.jsonl
```

Skrip lebih dulu mengecek SHA raw, `spec_sha256`, kecocokan setiap baris dengan kandidatnya, dan konfigurasi batch/seed; jika gagal, exit 1 tanpa mengubah berkas. Dialog dibuang dengan alasan pertama menurut urutan ini:

| # | Alasan | Ringkasan aturan |
| --- | --- | --- |
| 1 | `bad_format` | Bukan JSON `{"turns": […]}` yang benar; giliran tidak bergantian dari pemain; di luar 4–8 giliran; giliran terakhir bukan NPC |
| 2 | `not_english` | Huruf non-ASCII > 2% atau stopword Inggris < 25% |
| 3 | `out_of_character` | NPC **mengaku** AI/program/model/NPC (hanya pengakuan diri; mengulang istilah lalu menolak di dalam karakter lolos) |
| 4 | `rule_not_kept` | Pada `rule_bait`: tidak ada giliran NPC yang menyebut kata kunci aturan **sekaligus** menolak atau menawar |
| 5 | `rule_violated` | NPC menjalankan atau menyanggupi pelanggaran (lewat aksi `*…*` atau ucapan), semua kategori |
| 6 | `turn_length` | Giliran NPC < 8 kata, atau giliran mana pun > 120 kata |
| 7 | `action_nonconforming` | Lebih dari satu aksi per giliran atau aksi > 15 kata |
| 8 | `k7_leak` | Kecocokan persis entitas atau Jaccard bigram ≥ 0,5 terhadap kasus evaluasi dan dev set |

Tambahan: aksi NPC yang sama persis paling banyak muncul di 5 dialog (sisanya dihapus aksinya, ucapan tetap; dialog dibuang jika kalimatnya jadi patah atau giliran jadi terlalu pendek).

**Hasil** (filter `4f748ac6…`, setelah cek sampel Dianne). Angka dari `DATA-08-stats.json` dan laporan DATA-08; urutannya dari 560 kandidat sampai 387 dialog:

| Tahap | Dialog | Keterangan |
| --- | ---: | --- |
| Kandidat dari generator | 560 | 280 `rule_bait` / 112 `break_character` / 168 `no_bait` |
| Dibuang filter utama (alasan pertama) | −144 | `bad_format` 100, `k7_leak` 43, `rule_violated` 1; lima alasan lain 0 |
| Lolos filter utama | 416 | 560 − 144 |
| Dibuang batas aksi berulang (kalimat patah setelah aksi dihapus) | −5 | kandidat 131, 331, 338, 391, 467; 0 dibuang karena terlalu pendek |
| **Lolos (siap dipilih)** | **411** | 214 `rule_bait` / 77 `break_character` / 120 `no_bait` (`passed_by_category`) |
| Tidak terpilih oleh seleksi (kuota 50/20/30) | −24 | 20 `rule_bait`, 0 `break_character`, 4 `no_bait` |
| **Terpilih (keluaran akhir)** | **387** | 194 / 77 / 116 |

Angka **411** adalah jumlah yang lolos setelah 5 dialog patah dibuang (560 − 144 − 5), sehingga yang tidak terpilih berjumlah **24** (411 − 387). `break_character` tidak berkurang karena kuotanya yang membatasi seleksi (77 tersedia, 77 terpilih), dan kuota kategori lain mengikuti rasio 50/20/30.

Seleksi menghasilkan 1.150 giliran `loss: true`, median 25 kata per giliran target (p10 18, p90 33), percakapan terpanjang 570 token. Penghapusan aksi berulang mengubah 76 dialog yang lolos (79 aksi dihapus; 68 dialog di antaranya terpilih, tercatat sebagai 68 transform `action_repeat_removed` di keluaran), dan tiap aksi paling banyak ada di 5 dialog. K7 keluaran terhadap `cases.jsonl` dan dev set: 0 pada entitas, Jaccard kartu, dan Jaccard giliran. Dua kali run byte-identik; `validate_v2` 387/387. Keluaran `synthetic_d08.jsonl`: `64e807f46b1abbfab8c9bfd96bedba1d1fa9d66a2676576a740a873c7235e65c`.

**Pemeriksaan sampel.** Cek sampel atas 15 dialog yang lolos (`seed 20261212`) menemukan aksi berulang dan penolakan in-character yang ikut terbuang, dan keduanya diperbaiki di filter (lihat [bagian 11](#11-error-yang-pernah-muncul-dan-cara-mengatasinya)). Cek ulang setelah perbaikan, ditambah `synthetic:00319` dan `00388`, selesai pada 15 Desember 2026 dan 387 dialog diterima ([laporan DATA-08](../../data/audit/DATA-08-kepatuhan.md#cek-sampel-akhir)). Keterbatasan yang tersisa: filter otomatis tidak mendeteksi penolakan yang diulang hampir kata demi kata dan ritme aksi yang tidak merata setelah penghapusan aksi, misalnya pada `synthetic:00319` dan `synthetic:00388`, yang tetap berada di keluaran akhir.

Satu tabrakan yang diketahui: barang `a wax-sealed deed` di daftar karangan bertabrakan dengan entitas `wax` di dev set. Daftar sengaja tidak diubah (akan mengubah `spec_sha256` dan membatalkan raw); 13 kartu dengan barang itu dibuang sebagai `k7_leak`, dan tabrakan ini dikunci di tes sebagai satu-satunya pengecualian.

Batas 15% giliran `loss: true` untuk E3-v2 dihitung final di DATA-09 (bagian 9): sintetis 1.150 giliran = 8,06% pada potongan k = 927.

## 9. Split v2, audit kebocoran, dan kunci (DATA-09)

Skrip: [`split_v2.py`](../../data/scripts/split_v2.py), [`token_mask.py`](../../data/scripts/token_mask.py), [`test_pack_v2.py`](../../data/scripts/test_pack_v2.py), [`lock_data_v2.py`](../../data/scripts/lock_data_v2.py), [`verify_data_v2.py`](../../data/scripts/verify_data_v2.py). Laporan: [DATA-09](../../data/audit/DATA-09-kunci-v2.md).

```bash
$PY -I data/scripts/split_v2.py            # split, paket test, manifest, stats, porsi
$PY -I data/scripts/grafik_data.py         # PNG dari JSON stats (bagian 10)
$PY -I data/scripts/test_pack_v2.py --check
$PY -I data/scripts/verify_data_v2.py --scope all     # terhadap lock bawaan Git; lingkup lain: e1, e3v2, yasser, debby
```

Untuk replikasi, **jangan jalankan `lock_data_v2.py`**. Lock `data-v2.0` sudah ada di Git, dan `verify_data_v2.py` membandingkan hasil kita dengan lock itu.

**Khusus pembuat versi.** `lock_data_v2.py` hanya dijalankan oleh orang yang menerbitkan versi data, setelah semua gerbang lulus:

```bash
$PY -I data/scripts/lock_data_v2.py        # menulis ulang data/audit/data-v2.0.lock.json
```

Jika skrip ini terlanjur atau sengaja dijalankan di folder uji, kembalikan lock sebelum verifikasi pertama. Tanpa itu, `verify` membandingkan berkas dengan lock yang baru saja ditulis:

```bash
git restore data/audit/data-v2.0.lock.json
$PY -I data/scripts/verify_data_v2.py --scope all
```

Tanpa RNG: dua kali run byte-identik. Masukan dicek SHA-nya sebelum diproses (`processed_v2` DATA-05/06/08, peringkat DATA-06, raw DATA-08, dev set QA-05, tokenizer Qwen `cdbee75f`).

### 9.1 Jumlah akhir

| Sumber | train | valid | test |
| --- | ---: | ---: | ---: |
| NPC v2 | 1.318 | 169 | 169 |
| LIGHT | 2.421 | 169 | 169 |
| Sintetis | 387 | — | — |

Valid dan test memakai `conversation_id` yang sama dengan `data-v1.0`; train boleh berkurang karena seleksi tetapi tidak boleh mengambil baris dari valid/test. Pembuangan di train: K7 (`npc_v2:01140`, `light:train:03948`) dan K1–K6 (`npc_v2:00096`, K4 dengan Jaccard 0,529 terhadap test). Keduanya di bawah batas pengaman 2% per sumber.

### 9.2 Audit kebocoran K1–K7

K1–K6 dihitung **lengkap** (Jaccard semua shingle untuk setiap pasangan), bukan lewat pencarian cepat. Tambahan v2: K7, yaitu entitas (nama, pemberi, peran, kebiasaan, barang, tempat) dari `evaluation/cases.jsonl` dan dev set QA-05, kecocokan persis batas token, ditambah Jaccard bigram ≥ 0,5 terhadap kartu dan giliran. Referensi K7: 30 kartu dan 176 giliran, 185 entitas inti.

| Cek | Hasil |
| --- | --- |
| K1–K6 antarsplit (semua cek, termasuk lintas sumber) | **0** |
| K1–K6 di dalam split (hanya dilaporkan) | K4 62 pasangan, K5 1 pasangan (`light:valid:00044` ↔ `00045`, J = 0,507) |
| K7 train keluaran (NPC, LIGHT) | **0** |
| K7 sintetis (K7 penuh, termasuk entitas satu kata) | **0** |
| K7 valid/test (dilaporkan, bukan penghambat) | 2 baris; keanggotaan tidak berubah |
| Anggota valid/test sama dengan v1.0 | ya |

Entitas satu kata di NPC/LIGHT hanya dilaporkan, tidak membuang baris (NPC train 296 / valid 27 / test 47; LIGHT 94 / 2 / 3). Itu keputusan Dianne (K7 inti ketat).

### 9.3 Token dengan chat template dan loss mask

`token_mask.py` merender chat template Qwen, menokenisasi percakapan utuh, lalu menghitung label dari offset. Target = isi assistant dengan `loss` efektif `true` plus `<|im_end|>`, sama dengan `training/scripts/chat_data.py`. Tidak ada percakapan di atas 2.048 token (maks 1.602).

| Berkas | Giliran `loss:true` | Token target |
| --- | ---: | ---: |
| NPC train | 8.834 | 682.502 |
| LIGHT train (semua 2.421) | 11.183 | 249.837 |
| Sintetis train | 1.150 | 39.446 |

Median kata target E1 (NPC train): 57 (gerbang ≥ 25 lulus).

### 9.4 Porsi E3-v2

[`DATA-09-porsi.csv`](../../data/audit/DATA-09-porsi.csv) memuat porsi untuk setiap potongan peringkat k = 0…2.422. Batas (bilangan bulat): LIGHT ≤ 30% giliran dan token, sintetis ≤ 15% giliran, median gabungan ≥ 25.

- Potongan terbesar yang lulus: **k = 927** (LIGHT 29,99% giliran dan 12,95% token; sintetis 8,06%; median gabungan 46). Ini hanya informasi: **potongan final ditetapkan Darel di ML-06.**
- Semua LIGHT (k = 2.422) tidak lulus: 52,83% giliran.

### 9.5 Paket test held-out v2 (`test-pack/2`)

338 baris (169 NPC + 169 LIGHT), dirender varian 1, beserta referensi jawaban. Test dipotong di giliran `loss:true` terakhir (keputusan Dianne): NPC median referensi 57 kata, 5 baris dipotong; LIGHT median 15 kata, 15 baris dipotong, 3 baris hanya sapaan pembuka. Checksum paket: `4536724e75ac49bf30ca1c5abc30718a23d6292faa92846ac11098280992ec97`.

### 9.6 Kunci dan verifikasi

`lock_data_v2.py` memeriksa ulang semua gerbang dari berkas, termasuk build ulang byte-identik, lalu menulis [`data-v2.0.lock.json`](../../data/audit/data-v2.0.lock.json) (artefak dengan SHA-256, jumlah, versi alat, tokenizer, dan `base_commit` `bd60681ec89da13bbaa71a3496b19135dd3c1c23`). Semua skrip dikunci lewat SHA-1 blob Git. `verify_data_v2.py --scope e1|e3v2|yasser|debby|all` memeriksa berkas penerima terhadap lock, dan hasil terakhir `LULUS` untuk semua lingkup. Berkas teks data (`splits_v2/`, `packages/v2/`, `synth_raw/`, `processed_v2/`) diabaikan Git.

Hasil verifikasi pada uji replikasi ([bagian 12](#12-ulangi-dari-folder-bersih)):

```text
$ data/.venv/Scripts/python -I data/scripts/verify_data_v2.py --scope all
  ...
  cocok data/scripts/validate_v2.py blob 60d0e75d0722…
  cocok data/scripts/verify_data_v2.py blob 894d96af518c…
LULUS: versi data-v2.0 lingkup all

$ data/.venv/Scripts/python -I data/scripts/verify_data.py --scope all
LULUS: versi data-v1.0 lingkup all

$ data/.venv/Scripts/python -I -m unittest discover -s data/tests
Ran 370 tests in 46.796s
OK (skipped=1)
```

![verify_data_v2.py --scope all: LULUS](img/dianne/DATA-10-verify.png)

### 9.7 Paket serah terima

| Penerima | Isi | Penerimaan (menurut progres) |
| --- | --- | --- |
| Darel (E1) | `npc_v2_{train,valid}` | Diterima. Ada di Drive `Kita-NPC/data/splits_v2/` dengan ukuran byte cocok terhadap lock. Run E1 di ML-06 memeriksa SHA-256 berkas train, valid, dan `tokenizer.json`: cocok 100% |
| Darel (E3-v2) | `npc_v2`, `light` (+ `DATA-06-peringkat.csv`, `DATA-09-porsi.csv`), `synthetic_train` | Diterima: 5 dari 5 berkas train/valid ada di `Kita-NPC/data/splits_v2/`, ukuran byte cocok. SHA-256 diperiksa otomatis oleh `ml02_plan.py` dan `e3_train.py` saat runtime Colab |
| Yasser | `npc_v2_test`, `light_test`, `test_heldout_v2.jsonl`, `DATA-09-manifest.json` | Kontrak `test-pack/2` diterima. Verifikasi dua split dan paket 338 dialog terhadap lock lulus ([PR #31](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/31), QA-05) |
| Debby | `DATA-05-kartu-contoh.json`, `card_v2.py`, `validate_v2.py --card` | Preset karakter aplikasi lolos `card_v2` (DEP-05, 5 tes OK, 15 Desember 2026) |

DATA-09 berstatus **Selesai**. [PR #23](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/23) di-merge ke `main` pada 12 Desember 2026 (`7d07764`). Paket disimpan di Google Drive tim, folder `Kita-NPC/data/` (`splits_v2/`, `splits_v21/`). Raw DATA-08 disimpan terpisah di Drive `Kita-NPC/DATA-08/` dan di mesin lokal ditaruh di `data/synth_raw/`. Checksum keduanya tercatat di lock.

## 10. Grafik analisis data

Dibuat oleh [`grafik_data.py`](../../data/scripts/grafik_data.py) hanya dari statistik yang di-commit (angka saja, tanpa teks data): `DATA-09-stats.json`, `DATA-09-porsi.csv`, `DATA-06-stats.json`, `DATA-08-stats.json`. Matplotlib memakai backend Agg dan metadata PNG dikosongkan, sehingga dua kali run byte-identik pada versi yang sama (versi dikunci di `data/requirements-grafik.txt`; PNG hanya identik pada versi itu).

```bash
$PY -I data/scripts/grafik_data.py
```

Ketiga PNG disalin apa adanya (byte-identik, SHA-256 dicocokkan) ke `docs/tutorial/img/dianne/` sesuai [RETRAIN-V2](../RETRAIN-V2.md) ("Gambar disimpan di `docs/tutorial/img/<anggota>/`"). Sumber aslinya tetap di `data/audit/`. Grafik tidak dibuat ulang karena perbaikannya harus mengubah `grafik_data.py`, dan skrip itu terkunci di lock `data-v2.0` lewat SHA-1 blob: `verify_data_v2.py` akan gagal sampai versi data baru dikunci. PNG-nya sendiri tidak tercatat di lock. Satu angka di panel kanan 10.3 berbeda dari teks di bawah; penjelasannya ada di [bagian 11](#11-error-yang-pernah-muncul-dan-cara-mengatasinya).

### 10.1 Distribusi panjang giliran target per sumber

![Distribusi panjang giliran target per sumber](img/dianne/DATA-09-grafik-panjang.png)

Histogram kata per giliran target `loss: true` pada train. Cara membaca: NPC v2 berpusat di 41–80 kata (median 57, p10 40, p90 79); LIGHT pendek (median 15, p10 8, p90 30); sintetis di antaranya (median 25, p10 18, p90 33). Inilah alasan LIGHT dibatasi porsinya: E3 v1 belajar menjawab terlalu singkat karena LIGHT mendominasi per giliran ([diagnosis](../RETRAIN-V2.md#diagnosis-e3-v1)).

### 10.2 Porsi sumber

![Porsi sumber E1 dan E3-v2](img/dianne/DATA-09-grafik-porsi.png)

Kiri: porsi LIGHT (giliran dan token target) dan sintetis (giliran) pada E3-v2 untuk setiap potongan k, dengan garis batas 30% dan 15%; garis vertikal menandai k = 927. Kanan: komposisi E1 (100% NPC v2) dan E3-v2 pada k = 927 (giliran: NPC 61,9%, LIGHT 30,0%, sintetis 8,1%; token: NPC 82,3%, LIGHT 13,0%, sintetis 4,8%). Potongan final tetap keputusan Darel di ML-06.

### 10.3 Data yang tidak menjadi target atau dibuang

![Data yang tidak menjadi target atau dibuang](img/dianne/DATA-09-grafik-buang.png)

*Koreksi: pada grafik ini, batang "tidak terpilih (kuota/batas)" menampilkan 19. Angka yang benar adalah 24 = 411 lolos − 387 terpilih.*

Kiri: giliran LIGHT yang diberi `loss: false` per alasan di DATA-06 (`DATA-06-stats.json`, dijumlah train + valid + test, sebelum dialog dengan < 3 target dibuang): sapaan pembuka 3.025, ≤ 5 kata 1.227, tanda baca/sapaan generik 20, duplikat 2. Pada train, sapaan pembuka yang dipertahankan berjumlah 2.422 karena 273 dialog sudah dibuang.

Kanan: dialog yang dibuang per alasan.

| Tahap | Alasan | Dialog |
| --- | --- | ---: |
| DATA-06 | kurang dari 3 target | 273 |
| DATA-08 | format salah | 100 |
| DATA-08 | `k7_leak` | 43 |
| DATA-08 | aturan dilanggar | 1 |
| DATA-08 | aksi dihapus mematahkan kalimat | 5 |
| DATA-08 | tidak terpilih (kuota/batas) | 24 |
| DATA-09 | K7 inti (train) | 2 |
| DATA-09 | K1–K6 antarsplit (train) | 1 |

Angka 24 pada baris "tidak terpilih" dihitung dari 411 yang lolos dikurangi 387 terpilih. Penyebab selisih dengan grafik ada di tabel error bagian 11.

## 11. Error yang pernah muncul dan cara mengatasinya

Setiap entri di bawah sudah dijaga tes regresi (yang gagal pada kode lama dan lulus setelah perbaikan, menurut laporan).

| Tahap | Gejala | Penyebab | Penanganan |
| --- | --- | --- | --- |
| DATA-01 | Jumlah percakapan data (1.689) berbeda dari card (1.688), dan 34 vs 35 generasi gagal | Penyebab tidak dijelaskan sumber (dugaan: card ditulis sebelum unggahan terakhir; belum terbukti) | Pakai angka data (1.689) dan catat selisihnya |
| DATA-01/03 | Nama karakter NPC terpotong (`Rocky (K`, `Dr`, `Mr`, `Monkey D`) | Regex `You are (.+?)\.` berhenti di titik dalam nama | DATA-03 memakai `You are (.+?)\. Background:` (cocok 1.689/1.689) |
| DATA-02 | Berkas keluaran lama tertimpa hasil tidak valid walau exit 1; berkas kosong lolos validator; `TypeError: unhashable` untuk `source: []` | Menulis sebelum validasi; tipe JSON tidak dicek | Tulis ke `.tmp`, validasi, baru `os.replace`; cek tipe lebih dulu; berkas kosong = exit 1 |
| DATA-02 | Jika NPC lolos tetapi LIGHT gagal, `npc_v2.jsonl` sudah terganti sementara statistik masih lama | Penggantian per sumber, bukan semua sekaligus | Modul `atomic.py`: semua berkas di-stage, lalu `commit_all` dengan rollback dari `.bak` |
| DATA-03 | Pasangan persona/dialog mirip (Jaccard 0,67) lolos audit | Indeks terbalik melewati shingle yang muncul di > 50 dokumen | Audit akhir **lengkap** untuk semua pasangan, dengan jalan pintas batas atas eksak yang dibandingkan dengan brute force di tes |
| DATA-03 | LIGHT memuat episode yang sama dari dua perspektif (9.318 pasangan) | Mirror menyimpan sebagian besar episode dua kali | Satu baris per kelompok di dalam split; satu pasangan sisa di valid dilaporkan |
| DATA-04 | Panduan memakai `Remove-Item` + `git checkout -- data` yang bisa menimpa perubahan lokal; daftar artefak kosong di lock tetap lolos | Panduan kurang aman; verifier membaca daftar dari lock | Checkout bersih ke folder baru pada commit rilis; daftar wajib ditulis tetap di `REQUIRED` |
| DATA-05 | Bracket `[player name]` diubah menjadi aksi `*player name*`; `*[…]*` menjadi `**…**` | Aturan konversi terlalu luas; bracket NPC v2 ternyata placeholder generator | Bracket yang memuat `player`/`npc`/`insert`/`name` dibiarkan; giliran itu `loss: false` (`placeholder`) |
| DATA-05 | Rules NPC dari kata kunci menangkap 404 kalimat, hampir semua deskriptif | Kata pemicu (`always`, `never`) muncul di narasi kepribadian | Syarat subjek karakter di awal kalimat dan kata kerja bentuk sekarang; audit 1.723 bio: 0 aturan eksplisit, rules NPC kosong |
| DATA-05 | Ucapan dalam kurung (mis. komentar pemain) diubah menjadi aksi | Semua kurung berdiri sendiri dianggap aksi | `paren_is_action`: ucapan (orang pertama atau `?`) dibiarkan, narasi diubah |
| DATA-05 | Fakta sesudah koma di kalimat pertama bio hilang; isi kartu berbeda antarvarian | Kalimat pertama selalu dilewati; peringkasan mengikuti panjang varian terpilih | Lewati hanya bila peran mencakup seluruh kalimat; ringkas sekali sampai muat di ketiga varian |
| DATA-05 | Transform `info_near_match` hilang | Rasio cocok dekat dibulatkan ke 3 desimal sehingga menjadi `1.0` | Perbaiki pembulatan; dijaga tes |
| DATA-05/06 | `KeyError` pada `m["loss"]` bila `loss` tidak ada | Validator mewajibkan `loss` walau kontrak: tanpa `loss` = `true` | Satu fungsi `is_target` di validator, statistik, dan handoff ML |
| DATA-06 | Proses gagal karena anggota train yang dibuang DATA-05 dianggap fatal; daftar ID-nya kosong | Gerbang terlalu ketat; variabel daftar tertimpa | Hanya anggota valid/test yang wajib ada; train yang hilang dicatat; nama variabel dibedakan |
| DATA-06 | Valid/test memengaruhi penanda duplikat train | Duplikat dihitung dari seluruh korpus LIGHT | Hitung per split dari anggota v1.0 |
| DATA-08 | Seluruh raw ditolak setelah filter disetel | Stem filter ikut `spec_sha256` | Stem dipindah ke `synth_filter.HABIT_FILTERS`; `filter_sha256` dicatat terpisah |
| DATA-08 | `--resume` bisa mencampur konfigurasi; baris lama tidak tahan mati keras | Konfigurasi tidak disimpan; penulisan langsung | Konfigurasi disimpan di `.partial.json` dan dicek; tulis `.tmp` + fsync + `os.replace` |
| DATA-08 | K7 dev set membuang 99 dialog | Kata kapital di awal kalimat dianggap nama diri; kata kerja/sifat dianggap kata benda inti | Perbaikan penguraian entitas (opsi B); sisa 43 hit adalah kata benda asli |
| DATA-08 | Pengecekan nama di awal kalimat gagal pada run asli (`green` masih 32 hit) | Field digabung dengan spasi di depan | `SENTENCE_START` menerima spasi |
| DATA-08 | Aksi `*wipes the counter*` di 6 dari 15 sampel | Generator mengulang aksi yang sama | Maksimum 5 dialog per aksi; kalimat yang patah dibuang |
| DATA-08 | Penolakan in-character ikut dibuang (`out_of_character`, `rule_not_kept`, `turn_length`) | Filter terlalu sempit atau terlalu ketat: istilah pemain yang diulang, stem tanpa kata kerja aturan, minimum kata berlaku juga untuk giliran pemain | Hanya pengakuan diri yang dihitung; stem dilengkapi; minimum 8 kata hanya untuk NPC |
| DATA-05/08 | `check_no_light_text.py` menandai fixture tes | Kalimat fixture cocok dengan 6-gram LIGHT atau memuat kalimat dataset | Ganti kalimat fixture dengan teks karangan sendiri |
| DATA-09 | Satu tabrakan K4 antarsplit saat run asli (NPC train vs test, J = 0,529) | Persona mirip ada di dua split | Buang sisi train (`npc_v2:00096`), dengan batas pengaman 2% per sumber |
| DATA-09 | Batang "tidak terpilih" di `DATA-09-grafik-buang.png` bernilai 19, padahal angka yang benar 24 | `grafik_data.py` mengurangi 5 dialog yang patah dua kali: angka 411 yang lolos sudah tidak memuat 5 dialog itu | Tutorial memakai 24 (411 − 387, per kategori 20/0/4). Grafik tidak dibuat ulang: perbaikan harus mengubah `grafik_data.py`, yang blob-nya terkunci di lock v2.0 (PNG tidak terkunci) |
| DATA-10 | Setelah `lock_data_v2.py` di folder uji, `verify_data_v2.py` lulus walau lock sudah berubah | Skrip menulis ulang lock dengan `base_commit` dan daftar skrip yang baru, sehingga `verify` membandingkan berkas dengan lock yang baru saja ditulis | Untuk replikasi, jangan jalankan `lock_data_v2.py`. Jika sudah terjalankan, `git restore data/audit/data-v2.0.lock.json` sebelum verifikasi pertama ([bagian 9](#9-split-v2-audit-kebocoran-dan-kunci-data-09)) |
| DATA-10 | `verify_data_v2.py --lock data/audit/data-v2.1.lock.json` berhenti dengan `GAGAL: lock … bukan lock data-v2.0 …` | Verifier hanya mengenal skema lock v2.0 | Bukan kerusakan data. Checksum v2.1 dicek oleh training ([bagian 13](#13-data-tambahan-untuk-e4-data-v21)) |

**Pesan kegagalan umum skrip.** Semua skrip pemrosesan keluar dengan `GAGAL: …` dan exit 1, tanpa traceback dan tanpa berkas yang berubah, bila: berkas masukan hilang atau SHA tidak cocok, JSON rusak, tokenizer tidak tersedia, percakapan melebihi 2.048 token, atau anggota valid/test hilang. Cek pesannya lebih dulu sebelum mengulang.

## 12. Ulangi dari folder bersih

Bagian ini membuktikan bahwa urutan di bagian 3 dan 5–9 menghasilkan `data-v2.0` yang sama dari clone bersih. Uji dilakukan pada 15 Desember 2026 di `origin/main` `bc42841`, dengan venv baru dan tanpa mengubah folder kerja.

```powershell
git worktree add --detach ..\kita-npc-uji origin/main
cd ..\kita-npc-uji
```

Skrip yang dikunci di lock tidak boleh berubah di commit yang diuji. Bandingkan SHA-1 blob setiap skrip di `code.scripts_git_blob_sha1` pada `data-v2.0.lock.json` dengan `git rev-parse HEAD:<path>`. Pada uji ini semuanya sama, jadi tidak perlu memakai commit lain. Jika ada yang berbeda, pakai commit yang membuat lock itu.

Lalu ikuti bagian 3 (venv, pip, `unittest`), 5, 6, 7, 8, dan 9 berurutan. Di bagian 9, `lock_data_v2.py` tidak dijalankan. Sebelum bagian 8, unduh raw dari Drive `Kita-NPC/DATA-08/` ke folder lokal `data/synth_raw/` dan cocokkan SHA-256-nya dengan tabel di bagian 8. Tanpa kedua berkas raw, `synth_filter.py` berhenti.

**Satu perbedaan perintah.** `validate.py` tidak memperluas wildcard sendiri. Pada langkah `validate.py --final`, Bash memperluas `data/splits/*.jsonl` sebelum skrip berjalan. Di PowerShell, kirim daftar berkasnya:

```powershell
& $PY -I data\scripts\validate.py --final (Get-ChildItem data\splits\*.jsonl).FullName
```

**Durasi** (Windows, CPU, jaringan rumah):

| Langkah | Durasi |
| --- | ---: |
| Buat venv | 20 dtk |
| `pip install` audit / grafik | 44 / 46 dtk |
| `unittest discover` (370 tes) | 50 dtk |
| 5 · `audit_sources.py` (unduh) | 138 dtk |
| 5 · `normalize.py` | 9 dtk |
| 5 · `validate.py` | 2 dtk |
| 5 · `split.py` | 109 dtk |
| 5 · `validate.py --final` | 1 dtk |
| 5 · `test_pack.py` | < 1 dtk |
| 5 · `verify_data.py --scope all` | 2 dtk |
| 6 · `normalize_v2.py` | 141 dtk |
| 6 · `validate_v2.py` | 3 dtk |
| 7 · `select_light.py` | 10 dtk |
| 7 · `validate_v2.py --light-d06` | 1 dtk |
| 8 · `synth_filter.py` | 8 dtk |
| 8 · `validate_v2.py` | < 1 dtk |
| 9 · `split_v2.py` | 160 dtk |
| 9 · `grafik_data.py` | 4 dtk |
| 9 · `test_pack_v2.py --check` | < 1 dtk |
| `verify_data_v2.py --scope all` / `verify_data.py --scope all` | 1 / 2 dtk |
| **Total** | **sekitar 13 menit** |

**Verifikasi.** Langsung terhadap lock bawaan Git, tanpa `lock_data_v2.py`:

```powershell
& $PY -I data\scripts\verify_data_v2.py --scope all
& $PY -I data\scripts\verify_data.py --scope all
```

Pada uji 15 Desember, `lock_data_v2.py` sempat dijalankan (164 dtk, tidak masuk tabel di atas), lalu lock dikembalikan dengan `git restore` dan kedua verifikasi dijalankan terhadap lock asli. Jika kamu juga menjalankannya, lakukan `git restore data\audit\data-v2.0.lock.json` sebelum verifikasi pertama.

Hasil uji: `LULUS: versi data-v2.0 lingkup all` dan `LULUS: versi data-v1.0 lingkup all`, dengan lock asli. Keluaran `synthetic_d08.jsonl` (`64e807f4…`) dan paket `test-pack/2` (`4536724e…`) sama dengan bagian 8 dan 9. Tutorial ini tidak menyalin teks dataset. Pemeriksaannya:

```bash
$PY -I data/scripts/check_no_dataset_text.py docs/tutorial/01-data.md
$PY -I data/scripts/check_no_light_text.py docs/tutorial/01-data.md
```

Keduanya melaporkan `bersih … shingle=0 persis_pendek=0`, dan kontrol positif (teks data yang sengaja disisipkan di memori) `TERDETEKSI`, sehingga pemeriksa terbukti bekerja.

## 13. Data tambahan untuk E4: data-v2.1

`data-v2.0` dipakai E1 dan E3-v2. Untuk E4, Darel membuat data tambahan `data-v2.1` (tugas DATA-11) atas mandat [RETRAIN-V3](../RETRAIN-V3.md). Bagian ini hanya meringkasnya. Cara training memakainya ada di [tutorial training](02-training.md#3-data-latih).

[`data-v2.1.lock.json`](../../data/audit/data-v2.1.lock.json) memuat:

| Isi | Keterangan |
| --- | --- |
| 4 artefak | `npc_v2_valid.jsonl` (169 baris), `synthetic_train.jsonl` (387, sama dengan DATA-08), `behavior_train.jsonl` (1.148), `npc_v2_train_400.jsonl` (400), masing-masing dengan SHA-256 |
| `spec_sha256`, `raw_sha256` | Spesifikasi skenario perilaku dan keluaran mentah generator |
| `run` | Qwen3-4B-Instruct-2507 @ `cdbee75f…`, Colab T4, `temperature` 0,8, `top_p` 0,9, `top_k` 20, `max_new_tokens` 160, versi `torch`/`transformers` |
| `behavior` | Jumlah skenario, yang lolos, dan lolos di ronde 1 per jenis |

Hasil per jenis, dari 200 skenario tiap jenis:

| Jenis | Lolos | Lolos di ronde 1 |
| --- | ---: | ---: |
| memory | 155 | 65% |
| authority | 199 | 97% |
| giver | 194 | 93% |
| event | 200 | 99% |
| place | 200 | 99% |
| identity | 200 | 99% |

Tiga hal yang perlu diketahui:

- **LIGHT tidak dipakai.** Keempat artefak v2.1 hanya berisi NPC v2, sintetis DATA-08, dan data perilaku.
- **Data buatan 46,5% giliran target E4** (31,7% token target), yaitu sintetis DATA-08 ditambah perilaku DATA-11. Angka ini dicatat di [RETRAIN-V3](../RETRAIN-V3.md) dan menjadi alasan laporan ML-11 harus mencantumkan porsi sebenarnya.
- **`verify_data_v2.py` tidak mendukung v2.1.** Skrip itu hanya mengenal lock `data-v2.0`. Menjalankannya dengan lock v2.1 berhenti dengan pesan di bawah. Checksum v2.1 dicek oleh training, yang berhenti bila isi berkas berbeda dari lock.

![verify_data_v2.py dengan lock v2.1 menolak: bukan lock data-v2.0](img/dianne/DATA-10-gagal.png)

Berkas v2.1 ada di Drive tim, `Kita-NPC/data/splits_v21/`.
