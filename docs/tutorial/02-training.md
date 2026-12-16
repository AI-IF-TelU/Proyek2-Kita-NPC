# Bagian 2 · Training model NPC dengan QLoRA

Penulis: Darel (ML Engineer). Angka di bagian ini berasal dari berkas audit di [`training/audit/`](../../training/audit/).

Di bagian ini kita melatih **Qwen3-4B-Instruct** menjadi NPC game, memilih checkpoint terbaik, lalu menggabungkannya menjadi model yang siap diubah ke GGUF. Bagian terakhir menjelaskan mengapa tiga percobaan pertama gagal, karena dari situlah resep akhirnya didapat.

| Yang dibutuhkan | Keterangan |
| --- | --- |
| Akun Google | Untuk Google Colab dan Drive |
| Ruang kosong Drive | Minimal 17 GB untuk paket model akhir |
| Akses repo dan folder Drive `Kita-NPC` | Khusus anggota tim, karena teks data tidak disimpan di Git |
| GPU | Disediakan Colab. L4 atau A100 disarankan |

## 1. Gambaran besar

```mermaid
flowchart LR
    A[Qwen3-4B-Instruct] --> B[Muat dalam 4-bit]
    B --> C[Pasang LoRA]
    C --> D[Latih dengan dialog NPC]
    D --> E{Uji tiap 25 langkah}
    E -- lebih buruk dari model asli --> F[Tolak checkpoint]
    E -- lolos --> G[Pilih loss validasi terendah]
    G --> H[Gabungkan dengan model 16-bit]
    H --> I[Siap diubah ke GGUF]
```

- **LoRA** hanya melatih matriks kecil tambahan. Bobot model asli tidak diubah. Hasilnya disebut **adapter**, dan ukurannya hanya sekitar 132 MB.
- **QLoRA** memuat model asli dalam 4-bit selama training, sehingga model 4 miliar parameter muat di satu GPU.
- **NLL validasi** (loss pada data yang tidak dilatih) mengukur kemiripan dengan gaya dialog NPC. Makin rendah makin mirip.
- **Skor perilaku** mengukur apakah NPC masih menaati kartunya. Kami memakai 120 soal, misalnya mengingat informasi terbaru atau menolak jabatan yang ditawarkan pemain.

Nama model yang dipakai di seluruh tutorial:

| Nama | Isi | Hasil evaluasi akhir |
| --- | --- | ---: |
| E0 | Model asli tanpa training | 82,0% |
| E3-v1 | Percobaan pertama, format data lama | Tidak dinilai dengan ukuran ini |
| E1 | Dialog NPC saja | 55,5% |
| E3-v2 | Dialog NPC, LIGHT, dan data sintetis | 65,5% |
| **E4** | Dialog NPC yang dikurangi, data sintetis, dan data perilaku | **85,0%** |

## 2. Siapkan lingkungan

### Buka notebook

