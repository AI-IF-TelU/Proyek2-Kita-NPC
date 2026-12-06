# DATA-03 · Bersihkan kebocoran dan bentuk split

Pemilik: Dianne (Data Engineer). Tanggal: 6 Desember 2026. Masukan: keluaran [DATA-02](DATA-02-normalisasi.md).

Semua angka di dokumen ini berasal dari [`DATA-03-manifest.json`](DATA-03-manifest.json) dan [`DATA-03-stats.json`](DATA-03-stats.json). Kedua berkas ditulis oleh [`../scripts/split.py`](../scripts/split.py). Berkas split JSONL ada di `data/splits/`, yang diabaikan Git karena berisi teks data. Berkas yang di-commit hanya berisi angka, ID, dan nama karakter NPC v2 (Apache-2.0), tanpa teks LIGHT.

## Status

**Siap ditinjau.** Semua target tercapai tepat, audit tidak menemukan overlap untuk kriteria K1–K6, dan dua kali run menghasilkan keluaran yang byte-identik. Penguncian versi dan serah terima dilakukan di DATA-04.

## Hasil

| Sumber | Train | Valid | Test | Total |
| --- | ---: | ---: | ---: | ---: |
| NPC-Dialogue v2 | 1.350 | 169 | 169 | 1.688 |
| LIGHT | 2.700 | 169 | 169 | 3.038 |
| **Gabungan** | **4.050** | **338** | **338** | **4.726** |

Semua angka sama dengan target rancangan, sehingga tidak ada deviasi (`deviations: []`). Ada satu penyesuaian yang sudah disepakati:

- **NPC train 1.351 → 1.350.** DATA-02 menghasilkan 1.689 baris, satu di atas total target 1.688. Test dan valid terisi tepat oleh kelompok karakter utuh, sehingga train menerima 1.351 baris.
- Kelebihan satu baris dibuang dengan seed, dengan prioritas pada baris yang terpotong di DATA-02. Baris yang terbuang adalah `npc_v2:00956` (keputusan Dianne, 6 Desember 2026).
- Tidak ada kelebihan yang perlu dibuang dari kelompok test atau valid.

| Berkas (`data/splits/`) | Baris | SHA-256 |
| --- | ---: | --- |
| `npc_v2_train.jsonl` | 1.350 | `243284e2d65470e6491383b7c4991bd27f7acfcd83fd8de856fa72a3f7266a71` |
| `npc_v2_valid.jsonl` | 169 | `a9e6a80ea3d58f37a8232b1e097963dadf05db9647a530a57e8f536a1c2284e0` |
| `npc_v2_test.jsonl` | 169 | `d9da4ff0b84fabfab7243cd8f70eb5a3c72d52bc4e1460c61ed6d36989854835` |
| `light_train.jsonl` | 2.700 | `9ab39a87a2209303f36a5147501d11ccfdc2a1e3e781980d49ebf8e05f826915` |
| `light_valid.jsonl` | 169 | `b2a0d4b7dc21043418403c55276bbfdf6b88c56921c9afe90c3bb9e3e4d29518` |
| `light_test.jsonl` | 169 | `0498546aa41e83634c6b98a3c5f917a65912ff86b3ea12d59650134202758f19` |

- **Masukan:** sebelum membagi, SHA-256 `data/processed/` diverifikasi cocok dengan DATA-02 (`npc_v2.jsonl` `92005db8…ad7e`, `light.jsonl` `8c052c04…28d0`).
- **Seed:** `20261206`. Satu `random.Random(seed)` dipakai dengan urutan langkah yang tetap, dan masukan diurutkan menurut `example_id`.
- **Skema tidak berubah.** Setiap baris tetap berisi 6 field dan `provenance` tetap berisi 6 key. Yang berubah hanya nilai `split`, yang kini bernilai `train`, `valid`, atau `test`. Penanda tambahan disimpan di manifest berdasarkan `example_id`.

## Kriteria kebocoran

