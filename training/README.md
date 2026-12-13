# training/ · ML (Darel)

Kode, konfigurasi, dan hasil training QLoRA. Untuk belajar atau menjalankan ulang training E4, mulai dari [tutorial training](../docs/tutorial/02-training.md).

E1, E3-v2, dan E4 dilatih di Google Colab lewat notebook. E3-v1 dilatih di PC Windows dengan RTX 5060 Ti 16 GB, dan ringkasannya ada di [riwayat E3-v1](#riwayat-e3-v1-di-pc-gpu).

## Notebook Colab

| Urutan | Notebook | Fungsi |
| ---: | --- | --- |
| 1 | [`colab_train.ipynb`](notebooks/colab_train.ipynb) | Pilot, E1, dan E3-v2 (ML-06) |
| 2 | [`colab_ml07.ipynb`](notebooks/colab_ml07.ipynb) | Batch evaluasi E0, E1, dan E3-v2 (ML-07) |
| 3 | [`colab_ml10.ipynb`](notebooks/colab_ml10.ipynb) | Uji checkpoint dan skala adapter (ML-10) |
| 4 | [`colab_data11.ipynb`](../data/colab_data11.ipynb) | Membuat data perilaku (DATA-11) |
| 5 | [`colab_ml11.ipynb`](notebooks/colab_ml11.ipynb) | Training E4 (ML-11) |
| 6 | [`colab_ml12.ipynb`](notebooks/colab_ml12.ipynb) | Evaluasi akhir E4, hanya satu kali (ML-12) |
| 7 | [`colab_ml08.ipynb`](notebooks/colab_ml08.ipynb) | Paket model untuk deployment (ML-08) |

## Isi

| Berkas | Fungsi |
| --- | --- |
| `configs/ml01_smoke.json` | Konfigurasi smoke run: model dan revisi terkunci, LoRA, langkah latih, uji tekanan VRAM, dan toleransi. |
| `fixtures/smoke_dialogs.jsonl` | 14 dialog **sintetis** EN/ID dalam skema `dialog-jsonl/1`. Tanpa teks LIGHT/NPC, jadi aman dipakai di mana saja. |
| `scripts/chat_data.py` | Loader `dialog-jsonl/1`, render chat template Qwen, dan masking assistant. Dipakai ulang di ML-02/ML-03. |
| `scripts/smoke_qlora.py` | Smoke run QLoRA 4-bit: latih, simpan, muat ulang adapter, lalu catat puncak VRAM. |
| `scripts/compare_runs.py` | Membuktikan dua run dengan seed sama memberi loss yang sama dalam toleransi. |
| `scripts/env_report.py` | Mencatat OS, Python, GPU, driver, CUDA, dan versi paket. |
| `scripts/receive_data.py` | Menerima `data-v1.0` (DATA-04) di mesin mana pun dan menulis receipt. |
| `configs/e3.json` | Konfigurasi E3-v1 terkunci (ML-02). |
| `configs/e1.json`, `configs/e3v2.json`, `configs/e4.json` | Konfigurasi E1, E3-v2, dan E4. |
| `scripts/ml02_plan.py` | ML-02 di CPU: verifikasi data dan ukur anggaran token nyata, lalu tulis ke `audit/ML-02-plan.json`. |
| `scripts/e3_train.py` | Training semua eksperimen. Mode `feasibility` mencari batch yang muat, mode `train` melatih, memvalidasi, memilih checkpoint, dan memuat ulang adapter. |
| `scripts/e3_common.py` | Konfigurasi, verifikasi data terhadap lock, larangan test, anggaran, dan seleksi checkpoint. |
| `scripts/report_e3.py` | Menulis hasil ML-02/ML-03 ke progres dan ke `audit/` (tanpa teks data). |
| `scripts/report_ml01.py` | Menulis hasil run dan receipt ke progres Darel tanpa menyalin manual. |
| `scripts/behavior_probe.py`, `scripts/behavior_checks.py`, `probe/dev_behavior.json` | Uji perilaku checkpoint: panjang, bahasa, dan 120 soal perilaku. |
| `scripts/report_ml06.py`, `scripts/plot_ml06_curves.py` | Laporan dan kurva ML-06. |
| `scripts/ml04_package.py`, `scripts/ml07_package.py` | Rekonsiliasi batch evaluasi. |
| `scripts/sweep_adapters.py` | Uji checkpoint dan skala adapter (ML-10). |
| `scripts/ml12_package.py` | Membekukan E4 dan membuat laporan evaluasi akhir. |
| `scripts/ml08_package.py` | Menggabungkan adapter dan memverifikasi paket untuk [serah terima](ML-08-serah-terima.md). |
| `audit/` | Hasil setiap tahap: angka, checksum, dan kurva. |
| `tests/` | Tes tanpa GPU dan jaringan. |

Keluaran ditulis ke `training\runs\` dan diabaikan Git, termasuk adapter, laporan, dan receipt data. Ringkasan dan hash dipindahkan ke [progres Darel](../docs/progres/darel.md).

## Riwayat E3-v1 di PC GPU

ML-01 sampai ML-03 dijalankan pada 8 Desember 2026 di PC Windows dengan skrip otomatis `gpu_run.ps1`. Hasilnya E3-v1, yang sudah diarsipkan dan tidak dipakai lagi. Skripnya sudah dihapus dari `main`, tetapi masih bisa dilihat di riwayat Git:

```powershell
git show 1315194:training/gpu_run.ps1
```

Bukti run ada di [`audit/`](audit/) dan [progres Darel](../docs/progres/darel.md).

### ML-04: paket evaluasi Yasser

Paket ada di [`evaluation/`](../evaluation/README.md) dan memakai `training\.venv` yang sama. Jalankan hanya setelah ML-03 lulus dan batch evaluasi akhir disepakati tim. Data v1 dibuat ulang di clone terpisah `..\kita-npc-data-v1.0`, bukan di repo kerja. Karena itu, arahkan `--heldout` ke `..\kita-npc-data-v1.0\data\packages\test_heldout.jsonl`, atau buat ulang data di repo kerja lebih dulu sebelum memakai perintah di README evaluasi.

### Konfigurasi E3-v1 (ML-02, terkunci)

Konfigurasi ada di [`configs/e3.json`](configs/e3.json). Rencana tokennya dihitung di laptop dan ditulis ke [`audit/ML-02-plan.json`](audit/ML-02-plan.json).

| Aspek | Nilai |
| --- | --- |
| Data | `data-v1.0`, train 1.350 NPC + 2.700 LIGHT, valid 169 + 169. SHA dicocokkan dengan lock, dan berkas test ditolak oleh kode. |
| Token yang ikut loss | Isi semua giliran assistant ditambah `<\|im_end\|>` |
| Sampling | Natural: setiap epoch memakai semua 4.050 sampel unik, diacak dengan seed 3407 |
| Anggaran | 2 epoch = 2.199.510 token target (NPC 72,25%, LIGHT 27,75%), 508 langkah optimizer |
| Optimasi | LoRA r16/α16 di semua proyeksi linear, lr 2e-4 linear, warmup 3%, AdamW 8-bit, batch efektif 16, max_seq_len 2048 |
| Pemilihan checkpoint | Setiap 50 langkah. Dipilih macro NLL valid terendah, yaitu rerata NLL NPC dan NLL LIGHT. |

## Mesin baru (Windows native)

Prasyarat:
- Driver NVIDIA terbaru. RTX 50 butuh CUDA driver 12.8 atau lebih baru.
- Git dan Python 3.13 (`winget install -e --id Python.Python.3.13`).
- Ruang disk sekitar 20 GB: model Qwen sekitar 8 GB di cache Hugging Face, ditambah venv sekitar 6 GB.

Jika drive sistem sempit, set `HF_HOME` ke drive lain sebelum mulai.

Pasang paket dengan versi yang sama persis seperti di PC GPU, lalu jalankan smoke run. Contoh ini untuk driver CUDA 13.x:

```powershell
git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git
cd Proyek2-Kita-NPC\training
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r env\lock\windows-cu130.txt --extra-index-url https://download.pytorch.org/whl/cu130
.venv\Scripts\python -X utf8 -I scripts\smoke_qlora.py --out runs\smoke\a
.venv\Scripts\python -X utf8 -I scripts\smoke_qlora.py --out runs\smoke\b
.venv\Scripts\python -X utf8 -I scripts\compare_runs.py runs\smoke\a runs\smoke\b
```

- Laporan setiap run ada di `runs\smoke\<a atau b>\summary.md`. Kode keluar 0 berarti semua cek lulus.
- Bila kehabisan memori, tambahkan `--batch-size 1 --grad-accum 4` atau `--max-seq-len 1024` ke perintah `smoke_qlora.py`.

### Cek yang dibuktikan ML-01

| Cek | Arti |
| --- | --- |
| `model_revision_pinned` | Snapshot yang dimuat adalah revisi `cdbee75f…`. Revisi ini sama dengan tokenizer di lock `data-v1.0`. |
| `chat_template_matches_render`, `tokenizer_ids_match` | Render dan token `chat_data` sama dengan `apply_chat_template` tokenizer HF. |
| `no_boundary_tokens`, `no_truncation` | Masking bersih dan tidak ada baris yang terpotong. |
| `loss_finite`, `loss_decreased` | Pelatihan berjalan normal. |
| `raw_loss_logging` | `logging_nan_inf_filter=False` diterapkan, jadi loss NaN/Inf di log tidak diganti rerata oleh Trainer dan `loss_finite` memeriksa nilai mentah. |
| `vram_stress_fits` | Satu forward+backward batch 2×2048 token muat di VRAM. Puncaknya dicatat. |
| `base_reload_matches`, `adapter_reload_matches`, `adapter_changes_model` | Adapter tersimpan, terpasang kembali di base yang dimuat ulang, dan benar-benar mengubah model (E3 ≠ E0). |
| `compare.json` | Dua run dengan seed sama memberi loss per langkah yang sama dalam toleransi `0,05`. |

## Data latih (DATA-04)

Teks data tidak pernah masuk Git. Buat ulang data di **clone terpisah** yang bersih pada commit rilis, sesuai [serah terima DATA-04](../data/audit/DATA-04-serah-terima.md). Lalu terima paketnya dari repo kerja:

```powershell
python -I training\scripts\receive_data.py --clone <folder-clone-data> --regenerate
```

Skrip ini:
- memeriksa HEAD clone, `git status` yang bersih, dan SHA lock `760a41d7…`;
- menjalankan pipeline Dianne bila diberi `--regenerate`;
- menjalankan `verify_data.py --scope darel`;
- membaca keempat berkas train/valid dengan loader ML.

Hasilnya ditulis ke `training\runs\data_receipt.json`. Berkas test tidak pernah dibaca.

## Tes

```powershell
python -I -m unittest discover -s training\tests
```

Tes tokenizer asli ikut berjalan bila `QWEN_TOKENIZER_JSON` menunjuk ke `tokenizer.json` Qwen revisi terkunci dan paket `tokenizers` terpasang.

## Catatan

- **Windows.** Ikuti panduan Unsloth: `dataset_num_proc = 1` dan `dataloader_num_workers = 0` sudah diset. Jangan upgrade `triton` terpisah dari `torch`. Jika `pip install unsloth` memilih versi lama atau gagal di `torchao`, pasang `torchao` lebih dulu lalu ulangi instalasi.
- **Cadangan Colab.** Gunakan hanya fixture sintetis untuk ML-01. Data LIGHT tetap diolah lokal sesuai keputusan DATA-01. Di Colab, jalankan `pip install unsloth`, lalu `python training/scripts/smoke_qlora.py --out training/runs/colab-a`.
- **Lingkup.** Smoke run ini bukan konfigurasi E3. Anggaran token, sampling dua sumber, dan pemilihan checkpoint diputuskan di ML-02.
