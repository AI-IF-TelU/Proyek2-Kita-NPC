# DATA-05 · Kartu persona kanonik dan normalisasi v2

Status: **Siap ditinjau**. Pemilik: Dianne (Data Engineer). Dasar: [arahan data v2](../../docs/ARAHAN-DATA-V2.md) bagian 1–2 dan [keputusan RETRAIN-V2](../../docs/RETRAIN-V2.md).

`data-v1.0` dan skrip v1 tidak diubah. Semua skrip v2 berupa berkas baru, dan `verify_data.py` tetap `LULUS` untuk lingkup all.

## Ringkasan

- Seluruh 20.982 baris keluaran DATA-02 dirender ke kartu persona kanonik bahasa Inggris dengan 3 varian, ditambah field `language: "en"` dan penanda `loss` pada setiap giliran `assistant`. Bentuk aksi diseragamkan menjadi `*…*`.
- Keluaran berisi **20.967 baris** (NPC v2 1.689, LIGHT 19.278). Sebanyak 15 baris LIGHT dibuang karena tidak punya satu pun giliran yang layak menjadi target. Tidak satu pun dari baris itu anggota valid atau test `data-v1.0`.
- `validate_v2.py` menerima 20.967 dari 20.967 baris. Dua kali run menghasilkan kelima keluaran yang byte-identik.
- 0 percakapan melebihi 2.048 token (chat template Qwen `cdbee75f…`). Percakapan terpanjang NPC 1.581 token, LIGHT 976.

## Cara menjalankan

```powershell
data/.venv/Scripts/python -I data/scripts/normalize_v2.py
data/.venv/Scripts/python -I data/scripts/validate_v2.py data/processed_v2/npc_v2.jsonl data/processed_v2/light.jsonl
data/.venv/Scripts/python -I -m unittest discover -s data/tests
```

Masukan yang diperlukan:
- `data/processed/{npc_v2,light}.jsonl` dari DATA-02. SHA-nya dicek terhadap `DATA-02-stats.json`.
- `DATA-03-manifest.json`, untuk menjaga anggota valid/test v1.0.
- Data mentah terkunci DATA-01: `Generated_info.jsonl` dan parquet LIGHT, dengan checksum inventaris.
- Tokenizer Qwen di `data/raw/`.

Berkas yang dihasilkan:

| Berkas | Git | SHA-256 |
| --- | --- | --- |
| `data/processed_v2/npc_v2.jsonl` | diabaikan (teks data) | `bc7d9b35903c8e79dbe4e593cceb09884036ce6de9ebcfe105551fdfbd86c08e` |
| `data/processed_v2/light.jsonl` | diabaikan (teks data) | `ce629cd945d3108ab94d890cdac110eeace9e4a1c45e0ca76cb8ae3984fdaf98` |
| [`DATA-05-stats.json`](DATA-05-stats.json) | di-commit (angka saja) | `1d9fd847a2a71c7234233655208172df48b1d4209ef6a6201eb1d8aca5142dc0` |
| [`DATA-05-kartu-contoh.json`](DATA-05-kartu-contoh.json) | di-commit (persona fiktif) | `71bd60eaef2ba29587ed563f29978c0a7f9a0843ea252660b5676939c6b32cb3` |
| `data/samples/DATA-05-rules-sample.md` | diabaikan (teks data) | — |

Penulisan bersifat atomik, memakai `atomic.py` yang sudah ada. Kelima berkas disiapkan sebagai `.tmp`, JSONL dibaca ulang dan divalidasi `validate_v2`, lalu semuanya diganti bersama. Input buruk menghasilkan `GAGAL: …` dengan exit 1 tanpa traceback, dan tidak ada berkas yang berubah. Input buruk mencakup berkas hilang, SHA tidak cocok, JSON rusak, pemetaan info yang tidak 1:1, hash baris mentah LIGHT yang berbeda dari provenance, tokenizer yang tidak tersedia, percakapan lebih dari 2.048 token, dan baris valid/test v1.0 yang kehilangan target.

