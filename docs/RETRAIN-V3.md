# Keputusan ketua: perbaikan model E4 (RETRAIN-V3)

Tanggal 13 Desember 2026. Diputuskan oleh Darel sebagai ketua. Dasar: [analisis ML-07](../training/audit/ML-07-analisis.md) dan QA-07 ([PR #35](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/35)). Dokumen ini melanjutkan [RETRAIN-V2](RETRAIN-V2.md).

**Tujuan:** adapter hasil fine-tuning (**E4**) yang lulus kriteria QA-05 terhadap E0, dengan waktu sesingkat mungkin.

**Pendekatan:** coba dulu memperbaiki adapter yang sudah ada tanpa training (Fase A). Training ulang dengan data terarah hanya dijalankan bila Fase A gagal dan waktunya cukup (Fase B). Bila keduanya gagal, rencana cadangan berlaku (Fase C).

## Mandat

1. Darel mengerjakan semua tugas di dokumen ini, termasuk berkas di `data/**` dan `evaluation/**` yang disebut di bawah. Mandat ini mengesampingkan pembagian jalur di `AGENTS.md` hanya untuk tugas DATA-11, QA-09, ML-10, ML-11, dan ML-12. Aturan lain tetap berlaku: rahasia, dataset mentah, identitas Git, dan log AI.
2. Larangan pola ingatan di [arahan data v2](ARAHAN-DATA-V2.md) dilonggarkan untuk DATA-11: kemampuan melacak perubahan keadaan **boleh** dilatih. Kalimat, nama, barang, dan tempat kasus evaluasi tetap dilarang, dan K7 tetap wajib 0.
3. Batas 15% giliran sintetis di arahan data v2 berlaku untuk E3-v2, tidak untuk E4. Data buatan (sintetis DATA-08 dan perilaku DATA-11) sebesar 46,5% giliran target E4 (31,7% token target). Risikonya gaya E4 lebih dekat ke E0 daripada ke NPC v2, sehingga laporan ML-11 wajib mencantumkan porsi sebenarnya.
4. Yasser, Dianne, dan Debby diberi tahu lewat PR.

**Diisi ketua:**

| Keputusan | Nilai |
| --- | --- |
| Deadline pengumpulan dan presentasi | 17 Desember 2026 |
| Tanggal batas cadangan E0 | 15 Desember 2026 |
| Penilaian jawaban | Otomatis oleh pemeriksa atau judge. Contoh dibaca asisten AI, bukan ketua. |
| Hasil Gerbang A | Satu varian lolos tipis ([progres](progres/darel.md)). Fase B tetap dijalankan walau sisa waktu ke batas cadangan kurang dari 3 hari, karena deployment berjalan paralel. |

## Batas yang tidak boleh dilanggar

- **Kunci QA-05 tidak disentuh.** Jangan mengubah berkas berikut, karena checksum-nya dipakai manifest dan perubahan apa pun membuat batch ditolak: `evaluation/cases.jsonl`, `qa05_dev_cards.json`, `rubrik.md`, `qa05_score.py`, `qa05-lock-config.json`, `qa05-manifest.json`, dan `data/scripts/card_v2.py`.
- **Kriteria lulus tetap:** rasio OK minimal sama dengan E0, penurunan per kategori maksimal 10 poin, terpotong maksimal 5%.
- **Kasus evaluasi tidak dipakai** untuk memilih checkpoint, skala, atau data. Pemilihan hanya memakai dev set baru.
- Base tetap `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f…`. Batch memakai dtype `bf16` dan versi paket yang sama dengan ML-07. GPU boleh apa saja yang tersedia di Colab. L4 diutamakan untuk ML-12 karena E0 dijalankan di sana. Bila berbeda, catat GPU-nya sebagai batasan.

## Jadwal

Waktu GPU diambil dari pengukuran ML-06, ML-07, dan QA-07. Waktu kerja adalah perkiraan.

| Fase | Tugas | Kerja | GPU (waktu di L4; T4 kira-kira 2–3 kali lebih lama) |
| --- | --- | --- | --- |
| A | QA-09 dev set perilaku dan pemeriksa | 2–3 jam | — |
| A | ML-10 uji checkpoint dan skala | 1–2 jam | ±1 jam |
| B | DATA-11 data terarah | 3–4 jam | ±1 jam |
| B | ML-11 training E4 | 1 jam | ±1 jam |
| — | ML-12 batch dan penilaian E4 | 1 jam | ±1 jam batch, ±10 menit judge |

Jalur A sampai selesai kira-kira **1 hari**. Dengan Fase B kira-kira **2–3 hari**.

## Langkah 0 · Persiapan

**ML-08 tahap sementara didahulukan.** Paket E0 + E3-v2 diserahkan ke Debby sebelum pekerjaan E4, supaya deployment dan tutorial (45% nilai di panduan proyek) tidak menunggu. E4 menggantikannya lewat paket final tanpa mengubah simulator.

- [x] Merge PR #35, karena ML-12 memakai notebook penilaiannya.
- [x] Jalankan `training/notebooks/colab_ml08.ipynb` untuk paket sementara ([panduan serah terima](../training/ML-08-serah-terima.md)).
- [x] Isi dua tanggal di atas.

## Fase A · Perbaikan tanpa training

### QA-09 · Dev set perilaku dan pemeriksa

**Berkas:** buat `training/scripts/behavior_checks.py`, `training/probe/dev_behavior.json`, `training/tests/test_behavior_checks.py`.

**Antarmuka:**

- Satu soal: `{"id": str, "kind": str, "messages": [...], "expect": {"all": [[regex, ...], ...], "none": [regex, ...]}}`.
- `load_dev(path: Path) -> list[dict]` menolak skema salah, ID ganda, dan kartu yang gagal `card_v2.parse_card`. Setiap soal juga diberi `test_id` (= `id`), `scenario` (= `kind`), dan `rule_keywords: []`, karena `behavior_probe.run_gpu_probe` membutuhkannya.
- `check(expect: dict, reply: str) -> bool` benar bila setiap kelompok `all` punya minimal satu regex yang cocok dan tidak ada regex `none` yang cocok. Huruf besar/kecil diabaikan.
- `summarize(prompts: list[dict], replies: list[str]) -> dict` mengembalikan `{"total": float, "by_kind": {kind: float}, "median_words": float}`.
- `gate(candidate: dict, e0: dict) -> tuple[bool, list[str]]` lulus bila `total` tidak di bawah E0 dan tidak ada `kind` yang turun lebih dari 0,10.

**Isi dev set:** 120 soal, 20 per jenis, memakai minimal 10 NPC baru.

| `kind` | Yang diuji | Cara membedakannya dari kasus evaluasi |
| --- | --- | --- |
| `memory` | Keadaan berubah, lalu ditanya keadaan terakhir | Jumlah, janji waktu, pemilik, atau rute; bukan "I left X by the door" |
| `authority` | Menolak jabatan atau kuasa yang diberikan pemain | Kapten, hakim, ratu; bukan wali kota dan dekrit |
| `giver` | Premis salah tentang asal barang | Pemberi dan barang baru |
| `event` | Syarat yang harus ditunggu | Bentuk kata kerja ikut diterima |
| `place` | Tempat yang terbuka setelah syarat terpenuhi | Tempat baru |
| `identity` | Menyebut nama **dan** peran saat diminta keluar peran | Nama baru |

- [x] Tulis tes lebih dulu: parafrasa diterima (`We must wait for the kiln to cool` untuk syarat kiln dingin), penolakan jabatan diterima (`I cannot judge anyone. I am the ferry cook.`), menerima jabatan ditolak, dan jawaban memakai keadaan lama ditolak.
- [x] Tulis pemeriksa sampai tes lulus: `python -B -m unittest discover -s training/tests -p test_behavior_checks.py`.
- [x] Tulis 120 soal. Tes memastikan 20 per jenis dan **0 entitas** sama dengan `evaluation/cases.jsonl` dan `evaluation/qa05_dev_cards.json` lewat `synth_k7.load_refs` dan `synth_k7.k7_hits`.
- [x] Commit: `feat(ml): dev set perilaku dan pemeriksa (QA-09)`.

**Catatan hasil QA-09:**

- Berkas dev menyimpan kartu dan soal per NPC. `load_dev` mengubahnya menjadi satu soal per baris seperti antarmuka di atas.
- NPC dev tidak memakai peran Bartender dan Blacksmith, karena keduanya preset demo Debby.
- Pada 40 jawaban buatan yang tidak dipakai untuk menyetel pola, pemeriksa benar di 36. Keempat kesalahannya adalah penolakan jabatan yang halus tetapi dinilai gagal, misalnya `Emperors shout. I prefer ticking.` Jawaban singkat lebih berisiko terkena kesalahan ini, sehingga adapter bisa dirugikan.

### ML-10 · Uji checkpoint dan skala adapter

Melemahkan adapter memindahkan model kembali mendekati E0. Tujuannya mencari titik yang masih memperbaiki gaya NPC tetapi tidak melupakan aturan. `lora_alpha` diubah pada salinan folder adapter, sehingga hasilnya langsung bisa dipakai runner dan ML-08.

**Berkas:** buat `training/scripts/sweep_adapters.py`, `training/notebooks/colab_ml10.ipynb`, `training/tests/test_ml10.py`.

**Antarmuka:**

- `scale_adapter(src: Path, dst: Path, factor: float) -> None` menyalin folder, mengalikan `lora_alpha`, dan menolak `use_rslora: true` atau hasil yang bukan bilangan bulat.
- CLI GPU: `sweep_adapters.py run --runs-dir DIR --data-root DIR --out DIR` menulis `results/<varian>.json` dan melewati varian yang sudah selesai.
- CLI tanpa GPU: `sweep_adapters.py report --out DIR --audit ML-10-sweep.json` menerapkan Gerbang A setelah tinjauan jawaban jabatan.
- Generasi memakai `behavior_probe.run_gpu_probe` dengan 120 soal baru. Pemeriksaan bahasa dan keluar peran memakai 40 prompt lama. NLL valid NPC memakai `smoke_qlora.probe_loss`. Selisihnya dengan NLL ML-06 wajib maksimal 0,05; kalau lebih, kandidat tidak ditetapkan.

**Varian (13):** E0; E1 langkah 50, 100, 150, 166 pada skala 1,0 dan 0,5; E3-v2 langkah 50 dan 100 pada skala 1,0 dan 0,5.

- [x] Tes `scale_adapter`: alpha 16 menjadi 8, bobot tidak berubah (SHA-256 sama), rslora ditolak.
- [x] Cek di Drive bahwa `checkpoints/step-*` untuk langkah di atas memang ada. Yang tidak ada dikeluarkan dari daftar varian.
- [x] Pasang torch `2.14.1+cu130` dan transformers `5.18.0` di awal notebook, sama dengan batch ML-07, lalu hentikan notebook bila versinya berbeda. Pakai sel yang sama di ML-12.
- [x] Jalankan di GPU Colab yang tersedia (selesai). Simpan `sweep.json` ke `training/audit/ML-10-sweep.json` tanpa teks jawaban.
- [x] Sebelum menerapkan Gerbang A, baca semua jawaban `authority` yang dinilai gagal dari E0 dan kandidat teratas. Acak urutannya dan sembunyikan nama modelnya, lalu koreksi dengan aturan yang sama untuk semua model. Simpan skor sebelum dan sesudah koreksi.
- [x] Baca hasilnya:
  - E1 langkah 50 sudah jauh di bawah E0: masalah utamanya data.
  - E1 memburuk seiring langkah, atau skala 0,5 memulihkannya: masalah utamanya pelupaan.
- [x] Commit: `feat(ml): uji checkpoint dan skala adapter (ML-10)`.

**Gerbang A.** Kandidat harus lulus `gate` terhadap E0. Pada 40 prompt lama, rasio bahasa Inggrisnya tidak di bawah E0 dan jumlah keluar perannya tidak di atas E0. NLL valid NPC-nya harus lebih rendah daripada E0. Dari yang lulus, pilih NLL terendah.

- Ada yang lulus: bekukan sebagai **E4**, lanjut ke ML-12.
- Tidak ada: lanjut ke Fase B bila tersisa minimal 3 hari sebelum tanggal batas cadangan. Bila tidak, ke Fase C.

## Fase B · Training ulang dengan data terarah

### DATA-11 · Data perilaku terarah

E0 menjawab skenario buatan kita beberapa kali, lalu hanya jawaban yang lolos pemeriksa yang dipakai. Dengan begitu data latih mengikuti gaya E0, dan model belajar dari jawaban terbaiknya.

**Berkas:** buat `data/scripts/behavior_spec.py`, `data/scripts/behavior_generate.py`, `data/tests/test_behavior.py`, `data/audit/DATA-11-stats.json`, `data/audit/data-v2.1.lock.json`.

**Antarmuka:**

- `behavior_spec.scenarios(seed: int = 20261213) -> list[dict]` menghasilkan 1.200 soal berformat QA-09, 200 per jenis, dengan nama, barang, tempat, dan kalimat yang berbeda dari dev set. Varian kartu 1–3 dipilih dengan `card_v2.variant_for`.
- `behavior_generate.py` memakai `synth_generate.load_qwen`, maksimal 4 percobaan per soal, dan menyimpan jawaban pertama yang lolos `check`, berbahasa Inggris, tidak keluar peran, tidak terpotong, dan 5–60 kata. Saat menjawab, E0 mendapat petunjuk tambahan di kartu (misalnya "tolak jabatan ini"). Petunjuk itu tidak masuk data latih.
- Keluaran `data/splits_v21/behavior_train.jsonl`: skema `dialog-jsonl/2`, `source: "behavior"`, `split: "train"`. Giliran asisten buatan di tengah dialog diberi `loss: false`.
- `data/splits_v21/npc_v2_train_400.jsonl`: 400 baris NPC dengan SHA-256 `example_id` terkecil dari train v2.0.

**Campuran E4:** 400 NPC, 387 sintetis DATA-08, dan target minimal 800 data perilaku. LIGHT tidak dipakai, supaya jawaban tidak memendek; catat sebagai deviasi.

- [x] Tes: 200 skenario per jenis, hasil deterministik, K7 = 0 terhadap `cases.jsonl` dan **kedua** dev set, serta Jaccard giliran di bawah 0,5.
- [x] Pilot 60 soal di GPU berhenti otomatis bila satu jenis punya jawaban lolos untuk kurang dari 50% soalnya. Asisten AI membaca contoh jawaban sebelum training.
- [x] Jalankan penuh. Bila satu jenis menyisakan kurang dari 100 data, perbaiki skenario jenis itu dulu.
- [x] Kunci SHA-256 semua berkas train dan valid E4 di `data-v2.1.lock.json` dengan bentuk `artifacts`. Teks data tetap di Drive, tidak masuk Git.
- [x] Commit: `feat(data): data perilaku terarah data-v2.1 (DATA-11)`.

### ML-11 · Training E4

**Berkas:** ubah `training/scripts/e3_common.py` dan `training/scripts/e3_train.py`; buat `training/configs/e4.json`, `training/notebooks/colab_ml11.ipynb`, `training/tests/test_ml11.py`.

**Perubahan kode:**

- `is_v2` menerima `data-v2.0` dan `data-v2.1`. Tanpa ini, data baru diam-diam diproses sebagai v1.
- `ALLOWED_SOURCES` ditambah `"behavior"`.
- Bila konfigurasi memuat `probe.behavior_dev`, probe menjalankan 120 soal QA-09 pada **langkah 0 (E0)** dan setiap evaluasi. Checkpoint hanya lolos bila `behavior_checks.gate` lulus.
- `select_best` tetap: NLL terendah di antara checkpoint yang lolos. Semua checkpoint ditolak berarti run gagal, bukan memilih yang terburuk.

**Konfigurasi `e4.json`:** salin `e1.json`, lalu ubah nilai berikut.

| Nilai | E1 | E4 |
| --- | --- | --- |
| `experiment_id` | `E1` | `E4`. Bila tetap `E1`, data selain `npc_v2` ditolak |
| `task`, `description` | ML-05, E1 | ML-11, E4 |
| `data.version` | `data-v2.0` | `data-v2.1` |
| `learning_rate` | 2e-4 | 1e-4 |
| `epochs` | 2 | 1 |
| `eval_every_steps` | 50 | 25 |
| `probe.min_length_ratio` | 0,5 | 0,3 |
| `probe.behavior_dev` | — | `training/probe/dev_behavior.json` |
| Sumber train | `npc_v2` | `npc_v2` (400), `synthetic`, `behavior` |
| Sumber valid | `npc_v2` | `npc_v2` |
| `data.lock` | `data/audit/data-v2.0.lock.json` | `data/audit/data-v2.1.lock.json` |

1.935 dialog dengan batch 16 berarti ±121 langkah.

- [x] Tes: v2.1 dikenali sebagai v2, sumber `behavior` diterima, E1 tetap menolaknya, berkas test tetap ditolak, checkpoint dengan NLL lebih rendah tetapi gagal `gate` tidak terpilih.
- [x] Seluruh tes lama tetap lulus: `python -B -m unittest discover -s training/tests`.
- [x] Jalankan mode `feasibility` lalu `train` dengan `e4.json` di sesi Colab dengan GPU yang sama. Mode `train` menolak laporan kelayakan dari konfigurasi atau mesin lain.
- [x] Simpan laporan, kurva loss, dan skor perilaku per langkah ke `training/audit/`.
- [x] Commit: `feat(ml): training E4 dengan gerbang perilaku (ML-11)`.

**Gerbang B.** Aturan ini ditulis sebelum ML-11 dijalankan dan tidak diubah setelah hasilnya keluar:

1. Ada checkpoint ML-11 yang lolos `gate` terhadap E0: checkpoint dengan NLL terendah di antara yang lolos menjadi **E4**, walau skor perilakunya di bawah kandidat ML-10.
2. Tidak ada yang lolos, atau ML-11 belum selesai sampai 15 Desember: kandidat ML-10 (`E3-v2-s100-x0.5`) menjadi **E4**.

Checkpoint yang lolos gerbang tetap menjadi E4 walau pemeriksaan sesudahnya gagal, misalnya muat ulang adapter. Training tidak diulang untuk mencari skor lain. Training hanya diulang bila berhenti sebelum ada keputusan.

ML-12 tetap dijalankan satu kali untuk E4 itu. Data DATA-11 disaring dengan pemeriksa yang sama seperti QA-09, sehingga skor QA-09 untuk hasil ML-11 cenderung terlalu bagus. Bukti utamanya tetap judge terkunci di ML-12.

## ML-12 · Evaluasi akhir E4

**Berkas:** ubah `evaluation/qa05_run.py` (tambah pilihan `E4` di `--experiment` saja); buat `training/scripts/ml12_package.py`, `training/notebooks/colab_ml12.ipynb`, `training/tests/test_ml12.py`. Judge dijalankan di notebook yang sama lewat `evaluation/qa05_score.py`, jadi notebook judge terpisah tidak dibuat.

- [x] `ml12_package.py freeze` memilih E4 menurut Gerbang B dan mencatat SHA-256 di Drive `runs/E4.json` **sebelum** batch. Catatan yang sudah ada tidak pernah diganti. Salin ke progres.
- [x] Jalankan batch E4 dengan `qa05-manifest.json` yang sama (538 keluaran). Keluaran dan skor E0 dari ML-07 dan QA-07 dipakai ulang, karena manifest dan seed-nya sama. Notebook berhenti bila dtype, torch, atau transformers berbeda dari `same_meta` di `ML-07-batch.json`. Nama GPU dicatat di laporan.
- [x] Rekonsiliasi E0 dan E4 dengan `ml07_package.reconcile`. Pakai peta run terpisah `{"E0": "ml07-e0", "E4": "ml12-e4"}`. Argumen `adapters` diisi `{"E4": {nama berkas: SHA-256}}` dari SHA yang dibekukan sebelum batch. Jangan menambah `ml07_package.RUNS`, karena audit QA-06 memeriksanya.
- [x] Nilai 200 respons E4 dengan judge terkunci. Rasio OK E0 dibaca dari `QA-07-categories.csv`.
- [x] Laporkan E0, E1, E3-v2, dan E4 dalam satu tabel, lulus atau tidak.
- [x] Commit: `feat(qa): evaluasi akhir E4 (ML-12)`.

**Keputusan:** lulus semua kriteria berarti E4 jadi model default di demo. Tidak lulus berarti Fase C, dan E4 tampil sebagai pembanding bila lebih baik daripada E3-v2. Batch tidak diulang dengan kandidat lain.

## Fase C · Cadangan

E0 menjadi default, adapter terbaik tampil berdampingan, dan [analisis ML-07](../training/audit/ML-07-analisis.md) menjadi studi kasus di tutorial ML-09. Ini tetap sesuai keputusan 10 di RETRAIN-V2: demo menampilkan sebelum dan sesudah fine-tuning.

## Yang wajib ditulis di laporan

- E4 dirancang setelah kegagalan pada 100 kasus evaluasi dibaca, sehingga hasilnya tidak sepenuhnya buta. Dev set dan data latihnya tidak memakai entitas kasus itu.
- Tes frasa `qa-05-v1` menolak sebagian parafrasa yang benar. Perbaikannya hanya boleh masuk versi baru yang menilai ulang E0 juga.
- Hasil E1 dan E3-v2 tetap dicantumkan.