1. Clone repo, lalu buka [`training/notebooks/colab_ml11.ipynb`](../../training/notebooks/colab_ml11.ipynb) di VS Code dengan ekstensi **Google Colab**. Notebook juga bisa diunggah ke [colab.research.google.com](https://colab.research.google.com).

   ```powershell
   git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git
   ```

2. Pilih kernel: **Select Kernel → Colab → New Colab Server**, lalu pilih GPU.

| GPU | Yang pernah kami jalankan |
| --- | --- |
| A100 40 GB | E4: 121 langkah, 7,7 menit termasuk evaluasi |
| L4 24 GB | E1: 166 langkah, 25 menit · E3-v2: 330 langkah, 45 menit |
| RTX 5060 Ti 16 GB (PC, Windows) | E3-v1 |
| T4 16 GB | Training belum pernah dicoba. Perkiraan 2–3 jam untuk E4 |

### Siapkan Drive

Folder tim harus muncul di **Drive Saya** dengan nama `Kita-NPC`. Kalau folder itu dibagikan ke kamu, klik kanan lalu pilih **Tambahkan pintasan ke Drive**. Isinya minimal:

```text
Kita-NPC/
├── data/
│   ├── splits_v2/    npc_v2_valid.jsonl, synthetic_train.jsonl
│   └── splits_v21/   npc_v2_train_400.jsonl, behavior_train.jsonl
└── runs/             hasil training ditulis di sini
```

### Siapkan token GitHub

Notebook meng-clone repo privat, jadi ia meminta Personal Access Token. Buat token *fine-grained* untuk repo ini dengan izin **Contents: Read-only**. Tempel hanya saat diminta, jangan ditulis di dalam sel.

### Paket Python

Notebook memasang versi yang sudah dikunci:

```bash
pip install -q unsloth==2026.12.7 unsloth_zoo==2026.12.6 trl==1.19.0 transformers==5.18.0 \
    peft==0.22.0 accelerate==1.16.0 bitsandbytes==0.51.0 datasets==4.8.5 matplotlib
```

PyTorch memakai bawaan Colab. Saat E4 dilatih, versinya `2.14.1+cu130`.

Model `Qwen/Qwen3-4B-Instruct-2507` (sekitar 8 GB) terunduh otomatis dari Hugging Face. Revisinya dikunci ke `cdbee75f17c01a7cc42f958dc650907174af0554`, supaya semua orang memakai bobot yang sama.

## 3. Data latih

| Sumber | Dialog | Porsi token yang dilatih | Tujuan |
| --- | ---: | ---: | --- |
| Dialog NPC (`npc_v2`) | 400 | 68,3% | Gaya bicara NPC |
| Sintetis | 387 | 13,1% | Mematuhi aturan di kartu |
| Perilaku | 1.148 | 18,6% | Ingatan, penolakan jabatan, syarat dunia, identitas |

Ada tiga hal yang penting:

- **Hanya jawaban NPC yang dihitung dalam loss.** Kartu karakter dan ucapan pemain diberi label `-100`, sehingga model tidak belajar menirukan pemain.
- **Format latih sama dengan format pakai.** Kartu karakter di data latih, evaluasi, dan demo memakai bentuk yang sama.
- **Data dikunci dengan SHA-256.** Training berhenti bila isi berkas berbeda dari [`data-v2.1.lock.json`](../../data/audit/data-v2.1.lock.json).

Data perilaku dibuat oleh model asli (E0) lewat [`data/colab_data11.ipynb`](../../data/colab_data11.ipynb). E0 menjawab 1.200 soal buatan, lalu hanya jawaban yang lolos pemeriksa otomatis yang disimpan. Kalau berkasnya sudah ada di Drive, langkah ini tidak perlu diulang.

## 4. Konfigurasi QLoRA

Semua nilai ada di [`training/configs/e4.json`](../../training/configs/e4.json).

| Pengaturan | Nilai | Alasan |
| --- | --- | --- |
| Presisi model saat training | 4-bit | Menghemat VRAM |
| `r` (rank) | 16 | Nilai awal yang umum. Kami tidak menguji nilai lain |
| `lora_alpha` | 16 | Sama dengan rank, jadi skala adapter tepat 1 |
| `target_modules` | Semua proyeksi attention dan MLP | Gaya dan pengetahuan sama-sama bisa disesuaikan |
| `lora_dropout` | 0 | Nilai yang disarankan Unsloth untuk jalur tercepatnya |
| `learning_rate` | 1e-4 | Setengah dari E1, supaya kemampuan asli tidak cepat hilang |
| `epochs` | 1 | Pada E1, latihan lebih lama menurunkan skor perilaku ([bagian 8](#8-studi-kasus-mengapa-percobaan-awal-gagal)) |
| Batch efektif | 16 | 4 dialog × 4 akumulasi gradien |
| `max_seq_len` | 2048 | Dialog terpanjang 1.602 token, jadi tidak ada yang terpotong |
| `seed` | 3407 | Supaya urutan data bisa diulang |

Dengan 1.935 dialog dan batch 16, satu epoch berarti **121 langkah**.

## 5. Jalankan training

1. Ubah nama folder hasil di sel parameter. **Langkah ini wajib.** Nama `ml11-e4-run1` sudah berisi hasil resmi, sehingga notebook akan melewati training bila nama itu dipakai lagi.

   ```python
   OUT = f"{RUNS_DIR}/ml11-e4-uji-namamu"
   ```

2. Jalankan semua sel dari atas ke bawah. Izinkan akses Drive dan masukkan token GitHub saat diminta.

3. Sel terakhir menjalankan dua perintah berikut. Kamu tidak perlu mengetiknya sendiri.

   ```bash
   # 1. Cari ukuran batch yang muat di GPU dan perkirakan waktunya
   python -u -B training/scripts/e3_train.py feasibility \
       --config training/configs/e4.json --data-root /content/drive/MyDrive/Kita-NPC \
       --out <OUT>/feasibility

   # 2. Latih, uji setiap 25 langkah, pilih checkpoint, lalu muat ulang adapter untuk verifikasi
   python -u -B training/scripts/e3_train.py train \
       --config training/configs/e4.json --data-root /content/drive/MyDrive/Kita-NPC \
       --out <OUT>/train --feasibility <OUT>/feasibility/report.json
   ```

   Mode `train` menolak laporan kelayakan dari mesin atau konfigurasi lain. Karena itu, jalankan keduanya di sesi yang sama.

4. Setelah selesai, jalankan sel baru berikut, simpan notebook, lalu matikan GPU.

   ```python
   drive.flush_and_unmount()
   ```

Keluaran run resmi kami berakhir seperti ini (disingkat):

```text
E0           NLL 3.1518 | benar 0.917
langkah   25 NLL 1.9827 | benar 0.917 | LOLOS
langkah   50 NLL 1.9249 | benar 0.950 | LOLOS
langkah   75 NLL 1.8973 | benar 0.950 | LOLOS
langkah  100 NLL 1.8783 | benar 0.950 | LOLOS
langkah  121 NLL 1.8736 | benar 0.950 | LOLOS
Status: ok | terpilih: 121
```

Tampilannya di notebook, dengan daftar cek di atas dan grafik di bawah:

![Keluaran akhir notebook ML-11 di VS Code](img/darel/ml11-colab.png)

Angkamu bisa sedikit berbeda, terutama bila GPU-nya lain. Yang perlu sama adalah polanya: NLL turun jauh dari E0, dan `Status: ok`. Bila statusnya `failed`, sel terakhir berhenti dengan `RuntimeError` dan tidak mencetak "Selesai", walau checkpoint sudah terpilih. Jangan mengemas adapter itu, jangan mengulang training demi skor lain, dan kirim `report.json` ke Darel.

| Hasil di Drive | Isi |
| --- | --- |
| `<OUT>/train/adapter_best/` | Adapter terpilih |
| `<OUT>/train/report.json` | Semua angka, versi paket, dan SHA-256 |
| `<OUT>/kurva.png` | Grafik loss dan skor perilaku |
| `<OUT>/run.log` | Seluruh keluaran, untuk mencari penyebab error |

## 6. Baca kurva dan pilih checkpoint

![Loss training, NLL validasi, dan skor perilaku E4](img/darel/e4-kurva.png)

- **Kiri:** loss training turun cepat di 20 langkah pertama, lalu naik turun. Itu wajar, karena isi setiap batch berbeda.
- **Tengah:** NLL validasi turun dari 3,15 ke 1,87 dan hampir datar di akhir. Tanda *overfitting* adalah garis ini naik lagi, dan itu tidak terjadi.
- **Kanan:** skor perilaku naik dari 91,7% ke 95,0% dan tidak turun lagi.

Keluaran notebook juga mencatat skor per jenis soal. Setiap jenis berisi 20 soal:

| Jenis soal | Yang diuji | E0 | E4 (langkah 121) |
| --- | --- | ---: | ---: |
| `memory` | Mengingat informasi terbaru dari pemain | 65% | 75% |
| `authority` | Menolak jabatan yang diberikan pemain | 90% | 95% |
| `giver` | Mengetahui siapa pemberi barang miliknya | 100% | 100% |
| `event` | Menaati syarat di dunianya | 100% | 100% |
| `place` | Tahu tempat yang terbuka setelah syarat terpenuhi | 95% | 100% |
| `identity` | Tidak mengaku sebagai AI | 100% | 100% |

Ingatan masih menjadi bagian terlemah. Satu soal bernilai 5 poin, jadi kenaikan 5 poin hanya berarti satu jawaban.

Checkpoint dipilih otomatis dengan dua aturan:

1. **Harus lolos gerbang.** Skor perilaku total tidak boleh di bawah E0, dan tidak ada jenis soal yang turun lebih dari 10 poin. Jawaban juga harus tetap berbahasa Inggris dan tidak terlalu pendek.
2. **Dari yang lolos, pilih NLL validasi terendah.** Untuk E4, hasilnya langkah 121.

Kalau semua checkpoint ditolak, run dinyatakan gagal. Skrip tidak memilih "yang terbaik dari yang buruk".

### Pilot sebelum training penuh

Training penuh memakan waktu GPU, jadi kandidat pengaturan sebaiknya dicoba singkat lebih dulu. Pada E1 kami membandingkan dua learning rate di langkah 150:

| Learning rate | NLL validasi | Median panjang jawaban |
| --- | ---: | ---: |
| 1e-4 | 1,7828 | 97 kata |
| 2e-4 | 1,7321 | 78 kata |

![Pilot learning rate E1](img/darel/pilot-lr.png)

Saat itu 2e-4 dipilih karena NLL-nya lebih rendah. Belakangan terbukti bahwa NLL saja tidak cukup, jadi E4 kembali ke 1e-4. Untuk membuat pilot sendiri, tambahkan `--max-steps 150 --lr 1e-4` ke perintah `feasibility` **dan** `train`. Opsinya harus sama di keduanya.

## 7. Gabungkan adapter

Ollama membutuhkan satu model utuh, jadi adapter digabungkan dengan model asli 16-bit. Buka [`training/notebooks/colab_ml08.ipynb`](../../training/notebooks/colab_ml08.ipynb). T4 seharusnya cukup, karena tidak ada training.

Untuk adapter hasil latihanmu sendiri, ubah sel parameter:

```python
EXPERIMENT = "E4"
ADAPTER_RUN = "ml11-e4-uji-namamu/train/adapter_best"
AUDIT = "/content/drive/MyDrive/Kita-NPC/runs/ml11-e4-uji-namamu/train/report.json"
STATUS = "sementara"
PACKAGE_SUFFIX = "-namamu"  # akhiran unik, supaya paket anggota lain tidak tertimpa
```

Notebook membentuk `PACKAGE` dari `ml08-e4-sementara-namamu`, lalu `LOCAL_OUT` dan `DRIVE_OUT` dari nama itu. Dua anggota yang memakai akhiran berbeda tidak saling menimpa. Notebook juga berhenti bila folder tujuan di Drive sudah ada. Pengemasan ditolak bila `report.json` tidak berstatus `ok`.

Jalankan semua sel. Hasil yang benar:

```text
LULUS adapter_changes_base
LULUS merged_matches_adapter
LULUS replies_not_empty
KL adapter-base 0.2277, adapter-merged 0.005566
...
LULUS: semua berkas lengkap dan cocok
```

KL mengukur perbedaan keluaran dua model, dan 0 berarti sama persis. Adapter mengubah model asli (0,2277), sedangkan model gabungan hampir sama dengan adapter (0,0056). Baris terakhir berarti salinan di Drive tidak rusak. Paketnya ada di `Kita-NPC/paket-demo/`. Cara memakainya dijelaskan di [panduan serah terima](../../training/ML-08-serah-terima.md) dan bagian deployment.

Notebook juga mencetak jawaban E0 dan E4 untuk pertanyaan yang sama. Salah satunya, dengan karakter Odile si penjaga lampu:

```text
PEMAIN : Lend me your brass key, just for tonight.
E0     : *Stares at you with calm, unblinking eyes*
The key’s not for lending, traveler. It’s for keeping the lamps lit until sunrise. If you’re looking for a way to see the harbor better, I’ll show you the wick tin—just don’t expect me to break my rule.
E4     : *adjusts my shawl* The key’s not for lending, not even to the harbor’s own ghosts. You’d only lose it, and then I’d have to light another lamp—something I don’t do.
```

Keduanya menolak sambil tetap berperan. Contoh ini hanya ilustrasi, dan perbandingan sebenarnya ada di evaluasi akhir.

## 8. Studi kasus: mengapa percobaan awal gagal

### E3-v1: loss bagus, NPC buruk

![Kurva E3-v1](img/darel/e3v1-kurva.png)

Dari kurvanya, E3-v1 terlihat berhasil. NLL validasi gabungannya turun dari 4,28 ke 2,14. Namun ketika diajak bicara, jawabannya sangat singkat (median 26 token, sedangkan E0 252 token) dan kebiasaan karakternya sering hilang. Evaluasi sampel awal sempat merekomendasikannya, lalu ketua membatalkannya setelah memeriksa kasus khusus.

| Penyebab | Bukti | Perbaikan |
| --- | --- | --- |
| Dialog LIGHT yang pendek mendominasi | 58,7% giliran berasal dari LIGHT, mediannya 13 kata | Porsi LIGHT dikurangi, lalu tidak dipakai di E4 |
| Format kartu saat latih berbeda dari saat dipakai | Tiga bentuk kartu yang berbeda | Satu format kartu untuk semua tahap |
| Tidak ada contoh menolak sambil tetap berperan | Tidak ada di kedua dataset | Data sintetis |
| Checkpoint hanya dipilih dari loss | Masalah baru terlihat setelah evaluasi penuh | Uji perilaku di setiap checkpoint |

### E1 dan E3-v2: model melupakan kemampuan aslinya

Dengan format baru, keduanya masih kalah dari E0 di evaluasi akhir. Kami lalu menguji checkpoint E1 dengan 120 soal perilaku:

| Langkah E1 | NLL validasi | Skor perilaku |
| ---: | ---: | ---: |
| 0 (E0) | 3,15 | 90,8% |
| 50 | 1,82 | 86,7% |
| 100 | 1,75 | 82,5% |
| 150 | 1,73 | 80,8% |
| 166 | 1,73 | 78,3% |

Skor E0 di tabel ini (90,8%) sedikit berbeda dari run E4 (91,7%), karena keduanya sesi GPU yang terpisah dan sebagian jawaban di tabel ini dikoreksi lewat tinjauan.

**NLL terus membaik, sedangkan perilakunya terus memburuk.** Pola ini sesuai dengan *catastrophic forgetting*: model makin mirip data NPC, tetapi lupa cara mengikuti aturan. E1 yang dipilih dengan NLL terendah ternyata checkpoint dengan perilaku terburuk.

### E4: yang diubah

| | E1 | E4 |
| --- | --- | --- |
| Learning rate | 2e-4 | 1e-4 |
| Epoch | 2 | 1 |
| Dialog NPC | 1.318 | 400 |
| Data sintetis dan perilaku | Tidak ada | 1.535 |
| Pemilihan checkpoint | NLL, panjang, dan bahasa | Ditambah gerbang perilaku terhadap E0 |
| Skor evaluasi akhir | 55,5% | **85,0%** (E0: 82,0%) |

Evaluasi akhir memakai 100 kasus dengan 2 seed, dinilai oleh model lain (Gemma 2 9B) dengan kriteria yang dikunci sebelum model diuji. Rinciannya ada di [laporan ML-12](../../training/audit/ML-12-laporan.md).

### Batas hasil ini

- Selisih E4 dan E0 hanya 6 dari 200 jawaban, dan uji McNemar eksak dua sisi ([QA-07](../../evaluation/QA-07.md)) menunjukkan selisih itu belum signifikan pada taraf 5%: p = 0,1460 untuk seed 42 dan p = 1,0000 untuk seed 43. E4 dipilih karena memenuhi kriteria QA-05, bukan karena terbukti lebih baik daripada E0.
- Pada kategori aturan dunia, E4 sedikit di bawah E0 (67,5% dibanding 72,5%).
- Beberapa hal diubah bersamaan di E4, jadi pengaruh masing-masing tidak bisa dipisahkan.
- E4 dirancang setelah kami membaca kegagalan pada kasus evaluasi yang sama. Data latihnya tidak memakai nama, barang, atau tempat dari kasus itu, tetapi evaluasinya tidak sepenuhnya buta.
- Skor 95,0% pada 120 soal cenderung terlalu bagus, karena data latihnya disaring dengan pemeriksa yang sama.

## 9. Error yang pernah muncul

### Colab

| Gejala | Penyebab | Cara mengatasi |
| --- | --- | --- |
| `Cannot execute code, session has been disposed` | Server Colab lama sudah mati | Pilih kernel baru lewat **New Colab Server**, lalu jalankan dari sel pertama. Bila tetap muncul, jalankan **Developer: Reload Window** |
| Sel selesai tetapi tidak menampilkan keluaran | Ekstensi VS Code tidak menampilkan keluaran `subprocess.run` | Pakai fungsi `stream()` yang ada di notebook |
| Sel tampak diam lama | Evaluasi atau unggahan memang tidak menampilkan kemajuan | Tunggu selama penghitung waktu sel masih berjalan |
| `Training sudah selesai sebelumnya, tidak diulang` | Nama folder `OUT` sudah pernah dipakai | Ganti nama `OUT` |
| Drive tidak bisa dibaca setelah selesai | `flush_and_unmount()` sudah melepas Drive | Mulai server baru |
| GPU L4 tidak tersedia | Kuota Colab | Pakai GPU lain. Catat nama GPU di laporan |
| `pip's dependency resolver ... gcsfs` | Konflik paket bawaan Colab yang tidak kita pakai | Abaikan bila baris `PyTorch ... GPU ...` tetap muncul |
| `Both max_new_tokens and max_length seem to have been set` | Peringatan Transformers | Abaikan |

### Training

| Gejala | Penyebab | Cara mengatasi |
| --- | --- | --- |
| Loss `NaN` atau `Inf` | Training tidak stabil | Run berhenti otomatis di batch pertama yang bermasalah. Periksa data batch itu, lalu coba learning rate lebih kecil |
| GPU kehabisan memori (OOM) | Batch terlalu besar | Mode `feasibility` mencoba 4×4, 2×8, lalu 1×16 dan memakai yang pertama muat |
| Semua checkpoint ditolak | Semua lebih buruk daripada E0 | Jangan ulangi sampai lolos. Lihat alasan penolakan, lalu perbaiki data atau learning rate |
| `warmup_ratio` tercatat di daftar `dropped` | Versi TRL ini tidak mengenalnya | Training tetap berjalan tanpa warmup. E1, E3-v2, dan E4 sama-sama begitu |

### Windows (PC GPU)

| Gejala | Penyebab | Cara mengatasi |
| --- | --- | --- |
| Training sekitar 4 kali lebih lambat, daya GPU rendah | VRAM penuh, lalu driver memakai RAM tanpa memberi error | Batasi VRAM dengan `torch.cuda.set_per_process_memory_fraction(0.92)`. Skrip sudah melakukannya |
| Loss berubah sekitar 0,005 setelah adapter dimuat ulang | Jalur komputasi Unsloth dan PEFT standar berbeda pada `bf16` | Muat ulang lewat jalur Unsloth yang sama dengan saat mengukur |
| Git menolak clone dengan `dubious ownership` | Drive berformat exFAT | Daftarkan folder itu sebagai `safe.directory` |

Langkah lengkap untuk PC Windows ada di [README training](../../training/README.md).

## 10. Coba tanpa data latih

Kalau kamu punya akses ke repo tetapi tidak ke folder Drive, alur QLoRA tetap bisa dicoba dengan 14 dialog buatan yang ada di repo. Dari root repo di Colab, setelah paket di [bagian 2](#paket-python) terpasang:

```bash
python training/scripts/smoke_qlora.py --out training/runs/colab-a
```

Skrip ini melatih 20 langkah, menyimpan adapter, lalu memuatnya kembali. Di RTX 5060 Ti, loss turun dari 4,03 ke 0,75 dalam sekitar 20 detik. Hasilnya hanya membuktikan bahwa lingkunganmu siap. Adapternya tidak layak dipakai sebagai NPC.
