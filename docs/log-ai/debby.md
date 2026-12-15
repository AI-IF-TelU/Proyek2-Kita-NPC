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

## 2026-12-15 · DEP-05 · Preset karakter kartu persona v2

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: mengubah `characters_persona.json` dari tim menjadi preset simulator, mencocokkan gambar dengan karakter dan mengecilkannya, menulis tes validasi kartu v2, lalu menguji dua preset ke Ollama.
- File repo:
  - `app/presets/characters.json`: 3 preset kartu v2 dengan lokasi, aset, dan quick prompt
  - `app/assets/*.jpg`: 4 portrait dan 3 background yang sudah diperkecil
  - `app/assets/SUMBER.md`: asal setiap gambar
  - `app/test_presets.py`: validasi preset dengan `data/scripts/card_v2.py`
- Tes: `python -m unittest app/test_presets.py` → OK (5 tes). Uji Ollama Bartender dan Blacksmith → 4/4 jawaban sesuai kartu.
- Commit: `beb32f5` di branch `debby/dep-05-preset` (bertumpuk di atas `debby/dep-02-gguf-ollama`), belum di-push.

### Prompt asli tersanitasi

```text
Ya, lanjut DEP-05
```

## 2026-12-15 · DEP-03 · Simulator web Streamlit

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: atas izin Debby memasang Streamlit 1.65.0 di venv `D:\Tools\venv-app`, menulis simulator dan tesnya, menjalankan aplikasi dengan Ollama lokal, lalu mengecek tampilan di browser.
- File repo:
  - `app/npc_chat.py`: baca `models.json` dan preset, render kartu, panggil `/api/chat`, cek status server, `OllamaError`
  - `app/app.py`: UI Streamlit (panggung visual, preset, Mode Bandingkan/Roleplay, reset, quick prompt, pesan galat)
  - `app/test_app.py`: tes logika dan `AppTest` dengan Ollama tiruan
  - `app/requirements.txt`, `app/.gitignore`
- Tes: `python -m unittest app/test_app.py app/test_presets.py` → OK (12 tes). Uji manual Mode Bandingkan dengan model sungguhan → kedua model menjawab sesuai kartu.
- Commit: `53640e9` di branch `debby/dep-03-simulator` (bertumpuk di atas `debby/dep-05-preset`), belum di-push.

### Prompt asli tersanitasi

```text
Ya, lanjut DEP-03
```

## 2026-12-15 · DEP-03 · Rapikan jarak dan proporsi tampilan

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: mengambil screenshot aplikasi pada lebar 1366 dan 1920 px dengan Chrome headless, lalu memperbaiki tata letak secara bertahap dan mengecek ulang dengan model sungguhan. Sumber aset juga dicatat.
- File repo:
  - `app/app.py`: lebar konten maksimal 1180 px dan input chat disejajarkan; jarak antara panggung, kartu persona, dan panel model; panggung 290 px dengan portrait 140 px; bubble panggung dipisah (NPC kiri atas, pemain kanan bawah), teks dipotong rapi, dan aksi `*...*` dimiringkan; panel E0 dan E4 berbingkai dengan label alias dan area chat setinggi 310 px yang bisa digulir; sidebar lebih ringkas (nama preset tanpa peran, peran dan lokasi di bawahnya, quick prompt rata kiri, pemisah)
  - `app/assets/SUMBER.md`: gambar dibuat dengan Google Gemini oleh anggota tim
- Tes: `python -m unittest app/test_app.py app/test_presets.py` → OK (12 tes). Pengecekan visual: tiga percakapan nyata di Mode Bandingkan pada 1920×960.
- Commit: `8730e76` di branch `debby/dep-03-simulator`, belum di-push.

### Prompt asli tersanitasi

```text
assetnya katanya pakai gemini, generated.

untuk tampilannya kenapa gambar/ilustrasi dan lihat kartu personannya dempet bgt ya? apa bisa dikasih jarak? aku ingin kamu perhatikan proporsi tiap tiap itemnya biar dia nyaman di lihat
```

## 2026-12-15 · DEP-02 · Temperature demo 0,5

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: mengubah `temperature` demo, membuat ulang alias Ollama, menjalankan tes dan smoke test. Runner validasi QA-05 sengaja tidak diubah.
- File repo: `deployment/models.json`, `temperature` 0.7 → 0.5
- Tes: `python -m unittest deployment/test_deployment.py` → OK. `python -m unittest app/test_app.py app/test_presets.py` → OK (12 tes). `python deployment/smoke_test.py <contoh.json>` → LULUS.
- Commit: `c2f3648` di branch `debby/dep-03-simulator` (PR #58).

### Prompt asli tersanitasi

```text
kata ketua kelompokku, temperaturenya ganti dari 0.7 jadi 0.5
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

## 2026-12-15 · DEP-04 · Panduan demo dan pengukuran

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: menulis skrip pengukuran dan panduan demo, mengukur di laptop Debby, menguji swap alias, dan menguji Ollama dihentikan lalu dinyalakan lagi saat aplikasi berjalan (lewat browser)
- File repo:
  - `deployment/demo_bench.py`: ukur latensi dingin dan hangat serta memori (Ollama `/api/ps`, nvidia-smi, psutil) untuk Mode Compare dan Roleplay
  - `deployment/bench/laptop-debby.json`: hasil pengukuran
  - `deployment/DEMO.md`: panduan demo
- Tes: `python -m unittest deployment/test_deployment.py` → OK. `python deployment/demo_bench.py --label laptop-debby` → selesai. Uji swap dan uji Ollama mati → sesuai harapan (lihat progres).
- Commit: `57fecfb` di branch `debby/dep-04-demo` (di atas `debby/dep-03-simulator`), belum di-push.

### Prompt asli tersanitasi

```text
Ya, mulai DEP-04
```

Gunakan [format log dan aturan sanitasi](README.md) ketika AI menambah atau mengubah kode untuk tugas Debby.

[Checklist Debby](../tugas/debby.md) · [Progres Debby](../progres/debby.md)