## Skema v2

Skema v2 sama dengan skema v1 ditambah perubahan berikut. Semuanya dicek `validate_v2.py`.

- **Baris:** field `language`, wajib `"en"`.
- **Provenance:** field v1, ditambah `template_variant` (1–3) dan `card_source` `{file, row_index, content_sha256}`. Untuk NPC, `card_source` menunjuk baris `Generated_info.jsonl`; untuk LIGHT, baris parquet asal.
- **Pesan `assistant`:** wajib punya `loss` bertipe boolean. `loss` pada `system` atau `user` ditolak.
- **Target:** setiap baris wajib punya minimal satu `assistant` dengan `loss: true`.
- **`system`:** harus kartu v2 yang bisa di-parse `card_v2.parse_card`, dan variannya harus sama dengan `template_variant`.
- **Cek v1 yang tetap berlaku:** role dan urutan giliran, pesan kosong, pesan terakhir `assistant`, `example_id` unik lintas berkas, tipe JSON yang salah tidak menyebabkan crash, serta berkas kosong, hilang, atau tidak terbaca menghasilkan exit 1.

`loss` ditulis eksplisit di setiap giliran `assistant`, termasuk yang bernilai `true`, supaya masking di ML-05 tidak bergantung pada nilai default.

## Kartu persona

`card_v2.py` adalah modul murni tanpa dependensi, untuk dipakai juga di runner QA-05 dan simulator DEP-05. Varian 1 sama persis dengan template arahan bagian 1. Varian 2 dan 3 memuat isi yang sama dengan urutan field dan kalimat pengantar berbeda. Varian dipilih dengan `int(sha256(example_id), 16) % 3 + 1`. Field tanpa nilai dihilangkan, dan `parse_card(render_card(f, v)) == (v, f)`.

Contoh varian 1 (persona fiktif dari [`DATA-05-kartu-contoh.json`](DATA-05-kartu-contoh.json), bukan dari dataset maupun `evaluation/cases.jsonl`):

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

Pemetaan sumber mengikuti tabel arahan:

| Field | NPC v2 | LIGHT |
| --- | --- | --- |
| nama, peran | Nama dari `You are …` di system v1. Peran dari kalimat pertama `Character Biography` (Extracted Info) berbentuk `<nama> is a/an/the …`, dipotong sebelum koma atau anak kalimat, 2–12 kata. Jika tidak ada, peran dihilangkan. | `self_name` sebagai nama sekaligus peran. Artikel yang sudah ada dipertahankan; selain itu ditulis `the {self_name}`. Semua `self_name` LIGHT berhuruf kecil. |
| persona | Kalimat `Character Bio`, ditambah `Current mood: {Current Emotion}.` | `self_persona` |
| rules | Kosong (lihat bagian Rules) | Kalimat persona yang lolos aturan di bawah, dipindahkan apa adanya |
| knowledge | Kalimat utuh `Character Biography` yang tidak duplikat. Kalimat pertama hanya dilewati bila isinya dipakai sebagai peran (review PR #17). `Sample Question/response` tidak dipakai. | Kosong |
| world | `Location Description` | `setting.name` + `setting.description` |
| partner | `the traveler` | `partner_name` |

Boilerplate `Enter roleplay mode` dan `Roleplaying Instructions` hilang dengan sendirinya, karena kartu dibangun dari field `Generated_info`, bukan dari teks prompt v1.

**Pemetaan NPC ke `Generated_info`:** 1.655 cocok persis setelah spasi dinormalisasi dan 34 cocok dekat (rasio difflib minimum 0,966, dengan kandidat bernama sama). Hasilnya 1:1. DATA-01 mencatat 1.654 cocok persis dan 35 cocok dekat. Selisih satu baris kemungkinan berasal dari normalisasi spasi di v2, karena DATA-01 hanya memakai `strip`; hal ini belum diverifikasi per baris. Baris cocok dekat diberi transform `info_near_match`.

**Peringkasan ekstraktif:** jika kartu lebih dari 180 kata di salah satu dari ketiga varian, kalimat terakhir dari field terpanjang (world, knowledge, atau persona) dibuang sampai kartu muat di **ketiga** varian. Ringkasan dilakukan sekali, lalu fields yang sama dirender dengan varian terpilih, sehingga isi kartu tidak bergantung pada varian (review PR #17). Persona dan world disisakan minimal satu kalimat. Tidak ada kalimat yang dikarang atau diubah. Cek pada keluaran: setiap kartu ≤ 180 kata di ketiga varian, kecuali satu kartu NPC (lihat Statistik).

### Rules

**NPC v2: rules dikosongkan** (keputusan Dianne setelah cek sampel). Semua kalimat bio NPC yang lolos aturan di bawah ternyata deskripsi panjang berpola "Though/While/Despite …", bukan aturan eksplisit. Sesuai arahan ("kosongkan bila tidak ada"), kalimat itu tetap di persona. Rules hanya diambil dari persona LIGHT.

Rules LIGHT hanya diambil dari kebiasaan atau larangan yang jelas dan berlaku sekarang. Syaratnya, subjek tepat sebelum `always`/`never`/`refuse(s) to` adalah karakter itu sendiri (`I`, `he`, `she`, atau bagian namanya), boleh diselingi `will`/`would`/`shall`, lalu diikuti kata kerja bentuk sekarang. Kasus ragu tetap di persona:
- subjek lain, misalnya "her courage never fades";
- kata sifat atau partisip, misalnya "always ready", "never resting";
- bentuk lampau atau perfek, misalnya "has always been", "never knew";
- kemampuan atau keadaan, misalnya "can never swim", "will never know";
- klaim hasil, bukan perilaku, misalnya "always win at cards" (ditambahkan setelah cek Dianne).

**Riwayat cek.** Versi pertama aturan ini memakai kata kunci saja dan menangkap 404 kalimat NPC yang sebagian besar deskriptif, sehingga aturannya diperketat dua kali. Cek Dianne atas sampel pertama (8 NPC, 7 LIGHT) menghasilkan:
- NPC: 0 dari 8 merupakan aturan eksplisit, sehingga rules NPC dikosongkan;
- LIGHT: 6 dari 7 tepat; `light:test:01106` adalah klaim hasil, sehingga sekarang dikecualikan.

**Hasil saat ini:**
- **NPC v2:** 0 baris punya rules.
- **LIGHT:** 266 baris punya rules (266 butir). Sebelum pengecualian klaim hasil, jumlahnya 286. Persona LIGHT berulang di banyak baris, sehingga kalimat uniknya jauh lebih sedikit.
- **Sampel cek manual kedua:** 15 set rules unik LIGHT (seed `20261211`) ada di `data/samples/DATA-05-rules-sample.md` (diabaikan Git, karena berisi teks dataset). ID-nya: `light:test:00104`, `00118`, `00130`, `00145`, `00167`, `00405`, `00602`, `00831`, `01024`, `01072`, `light:train:00082`, `00231`, `00239`, `02396`, `03877`.
  - Enam ID (`00145`, `00405`, `00602`, `01072` di test, `00082` dan `03877` di train) sudah dinyatakan tepat oleh Dianne pada cek pertama.
  - Cek awal AI untuk sisanya: berupa kebiasaan, kecuali `light:test:01024`, yang lebih mirip klaim ketahanan diri daripada perilaku. **Keputusan Dianne: dibiarkan sebagai rules; rules dinyatakan oke.**

## Giliran, aksi, dan `loss`

**Aksi.** Bentuk `**…**`, `[…]`, `_…_`, `*[…]*`, dan `*(…)*` diubah menjadi `*…*`. Bentuk `(…)` hanya diubah bila berdiri sendiri, yaitu di awal atau akhir giliran atau di antara kalimat. Kurung di tengah kalimat dianggap bagian ucapan. Selain penandanya, isi ucapan tidak diubah.

| Pesan yang diubah | NPC v2 | LIGHT |
| --- | ---: | ---: |
| `[…]` | 8 | 49 |
| `(…)` | 73 | 174 |
| `*[…]*` / `*(…)*` | 22 | 0 |
| `**…**` | 0 | 27 |

**Placeholder generator NPC v2.** Cek manual 10 contoh konversi pertama menemukan bahwa bracket di NPC v2 hampir seluruhnya bukan aksi, melainkan placeholder atau meta-instruksi generator: `[player name]` 167 kali, ditambah bentuk seperti `[NPC responds …]` dan `[insert … here]`. Versi awal mengubahnya menjadi `*player name*`, dan aksi `*[…]*` menjadi `**…**`. Keduanya sudah diperbaiki dan dijaga tes regresi:
- bracket yang memuat `player`, `npc`, `insert`, atau `name` dibiarkan;
- giliran `assistant` yang memuatnya diberi `loss: false` dengan alasan `placeholder`, karena model tidak boleh belajar menulis placeholder apa adanya.

Cek ulang 10 contoh acak (seed `20261211`) setelah perbaikan menunjukkan 10 dari 10 konversi benar.

**`loss: false` per alasan:**

| Alasan | NPC v2 | LIGHT |
| --- | ---: | ---: |
| `greeting`: giliran `assistant` pertama sebelum pesan pemain | 1.689 | — |
| `placeholder` | 126 | 0 |
| `action_nonconforming`: lebih dari 1 aksi atau aksi lebih dari 15 kata. Teksnya dibiarkan sebagai konteks. | 335 | 145 |

## Statistik

Rincian lengkap ada di [`DATA-05-stats.json`](DATA-05-stats.json).

| | NPC v2 | LIGHT |
| --- | ---: | ---: |
| Baris masuk → keluar | 1.689 → 1.689 | 19.293 → 19.278 |
| Varian 1 / 2 / 3 | 571 / 583 / 535 | 6.278 / 6.519 / 6.481 |
| Kata kartu, varian terpilih (p10 / median / p90) | 153 / 165 / 176 | 91 / 115 / 154 |
| Kartu < 60 / > 180 kata | 0 / 1 | 0 / 0 |
| Baris diringkas | 1.687 | 441 |
| Peran ditemukan | 1.461 | — |
| Baris dengan knowledge | 1.371 | 0 |
| `Current mood` tersisa setelah peringkasan | 21 dari 1.689 | — |
| Giliran `assistant` / `loss: true` | 13.504 / 11.354 | 110.460 / 110.315 |
| Kata per giliran target `loss: true` (p10 / median / p90) | 40 / 57 / 79 | 5 / 13 / 28 |
| Token percakapan (median / maks) | 1.064 / 1.581 | 401 / 976 |

Ada satu kartu NPC dengan 185 kata. Kartu ini tidak bisa diringkas lebih jauh tanpa mengosongkan persona atau world, sehingga dicatat saja. `Current mood` adalah kalimat terakhir persona, jadi paling sering terbuang saat peringkasan.

**Baris yang dibuang (`no_loss_target`, 15 baris LIGHT).** Semua giliran `assistant` di baris-baris ini adalah aksi beruntun atau narasi panjang. Daftarnya:
- `light:train:09146`, `09679`, `09776`, `11109`, `11273`, `11389`, `11476`, `11753`, `12811`, `14719`, `15927`, `15941`, `16008`;
- `light:valid:00022`, `00469`.

Tidak ada yang termasuk anggota valid atau test `data-v1.0`; skrip akan gagal bila itu terjadi. `light:train:11753` dan `14719` adalah anggota train v1.0. Ini sesuai arahan bagian 4: train boleh berkurang karena seleksi.

## Handoff

- **Yasser (QA-05):** kartu final ada di [`DATA-05-kartu-contoh.json`](DATA-05-kartu-contoh.json), berisi field, 3 rendering, aturan varian, dan skema baris. Mohon konfirmasi bentuk kartu di progres Yasser; ini syarat selesai DATA-05.
  - **Render:** kasus EN dirender dengan varian 1 lewat `card_v2.render_card(fields, 1)`, dengan `who = card_v2.who(name, role)`.
  - **Validasi kasus inferensi QA:** gunakan `card_v2.parse_card(system)`. Hasilnya harus `(1, fields)`, yaitu kartu sah **dan** varian 1. Hasil `None` berarti kartu tidak sah.
  - **Jangan jalankan `validate_v2.py` pada baris QA mentah** (hanya `system` + `user`). Validator itu untuk baris latih/test berskema v2 lengkap (`language`, `loss`, provenance, dan giliran `assistant` terakhir), sehingga baris QA pasti ditolak.
- **DATA-06:**
  - Penanda `loss` LIGHT (≤ 5 kata, duplikat, sapaan generik) belum diterapkan di DATA-05, sehingga median kata target LIGHT masih 13.
  - Jika giliran pertama LIGHT, yang selalu muncul tanpa pesan pemain, juga diberi `loss: false`, baris LIGHT yang hanya berisi sapaan pembuka (81 / 5 / 3 baris `opening_only` di train/valid/test v1.0) tidak punya target. Validator akan menolak baris seperti itu, jadi DATA-06 harus membuangnya dari train dan menangani anggota valid/test-nya tanpa mengubah keanggotaan.
- **DATA-09:** test LIGHT dan NPC dirender ulang dengan **varian 1 tetap**, bukan varian hash, agar NLL antarmodel sebanding. Contoh kartu dan validator v2 masuk paket untuk DEP-05 (Debby).
- **Darel (ML-05):** setiap giliran `assistant` membawa `loss` eksplisit. Giliran `loss: false` tetap ada sebagai konteks dan harus di-mask.

## Tes

- `unittest`: 193 tes OK (150 tes v1 lama dan 43 tes v2 baru). Semua fixture sintetis.
  - Regresi review Darel di PR #17 (`ReviewPr17`): kalimat pertama biografi tanpa peran tetap masuk Knowledge, dan isi kartu sama di ketiga varian (lewat `build()`, ketiga varian ≤ 180 kata). Keduanya gagal pada kode `c331b50` (`AssertionError`) dan lulus setelah perbaikan.
  - `test_card_v2.py`: round-trip 3 varian; varian 1 sama dengan template arahan; field kosong dihilangkan; kartu tidak sah ditolak; rumus varian; kartu contoh valid, berada di rentang 60–180 kata, dan namanya tidak muncul di `evaluation/cases.jsonl`.
  - `test_validate_v2.py`: setiap aturan tolak di atas, tipe yang salah tanpa crash, `example_id` duplikat, dan CLI exit 1 untuk berkas kosong, rusak, non-UTF-8, atau hilang.
  - `test_normalize_v2.py`: bentuk aksi, ucapan yang tidak berubah, placeholder, `loss` per alasan, rules positif dan ragu, peringkasan ekstraktif, pemetaan info persis/dekat/gagal, dan run ganda byte-identik. Juga diuji bahwa input buruk menghasilkan exit 1 tanpa traceback, tanpa berkas yang berubah, dan tanpa sisa `.tmp`/`.bak`. Kasus input buruk mencakup kegagalan di sumber kedua, baris tanpa target yang dibuang, dan baris terlindungi yang membuat proses gagal.
- Selama pengerjaan, tes menemukan satu bug: rasio cocok dekat dibulatkan ke 3 desimal sehingga bisa menjadi `1.0`, dan transform `info_near_match` hilang. Bug ini sudah diperbaiki.
- `check_no_light_text.py`: semua berkas yang di-commit bersih.
- Pemindaian shingle 6 kata ad-hoc terhadap teks NPC v2: bersih, kecuali awalan format `"content": "Enter roleplay mode. You are`, yang sudah ada di kode v1 (`PERSONA_PREFIX`).
