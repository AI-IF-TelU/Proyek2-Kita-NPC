# Training model NPC

Kode, konfigurasi, dan hasil fine-tuning `Qwen/Qwen3-4B-Instruct-2507` dengan QLoRA. Penanggung jawab: Darel (ML Engineer).

**Mau menjalankan ulang training?** Ikuti [tutorial training](../docs/tutorial/02-training.md). README ini hanya menjelaskan isi folder.

## Hasil akhir

| Model | Data latih | Langkah terpilih | NLL validasi NPC | Respons OK (200) |
| --- | --- | ---: | ---: | ---: |
| E0 | Tanpa training | — | 3,15 | 82,0% |
| E1 | 1.318 dialog NPC | 166 | 1,73 | 55,5% |
| E3-v2 | Dialog NPC, LIGHT, dan sintetis | 50 | 1,85 | 65,5% |
| **E4** | 400 dialog NPC, 387 sintetis, 1.148 perilaku | 121 | 1,87 | **85,0%** |

NLL lebih rendah berarti gaya bicara lebih mirip data NPC. E1 punya NLL terbaik tetapi skor terburuk, sehingga checkpoint E4 juga wajib lolos uji perilaku. Batas hasil ini ada di [laporan evaluasi E4](audit/ML-12-laporan.md), dan penyebab kegagalan E1 dan E3-v2 ada di [analisis ML-07](audit/ML-07-analisis.md).

Model E4 untuk demo ada di Drive tim, `Kita-NPC/paket-demo/ml08-e4-final/`. Cara memakainya ada di [panduan serah terima](ML-08-serah-terima.md).

## Notebook

Semua notebook dijalankan di Google Colab dengan GPU. Data dan hasil training disimpan di Drive tim.

| Urutan | Notebook | Fungsi |
| ---: | --- | --- |
| 1 | [`colab_train.ipynb`](notebooks/colab_train.ipynb) | Pilot, E1, dan E3-v2 (ML-06) |
| 2 | [`colab_ml07.ipynb`](notebooks/colab_ml07.ipynb) | Batch evaluasi E0, E1, dan E3-v2 (ML-07) |
| 3 | [`colab_ml10.ipynb`](notebooks/colab_ml10.ipynb) | Uji checkpoint dan skala adapter (ML-10) |
| 4 | [`colab_data11.ipynb`](../data/colab_data11.ipynb) | Membuat data perilaku (DATA-11) |
| 5 | [`colab_ml11.ipynb`](notebooks/colab_ml11.ipynb) | Training E4 (ML-11) |
| 6 | [`colab_ml12.ipynb`](notebooks/colab_ml12.ipynb) | Evaluasi akhir E4 (ML-12). Sudah dijalankan satu kali dan tidak diulang |
| 7 | [`colab_ml08.ipynb`](notebooks/colab_ml08.ipynb) | Menggabungkan adapter menjadi paket model (ML-08) |

## Isi folder

| Folder | Isi |
| --- | --- |
| [`configs/`](configs/) | Konfigurasi `e1.json`, `e3v2.json`, dan `e4.json`. `e3.json` milik E3-v1, dan `ml01_smoke.json` untuk smoke run |
| [`scripts/`](scripts/) | Skrip yang dipanggil notebook |
| [`audit/`](audit/) | Laporan, checksum, dan kurva setiap tahap |
| [`probe/`](probe/) | 120 soal perilaku untuk menyaring checkpoint |
| [`fixtures/`](fixtures/) | Dialog buatan untuk tes dan smoke run |
| [`tests/`](tests/) | Tes tanpa GPU dan jaringan |
| [`env/lock/`](env/lock/) | Daftar paket persis untuk PC Windows |

Keluaran lokal ditulis ke `training/runs/` dan diabaikan Git. Teks data latih, adapter, dan model tidak masuk Git.

### Skrip utama

| Skrip | Fungsi |
| --- | --- |
| `e3_train.py` | Training semua eksperimen. `feasibility` mencari batch yang muat di GPU. `train` melatih, menguji checkpoint, memilih yang terbaik, lalu memuat ulang adapter |
| `e3_common.py` | Membaca konfigurasi, mencocokkan data dengan kunci SHA-256, menolak berkas test, dan memilih checkpoint |
| `chat_data.py` | Membaca dialog, menerapkan template Qwen, dan menandai token yang dilatih |
| `behavior_probe.py`, `behavior_checks.py` | Menguji panjang, bahasa, dan perilaku jawaban |
| `sweep_adapters.py` | Menguji beberapa checkpoint dan skala adapter |
| `ml07_package.py`, `ml12_package.py` | Mencocokkan keluaran evaluasi dan membuat laporan |
| `ml08_package.py` | Menggabungkan adapter dan memverifikasi paket model |
| `smoke_qlora.py`, `compare_runs.py`, `env_report.py` | Memeriksa GPU, paket, dan apakah training bisa diulang |
| `report_ml06.py`, `plot_ml06_curves.py` | Laporan dan kurva E1 dan E3-v2 |

Skrip lain (`ml02_plan.py`, `ml04_package.py`, `receive_data.py`, `report_e3.py`, `report_ml01.py`) berasal dari tahap E3-v1. Sebagian masih dipakai skrip dan notebook di atas.

## Tes

Dari root repo, tanpa GPU:

```powershell
python -B -m unittest discover -s training/tests
```

Tiga tes dilewati bila tokenizer Qwen atau `matplotlib` tidak tersedia di komputer itu.

## Smoke run di PC Windows

Untuk memeriksa apakah PC dengan GPU NVIDIA bisa menjalankan QLoRA. Yang dibutuhkan: Git, Python 3.13, driver dengan CUDA 13.x, dan ruang disk sekitar 20 GB.

```powershell
git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git
cd Proyek2-Kita-NPC\training
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r env\lock\windows-cu130.txt --extra-index-url https://download.pytorch.org/whl/cu130
.venv\Scripts\python -X utf8 -I scripts\smoke_qlora.py --out runs\smoke\a
```

Kode keluar 0 berarti semua cek lulus, dan rinciannya ada di `runs\smoke\a\summary.md`. Skrip memeriksa revisi model, masking token, penurunan loss, VRAM, dan apakah adapter bisa dimuat ulang.

- **Kehabisan memori:** tambahkan `--batch-size 1 --grad-accum 4` atau `--max-seq-len 1024`.
- **Drive sistem sempit:** set `HF_HOME` ke drive lain sebelum mulai.
- **`triton`:** jangan di-upgrade terpisah dari `torch`.

## Arsip E3-v1

E3-v1 dilatih pada 8 Desember 2026 di PC Windows dengan RTX 5060 Ti 16 GB. Data latihnya 1.350 dialog NPC dan 2.700 dialog LIGHT (`data-v1.0`), dengan 2 epoch atau 508 langkah. Model ini tidak dipakai karena jawabannya terlalu singkat dan sering melupakan kebiasaan karakter.

- Konfigurasi: [`configs/e3.json`](configs/e3.json)
- Hasil: [laporan training](audit/ML-03-E3-run.json), [kurva](audit/ML-06-kurva-e3v1.png), dan [batch evaluasi](audit/ML-04/README.md)
- Penyebab kegagalan: [RETRAIN-V2](../docs/RETRAIN-V2.md#diagnosis-e3-v1)
- Skrip otomatisnya sudah dihapus, tetapi masih bisa dilihat dengan `git show 1315194:training/gpu_run.ps1`