Kriteria berikut dicek saat memilih sampel, lalu dihitung ulang oleh audit atas keluaran final. Normalisasi teks: huruf kecil, lalu diambil token `[a-z0-9']+`. Untuk K4 dan K5, **audit akhir dilakukan secara lengkap** (lihat [Dua tahap pengecekan kemiripan](#dua-tahap-pengecekan-kemiripan-k4k5)).

| # | Kriteria | Ambang | Hasil audit |
| --- | --- | --- | ---: |
| K1 | `example_id`, `conversation_id`, dan `provenance.content_sha256` unik di semua split dan sumber | persis | 0 duplikat |
| K2 | Kelompok karakter NPC hanya ada di satu split | kunci = token pertama nama, setelah honorifik dibuang | 0 |
| K3 | Persona yang sama tidak ada di dua split, termasuk lintas sumber | persis setelah normalisasi | 0 |
| K4 | Persona mirip tidak ada di dua split | Jaccard bigram kata ≥ 0,5 | 0 lintas split, 0 di dalam split |
| K5 | Dialog mirip (semua pesan non-`system`) tidak ada di dua split. Di dalam split diambil satu baris per kelompok. | Jaccard 5-gram kata ≥ 0,5, atau dialog identik | 0 lintas split, 0 lintas sumber, **1 di dalam split** (dilaporkan, tidak diubah) |
| K6 | Ucapan panjang yang identik tidak ada di dua split | ≥ 40 karakter ternormalisasi | 0 |

- **Persona.** Untuk LIGHT, persona adalah `self_persona` (baris ke-2 `system`). Untuk NPC, persona adalah teks setelah `Background:`.
- **Dialog identik** dicek terpisah dengan kecocokan persis. Langkah ini juga menangkap dialog pendek yang shingle-nya umum.
- **Ambang 0,5 dipilih dari sebaran data** pada analisis awal, yang memakai pencarian cepat.
  - Persona: kemiripan tertinggi antara persona LIGHT yang berbeda adalah 0,30, sedangkan antara bio NPC yang berbeda 0,22.
  - Dialog: sebarannya bimodal. Hampir semua pasangan berada di < 0,1 atau ≥ 0,7.

### Dua tahap pengecekan kemiripan (K4/K5)

Revisi ini dibuat setelah review Darel di [PR #4](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/4).

| Tahap | Dipakai untuk | Metode | Bisa melewatkan pasangan? |
| --- | --- | --- | --- |
| Pencarian cepat | Seleksi sampel, pemblokiran antarsplit, dan dedup di dalam split | Indeks terbalik shingle. Shingle yang muncul di lebih dari 50 dokumen dilewati. | **Ya.** Pasangan yang shingle bersamanya sebagian besar umum bisa tampak di bawah ambang. |
| **Audit akhir lengkap** | Bukti akhir bebas kebocoran | Jaccard dari **semua** shingle untuk setiap pasangan baris final (dialog) dan setiap pasangan persona unik (2.708 persona), di split berbeda termasuk lintas sumber, juga di dalam split yang sama (dilaporkan) | Tidak |

- **Jalan pintas di audit lengkap.** Satu-satunya jalan pintas adalah batas atas eksak J(A,B) ≤ min(\|A\|,\|B\|) / max(\|A\|,\|B\|).
  - Jika rasio ukuran dua himpunan di bawah 0,5, Jaccard-nya pasti di bawah 0,5, sehingga irisannya tidak perlu dihitung.
  - Batas ini berlaku untuk semua himpunan, jadi tidak ada pasangan ≥ 0,5 yang terlewat.
  - Tes `test_size_bound_matches_brute_force` membandingkan hasilnya dengan perhitungan brute force tanpa jalan pintas.
- **Aturan audit.** Pasangan antarsplit harus 0, jika tidak `split.py` exit 1 dan tidak ada berkas yang berubah. Pasangan di dalam split yang sama hanya dilaporkan.
- **Waktu.** Audit lengkap menambah sekitar 1,5 menit per run.

**Hasil audit lengkap pada split final:**
- 0 pasangan persona atau dialog mirip antarsplit. Split tidak diubah.
- **1 pasangan dialog mirip di dalam valid** yang terlewat oleh dedup: `light:valid:00044` ↔ `light:valid:00045`, dengan Jaccard 0,507.
  - Kedua baris bersebelahan dengan nama self/partner tertukar, jadi ini satu episode perspektif ganda.
  - Pencarian cepat melewatkan 1 dari 37 shingle bersama karena shingle itu muncul di lebih dari 50 dokumen. Akibatnya Jaccard terhitung 0,486, tepat di bawah ambang, sehingga keduanya tidak dikelompokkan saat dedup.
  - Pasangan ini tidak bocor antarsplit, jadi **dilaporkan dan tidak diubah**, sesuai instruksi Darel bahwa split hanya diubah jika ada benturan antarsplit.
  - ID-nya tercatat di `audit.reported_only.K5_dialog_near_pairs_within_split_ids` pada statistik.
  - Untuk Darel: valid berisi 1 episode yang muncul dari dua perspektif. Dampaknya pada validasi per sumber kecil (2 dari 169 baris LIGHT).

**Diukur dan dilaporkan, bukan syarat mutlak:**

| | train–valid | train–test | valid–test |
| --- | ---: | ---: | ---: |
| Nama setting LIGHT yang sama | 0 | 0 | 0 |
| Nama karakter LIGHT yang sama | 47 | 42 | 24 |

- **Setting LIGHT** bisa dipisahkan tanpa mengorbankan target. Caranya, valid dan train mendahulukan baris yang setting-nya belum dipakai split sebelumnya. Hasilnya tidak ada setting yang sama antarsplit, tetapi ini hasil prioritas, bukan syarat.
- **Nama karakter LIGHT** umumnya berupa nama peran, seperti penjaga atau pedagang. Persona yang berbeda dengan nama peran sama dianggap karakter yang berbeda. Jumlah baris yang nama karakternya juga muncul di split lain: train 692, valid 93, test 90.

## Cara split dibentuk

### NPC-Dialogue v2: per kelompok karakter

1. **Nama** diambil dengan `You are (.+?)\. Background:`, yang cocok untuk 1.689 dari 1.689 baris. Regex DATA-01 (`You are (.+?)\.`) memotong empat nama, dan semuanya sudah diperbaiki: `Rocky (K` → `Rocky (K.G.F)`, `Dr` → `Dr. Shaun Murphy`, `Mr` → `Mr. Argent`, dan `Monkey D` → `Monkey D. Luffy`.
2. **Kunci kelompok** adalah token pertama nama setelah honorifik (dr/mr/mrs/ms/lady/lord/sir/captain/agent) dibuang. Aturan ini sengaja konservatif. Dari 101 nama dihasilkan 91 kelompok, karena Arin, Kaela, Arinthea, Kiera ×2, Thorgar ×2, Lyra ×5, dan Jack ×2 masing-masing digabung.
3. **Kelompok juga digabung lewat K3–K6.** Ada 6 ucapan panjang identik (K6) yang dipakai bersama oleh karakter berbeda, dan K3–K5 tidak menemukan relasi lintas nama. Hasil akhirnya **85 kelompok**.
4. **Pembagian.** Kelompok diacak dengan seed, lalu dipilih lewat subset-sum konstruktif sampai jumlahnya tepat 169 untuk test, kemudian 169 untuk valid dari sisa kelompok. Sisanya menjadi train, lalu dikurangi satu baris seperti dijelaskan di [Hasil](#hasil). Jika jumlah tepat tidak tercapai, kelebihan dari kelompok test atau valid dibuang dan tidak dipindah ke train. Pada run ini tidak ada kelebihan.
5. **Peta kelompok ke split** tercatat di `npc_character_groups` pada manifest. Test berisi 11 kelompok (misalnya Drogath, Saitama, James Bond). Valid berisi 9 kelompok (misalnya Goku, Rocky (K.G.F), dan gabungan Kaela/Kaela the Enchantress).

### LIGHT: di dalam batas split resmi

- **Split final sama dengan split resmi asal.** Baris dari `test` resmi hanya bisa masuk test, dan seterusnya. Baris yang tidak terpilih tidak dipindah ke split lain. Kebijakan ini dinyatakan di `light_split_policy` pada manifest.
- **Urutan pemilihan** adalah test → valid → train, setelah NPC. Setiap split diacak dengan seed, lalu baris diambil satu per satu dengan dua syarat:
  - hanya satu baris per kelompok dialog mirip (K5) di dalam split, dengan kelompok dibentuk oleh pencarian cepat;
  - baris dilewati jika melanggar K3–K6 terhadap baris yang sudah terpilih di split lain, dari sumber mana pun.

| Split resmi | Masuk | Kelompok dialog (K5) | Dilewati: kelompok sudah terpakai | Diblokir: persona sama (K3) | Diblokir: dialog mirip (K5) | Terpilih |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| test | 1.965 | 1.014 | 7 | 0 | 0 | 169 |
| valid | 977 | 503 | 29 | 58 | 0 | 169 |
| train | 16.351 | 8.445 | 1.115 | 1.802 | 1 | 2.700 |

### Temuan: LIGHT memuat episode yang sama dari dua perspektif

- **Bentuk temuan.** Mirror `dap-exp` menyimpan sebagian besar episode **dua kali**. Kedua baris bersebelahan, nama self/partner tertukar, dan dialognya hampir sama (K5).
  - Pada ambang K5 (≥ 0,5) terdeteksi **9.318 pasangan**. Pada analisis awal dengan ambang ≥ 0,7 terdeteksi 9.104 pasangan.
  - Total pasangan dialog mirip di kedua sumber adalah 9.364. Tidak ada pasangan lintas sumber. Sisa 46 pasangan dijelaskan di bawah.
- **DATA-02 hanya membuang 6 pasangan.** Cek multiset DATA-02 hanya menangkap 6 pasangan dengan multiset ucapan yang persis sama. Pasangan lain berbeda satu ucapan di awal atau akhir, sehingga tidak tertangkap.
- **Dampak.** Semua pasangan berada di split resmi yang sama, sehingga tidak bocor antarsplit. Masalahnya adalah duplikat dekat di dalam split.
- **Penanganan di DATA-03.** Hanya satu baris per kelompok yang diambil. Audit lengkap menemukan satu pasangan yang terlewat di valid (`light:valid:00044` ↔ `00045`), dan pasangan itu dilaporkan tanpa diubah (lihat [Dua tahap pengecekan kemiripan](#dua-tahap-pengecekan-kemiripan-k4k5)). Data DATA-02 tidak diubah, dan catatan silang sudah ditambahkan di [laporan DATA-02](DATA-02-normalisasi.md#catatan-dari-data-03-perspektif-ganda-light).

### 46 pasangan dialog mirip lainnya: pembuka LIGHT yang identik

Selisih 9.364 − 9.318 = 46 pasangan **bukan berasal dari NPC v2**. NPC v2 tidak punya satu pun pasangan dialog mirip (K5), baik di dalam maupun antar kelompok karakter. Rinciannya ada di `other_dialog_near_pairs` pada statistik.

- **Lokasi.** Seluruh 46 pasangan ada di LIGHT dan semuanya **baris pembuka** (`system` + satu `assistant`). Ucapan assistant-nya identik setelah normalisasi dan sangat pendek, yaitu 1–5 kata.
- **Bukan perspektif ganda.** Barisnya tidak bersebelahan, karakternya berbeda, dan persona-nya berbeda. Ucapan seperti ini kemungkinan pembuka generik yang dipakai banyak pemain. Teksnya tidak dikutip karena LIGHT hanya boleh dipakai lokal.
- **Kenapa terhitung mirip.** Dialognya identik, sehingga terdeteksi oleh cek dialog identik pada K5. Cek ini sengaja tidak memakai batas panjang minimum, agar dialog pendek yang identik tidak lolos.

| Kelompok dialog identik | Panjang | Baris | Pasangan | Yang terpilih |
| --- | --- | --- | ---: | --- |
| A | 1 kata | 8 baris train | 28 | 1 baris train (dedup) |
| B | 1 kata | 5 baris train + 1 baris valid | 15 (10 train–train, 5 train–valid) | baris valid, sedangkan kelima baris train diblokir atau terlewati |
| C | 2 kata | 2 baris train | 1 | 1 baris train (dedup) |
| D | 5 kata | 2 baris train | 1 | tidak ada yang terpilih |
| E | 3 kata | 1 baris train + 1 baris test | 1 | tidak ada yang terpilih |

- **Penanganan.** Di dalam split diambil paling banyak satu baris per kelompok (dedup K5). Antarsplit, baris yang identik dengan baris terpilih di split lain diblokir.
- **Hasil.** Audit lengkap atas keluaran final tidak menemukan pasangan antarsplit dari kelompok-kelompok ini, dan tidak ada dua baris dari satu kelompok yang masuk split yang sama. Kelompok B dan E adalah dua kelompok lintas split yang disebut di analisis awal, dan keduanya tidak bocor. Satu-satunya pasangan di dalam split yang ditemukan audit adalah perspektif ganda di valid, bukan baris pembuka.

## Baris pembuka NPC (system → assistant)

Baris yang hanya berisi `system` + satu `assistant` (NPC membuka percakapan tanpa ucapan pemain) **tidak dibuang** dan **tidak diberi pesan pemain buatan** (catatan review Darel di PR #3). ID-nya dicatat di `opening_only_ids` pada manifest, sehingga dapat dipisahkan dari evaluasi yang mengharuskan pemain sudah bicara.

| | Train | Valid | Test |
| --- | ---: | ---: | ---: |
| LIGHT | 81 | 5 | 3 |
| NPC v2 | 0 | 0 | 0 |

## Token assistant untuk anggaran Darel

- **Tokenizer:** `Qwen/Qwen3-4B-Instruct-2507` pada revisi `cdbee75f17c01a7cc42f958dc650907174af0554`.
  - Revisi dikunci sebagai konstanta `QWEN_REVISION` di `split.py`, dan SHA-256 `tokenizer.json` adalah `aeb13307…2dae4`.
  - Pustaka yang dipakai: `tokenizers==0.23.3`.
- **Darel perlu mencocokkan revisi ini dengan revisi model di ML-01.** Jika berbeda, token perlu dihitung ulang.
- **Cara menghitung:**
  - **Token assistant:** konten setiap pesan `assistant` dihitung tanpa special token. Overhead template per giliran assistant (`<|im_start|>assistant\n` … `<|im_end|>\n`) adalah **5 token** dan dilaporkan terpisah.
  - **Panjang percakapan (pasti):** seluruh percakapan dirender dengan chat template Qwen pada revisi yang sama, lalu ditokenisasi utuh.
    - Sumber template: `tokenizer_config.json`, SHA-256 `a62ff0a2…5ce3`.
    - Template tanpa tools dan tanpa generation prompt menghasilkan `<|im_start|>{role}\n{content}<|im_end|>\n` per pesan, tanpa tag think, dan diimplementasikan di `render_chat()`.
    - Kecocokannya diverifikasi sekali dengan merender template Jinja asli untuk 4.726 dari 4.726 baris keluaran: 0 berbeda. Jinja2 hanya dipasang untuk verifikasi ini, lalu dicopot.
- **Belum termasuk** masking, truncation, dan pilihan giliran mana yang ikut loss. Semua itu ditetapkan Darel di ML-02.

| Sumber/split | Baris | Pesan assistant | Token konten assistant | Per baris: rerata / median / p95 / maks | Panjang percakapan: p95 / maks |
| --- | ---: | ---: | ---: | --- | --- |
| NPC train | 1.350 | 10.797 | 783.828 | 580,6 / 581 / 746 / 968 | 1.393 / 1.700 |
| NPC valid | 169 | 1.352 | 97.003 | 574,0 / 572 / 730 / 871 | 1.338 / 1.530 |
| NPC test | 169 | 1.349 | 97.764 | 578,5 / 577 / 745 / 936 | 1.379 / 1.681 |
| LIGHT train | 2.700 | 15.329 | 289.801 | 107,3 / 99 / 203 / 374 | 534 / 868 |
| LIGHT valid | 169 | 963 | 18.722 | 110,8 / 107 / 213 / 415 | 520 / 827 |
| LIGHT test | 169 | 956 | 18.508 | 109,5 / 97 / 208 / 294 | 569 / 707 |

- **Proporsi token train.** NPC menyumbang sekitar 73% token konten assistant (783.828 dari 1.073.629), walaupun barisnya hanya 33% dari train. Hal ini relevan untuk aturan sampling dua sumber di ML-02.
**Percakapan yang melebihi max sequence 2.048 token** (rancangan training ML-02). Angka ini adalah hitungan pasti total token semua pesan beserta chat template Qwen.

| Sumber | Train | Valid | Test |
| --- | ---: | ---: | ---: |
| NPC v2 (> 2.048 / baris) | **0** / 1.350 | **0** / 169 | **0** / 169 |
| LIGHT (> 2.048 / baris) | **0** / 2.700 | **0** / 169 | **0** / 169 |

- Percakapan terpanjang berisi **1.700 token** (NPC train). Untuk LIGHT, percakapan terpanjang 868 token (train).
- Dengan max sequence 2.048, tidak ada percakapan yang terpotong. Daftar ID yang melebihi batas tetap dicatat di `rows_over_2048_ids` pada statistik, dan saat ini daftarnya kosong.
- Hitungan pasti ini sama persis dengan perkiraan sebelumnya (konten + 5 token per pesan). Artinya, tokenisasi tidak menggabungkan token melewati batas template.

## Serah terima (untuk DATA-04)

- **Darel** menerima `*_train.jsonl` dan `*_valid.jsonl`. Validasi dipisah per sumber agar pemilihan checkpoint bisa per sumber. Data LIGHT hanya boleh dipakai lokal (keputusan 3 DATA-02).
  - **Proporsi token tidak seimbang.** NPC v2 menyumbang sekitar **73% token konten assistant train** (783.828 dari 1.073.629), walaupun barisnya hanya **33%** (1.350 dari 4.050). Penyebabnya, percakapan NPC rata-rata 16 pesan dengan sekitar 581 token assistant per baris, sedangkan LIGHT sekitar 107 token.
  - **Anggaran dan proporsi token adalah keputusan training (ML-02).** Termasuk di dalamnya aturan sampling dua sumber, pembobotan, dan giliran mana yang ikut loss. DATA-03 sengaja **tidak** mengubah komposisi untuk menyeimbangkan token. Split mengikuti target jumlah percakapan di rancangan.
  - **Max sequence 2.048:** tidak ada percakapan yang melebihinya (maksimum 1.700), sehingga truncation tidak memotong data mana pun. Lihat tabel di atas.
- **Yasser** menerima `*_test.jsonl` (338 unit) setelah dikunci di DATA-04. Pakai `opening_only_ids` untuk memisahkan 3 baris pembuka LIGHT di test.
- **Debby:** tidak ada perubahan format `system` dari DATA-02.

## Validator dan tes

- **`validate.py --final`** menolak split `unassigned` dan baris yang split-nya tidak sesuai nama berkas (`<sumber>_<train|valid|test>.jsonl`). Semua berkas divalidasi bersama, sehingga `example_id` yang sama di dua split terdeteksi. Mode default tidak berubah.
- **`split.py` dirancang semua atau tidak sama sekali.**
  - Enam JSONL, manifest, dan statistik disiapkan sebagai berkas sementara dan divalidasi, termasuk pengecekan bahwa source dan split setiap baris sesuai berkas.
  - Audit K1–K6 harus 0. Setelah itu semua berkas diganti bersamaan memakai `atomic.commit_all`, yang juga dipakai `normalize.py`.
  - Exit 1 tanpa traceback dan tanpa berkas yang berubah terjadi jika: input hilang, kosong, JSON rusak, salah tipe, SHA tidak cocok, format `system` tidak dikenal, target tidak tercapai, audit menemukan overlap, atau penulisan gagal.

Hasil pada 6 Desember 2026:

- **`unittest`: 80/80 lulus.** Tes baru `test_split.py` (28 tes, fixture sintetis) mencakup:
  - determinisme dan pengaruh seed;
  - satu karakter NPC hanya di satu split, normalisasi nama, dan pemangkasan train yang mengutamakan baris terpotong;
  - kelebihan test/valid dibuang dan tidak dipindah ke train;
  - LIGHT tetap di split resmi, pemblokiran persona persis dan mirip, dedup perspektif, dan `opening_only_ids`;
  - satu keluaran gagal (ganti berkas atau validasi) sehingga semua berkas lama tetap utuh;
  - audit menangkap kebocoran saat pemblokiran dimatikan;
  - 8 kelompok input buruk;
  - validator `--final`;
  - `render_chat` sesuai format template Qwen;
  - regresi audit lengkap (review Darel PR #4), dengan rincian di bawah.
- **Regresi audit lengkap** (`ExhaustiveAudit`, 4 tes):
  - Pasangan sintetis dialog (Jaccard 0,67) dan persona (Jaccard 0,69) yang shingle bersamanya muncul di 62 dokumen harus ditandai jika berada di split berbeda.
  - Pasangan yang sama di dalam satu split hanya dilaporkan.
  - Jalan pintas rasio ukuran harus memberi hasil yang sama dengan brute force.
  - Pada audit lama, 3 tes pertama gagal (`AssertionError: 0 != 1`, `FAILED (failures=3)`), dan semuanya lulus setelah perbaikan.
- **Determinisme:** dua kali menjalankan `split.py` menghasilkan SHA-256 yang identik untuk keenam JSONL, manifest (`ff7450f2…`), dan statistik (`c3f895fc…`).
  - Keenam JSONL sama dengan run sebelumnya, karena revisi audit tidak mengubah split.
  - Pada manifest hanya teks kriteria yang berubah (`candidate_search`, `K5_dialog_near`, dan `final_audit` yang baru).
  - Pada statistik hanya bagian `audit` yang berubah.
- **`validate.py --final data/splits/*.jsonl`:** 4.726 baris, 0 ditolak, 0 pelanggaran split, exit 0.
- **`check_no_light_text.py`:** semua berkas di `data/audit`, `data/scripts`, dan `data/tests` bersih, dan kontrol positif terdeteksi.
- **`git check-ignore`:** memastikan `data/splits/` diabaikan Git.

## Reproduksi

Gunakan venv dan `PY` seperti di [DATA-01](DATA-01-audit.md#reproduksi), lalu jalankan `pip install -r data/requirements-audit.txt` (kini termasuk `tokenizers`). Unduhan `tokenizer.json` memerlukan jaringan dan disimpan di `data/raw/` (diabaikan Git). Tanpa jaringan, split tetap terbentuk, dan statistik token diganti dengan jumlah kata dan karakter serta alasannya.

```bash
$PY -I -m unittest discover -s data/tests -v
$PY -I data/scripts/split.py                       # exit 1 jika input/target/audit gagal
$PY -I data/scripts/validate.py --final data/splits/*.jsonl
$PY -I data/scripts/check_no_light_text.py data/audit/*.md data/audit/*.json data/scripts/*.py data/tests/*.py data/tests/fixtures/*.jsonl
```
