# DATA-08 · Data kepatuhan aturan (E3-v2)

Status: **Sedang dikerjakan**. Skrip generator, prompt, filter, render, dan K7 sudah siap. Ada dua penghambat:
1. Darel perlu menjalankan generator di PC GPU, lalu mengembalikan keluaran mentahnya.
2. Dev set perilaku QA-05 belum tersedia. K7 sementara hanya dijalankan terhadap `evaluation/cases.jsonl`.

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

**Angka saat ini:** penyebut 9.081 + 3.889 = 12.970 giliran. Batasnya S/(12.970 + S) ≤ 15%, atau 85·S ≤ 15·12.970, sehingga **S ≤ 2.288 giliran**. Perhitungan memakai bilangan bulat tanpa pembulatan float.

Porsi token dilaporkan sebagai `*_est`, sama dengan DATA-06. **Hitungan final dilakukan di DATA-09** dengan NPC train v2 dan potongan final ML-06.

## K7

- **Referensi:**
  - 20 kartu unik `evaluation/cases.jsonl` (10 NPC × EN/ID) dengan 100 entitas: nama NPC, nama pemberi barang, peran, kebiasaan, barang, dan tempat. Peristiwa syarat masuk tidak termasuk daftar K7 arahan, tetapi tetap ikut dalam Jaccard kartu.
  - Semua **136 giliran unik** kasus dipakai untuk Jaccard giliran. Kartu di-dedup, tetapi giliran dikumpulkan dari setiap baris (Revisi 1; sebelumnya hanya 20 giliran).
  - Dev set QA-05 lewat `--devset`. Dari kartu v2 dev set diambil nama, peran, rules, serta barang dan tempat dalam bentuk **bigram kata isi** dari Knowledge dan World: dua token berurutan, masing-masing minimal 3 huruf dan bukan kata fungsi, di dalam satu kalimat. Selain itu diambil entitas **satu kata** (Revisi 2, opsi A):
    - **nama diri:** token berhuruf kapital (minimal 3 huruf, bukan kata fungsi) dari Persona, Knowledge, World, dan partner, termasuk di awal kalimat;
    - **barang:** kata benda inti setiap frasa benda di Knowledge, yaitu kata isi terakhir sesudah `a/an/the/his/her/their/its/my/some` sebelum kata fungsi atau tanda baca.

    Aturan ini ketat dengan sengaja. Kata umum (misalnya "fog" di awal kalimat, atau "post"/"cracked" sebagai kata benda inti) dan bigram umum bisa ikut membuang dialog. Jumlahnya terlihat di `reason_hits_all` saat dev set tersedia. Kartu dengan format yang tidak dikenal membuat skrip gagal, tidak diam-diam lolos.
- **Metode:** kecocokan persis (huruf kecil, batas token) dan Jaccard bigram untuk **setiap** pasangan, tanpa jalan pintas (pelajaran review PR #4).
- **Hasil saat ini:**
  - Daftar karangan dan 560 prompt: 0 hit, dan 0 pasangan Jaccard (bahkan pada ambang 0,2).
  - Keluaran akhir: belum ada, karena menunggu raw dari Darel.
- **Penghambat:** dev set QA-05 belum ada di repo. Saat dev set tersedia, jalankan ulang `synth_filter.py --devset <path>`.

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
- **Dianne → Yasser:** dev set perilaku QA-05 dibutuhkan untuk K7 DATA-08 dan DATA-09.
- **Langkah Dianne setelah raw kembali:**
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
