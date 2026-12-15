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
Kerjakan DEP-02: konversi paket E0 dan E4 ke GGUF Q4_K_M, daftarkan sebagai alias Ollama yang dapat ditukar (hot-swappable), lalu jalankan smoke test.
```

Gunakan [format log dan aturan sanitasi](README.md) ketika AI menambah atau mengubah kode untuk tugas Debby.

[Checklist Debby](../tugas/debby.md) · [Progres Debby](../progres/debby.md)
