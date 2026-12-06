# training/ · ML (Darel)

Kode pelatihan E3 dan pembuktian lingkungan GPU. Semua langkah berjalan di **Windows native** (PowerShell) pada GPU NVIDIA 16 GB (target: RTX 5060 Ti, Blackwell `sm_120`). Pindah mesin cukup dengan clone repo, lalu jalankan dua perintah di bawah.

## Isi

| Berkas | Fungsi |
| --- | --- |
| `setup_env.ps1` | Membuat `training\.venv`, memasang torch dari indeks CUDA yang cocok dengan driver, lalu Unsloth. Setelah itu memverifikasi GPU dan menulis daftar paket persis ke `env\lock\`. |
| `run_ml01.ps1` | Menjalankan ML-01 sekali jalan: laporan lingkungan, dua smoke run dengan seed sama, lalu perbandingan. |
| `configs/ml01_smoke.json` | Konfigurasi smoke run: model dan revisi terkunci, LoRA, langkah latih, uji tekanan VRAM, dan toleransi. |
| `fixtures/smoke_dialogs.jsonl` | 14 dialog **sintetis** EN/ID dalam skema `dialog-jsonl/1`. Tanpa teks LIGHT/NPC, jadi aman dipakai di mana saja. |
| `scripts/chat_data.py` | Loader `dialog-jsonl/1`, render chat template Qwen, dan masking assistant. Dipakai ulang di ML-02/ML-03. |
| `scripts/smoke_qlora.py` | Smoke run QLoRA 4-bit: latih, simpan, muat ulang adapter, lalu catat puncak VRAM. |
| `scripts/compare_runs.py` | Membuktikan dua run dengan seed sama memberi loss yang sama dalam toleransi. |
| `scripts/env_report.py` | Mencatat OS, Python, GPU, driver, CUDA, dan versi paket. |
| `scripts/receive_data.py` | Menerima `data-v1.0` (DATA-04) di mesin mana pun dan menulis receipt. |
| `gpu_ml01.ps1` | Menjalankan seluruh ML-01 di PC GPU: setup, data, smoke run, progres, serta commit dan push bila diminta. |
| `scripts/report_ml01.py` | Menulis hasil run dan receipt ke progres Darel tanpa menyalin manual. |
| `tests/test_ml01.py` | Tes tanpa GPU dan jaringan. |

Keluaran ditulis ke `training\runs\` dan diabaikan Git, termasuk adapter, laporan, dan receipt data. Ringkasan dan hash dipindahkan ke [progres Darel](../docs/progres/darel.md).

## PC GPU: sekali jalan

Satu perintah di PC GPU menjalankan semua langkah ML-01, tanpa perlu kembali ke laptop:

```powershell
git clone -b darel/ml-01-gpu https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git
cd Proyek2-Kita-NPC
powershell -ExecutionPolicy Bypass -File training\gpu_ml01.ps1 -Commit -Push
```

`gpu_ml01.ps1` menjalankan langkah berikut:
1. Memeriksa identitas Git Darel dan branch sebelum mulai.
2. Menjalankan `setup_env.ps1` bila venv belum ada.
3. Membuat clone data bersih `..\kita-npc-data-v1.0` pada commit rilis DATA-04, membuat ulang data, lalu menjalankan `receive_data.py`.
4. Menjalankan `run_ml01.ps1`.
5. Menjalankan `report_ml01.py`, yang mengisi baris ML-01 dan riwayat di [progres Darel](../docs/progres/darel.md): Siap ditinjau, atau Terhambat beserta penyebabnya.
6. Membuat commit `env/lock/windows-<indeks>.txt` dan progres, lalu push.

Hasil dan cara melanjutkan:
- Kode keluar 0 berarti ML-01 lulus. Lanjutkan dengan membuka PR.
- Bila OOM atau gagal, progres tetap tercatat. Ulangi dengan konfigurasi lebih ringan, misalnya `training\gpu_ml01.ps1 -Commit -Push --batch-size 1 --grad-accum 4`.
- Tanpa `-Commit`, semua file ditulis tetapi tidak di-commit, sehingga hasilnya bisa ditinjau dulu dengan `git diff`.

## Mesin baru (Windows native)

Prasyarat:
- Driver NVIDIA terbaru. RTX 50 butuh CUDA driver 12.8 atau lebih baru.
- Git dan Python 3.13 (`winget install -e --id Python.Python.3.13`).
- Ruang disk sekitar 20 GB: model Qwen sekitar 8 GB di cache Hugging Face, ditambah venv sekitar 6 GB.

Jika drive sistem sempit, set `HF_HOME` ke drive lain sebelum mulai.

```powershell
git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git
cd Proyek2-Kita-NPC
powershell -ExecutionPolicy Bypass -File training\setup_env.ps1
powershell -ExecutionPolicy Bypass -File training\run_ml01.ps1
```

- `setup_env.ps1` memilih `cu130` untuk CUDA driver 13.x dan `cu128` untuk 12.8–12.9. Versi ini dibaca dari `nvidia-smi`, termasuk format baru `CUDA UMD Version`.
- Untuk pemasangan persis seperti mesin yang sudah lulus ML-01, pakai `.\training\setup_env.ps1 -Lock training\env\lock\windows-cu130.txt`.
- `run_ml01.ps1` keluar dengan kode 0 jika semua cek lulus. Laporan ada di `training\runs\ml01-<waktu>\{a,b}\summary.md` dan `compare.json`.
- Jika OOM (exit 3), ulangi dengan konfigurasi lebih ringan, lalu catat perubahannya di progres: `.\training\run_ml01.ps1 --batch-size 1 --grad-accum 4`, atau tambahkan `--max-seq-len 1024`.

### Cek yang dibuktikan ML-01

| Cek | Arti |
| --- | --- |
| `model_revision_pinned` | Snapshot yang dimuat adalah revisi `cdbee75f…`. Revisi ini sama dengan tokenizer di lock `data-v1.0`. |
| `chat_template_matches_render`, `tokenizer_ids_match` | Render dan token `chat_data` sama dengan `apply_chat_template` tokenizer HF. |
| `no_boundary_tokens`, `no_truncation` | Masking bersih dan tidak ada baris yang terpotong. |
| `loss_finite`, `loss_decreased` | Pelatihan berjalan normal. |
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

- **Windows.** Ikuti panduan Unsloth: `dataset_num_proc = 1` dan `dataloader_num_workers = 0` sudah diset. Jangan upgrade `triton` terpisah dari `torch`. Jika `pip install unsloth` memilih versi lama atau gagal di `torchao`, pasang `torchao` lebih dulu lalu ulangi `setup_env.ps1`.
- **Cadangan Colab.** Gunakan hanya fixture sintetis untuk ML-01. Data LIGHT tetap diolah lokal sesuai keputusan DATA-01. Di Colab, jalankan `pip install unsloth`, lalu `python training/scripts/smoke_qlora.py --out training/runs/colab-a`.
- **Lingkup.** Smoke run ini bukan konfigurasi E3. Anggaran token, sampling dua sumber, dan pemilihan checkpoint diputuskan di ML-02.
