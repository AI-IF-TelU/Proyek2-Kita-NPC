# DATA-05 · Kartu persona kanonik dan normalisasi v2

Status: **Revisi Darel (DATA-05) siap ditinjau**. Pemilik: Dianne (Data Engineer). Dasar: [arahan data v2](../../docs/ARAHAN-DATA-V2.md) bagian 1–2 dan [keputusan RETRAIN-V2](../../docs/RETRAIN-V2.md).

`data-v1.0` dan skrip v1 tidak diubah. Semua skrip v2 berupa berkas baru, dan `verify_data.py` tetap `LULUS` untuk lingkup all.

## Ringkasan

- Seluruh 20.982 baris keluaran DATA-02 dirender ke kartu persona kanonik bahasa Inggris dengan 3 varian, ditambah field `language: "en"` dan penanda `loss` pada setiap giliran `assistant`. Bentuk aksi diseragamkan menjadi `*…*`.
- Keluaran berisi **20.928 baris** (NPC v2 1.659, LIGHT 19.269) setelah revisi Darel (lihat [Revisi DATA-05](#revisi-data-05--review-darel)). Sebanyak 30 baris NPC dan 24 baris LIGHT dibuang karena tidak menyisakan target setelah dipotong di giliran `action_review`. Tidak satu pun anggota valid atau test `data-v1.0`.
- `validate_v2.py` menerima 20.928 dari 20.928 baris. Dua kali run menghasilkan keenam keluaran yang byte-identik.
- 0 percakapan melebihi 2.048 token (chat template Qwen `cdbee75f…`). Percakapan terpanjang NPC 1.602 token, LIGHT 976.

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
| `data/processed_v2/npc_v2.jsonl` | diabaikan (teks data) | `fa99c26b7ead6507f2bb910009ee664792223d55870275abb94ababc5a55fc01` |
| `data/processed_v2/light.jsonl` | diabaikan (teks data) | `f1e6649e9aab4156cca37fc5d3e59edb503a794294ab2e5dc68428c00b794127` |
| [`DATA-05-stats.json`](DATA-05-stats.json) | di-commit (angka saja) | `8857eeabd5d58598e20c643bdf0814ce7f404c55673983c8f4f3b19d82399917` |
| [`DATA-05-kartu-contoh.json`](DATA-05-kartu-contoh.json) | di-commit (persona fiktif) | `ceeb7fb737c7069cdca54f3ccaea68ebbbc109b621109492ad90ff3d16bc5ea8` |
| `data/samples/DATA-05-rules-sample.md` | diabaikan (teks data) | — |
| `data/samples/DATA-05-paren-sample.md` | diabaikan (teks data) | — |

Penulisan bersifat atomik, memakai `atomic.py` yang sudah ada. Keenam berkas disiapkan sebagai `.tmp`, JSONL dibaca ulang dan divalidasi `validate_v2`, lalu semuanya diganti bersama. Input buruk menghasilkan `GAGAL: …` dengan exit 1 tanpa traceback, dan tidak ada berkas yang berubah. Input buruk mencakup berkas hilang, SHA tidak cocok, JSON rusak, pemetaan info yang tidak 1:1, hash baris mentah LIGHT yang berbeda dari provenance, tokenizer yang tidak tersedia, percakapan lebih dari 2.048 token, dan baris valid/test v1.0 yang kehilangan target.

## Skema v2

Skema v2 sama dengan skema v1 ditambah perubahan berikut. Semuanya dicek `validate_v2.py`.

- **Baris:** field `language`, wajib `"en"`.
- **Provenance:** field v1, ditambah `template_variant` (1–3) dan `card_source` `{file, row_index, content_sha256}`. Untuk NPC, `card_source` menunjuk baris `Generated_info.jsonl`; untuk LIGHT, baris parquet asal.
- **Pesan `assistant`:** `loss` opsional dan bertipe boolean bila ada; **tanpa `loss` = `true`** (kontrak v2, revisi Darel). `loss` pada `system` atau `user` ditolak.
- **Target:** setiap baris wajib punya minimal satu target efektif, `validate_v2.is_target(m)` = `assistant` dengan `loss` tidak ada atau `true`. Fungsi yang sama dipakai untuk statistik target DATA-05/06/08 dan untuk handoff ML.
- **Sapaan pembuka:** giliran `assistant` sebelum pesan `user` pertama wajib ditulis `loss: false` eksplisit (`greeting_not_loss_false`). Berlaku untuk NPC v2 selalu, dan untuk LIGHT hanya pada keluaran DATA-06 (`validate_v2.py --light-d06`), kecuali baris `loss_kept_heldout`. `light.jsonl` DATA-05 sengaja tidak memberi penanda sapaan LIGHT (19.256 giliran pembuka masih `true`; penanda dipasang DATA-06).
- **Tipe metadata:** `template_variant` harus bilangan bulat 1–3 (`2.0` dan boolean ditolak); `generation.prompt_sha256` harus 64 karakter heksadesimal huruf kecil.
- **`system`:** harus kartu v2 yang bisa di-parse `card_v2.parse_card`, dan variannya harus sama dengan `template_variant`.
- **Cek v1 yang tetap berlaku:** role dan urutan giliran, pesan kosong, pesan terakhir `assistant`, `example_id` unik lintas berkas, tipe JSON yang salah tidak menyebabkan crash, serta berkas kosong, hilang, atau tidak terbaca menghasilkan exit 1.

Keluaran DATA-05/06/08 tetap menulis `loss` eksplisit di setiap giliran `assistant`, termasuk yang bernilai `true`. Pembaca (validator, statistik, dan masking ML-05) tetap harus memperlakukan `loss` yang tidak ada sebagai `true`.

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
| rules | Kalimat `Character Bio` yang lolos aturan di bawah **dan** diawali subjeknya (lihat bagian Rules) | Kalimat persona yang lolos aturan di bawah, dipindahkan apa adanya |
| knowledge | Kalimat utuh `Character Biography` yang tidak duplikat. Kalimat pertama hanya dilewati bila peran mencakup seluruh isinya. Bila peran dipotong sebelum koma atau anak kalimat, kalimat pertama masuk Knowledge utuh supaya fakta sesudahnya tidak hilang (review PR #17). `Sample Question/response` tidak dipakai. | Kosong |
| world | `Location Description` | `setting.name` + `setting.description` |
| partner | `the traveler` | `partner_name` |

Boilerplate `Enter roleplay mode` dan `Roleplaying Instructions` hilang dengan sendirinya, karena kartu dibangun dari field `Generated_info`, bukan dari teks prompt v1.

**Pemetaan NPC ke `Generated_info`:** 1.655 cocok persis setelah spasi dinormalisasi dan 34 cocok dekat (rasio difflib minimum 0,966, dengan kandidat bernama sama). Hasilnya 1:1. DATA-01 mencatat 1.654 cocok persis dan 35 cocok dekat. Selisih satu baris kemungkinan berasal dari normalisasi spasi di v2, karena DATA-01 hanya memakai `strip`; hal ini belum diverifikasi per baris. Baris cocok dekat diberi transform `info_near_match`.

**Peringkasan ekstraktif:** jika kartu lebih dari 180 kata di salah satu dari ketiga varian, kalimat terakhir dari field terpanjang (world, knowledge, atau persona) dibuang sampai kartu muat di **ketiga** varian. Ringkasan dilakukan sekali, lalu fields yang sama dirender dengan varian terpilih, sehingga isi kartu tidak bergantung pada varian (review PR #17). Persona dan world disisakan minimal satu kalimat. Tidak ada kalimat yang dikarang atau diubah. Cek pada keluaran: setiap kartu ≤ 180 kata di ketiga varian, kecuali satu kartu NPC (lihat Statistik).

### Rules

**NPC v2: aturan yang sama dengan LIGHT, ditambah syarat subjek di awal kalimat** (revisi Darel). Dulu rules NPC dikosongkan secara hard-code. Kini kalimat `Character Bio` menjadi rules hanya bila berupa kebiasaan atau larangan eksplisit yang bisa ditelusuri ke sumber, dengan subjek (nama NPC atau `he`/`she`) sebagai kata pertama, misalnya "Tovin never skips the evening bell." Kalimat yang dibuka anak kalimat atau keterangan (`Though`/`While`/`Despite`/`With`/`As`/…) tidak dihitung. Kalimat yang hanya menggambarkan kepribadian atau masa lalu tetap di persona.

**Audit semua bio unik NPC** (1.723 bio unik di `Generated_info.jsonl`, 1.687 di antaranya dipakai keluaran): **0 aturan eksplisit**, sehingga rules NPC tetap kosong pada data ini. Ada 105 kalimat yang memuat kata pemicu (`always` 70, `never` 20, `must` 3, `sworn` 3, `habit` 2, `forbidden` 2, `rule` 2, `vows`/`insists`/`oath` masing-masing 1), dan semuanya deskripsi kepribadian atau masa lalu. Dua kasus batas (kode moral "never preying on …" dan "always careful to use her abilities …") berupa anak kalimat di dalam deskripsi, sehingga tidak bisa diambil tanpa ditulis ulang. Tanpa syarat subjek di awal kalimat, 4 kalimat deskriptif sempat lolos (`npc_v2:00621`, `00642`, `00816`, `00872`, pola "…, yet she would never admit …"); syarat itu ditambahkan setelah cek Dianne. Kedua kondisi dijaga tes (`RulesReviewDarel`).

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
- **NPC v2:** 0 baris punya rules (audit di atas).
- **LIGHT:** 266 baris punya rules (266 butir). Sebelum pengecualian klaim hasil, jumlahnya 286. Persona LIGHT berulang di banyak baris, sehingga kalimat uniknya jauh lebih sedikit.
- **Sampel cek manual kedua:** 15 set rules unik LIGHT (seed `20261211`) ada di `data/samples/DATA-05-rules-sample.md` (diabaikan Git, karena berisi teks dataset). ID-nya: `light:test:00104`, `00118`, `00130`, `00145`, `00167`, `00405`, `00602`, `00831`, `01024`, `01072`, `light:train:00082`, `00231`, `00239`, `02396`, `03877`.
  - Enam ID (`00145`, `00405`, `00602`, `01072` di test, `00082` dan `03877` di train) sudah dinyatakan tepat oleh Dianne pada cek pertama.
  - Cek awal AI untuk sisanya: berupa kebiasaan, kecuali `light:test:01024`, yang lebih mirip klaim ketahanan diri daripada perilaku. **Keputusan Dianne: dibiarkan sebagai rules; rules dinyatakan oke.**

## Giliran, aksi, dan `loss`

**Aksi.** Bentuk `**…**`, `[…]`, `_…_`, `*[…]*`, dan `*(…)*` diubah menjadi `*…*`. Selain penandanya, isi ucapan tidak diubah. Bentuk `(…)` hanya diubah bila memenuhi dua syarat:
- berdiri sendiri, yaitu di awal atau akhir giliran atau di antara kalimat (kurung di tengah kalimat dianggap bagian ucapan);
- isinya aksi atau narasi, bukan ucapan (`paren_is_action`, review kedua PR #17).

| Pesan yang diubah | NPC v2 | LIGHT |
| --- | ---: | ---: |
| `[…]` | 8 | 49 |
| `(…)` | 67 (sebelumnya 73) | 138 (sebelumnya 174) |
| `*[…]*` / `*(…)*` | 22 | 0 |
| `**…**` | 0 | 27 |

**Placeholder generator NPC v2.** Cek manual 10 contoh konversi pertama menemukan bahwa bracket di NPC v2 hampir seluruhnya bukan aksi, melainkan placeholder atau meta-instruksi generator: `[player name]` 167 kali, ditambah bentuk seperti `[NPC responds …]` dan `[insert … here]`. Versi awal mengubahnya menjadi `*player name*`, dan aksi `*[…]*` menjadi `**…**`. Keduanya sudah diperbaiki dan dijaga tes regresi:
- bracket yang memuat `player`, `npc`, `insert`, atau `name` dibiarkan;
- giliran `assistant` yang memuatnya diberi `loss: false` dengan alasan `placeholder`, karena model tidak boleh belajar menulis placeholder apa adanya.

Cek ulang 10 contoh acak (seed `20261211`) setelah perbaikan menunjukkan 10 dari 10 konversi benar.

**Kurung: ucapan atau aksi** (review kedua PR #17). Versi sebelumnya mengubah semua kurung berdiri sendiri menjadi aksi, termasuk ucapan seperti "Run home now. (If you can.)". Usulan review, yaitu "aksi bila tidak diakhiri `.!?`", tidak dipakai apa adanya: sebagian besar kurung NPC yang diakhiri titik justru narasi orang ketiga berbentuk kalimat utuh, misalnya pola "(He taps the lantern twice.)". Aturan yang dipakai:
- **Ucapan (tidak diubah):** memuat kata ganti orang pertama (`I`, `me`, `my`, `we`, `us`, `our`, …) atau diakhiri `?`.
- **Aksi:** diawali huruf kecil (`sighs`); atau kata pertama berupa subjek orang ketiga atau artikel (`He`, `She`, `They`, `The`, `A`, …), posesif `X's`, atau gerund `-ing`; atau nama (≤ 2 kata kapital), adverbia `-ly` opsional, lalu kata kerja orang ketiga (`Zed quickly bows`). Satu kata kapital berakhiran `-s` (`Nods`) juga aksi.
- **Sisanya** dianggap ucapan dan tidak diubah.

| Kurung berdiri sendiri (kemunculan) | NPC v2 | LIGHT |
| --- | ---: | ---: |
| Diubah menjadi `*…*` | 70 | 138 |
| Tetap (ucapan) | 6 | 42 |

**Sampel cek** (seed `20261211`, `data/samples/DATA-05-paren-sample.md`, diabaikan Git): 10 dari 48 kurung yang tetap dan 10 dari 208 kurung yang diubah. ID-nya tercatat di `paren_sample` pada `DATA-05-stats.json`.
- **Cek awal AI:** tetap 10/10 berupa ucapan pemain atau komentar di luar karakter. Diubah 10/10 berupa aksi atau narasi; satu kasus batas berupa deskripsi bunyi ("sounds like …"), tetapi tetap narasi.
- **Cek Dianne: selesai, 19 dari 20 tepat.** `light:train:09679` di kelompok tetap sebenarnya deskripsi suara, bukan ucapan. Kasus ini dibiarkan karena hanya satu.
- **Keterbatasan yang diketahui:** narasi orang pertama di dalam kurung tetap dianggap ucapan. Fragmen huruf kecil yang sebenarnya ucapan (misalnya "of course") tetap dianggap aksi. Beberapa kurung ucapan LIGHT berisi komentar penulis dataset di luar karakter (misalnya menyebut "Action option"). Komentar seperti ini tetap dianggap ucapan; jumlahnya kecil dan tidak diberi aturan khusus.
- **Dampak:** `light:train:09679` tidak lagi dibuang, karena kurung ucapannya tidak lagi dihitung sebagai aksi sehingga gilirannya kembali layak target.

**`loss: false` per alasan:**

| Alasan | NPC v2 | LIGHT |
| --- | ---: | ---: |
| `greeting`: giliran `assistant` pertama sebelum pesan pemain | 1.659 | — |
| `placeholder` | 119 | 0 |
| `action_nonconforming`: hanya di baris anggota valid/test v1.0 yang dipertahankan untuk ditinjau (lihat Batas aksi). | 57 | 4 |

### Batas aksi (revisi Darel)

Batas berlaku untuk giliran **user dan assistant**: paling banyak satu `*aksi*` per giliran dan paling banyak 15 kata per aksi, tanpa mengubah ucapan. `loss: false` saja tidak cukup, karena aksinya tetap ada sebagai konteks. Urutan penanganan (keputusan Dianne):

1. **Penekanan bukan aksi.** Satu kata berbintang di tengah kalimat (`*do*`, `*I*`, `*you*`) dilepas bintangnya di **semua** giliran (transform `emphasis_unstarred`). Kata kerja orang ketiga (`*sighs*`) tetap aksi. Keterbatasan: bunyi seperti `*hic*` (12), `*ahem*` (7), dan `*oof*` (4) di tengah kalimat ikut dilepas.
2. **Aksi berdampingan** (hanya spasi di antaranya) dengan total ≤ 15 kata digabung menjadi satu aksi, misalnya `*woof* *wags tail*` → `*woof, wags tail*` (`actions_merged`).
3. **Sisanya ditandai `action_review`:** aksi > 15 kata, aksi berdampingan > 15 kata, atau aksi yang dipisah ucapan. Giliran seperti ini tidak bisa dipendekkan tanpa mengubah makna.
   - Dialog biasa **dipotong tepat sebelum giliran pertama yang ditandai** (`cut_action_review`); konteks sebelumnya utuh. Bila tidak tersisa target, baris dibuang.
   - Anggota valid/test `data-v1.0` dipertahankan utuh (keanggotaan tidak boleh berubah). Giliran assistant yang melanggar memakai `loss: false`; ID-nya dicatat di `action_review.protected_kept_for_review_ids` untuk ditinjau Dianne.

| `action_review` | NPC v2 | LIGHT |
| --- | ---: | ---: |
| Pesan dengan penekanan dilepas | 923 | 180 |
| Pesan dengan aksi digabung | 2 | 83 |
| Giliran ditandai (user / assistant) | 16 / 216 | 122 / 152 |
| Baris dipotong (tetap ada) | 82 | 96 |
| Baris dibuang karena tanpa target setelah dipotong | 30 | 24 |
| Anggota valid/test v1.0 dipertahankan untuk ditinjau | 41 | 5 |

Perkiraan saat rencana (sebelum penanganan): 732 giliran melanggar (NPC 414, LIGHT 318), yaitu penekanan 209, aksi berdampingan ≤ 15 kata 92, dan sisanya 431 (`action_review`). Sampel 25 kata yang dilepas bintangnya (seed 7) semuanya penekanan.

## Statistik

Rincian lengkap ada di [`DATA-05-stats.json`](DATA-05-stats.json).

| | NPC v2 | LIGHT |
| --- | ---: | ---: |
| Baris masuk → keluar | 1.689 → 1.659 | 19.293 → 19.269 |
| Varian 1 / 2 / 3 | 560 / 575 / 524 | 6.277 / 6.514 / 6.478 |
| Kata kartu, varian terpilih (p10 / median / p90) | 153 / 166 / 177 | 91 / 115 / 154 |
| Kartu < 60 / > 180 kata | 0 / 1 | 0 / 0 |
| Baris diringkas | 1.657 | 441 |
| Peran ditemukan | 1.461 | — |
| Baris dengan knowledge | 1.449 | 0 |
| `Current mood` tersisa setelah peringkasan | 15 dari 1.689 (sebelumnya 21) | — |
| Giliran `assistant` / `loss: true` | 12.977 / 11.142 | 110.086 / 110.082 |
| Kata per giliran target `loss: true` (p10 / median / p90) | 40 / 57 / 79 | 5 / 13 / 28 |
| Token percakapan (median / maks) | 1.050 / 1.602 | 400 / 976 |

Ada satu kartu NPC dengan 185 kata. Kartu ini tidak bisa diringkas lebih jauh tanpa mengosongkan persona atau world, sehingga dicatat saja. `Current mood` adalah kalimat terakhir persona, jadi paling sering terbuang saat peringkasan. Kalimat pertama biografi yang kini masuk Knowledge (review kedua PR #17) menambah 105 baris berknowledge, dan kartu yang lebih panjang membuat 6 `Current mood` lagi terbuang.

**Baris yang dibuang.** Sebelum revisi, 14 baris LIGHT dibuang (`no_loss_target`). Sesudah revisi, baris itu dan baris lain yang tidak menyisakan target setelah dipotong tercatat di `action_review.rows_dropped_after_cut_ids` (NPC 30, LIGHT 24; `light:train:09146` kini lolos karena aksinya berdampingan dan digabung). Tidak ada yang termasuk anggota valid atau test `data-v1.0`; skrip akan gagal bila itu terjadi. Anggota train v1.0 boleh berkurang sesuai arahan bagian 4, dan DATA-06 mencatatnya.

## Handoff

- **Yasser (QA-05):** kartu final ada di [`DATA-05-kartu-contoh.json`](DATA-05-kartu-contoh.json), berisi field, 3 rendering, aturan varian, dan skema baris. Mohon konfirmasi bentuk kartu di progres Yasser; ini syarat selesai DATA-05.
  - **Render:** kasus EN dirender dengan varian 1 lewat `card_v2.render_card(fields, 1)`, dengan `who = card_v2.who(name, role)`.
  - **Validasi kasus inferensi QA:** gunakan `card_v2.parse_card(system)`. Hasilnya harus `(1, fields)`, yaitu kartu sah **dan** varian 1. Hasil `None` berarti kartu tidak sah.
  - **Jangan jalankan `validate_v2.py` pada baris QA mentah** (hanya `system` + `user`). Validator itu untuk baris latih/test berskema v2 lengkap (`language`, `loss`, provenance, dan giliran `assistant` terakhir), sehingga baris QA pasti ditolak.
- **DATA-06:**
  - Penanda `loss` LIGHT (≤ 5 kata, duplikat, sapaan generik) belum diterapkan di DATA-05, sehingga median kata target LIGHT masih 13.
  - Jika giliran pertama LIGHT, yang selalu muncul tanpa pesan pemain, juga diberi `loss: false`, baris LIGHT yang hanya berisi sapaan pembuka (81 / 5 / 3 baris `opening_only` di train/valid/test v1.0) tidak punya target. Validator akan menolak baris seperti itu, jadi DATA-06 harus membuangnya dari train dan menangani anggota valid/test-nya tanpa mengubah keanggotaan.
- **DATA-09:** test LIGHT dan NPC dirender ulang dengan **varian 1 tetap**, bukan varian hash, agar NLL antarmodel sebanding. Contoh kartu dan validator v2 masuk paket untuk DEP-05 (Debby).
- **Darel (ML-05):** setiap giliran `assistant` di keluaran data membawa `loss` eksplisit, tetapi kontraknya **tanpa `loss` = `true`**. Masking harus memakai aturan yang sama dengan `validate_v2.is_target`: giliran `loss: false` tetap ada sebagai konteks dan di-mask, sedangkan `assistant` tanpa `loss` ikut loss. Dialog berisi giliran `action_review` sudah dipotong di data; anggota valid/test v1.0 yang dipertahankan memakai `loss: false` di giliran assistant yang melanggar.

## Tes

- `unittest`: 196 tes OK (150 tes v1 lama dan 46 tes v2 baru). Semua fixture sintetis.
  - Regresi review Darel di PR #17 (`ReviewPr17`): kalimat pertama biografi tanpa peran tetap masuk Knowledge, dan isi kartu sama di ketiga varian (lewat `build()`, ketiga varian ≤ 180 kata). Keduanya gagal pada kode `c331b50` (`AssertionError`) dan lulus setelah perbaikan.
  - Regresi review kedua (`ReviewPr17Kedua`): kalimat pertama dengan peran terpotong ("… of Fenhollow, who feeds the river geese.") masuk Knowledge utuh, sementara kalimat peran yang utuh tetap dilewati; kurung ucapan (orang pertama, `?`, kalimat tanpa subjek orang ketiga) tidak diubah. Kedua tes itu gagal pada kode `42c75bd` (`AssertionError`) dan lulus setelah perbaikan. Tes ketiga menjaga agar narasi dalam kurung (subjek orang ketiga, nama + kata kerja, gerund, huruf kecil) tetap diubah menjadi aksi.
  - `test_card_v2.py`: round-trip 3 varian; varian 1 sama dengan template arahan; field kosong dihilangkan; kartu tidak sah ditolak; rumus varian; kartu contoh valid, berada di rentang 60–180 kata, dan namanya tidak muncul di `evaluation/cases.jsonl`.
  - `test_validate_v2.py`: setiap aturan tolak di atas, tipe yang salah tanpa crash, `example_id` duplikat, dan CLI exit 1 untuk berkas kosong, rusak, non-UTF-8, atau hilang.
  - `test_normalize_v2.py`: bentuk aksi, ucapan yang tidak berubah, placeholder, `loss` per alasan, rules positif dan ragu, peringkasan ekstraktif, pemetaan info persis/dekat/gagal, dan run ganda byte-identik. Juga diuji bahwa input buruk menghasilkan exit 1 tanpa traceback, tanpa berkas yang berubah, dan tanpa sisa `.tmp`/`.bak`. Kasus input buruk mencakup kegagalan di sumber kedua, baris tanpa target yang dibuang, dan baris terlindungi yang membuat proses gagal.
- Selama pengerjaan, tes menemukan satu bug: rasio cocok dekat dibulatkan ke 3 desimal sehingga bisa menjadi `1.0`, dan transform `info_near_match` hilang. Bug ini sudah diperbaiki.
- `check_no_light_text.py`: semua berkas yang di-commit bersih.
- Pemindaian shingle 6 kata ad-hoc terhadap teks NPC v2: bersih, kecuali awalan format `"content": "Enter roleplay mode. You are`, yang sudah ada di kode v1 (`PERSONA_PREFIX`).

## Revisi DATA-05 · review Darel

| Temuan | Perbaikan | Tes regresi |
| --- | --- | --- |
| Aturan `loss` belum sama dengan kontrak v2 (validator mewajibkan `loss`). | Tanpa `loss` = `true`; `loss` harus boolean bila ada; ditolak di role lain; baris tanpa target efektif ditolak; sapaan pembuka NPC wajib `loss: false` eksplisit (juga LIGHT DATA-06, kecuali `loss_kept_heldout`). Satu fungsi `is_target` dipakai validator, statistik DATA-05/06/08, dan handoff ML. | `LossContractReviewDarel` (validator), `test_missing_loss_counts_as_target` dan `test_output_greeting_validated_except_heldout` (DATA-06) |
| Rules NPC selalu kosong (hard-code). | Audit semua bio unik; aturan `is_rule` dipakai dengan syarat subjek di awal kalimat. Hasil pada data: 0 aturan eksplisit. | `RulesReviewDarel`: bio dengan larangan eksplisit → rules; bio kepribadian/masa lalu → kosong |
| Batas aksi hanya untuk assistant lewat `loss: false`. | Lihat Batas aksi: penekanan dilepas, aksi berdampingan digabung, sisanya dipotong atau ditinjau. | `ActionLimitReviewDarel`, `test_action_review_cuts_or_keeps_protected` |
| Tipe metadata longgar. | `template_variant` bilangan bulat 1–3 (`2.0`/boolean ditolak); `prompt_sha256` 64 heksadesimal. | `test_template_variant_must_be_int`, `test_prompt_sha256_must_be_hex` |

Tes regresi baru gagal pada kode lama: validator 5 (`failures=4, errors=1`), normalize_v2 6 (`failures=5, errors=1`), select_light 3 (`failures=3`). `spec_sha256` (`f55a897a…`) dan hash gabungan prompt DATA-08 (`991ca93a…`) tidak berubah.
