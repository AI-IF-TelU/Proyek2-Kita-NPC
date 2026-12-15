# Log AI Debby · Deployment & Software Engineer

## 2026-12-15 · DEP-02 · Ekspor GGUF dan alias Ollama hot-swappable

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: memasang llama.cpp `b13304`, venv converter, dan Ollama 0.40.22 di `D:\Tools` atas izin Debby; mengekspor `base-e0` dan `e4-merged` ke GGUF bf16 lalu Q4_K_M; menulis konfigurasi dan skrip deployment; mendaftarkan kedua alias ke Ollama; menjalankan tes.
- File repo:
  - `deployment/models.json`: host Ollama, folder GGUF, parameter decoding ML-08, alias `kita-npc-e0`/`kita-npc-ft`, model default, dan pasangan Mode Bandingkan
  - `deployment/Modelfile.tmpl`: ChatML Qwen tanpa `SYSTEM`, stop token, parameter
  - `deployment/create_models.py`: render Modelfile, `ollama create`, catat SHA-256 ke manifest
  - `deployment/smoke_test.py`: kirim prompt `contoh.json` ke setiap alias dan cek jawaban
  - `deployment/test_deployment.py`: tes unit tanpa Ollama
  - `deployment/gguf-manifest.json`: versi alat, ukuran, dan SHA-256 GGUF
  - `deployment/.gitignore`: abaikan `build/`
- Tes: `python -m unittest deployment/test_deployment.py` → OK (4 tes). `python deployment/smoke_test.py "D:\Model\ml08-e4-final\contoh.json"` → LULUS, 6/6 respons berbahasa Inggris tanpa token template.
- Commit: `c6d443b` di branch `debby/dep-02-gguf-ollama`, belum di-push.

### Prompt asli tersanitasi

```text
Ya, mulai DEP-02
```

```text
Ya, pasang
```

## 2026-12-15 · DEP-02 · Validasi dev set QA-05 lewat Ollama

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: menulis runner Ollama untuk dev set QA-05; atas izin Debby mengunduh Ollama 0.17.7 dan judge `gemma2:9b`; menjalankan `evaluation/qa05_score.py` tanpa mengubahnya; membuat ulang alias Ollama setelah blob terhapus oleh `pull` di 0.17.7; menyimpan ringkasan hasil.
- File repo:
  - `deployment/qa05_ollama_run.py`: kirim 40 prompt dev ke alias Ollama dengan decoding `evaluation/run.py`, tulis `predictions.jsonl` berformat `qa05_run.py`
  - `deployment/qa05-ollama-hasil.json`: ringkasan skor judge, latensi, versi, dan digest
- Tes: `python -m unittest deployment/test_deployment.py` → OK. `qa05_score.py` pada keluaran Ollama → E0 39/40 OK, E4 40/40 OK, 0 terpotong.
- Commit: `4cd072d` di branch `debby/dep-02-gguf-ollama`, belum di-push.

### Prompt asli tersanitasi

```text
Ya, lanjut QA-05
```

```text
Ya, unduh
```

## 2026-12-15 · DEP-02 · Tindak lanjut review PR #57

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: menindaklanjuti dua catatan review. Folder GGUF dibuat bisa diatur di mesin lain, dan klaim hasil kuantisasi dilunakkan.
- File repo:
  - `deployment/create_models.py`: `resolve_gguf_dir` dan opsi `--gguf-dir`. Urutannya argumen, lalu env `KITA_GGUF_DIR`, lalu `gguf_dir` di `models.json` sebagai default. Pesan galat menyebut kedua cara itu.
  - `deployment/test_deployment.py`: tes urutan sumber folder GGUF
  - `docs/progres/debby.md`: "tidak ada penurunan berarti" diganti "tidak terdeteksi penurunan" (selisih 1 dari 40 dengan run GPU lain masih dalam derau)
- Tes: `python -m unittest deployment/test_deployment.py` → OK (5 tes). `create_models.py --dry-run` dengan `--gguf-dir` dan `KITA_GGUF_DIR` ke folder kosong → galat jelas. Tanpa keduanya → memakai default.
- Commit: `2d21c41` di branch `debby/dep-02-gguf-ollama` (PR #57).

### Prompt asli tersanitasi

```text
Path mesin Debby tertanam. deployment/models.json berisi "gguf_dir": "D:/Model/gguf", jadi create_models.py akan gagal di komputer lain, termasuk mesin demo di DEP-04. Pakai env var atau argumen --gguf-dir dengan nilai ini sebagai default.
Wording kuantisasi. "Tidak ada penurunan berarti" membandingkan E0 39/40 (Ollama Q4_K_M) dengan 38/40 (GPU, run lain). Selisih 1 soal masih di dalam derau. Lebih tepat ditulis "tidak terdeteksi penurunan".


ini tadi sih
```

Gunakan [format log dan aturan sanitasi](README.md) ketika AI menambah atau mengubah kode untuk tugas Debby.

[Checklist Debby](../tugas/debby.md) · [Progres Debby](../progres/debby.md)
