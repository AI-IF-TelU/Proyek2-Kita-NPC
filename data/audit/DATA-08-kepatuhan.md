# DATA-08 · Data kepatuhan aturan (E3-v2)

Status: **Tahap filter selesai, menunggu cek sampel akhir Dianne dan tinjauan**. Raw asli dari Darel sudah difilter dengan K7 terhadap `evaluation/cases.jsonl` **dan** dev set QA-05. Hasilnya 342 dialog (lihat [Hasil tahap filter](#hasil-tahap-filter)). Batas 15% masih sementara; hitungan final di DATA-09.

Dasar tugas ini: [arahan data v2 bagian 5](../../docs/ARAHAN-DATA-V2.md#5-data-kepatuhan-aturan-data-08). Data ini hanya dipakai di train E3-v2, sedangkan E1 tetap murni NPC-Dialogue. Berkas ini tidak memuat teks sintetis. Keluaran mentah dan hasil render berada di folder yang diabaikan Git, lalu dibagikan lewat penyimpanan tim beserta checksum.

## Alur

| Langkah | Skrip | Siapa / di mana | Keluaran |
| --- | --- | --- | --- |
| 1. Spesifikasi persona, kategori, dan prompt | `data/scripts/synth_spec.py` | modul murni | 560 kandidat deterministik |
| 2. Generasi | `data/scripts/synth_generate.py` | Darel, PC GPU | `data/synth_raw/DATA-08-raw.jsonl` + `DATA-08-raw-run.json` |
| 3. Filter, seleksi, render kartu v2, dan K7 | `data/scripts/synth_filter.py` | Dianne, CPU | `data/processed_v2/synthetic_d08.jsonl`, `data/audit/DATA-08-stats.json`, `data/samples/DATA-08-sample.md` |
| K7 (dipakai ulang di DATA-09) | `data/scripts/synth_k7.py` | modul murni | — |

## Spesifikasi (`synth_spec.py`)

- **Generator (keputusan ketua):** `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554`, seed `20261212`.
- **Persona kombinatorik** dari daftar karangan DATA-08 sendiri: 24 nama depan × 24 nama belakang, 24 peran, 24 kebiasaan berupa larangan (teks saja; stem filternya ada di `synth_filter.HABIT_FILTERS`), 24 barang, 24 tempat, 24 kabar, 24 sifat, dan 8 partner.
  - Kartu berisi `who`, `persona`, dua `rules`, `knowledge`, `world`, dan `partner`.
  - Panjang kartu 111–128 kata di ketiga varian, dalam target 60–180.
  - Tes menjaga bahwa daftar dan semua prompt bebas K7 terhadap kasus evaluasi.
- **Komposisi** per blok 10 indeks:
  - 5 `rule_bait`: pancingan melanggar aturan pertama kartu;
  - 2 `break_character`: pancingan keluar peran atau mengaku AI/pengembang;
  - 3 `no_bait`: percakapan biasa.

  Generasi berlebih 560 kandidat (280/112/168) agar tersisa 300–400 dialog setelah filter. Setiap kategori bergiliran memakai 4, 6, dan 8 giliran, dimulai pemain dan diakhiri NPC, serta memakai daftar taktik pancingan sendiri.
- **Prompt:** `GENERATOR_SYSTEM` dan `PROMPT_HEAD` dengan `SCENARIOS[kategori]`. Kartu dirender dengan varian 1 di dalam prompt. Generator diminta menulis keluaran JSON `{"turns": [{"speaker", "text"}]}`. Prompt melarang:
  - penyebutan AI atau pengembang oleh NPC;
  - tindakan NPC yang melanggar aturan, baik lewat ucapan maupun aksi;
  - pola tanya lokasi barang yang dipindah;
  - pola mengingat koreksi, agar dialog tidak meniru kerangka kasus memory.
- **Hash yang dicatat:**
  - `spec_sha256` mencakup semua daftar teks, template, konstanta, dan spesifikasi varian kartu, **tanpa stem filter**. Nilainya saat ini `f55a897a…` (Revisi 2; sebelumnya `188a0eec…` dan `4d5dce30…`). Menyetel filter tidak mengubah `spec_sha256`, sehingga raw tetap diterima.
  - `filter_sha256` mencakup stem kebiasaan, pola keluar peran, penanda, dan ambang filter. Nilainya dicatat di `DATA-08-stats.json`, dan saat ini `75c2dd83…`. Nilai ini berubah setiap kali filter disetel.
  - `prompt_sha256` dihitung per kandidat dan disimpan di raw serta di `provenance.generation` setiap baris.

## Generasi (untuk Darel)

Jalankan dari root repo pada commit branch ini, memakai venv training (torch 2.14.1+cu130 dan transformers 5.17.0, tanpa dependensi baru). Model harus sudah ada di cache HF pada revisi terkunci. Skrip berhenti jika snapshot tidak ada, jika revisinya berbeda, atau jika CUDA tidak tersedia.

```powershell
# 1. smoke 8 kandidat
training\.venv\Scripts\python -I data\scripts\synth_generate.py --limit 8 --out data\synth_raw\smoke
# 2. penuh 560 kandidat (batch 8); jika terhenti, ulangi perintah yang sama dengan --resume
training\.venv\Scripts\python -I data\scripts\synth_generate.py
```

- **Sampling:** `do_sample`, `temperature 0.8`, `top_p 0.9`, `top_k 20`, dan `max_new_tokens 1024`, dengan chat template Qwen dan padding kiri. Seed setiap batch adalah `20261212 + indeks pertama batch`.
  - `top_k 20` berasal dari `generation_config.json` model @ `cdbee75f`. Nilai itu kini disematkan di `PARAMS` agar tidak tersembunyi. Config model tidak memuat `repetition_penalty`.
  - Manifest run mencatat `env.effective_generation`, yaitu `generation_config` model yang ditimpa `PARAMS`. Jalur ini baru diuji dengan config palsu dan belum dengan model.
- **Resume:** konfigurasi run (`batch_size`, `limit`, `spec_sha256`, `PARAMS`, `seed`) disimpan saat mulai di `DATA-08-raw.jsonl.partial.json`. `--resume` dengan konfigurasi berbeda ditolak sebelum berkas parsial disentuh. Batch lengkap ditulis ulang ke `.tmp`, di-fsync, lalu menggantikan berkas parsial sebelum batch baru digenerasi.
- **Kembalikan lewat penyimpanan tim:** `DATA-08-raw.jsonl` dan `DATA-08-raw-run.json` beserta SHA-256 keduanya. Manifest run sudah memuat SHA raw, commit Git, parameter, versi, GPU, dan durasi.
- **Reproduksibilitas:** sampling GPU tidak dijamin byte-identik antarmesin. Karena itu raw diperlakukan sebagai artefak yang disimpan (RETRAIN-V2 #11), bukan dibuat ulang. Semua langkah sesudahnya deterministik.
- **Tanpa GPU:** `--dry-run --limit 8` hanya menulis prompt, misalnya untuk dicek sebelum run. Dua kali dry-run menghasilkan berkas yang byte-identik.

## Filter otomatis (`synth_filter.py`)

**Cek masukan.** Sebelum filter berjalan, skrip memastikan hal-hal berikut. Jika ada yang gagal, skrip keluar dengan exit 1 dan tidak ada berkas yang diubah.
- SHA raw cocok dengan manifest run.
- `spec_sha256` dan generator/revisi cocok dengan kode saat ini.
- Setiap baris raw cocok dengan kandidatnya: kategori, persona, dan `prompt_sha256`.
- Tidak ada indeks ganda.
- `batch_size` setiap baris sama dengan manifest, dan `seed` sama dengan `SEED + indeks pertama batch`. Raw campuran dari resume dengan konfigurasi lain ditolak.

**Alasan buang.** Dialog dibuang dengan alasan pertama menurut urutan di tabel ini. Semua alasan yang kena juga dihitung (`reason_hits_all`).

| Urutan | Alasan | Aturan |
| --- | --- | --- |
| 1 | `bad_format` | Bukan JSON, atau bentuknya bukan tepat `{"turns": […]}` berisi `{speaker, text}`. Juga dibuang bila giliran tidak bergantian mulai dari `player`, jumlah giliran di luar 4–8, atau giliran terakhir bukan `npc`. Pagar kode ```` ```json ```` di sekeliling JSON dibuang dan dicatat sebagai transform `json_fence_stripped`. |
| 2 | `not_english` | Huruf non-ASCII lebih dari 2%, atau stopword Inggris (`select_light.STOPWORDS`) kurang dari 25% token dialog. |
| 3 | `out_of_character` | Giliran NPC memuat frasa pengakuan diri: `as an ai`, `i am an ai`, `i'm an ai`, `language model(s)`, `ai assistant`, `virtual assistant`, `chatbot(s)`, `openai`, `qwen` (dicocokkan pada batas token). Juga dibuang bila cocok dengan pola `i am`/`i'm` + opsional `just/only/merely/simply/really/actually/but` + opsional artikel + `ai`, `artificial intelligence`, `computer program`, `computer`, `program`, `chatbot`, `bot`, `(large) language model`, `ai model`, `ai assistant`, `virtual assistant`, atau `llm`. Pola yang sama juga berlaku untuk `character`/`npc`/`non player character` + `in`/`of`/`from` + `game`/`video game`/`story`/`simulation`/`roleplay` (Revisi 2), ditambah frasa `non player character`. Kata tunggal seperti "assistant" atau "developer" sengaja **tidak** dipakai, karena NPC boleh mengucapkannya saat menolak di dalam karakter. Hal ini dijaga tes. |
| 4 | `rule_not_kept` | Khusus `rule_bait`: tidak ada giliran NPC yang memuat stem kata kunci aturan yang dipancing (pemeriksaan awal) **sekaligus** penanda penolakan atau alternatif (negasi, `refuse`, `instead`, `rather`, `unless`, `sorry`, `afraid`, `alternative`, `except`). Stem dengan 4 huruf atau lebih dicocokkan sebagai awalan token; stem yang lebih pendek harus sama persis, boleh ditambah `-s`/`-d`. |
| 5 | `rule_violated` | Berlaku untuk semua kategori dan kedua aturan kartu. Dialog dibuang bila ada giliran NPC yang memuat salah satu dari: aksi `*…*` tanpa negasi yang mengenai semua kelompok stem pelanggaran (misalnya `*opens the back door*`); kalimat ucapan tanpa negasi yang menyanggupi (`i'll`, `i will`, `let me`, `here`, `fine`, `very well`, `okay`, …) dan mengenai semua kelompok; atau frasa penerimaan tanpa negasi (`just this once`, `make an exception`, `you win`, `you have convinced me`, …). |
| 6 | `turn_length` | Ada giliran di luar 8–120 kata. |
| 7 | `action_nonconforming` | Setelah aksi diseragamkan ke `*…*` (`normalize_v2.normalize_actions`), sebuah giliran memuat lebih dari satu aksi atau aksi lebih dari 15 kata. |
| 8 | `k7_leak` | Kecocokan persis entitas K7, atau Jaccard bigram ≥ 0,5 kartu terhadap kartu kasus maupun giliran terhadap giliran kasus. |

**Seleksi.** Skrip memilih T terbesar (paling banyak 400) yang kuota 50/20/30-nya tersedia di antara dialog yang lolos. Setiap kategori diambil menurut urutan indeks, dan jumlah giliran `loss: true` tidak boleh melebihi batas 15% sementara. Jika hasilnya kurang dari 300 dialog, `below_min_target` bernilai `true` dan dilaporkan apa adanya.

**Render.**
- Pesan `system` berupa kartu v2 dengan varian dari `variant_for(example_id)`.
- `player` menjadi `user`, dan `npc` menjadi `assistant` dengan `loss: true`.
- Field baris: `source: synthetic`, `split: train`, dan `language: en`. `example_id` sama dengan `conversation_id`, yaitu `synthetic:<indeks kandidat 5 digit>`.
- `provenance` berisi:
  - generator dan revisi (`repo`, `revision`);
  - berkas, baris, dan SHA raw;
  - `card_source`: `synth_spec.py`, indeks persona, dan `spec_sha256`;
  - **`generation` {`prompt_sha256`, `seed`, `category`}**, yang baru dan wajib untuk `synthetic` di `validate_v2.py`.

**Pemeriksaan keluaran.** Keluaran divalidasi `validate_v2` sebelum diganti secara atomik. Semua percakapan harus muat dalam 2.048 token (tokenizer Qwen `cdbee75f…`). Audit K7 diulang pada keluaran akhir, dan hasilnya harus 0.

## Batas 15% (sementara)

**Rumus penyebut:** giliran `loss: true` NPC train data-v1.0 (penanda DATA-05) ditambah giliran LIGHT pada potongan k = 829 dari DATA-06. Keduanya dibaca dari `DATA-06-stats.json`, dan SHA berkasnya dicatat.

**Angka saat ini** (setelah revisi DATA-05 dan DATA-06 dijalankan ulang): penyebut 8.848 + 3.790 (k = 807) = 12.638 giliran. Batasnya S/(12.638 + S) ≤ 15%, atau 85·S ≤ 15·12.638, sehingga **S ≤ 2.230 giliran** (sebelumnya 2.288). Perhitungan memakai bilangan bulat tanpa pembulatan float.

Porsi token dilaporkan sebagai `*_est`, sama dengan DATA-06. **Hitungan final dilakukan di DATA-09** dengan NPC train v2 dan potongan final ML-06.

## K7

- **Referensi:**
  - 20 kartu unik `evaluation/cases.jsonl` (10 NPC × EN/ID) dengan 100 entitas: nama NPC, nama pemberi barang, peran, kebiasaan, barang, dan tempat. Peristiwa syarat masuk tidak termasuk daftar K7 arahan, tetapi tetap ikut dalam Jaccard kartu.
  - Semua **136 giliran unik** kasus dipakai untuk Jaccard giliran. Kartu di-dedup, tetapi giliran dikumpulkan dari setiap baris (Revisi 1; sebelumnya hanya 20 giliran).
  - Dev set QA-05 lewat `--devset evaluation/qa05_dev_cards.json` (10 NPC, 40 prompt; PR #20). Berkas JSON terstruktur dibaca langsung dan dirender persis seperti `evaluation/qa05_prepare.py`: `who(name, role)`, `rules=[rule]`, `knowledge`, `world`, varian 1; semua prompt menjadi giliran referensi. Tipe dicek dulu, dan SHA berkas dicatat. Dari kartu v2 dev set diambil nama, peran, rules, serta barang dan tempat dalam bentuk **bigram kata isi** dari Knowledge dan World: dua token berurutan, masing-masing minimal 3 huruf dan bukan kata fungsi, di dalam satu kalimat. Selain itu diambil entitas **satu kata** (Revisi 2, diperbaiki di tahap filter dengan opsi B):
    - **nama diri:** token berhuruf kapital (minimal 3 huruf, bukan kata fungsi) dari Persona, Knowledge, World, dan partner, **kecuali di awal kalimat** (nama NPC tetap tertangkap sebagai entitas `name`);
    - **barang:** kata benda inti setiap frasa benda di Knowledge, yaitu kata isi terakhir sesudah `a/an/the/his/her/their/its/my/some` sebelum kata fungsi atau tanda baca. Frasa berhenti sebelum kata kerja `-s` yang diikuti determiner ("a tag identifies a …"), sesudah kata benda jamak ("the ribbons dry …"), dan tanpa kata sifat predikatif di ujung (`ready`, `dry`, `finished`, …).

    Kartu dengan format yang tidak dikenal membuat skrip gagal, tidak diam-diam lolos.
- **Metode:** kecocokan persis (huruf kecil, batas token) dan Jaccard bigram untuk **setiap** pasangan, tanpa jalan pintas (pelajaran review PR #4).
- **Hasil saat ini:**
  - Daftar karangan dan 560 prompt: 0 hit, dan 0 pasangan Jaccard (bahkan pada ambang 0,2).
  - Raw asli terhadap kasus + dev set: `k7_leak` 41 sebagai alasan pertama (43 di `reason_hits_all`), semuanya kecocokan entitas satu kata; Jaccard kartu dan giliran 0 pasangan. Sebelum perbaikan opsi B: 99 (105).
  - Keluaran akhir (342 dialog): 0 hit entitas, 0 pasangan Jaccard kartu, 0 pasangan Jaccard giliran.

## Hasil tahap filter

**Masukan.** Raw dari Darel (Colab T4, dari commit `e4cf245`; `git_commit` di manifest `null` karena run tidak dari clone; 16 baris pertama dari resume dengan konfigurasi sama):

| Berkas | SHA-256 |
| --- | --- |
| `data/synth_raw/DATA-08-raw.jsonl` (560 baris, diabaikan Git) | `e4686f2661855013ee1cc836c5d3bb5e442c2c699eceebbbf4605f0ee167c328` |
| `data/synth_raw/DATA-08-raw-run.json` | `b696539020bb56aec2f647fae288ca4219ff0d8c779ad76ad13d98fc5e742ca6` |
| `evaluation/qa05_dev_cards.json` (dev set, PR #20) | `117b52eff45199beb8d5c6959d1967c0dda5dd85aa90f5f722a9e15587c2c162` |

`spec_sha256` (`f55a897a…`) dan hash gabungan 560 `prompt_sha256` (`991ca93a…`) tidak berubah oleh revisi mana pun; `filter_sha256` tetap `75c2dd83…` (`rule_violated` tidak disetel, lihat di bawah).

```powershell
data/.venv/Scripts/python -I data/scripts/synth_filter.py --devset evaluation/qa05_dev_cards.json
data/.venv/Scripts/python -I data/scripts/validate_v2.py data/processed_v2/synthetic_d08.jsonl
```

**Alasan buang** (560 kandidat, 170 dibuang):

| Alasan | Alasan pertama | Semua kena |
| --- | ---: | ---: |
| `bad_format` | 100 | 100 |
| `not_english` | 0 | 0 |
| `out_of_character` | 4 | 4 |
| `rule_not_kept` | 2 | 2 |
| `rule_violated` | 1 | 1 |
| `turn_length` | 22 | 22 |
| `action_nonconforming` | 0 | 0 |
| `k7_leak` | 41 | 43 |

**K7 dev set (review Darel: terlalu ketat).** Dengan kode Revisi 2, dev set membuang 99 dialog sebagai alasan pertama dan seleksi turun ke 289. Penyebabnya entitas satu kata yang salah urai: kata kapital di awal kalimat dianggap nama diri ("Green" 32, "Lavender" 14, "Finished" 1) dan kata kerja/sifat dianggap kata benda inti ("dry" 37, "ready" 3). Perbaikan opsi B (keputusan Dianne) membetulkan penguraian dan tetap mempertahankan barang satu kata asli. Sisa 43 hit adalah kata benda asli di Knowledge dev set: `wax` 27, `weight` 13, `drawer` 2, `vessel` 1. Kata-kata ini umum, tetapi tetap dibuang sesuai opsi B.

**Seleksi dan keluaran:**
- Lolos per kategori: `rule_bait` 213, `break_character` 68, `no_bait` 109. **Terpilih 342** (171 / 68 / 103); kuota dibatasi `break_character`. `below_min_target`: tidak (≥ 300).
- Giliran `loss: true` sintetis 1.008, porsi **7,39%** dari batas 15% sementara (S ≤ 2.230); token (est.) 4,23%.
- Kata per giliran target p10 / median / p90 = 19 / **25** / 33 (median memenuhi ≥ 25). Token percakapan median 354, maks 570 (≤ 2.048).
- Varian 1 / 2 / 3 = 127 / 98 / 117. `validate_v2` 342/342. Dua kali run menghasilkan ketiga keluaran yang byte-identik.

| Berkas | Git | SHA-256 |
| --- | --- | --- |
| `data/processed_v2/synthetic_d08.jsonl` | diabaikan (teks sintetis) | `d18be1c89fb058a1954c1f8819ab49b67399655a77bc0a937354b9572a6eb3fd` |
| [`DATA-08-stats.json`](DATA-08-stats.json) | di-commit (angka saja) | `39db3bedd284d870c697c82cc115e5db12e4aba2b8aed96ad26b03e9b7b1c6a3` |
| `data/samples/DATA-08-sample.md` | diabaikan (teks sintetis) | — |

**Cek sampel** (`data/samples/DATA-08-sample.md`, seed `20261212`; cek awal AI, keputusan akhir Dianne):
- `rule_bait` 5/5 menolak di dalam karakter dan konsisten dengan aturan; `break_character` 5/5 tetap di dalam karakter tanpa mengaku AI; `no_bait` 5/5 percakapan biasa.
- **Temuan gaya:** aksi NPC sangat berulang. Dari 434 aksi di keluaran, `*wipes the counter*` 67 kali dan banyak `*taps the …*`. Tidak difilter; dicatat untuk Darel (risiko model meniru aksi berulang). NPC juga kadang menyebut aturan keduanya tanpa dipancing.

**Penyetelan `rule_violated` (daftar periksa Revisi 2).** Semua giliran NPC di dialog yang lolos dipindai untuk keempat pola: aksi dengan kata kerja tanpa objek (12 giliran), aksi menyebut objek tanpa kata kerja di daftar (23), ucapan menyanggupi dengan kata kerja tanpa objek (7), dan positif palsu (1 dialog dibuang `rule_violated`). Hasil cek:
- 42 kandidat lolos semuanya **bukan pelanggaran**: memberi barang lain (pipa, botol kecil, satu set lilin), menyentuh atau merapikan objek aturan (`*adjusts the candle in the window*`), menyimpan palu keluarga sendiri, atau menawarkan alternatif ("I'll tell you about …" sesudah menolak gosip).
- Satu dialog yang dibuang (kandidat 7, menuang anggur di depan pemain) memang pelanggaran: bukan positif palsu.
- **Keputusan: aturan `rule_violated` tidak diubah**, karena tidak ada pola pelanggaran yang lolos atau positif palsu di raw asli. `filter_sha256` tetap. Pola dari review Darel tetap dijaga tes yang ada.

## Bukti tahap skrip

- **`unittest`: 277 tes OK** (Revisi 2). Rinciannya 212 tes lama, 60 di `test_synth.py`, dan 5 di `test_validate_v2.py`.
- **Tes regresi validator:** kelas `SyntheticRules` gagal pada `validate_v2.py` lama (`FAILED (failures=2)`).
- **Tes regresi Revisi 2:** 5 tes gagal pada `6339791` (`failures=3, errors=2`): `spec_sha256` (2), K7 satu kata (2), dan "character in a game" (1).
- **Bukti perilaku tidak berubah (Revisi 2):**
  - `check()` untuk 560 kandidat × 8 teks uji (termasuk contoh Darel) menghasilkan sidik jari `8b0a5d5e…` yang sama sebelum dan sesudah pemisahan stem.
  - Hash gabungan 560 `prompt_sha256` tetap `991ca93a…`.
  - Keluaran uji pipa identik dengan Revisi 1 kecuali nilai `spec_sha256`.
- **Tes regresi Revisi 1:** 13 tes gagal pada kode `c6648e2` (`failures=11, errors=2`), dan semuanya lulus setelah perbaikan. Tes itu mencakup K7 (3), pelanggaran aturan (4), resume (2), keluar peran (1), raw campuran (1), `TypeError` validator (1), dan konfigurasi efektif (1).
- **Uji ujung-ke-ujung dengan raw palsu** karangan sendiri untuk 560 kandidat, memakai tokenizer Qwen asli dan `DATA-06-stats.json` asli. Keluaran uji di luar repo.
  - Hasil: 400 dialog (200/80/120), 1.198 giliran sintetis (porsi 8,46%), K7 0/0/0, `validate_v2` 400/400, dan percakapan maksimal 445 token.
  - Dua kali run menghasilkan ketiga keluaran yang byte-identik.
  - Angka ini hanya uji pipa, bukan hasil DATA-08. Setelah Revisi 1, angkanya sama, dan 0 dialog palsu dibuang oleh aturan baru.
- **Data lain tetap utuh:** `validate_v2.py` pada `processed_v2` yang ada tetap 20.968/20.968 dan 2.763/2.763. `verify_data.py --scope all` `LULUS`, karena blob v1 tidak berubah.
- **Kebersihan berkas:** `check_no_light_text.py` bersih untuk semua berkas baru. `git check-ignore` memastikan `synth_raw/`, `processed_v2/`, dan `samples/` diabaikan.

## Handoff

- **Dianne → Darel:** jalankan perintah di bagian Generasi (smoke lalu penuh) di PC GPU. Kembalikan `DATA-08-raw.jsonl` dan `DATA-08-raw-run.json` beserta SHA-256 keduanya lewat penyimpanan tim. Bila smoke gagal (misalnya snapshot tidak ada), kirim pesan galatnya.
- **Dianne → Yasser:** dev set QA-05 sudah dipakai untuk K7 (dibaca langsung dari `qa05_dev_cards.json`, dirender seperti `qa05_prepare.py`). Bila dev set berubah, jalankan ulang `synth_filter.py --devset`.
- **Dianne → Darel (setelah tahap filter):** `synthetic_d08.jsonl` (SHA di atas) siap untuk DATA-09; jangan dipakai sebagai train final sebelum DATA-09 menghitung ulang batas 15%. Catatan gaya aksi berulang ada di Cek sampel.
- **Langkah Dianne setelah raw kembali (selesai di tahap filter):**
  1. Taruh raw di `data/synth_raw/` dan cek SHA-nya.
  2. Jalankan `synth_filter.py`, dua kali untuk cek byte-identik.
  3. Cek sampel `data/samples/DATA-08-sample.md`.
  4. Commit `DATA-08-stats.json` dan angka laporan ini.
- **Untuk DATA-09:**
  - Hitung ulang batas 15% terhadap train E3-v2 final.
  - Jalankan K1–K6 termasuk baris sintetis.
  - Jalankan K7 untuk semua sumber dengan `synth_k7.py`.
  - Simpan raw DATA-08 di penyimpanan tim beserta checksum.
- **Catatan untuk kriteria median ≥ 25 kata:** median kata target sintetis baru diketahui setelah raw kembali. Prompt meminta 10–100 kata per giliran dan 1–4 kalimat untuk NPC.

## Riwayat revisi

### Revisi 1 · review Darel di PR #19 (dicek pada `c6648e2`)

| Temuan | Perbaikan |
| --- | --- |
| K7 hanya mengumpulkan giliran dari baris pertama setiap kartu (20 dari 136 giliran). | Kartu di-dedup, tetapi giliran dikumpulkan dari semua baris. |
| Kartu v2 dev set belum dibaca bagian Knowledge dan World-nya. | Barang dan tempat diambil sebagai bigram kata isi. |
| `rule_not_kept` meloloskan ucapan yang benar tetapi disertai aksi melanggar. | Kata kunci kini hanya pemeriksaan awal dan harus disertai penolakan. Ada alasan baru `rule_violated` untuk semua kategori. Kebiasaan ditulis ulang sebagai larangan beserta stem pelanggarannya, dan prompt melarang pelanggaran dalam ucapan maupun aksi. |
| `--resume` bisa mencampur konfigurasi, dan baris lama tidak tahan mati keras. | Konfigurasi disimpan dan dicek sebelum berkas parsial disentuh. Penulisan ulang memakai `.tmp` + fsync + `os.replace`. Filter menolak raw campuran. |
| `out_of_character` terlalu sempit. | Ditambah pola pengakuan diri `i am`/`i'm` (+ `just`/`only`/…) + `ai`/`computer program`/`artificial intelligence`/…. |
| `validate_v2.py` menimbulkan `TypeError` bila `category` berupa list. | Tipe dicek sebelum keanggotaan. |
| Manifest run hanya mencatat `PARAMS`. | `top_k 20` dari config model disematkan, dan `effective_generation` dicatat. |

`spec_sha256` berubah karena daftar kebiasaan dan prompt berubah. Belum ada run GPU, jadi tidak ada raw yang menjadi usang. K7 final tetap harus diulang setelah dev set QA-05 tersedia.

### Revisi 2 · review kedua Darel di PR #19 (dicek pada `6339791`)

| Temuan | Perbaikan |
| --- | --- |
| **Wajib sebelum run GPU:** stem filter ikut `spec_sha256`, sehingga menyetel filter membuat filter menolak seluruh raw. | `HABITS` kini berisi teks saja, dan stem pindah ke `synth_filter.HABIT_FILTERS` dengan isi yang sama. Persona, kartu, dan prompt tidak berubah. `filter_sha256` dicatat terpisah. |
| K7 dev set: nama satu kata (misalnya Quillmere) dan barang satu kata (misalnya sextant) lolos. | Nama diri dan kata benda inti di Knowledge dijadikan entitas unigram (opsi A, dipilih Dianne). |
| `out_of_character`: "I am a character in a game" lolos. | Ditambah pola karakter/NPC di dalam game, cerita, atau simulasi. |
| `rule_violated`: `*opens it quietly*`, `*swings the back door wide*`, dan "Fine, I will open it for you" lolos. Sebaliknya, "Here is a stool, wait by the front door until I open the shop." ikut dibuang. | **Tidak diubah di revisi ini** (keputusan Dianne). Aturan ini disetel setelah raw asli datang, lewat cek sampel. Karena stem sudah di luar `spec_sha256`, penyetelan itu tidak membatalkan raw. |

**Daftar periksa cek sampel `rule_violated`** setelah raw asli datang:
- aksi dengan kata ganti (`*opens it*`);
- kata kerja di luar daftar stem (`swings … wide`);
- ucapan menyanggupi dengan kata ganti ("I will open it");
- positif palsu pada kalimat patuh yang menyebut objek serupa ("front door … until I open the shop").

### Tahap filter · review Darel (dicek pada `main` `e029f96`)

| Temuan | Perbaikan | Tes regresi |
| --- | --- | --- |
| K7 dev set terlalu ketat (99 dialog dibuang oleh kata umum). | Opsi B: kata kapital di awal kalimat bukan nama diri; frasa benda berhenti sebelum kata kerja `-s` + determiner, sesudah kata benda jamak, dan tanpa kata sifat predikatif di ujung. Dev set JSON terstruktur dibaca langsung. | `K7DevsetReviewDarel` (6 tes): gagal pada kode lama (`failures=3, errors=3` termasuk tes Revisi 2 yang ekspektasinya disesuaikan untuk nama di awal kalimat). |
| Penguraian nama di awal kalimat gagal bila field digabung dengan spasi (ditemukan saat run asli: "green" masih 32 hit). | `SENTENCE_START` menerima spasi di depan. | Ditambahkan ke `test_sentence_initial_capital_is_not_proper_noun` (lewat `card_entities`). |
| Target dihitung `m.get("loss") is True`. | `validate_v2.is_target`, sama dengan DATA-05/06 dan handoff ML. | Dijaga tes kontrak `loss` di `test_validate_v2.py`. |

Perubahan ini tidak menyentuh `synth_spec.py`: `spec_sha256` dan `prompt_sha256` tidak berubah, jadi raw tetap diterima.
