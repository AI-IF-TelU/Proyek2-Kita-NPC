# Log AI Darel · ML Engineer

Gunakan [format log dan aturan sanitasi](README.md) ketika AI menambah atau mengubah kode untuk tugas Darel.

## 2026-12-06 · ML-01 · Smoke run QLoRA dan lingkungan GPU portabel

- **Anggota aktif dan peran:** Darel, ML Engineer. Identitas dikonfirmasi Darel di sesi sebelum file diubah.
- **Agen atau alat:** Claude Code di aplikasi desktop Claude (model Claude Opus 5.5).
- **Tindakan AI yang benar-benar dilakukan:**
  - Membaca aturan, rancangan, dan serah terima DATA-04.
  - Membuat clone bersih `data-v1.0` di luar repo, membuat ulang data, dan memverifikasinya.
  - Memeriksa revisi Qwen di HF.
  - Membaca dokumentasi resmi Unsloth untuk Windows dan Blackwell, serta PyPI Unsloth dan TRL.
  - Menulis kode `training/**` beserta tesnya, lalu menjalankan tes.
  - Memperbaiki dua bug yang ditemukan saat tes: encoding subprocess di Windows dan format `nvidia-smi` baru.
  - Membuat commit kode.
- **File repo yang diubah:**
  - `training/setup_env.ps1`: venv Windows, torch dari indeks CUDA sesuai driver, Unsloth dengan torch dikunci, verifikasi GPU, dan daftar paket persis.
  - `training/run_ml01.ps1`: ML-01 sekali jalan (dua smoke run dan perbandingan).
  - `training/scripts/smoke_qlora.py`: smoke run QLoRA 4-bit, simpan dan muat ulang adapter, VRAM, serta laporan.
  - `training/scripts/chat_data.py`: loader `dialog-jsonl/1`, render Qwen, dan masking assistant.
  - `training/scripts/compare_runs.py`: cek pengulangan.
  - `training/scripts/env_report.py`: laporan lingkungan.
  - `training/scripts/receive_data.py`: penerimaan `data-v1.0` dan receipt.
  - `training/configs/ml01_smoke.json`, `training/fixtures/smoke_dialogs.jsonl` (sintetis), `training/requirements.txt`, `training/README.md`, `training/.gitignore`, `training/.gitattributes`.
  - `training/tests/test_ml01.py`: 20 tes tanpa GPU.
- **Tes dan hasil aktual:**
  - `python -I -m unittest discover -s training/tests` dengan `QWEN_TOKENIZER_JSON` diset: `Ran 20 tests … OK`.
  - `receive_data.py --clone <clone data-v1.0>`: `LULUS`, dengan `verify_data.py --scope darel` 21 cocok.
  - Loader pada train/valid asli: token konten assistant sama persis dengan DATA-03 (1.073.629 untuk train) dan 0 token batas.
  - Parser PowerShell: 0 error untuk kedua skrip.
  - Smoke run GPU **belum** dijalankan, karena laptop tidak memenuhi syarat 16 GB.
- **Commit kode:** `fd9976de878a9edbba4cc6cd4658cd8ed8d2f29c` (`feat(ml): siapkan smoke run QLoRA dan lingkungan GPU portabel (ML-01)`) di branch `darel/ml-01-gpu`. Author dan committer: Darel. Belum di-push.

### Prompt asli tersanitasi

```text
Tinjau dan Analisis project ini, perhatikan rancangan dan data yang sudah disiapkan oleh Data Engineer. Verifikasi kembali data yang akan digunakan untuk fine-tuning, lalu kerjakan task ML-01. Buat agar nanti pemindahan environment / komputer pengerjaan mudah dan dapat digunakan tanpa banyak ribet. Terapkan skill yang sudah dipasang.
```

Jawaban pilihan Darel atas pertanyaan agen pada interaksi yang sama, berurutan:

```text
Ya, saya Darel, ML-01
Windows native
Ya, verifikasi di laptop (Recommended)
```

[Checklist Darel](../tugas/darel.md) · [Progres Darel](../progres/darel.md)
