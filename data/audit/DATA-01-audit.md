# DATA-01 · Audit dua sumber data

Pemilik: Dianne (Data Engineer). Tanggal audit: 6 Desember 2026.

Angka di dokumen ini diambil dari [`source_inventory.json`](source_inventory.json), yang dibuat oleh [`../scripts/audit_sources.py`](../scripts/audit_sources.py). Data mentah ada di `data/raw/` dan sampel ada di `data/samples/`. Keduanya diabaikan Git dan tidak dibagikan lewat repo.

## Status

**Selesai** (istilah status mengikuti [progres proyek](../../docs/progres/README.md)). Keluaran DATA-01 sudah lengkap, dan PR #2 ditinjau Darel lalu di-merge ke `main`. Penghambat izin distribusi LIGHT (lihat [Penghambat](#penghambat)) **sudah diputuskan** oleh Darel pada 6 Desember 2026: LIGHT dicoba digabung dan hanya diolah lokal (opsi b). Struktur LIGHT sudah diaudit tanpa mengutip atau meng-commit teksnya.

## Inventaris sumber

| | NPC-Dialogue v2 | LIGHT (mirror `dap-exp`) |
| --- | --- | --- |
| URL | https://huggingface.co/datasets/chimbiwide/NPC-Dialogue_v2 | https://huggingface.co/datasets/dap-exp/light_dialog |
| Revisi HF (commit) | `098599c78366d56e15ba49db0b0484fc0931f302` | `71a32a9923578c08c93821aaa645d5dbe87531eb` |
| Berkas yang diaudit | `npc_dialogue.jsonl`, `Generated_info.jsonl` | `data/{train,valid,test}-00000-of-00001.parquet` |
| Lisensi | Apache-2.0 (YAML card dan tag HF) | **Tidak dinyatakan**, card kosong selain skema |
| Akses | Publik, tidak gated | Publik, tidak gated |
| Split asli | Tidak ada, satu config `train` | train / valid / test |
| Jumlah awal | 1.689 percakapan (card menyebut 1.688, lihat [Skema](#skema-sumber)) | 17.075 / 1.000 / 2.000 |

### Checksum (diverifikasi terhadap metadata HF pada revisi di atas)

| Berkas | Byte | SHA-256 lokal | Pembanding HF | Cocok |
| --- | ---: | --- | --- | --- |
| `npc_dialogue.jsonl` | 9.190.434 | `549a1fe0c3f8ad751a01b161849cb57e55050fb5668dd89a30340b9b212757e0` | blob SHA-1 `66803eb848b129b18e92e2c1cfbd04551e067849` | ya |
| `Generated_info.jsonl` | 5.601.413 | `bd687ee106541c7de617fa5e50372d2586231b3100146081cc12077bc28e1534` | blob SHA-1 `1a5b79df3bad786b3d364a8375b6104782ecbea3` | ya |
| `train-…parquet` | 8.121.470 | `443a900f5756e02f53c592da7df772a04adcdd1b9fb971edb3f4c0d37b966503` | LFS SHA-256 sama | ya |
| `valid-…parquet` | 480.613 | `11a7a64904b69212933f92b52f9c2ee80225f8080addfb321c7b94e43287923d` | LFS SHA-256 sama | ya |
| `test-…parquet` | 977.853 | `93f977b0144362ede135ba54792a1a7b5cdd746b0bb72b407c8a1d949b474345` | LFS SHA-256 sama | ya |

Berkas NPC disimpan sebagai Git biasa di HF (bukan LFS). Karena itu verifikasinya memakai SHA-1 blob Git, yang sama dengan `oid` HF.

## Skema sumber

**NPC-Dialogue v2** (`npc_dialogue.jsonl`): satu baris berisi `{"messages": [{"role", "content"}, …]}`. Hanya ada role `user` (13.512) dan `assistant` (13.512). Tidak ada role `system`. Semua percakapan berisi tepat 16 pesan yang berselang-seling, dimulai `user` dan diakhiri `assistant`.

`Generated_info.jsonl` berisi 1.723 baris dengan kunci `Extracted Info`, `Location Description`, `Character Bio`, dan `System Prompt`.

Pemetaan dari data (`generated_info.mapping_to_conversations` di inventaris):
- Setiap percakapan dipasangkan satu-satu dengan satu baris info yang berbeda. 1.689 baris info cocok tepat sekali, tidak ada yang dipakai dua kali, dan **34 baris info tidak punya percakapan** (1.723 − 1.689 = 34).
- Card menyebut 35 generasi gagal dan 1.688 percakapan, padahal data menunjukkan 34 dan 1.689. Card dan data selisih satu percakapan. Penyebabnya tidak dijelaskan di sumber. Kemungkinan card ditulis sebelum unggahan terakhir `npc_dialogue.jsonl` (2025-10-14), tetapi ini dugaan, bukan fakta. Angka yang dipakai adalah angka data: 1.689.

**LIGHT mirror** (parquet):

```
task: string
setting: struct<description: string, name: string>
characters: struct<partner_name: string, self_name: string, self_persona: string>
dialogue: list<string>
```

`task` selalu bernilai `speech` di ketiga split. Tidak ada field yang null atau kosong selain `dialogue`.

## Kasus cacat

| Kasus | NPC v2 | LIGHT train | LIGHT valid | LIGHT test |
| --- | ---: | ---: | ---: | ---: |
| Dialog 0–1 ucapan | 0 | 703 (semua 0 ucapan) | 22 | 31 |
| Baris dengan pesan kosong | 3 baris / 4 pesan (semua `user`, posisi 10 atau 12) | 0 | 0 | 0 |
| Role di luar `system/user/assistant` | 0 | n/a (tanpa role) | n/a | n/a |
| Tidak berselang-seling / tanpa target assistant | 0 | n/a | n/a | n/a |
| Panjang ganjil | 0 | 0 | 0 | 0 |
| Duplikat persis dalam split | 0 | 0 | 0 | 0 |
| Dialog sama dari dua perspektif | n/a | 5 | 1 | 0 |

Distribusi panjang LIGHT dalam jumlah ucapan: 12 (mayoritas: train 15.014), lalu 10, 8, 6, 4, 2, dan 0. NPC semuanya 16 pesan.

### Risiko kebocoran untuk DATA-03

- **NPC: nama karakter berulang.** Hanya ada 101 nama unik dari 1.689 percakapan. Sebanyak 99 nama muncul lebih dari sekali dan mencakup 1.687 baris, dengan pola sekitar 20 varian bio per karakter (misalnya "Bikram" 20 kali). Pesan pembuka tidak ada yang identik, tetapi split acak per baris akan membocorkan karakter yang sama ke train dan test. **Split harus dikelompokkan per nama karakter.** Ekstraksi nama memakai regex `You are (.+?)\.`, sehingga nama yang memuat titik bisa terpotong (contoh: `Rocky (K`). Perlu normalisasi nama di DATA-03.
- **LIGHT: overlap persona dan setting antarsplit resmi.** Tidak ada dialog identik lintas split. Namun teks `self_persona` yang identik muncul di train+test (425), di ketiga split (383), di train+valid (160), dan di test+valid (1). Nama setting juga tumpang tindih. Split resmi ini tampaknya berupa *seen test*. Rancangan meminta batas split resmi dipertahankan, jadi kebijakan overlap persona perlu disepakati di DATA-03.
- NPC berisi karakter ber-merek atau ber-hak cipta (misalnya "Bugs Bunny", "Thor"). Catatan ini untuk keputusan pembersihan.

## Verifikasi hipotesis untuk DATA-02

**NPC v2: persona ada di pesan `user` pertama. Terverifikasi.**
- 1.689/1.689 pesan pertama ber-role `user` dan diawali `Enter roleplay mode. You are …`. Tidak ada satu pun role `system`.
- 1.654 pesan pertama identik dengan `System Prompt` di `Generated_info.jsonl`. Sisanya, 35 pesan, hampir identik: nama karakternya sama, dan rasio kemiripan difflib tanpa autojunk minimal 0,966. Kasus terjauh berbeda 107 karakter dalam satu blok. Pesan pertama ini adalah *system prompt* yang disalurkan sebagai `user`.
- Implikasi DATA-02: pindahkan pesan pertama ke `system`. Setelah itu percakapan dimulai dengan `assistant` (sapaan NPC), sehingga perlu ditetapkan apakah perlu ada giliran `user` pembuka sintetis atau sapaan pertama diperlakukan sebagai konteks.

**LIGHT: tidak ada label pembicara. Terverifikasi.** `dialogue` berupa daftar string saja. Yang tersedia hanya `self_name` dan `partner_name`. Panjang dialog selalu genap, sehingga ucapan bergantian dua pembicara.
- **Indeks mulai dari 0** (`dialogue[0]` adalah ucapan pertama dan berposisi genap).
- Heuristik penyebutan nama (pembicara menyebut nama lawan) menunjukkan ucapan **genap** cenderung milik `self_name`. Di train, `partner_name` disebut di ucapan genap 8.023 kali dan di ucapan ganjil 3.632 kali, sedangkan `self_name` disebut di ucapan ganjil 6.685 kali dan di ucapan genap 3.618 kali. Pola yang sama muncul di valid dan test.
- Dugaan pemetaan untuk dialog 12 ucapan:

  | Indeks (mulai 0) | 0 | 1 | 2 | 3 | … | 10 | 11 |
  | --- | --- | --- | --- | --- | --- | --- | --- |
  | Dugaan pembicara | `self_name` | `partner_name` | `self_name` | `partner_name` | … | `self_name` | `partner_name` |

  Dengan dugaan ini, `self_name` berbicara di indeks 0, 2, 4, 6, 8, 10 dan `partner_name` di indeks 1, 3, 5, 7, 9, 11. Jika `self_name` dijadikan NPC target (`assistant`), dialog diawali `assistant` dan diakhiri `user`, sehingga DATA-02 perlu memotong atau menggeser jendela agar target terakhir tetap `assistant`.
- Rasionya sekitar 2:1, bukan mutlak. **Perlu verifikasi manual pada sampel** sebelum DATA-02 menetapkan siapa NPC target, dan sebaiknya dibandingkan dengan format resmi ParlAI `light_dialog`.

**LIGHT: aksi/emote. Ada, inline di teks.** Berikut jumlah ucapan yang cocok dengan pola kandidat di train. Polanya bisa tumpang tindih dan berupa kandidat, bukan klasifikasi pasti.
- `*…*`: 1.629
- `(…)`: 296
- tag sisa ParlAI `_partner_*` / `_self_*`: 32
- `[…]`: 21
- awalan `action:`: 2
- Baris yang memuat kandidat: train 1.101, valid 67, test 199.
- Sebagian `*…*` adalah penekanan kata, bukan aksi. Tag `_partner_act` / `_partner_say` adalah artefak format ParlAI yang bocor dan perlu dibuang atau diubah. Mirror ini tidak memiliki field aksi atau emote terpisah seperti di rilis LIGHT asli.

## Penghambat

**Izin distribusi data LIGHT belum jelas.** Hasil pemeriksaan pada 6 Desember 2026:

- Mirror `dap-exp/light_dialog` tidak mencantumkan lisensi, deskripsi, atau asal-usul. Organisasi `dap-exp` ("dap-experimentos") tidak menunjukkan afiliasi dengan Meta, Facebook, atau ParlAI. **Ini bukan rilis resmi.**
- Sumber resmi (https://parl.ai/projects/light/, repo `facebookresearch/ParlAI` dan `facebookresearch/LIGHT`) hanya memuat lisensi **MIT untuk "Software"**. Tidak ada pernyataan lisensi untuk data dialog, dan tidak ada izin redistribusi eksplisit. Halaman proyek hanya meminta sitasi (Urbanek et al., 2019, arXiv:1903.03094). Kedua repo GitHub sudah diarsipkan.
- Dampak: teks LIGHT tidak boleh di-commit atau dibagikan ulang lewat repo sampai ada keputusan tim. Sementara ini aksesnya hanya melalui unduhan lokal per anggota dari sumber.
- Opsi yang perlu diputuskan tim: (a) beralih ke unduhan resmi ParlAI (`light_dialog` v2.03) dan membandingkan isinya dengan mirror; (b) memakai mirror hanya secara lokal untuk riset tanpa redistribusi, dengan sitasi; atau (c) meminta konfirmasi izin dari pemegang data.
- Catatan NPC v2: lisensinya Apache-2.0, tetapi isinya dihasilkan oleh Gemini 2.0 Flash menurut card. Ketentuan penggunaan keluaran Gemini dicatat sebagai pertimbangan, bukan penghambat.

## Reproduksi

Jalur interpreter venv berbeda per sistem operasi. Jalankan dari root repo.

| Sistem | `PY` |
| --- | --- |
| Windows (PowerShell / Git Bash) | `data/.venv/Scripts/python` |
| macOS / Linux / Google Colab | `data/.venv/bin/python` |

```bash
python -m venv data/.venv          # Colab: sudo apt-get install python3-venv bila venv belum tersedia
PY=data/.venv/bin/python           # Windows: PY=data/.venv/Scripts/python
$PY -m pip install -r data/requirements-audit.txt
$PY -I -m unittest discover -s data/tests -v
$PY -I data/scripts/audit_sources.py   # exit 1 jika checksum tidak cocok
$PY -I data/scripts/check_no_light_text.py data/audit/*.md data/audit/*.json data/scripts/*.py data/tests/*.py   # exit 1 jika ada teks LIGHT
```

Di PowerShell, ganti `$PY` dengan `& "data/.venv/Scripts/python"`.

Sampel: 5 baris per split dengan seed `20261205`, ditulis ke `data/samples/*.jsonl` (lokal saja).
