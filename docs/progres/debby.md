# Progres Debby · Deployment & Software Engineer

Baseline 5 Desember 2026. Handoff kandidat menunggu rekomendasi Yasser dan paket model Darel.

| ID tugas | Status | Bukti atau commit | Handoff atau penghambat |
| --- | --- | --- | --- |
| DEP-01 | Selesai | `ml08_package.py verify` LULUS pada paket `ml08-e4-final` (15 Des) | Diterima dari Darel. Paket sementara E3-v2 dilewati |
| DEP-02 | Berjalan | GGUF Q4_K_M E0 + E4, alias Ollama, smoke test `contoh.json` LULUS (15 Des). Lihat `deployment/gguf-manifest.json` | Sisa: validasi dev set QA-05 lewat Ollama, lalu bandingkan dengan skor GPU |
| DEP-03 | Belum mulai | — | — |
| DEP-04 | Belum mulai | — | — |

Perbarui tabel ketika status berubah. Untuk riwayat penting, tambahkan tanggal, ID tugas, hasil tes, tautan commit/PR atau versi artefak, dan langkah berikut. Catat siapa pengirim dan penerima untuk serah terima. Gunakan status dari [progres proyek](README.md).

## Riwayat

### 2026-12-15 · DEP-01 · Terima paket final E4

- Pengirim Darel, penerima Debby. Paket `paket-demo/ml08-e4-final` dari Drive tim, disimpan di laptop Debby (`D:\Model\ml08-e4-final`).
- Drive mengunduh tiga berkas safetensors besar terpisah dengan nama berubah. Setelah dipindah ke `base-e0/` dan `e4-merged/` dengan nama aslinya, `python training/scripts/ml08_package.py verify` menghasilkan `LULUS: semua berkas lengkap dan cocok` (SHA-256 dicek).
- Base `Qwen/Qwen3-4B-Instruct-2507` revisi `cdbee75f…`, template ChatML Qwen, lisensi Apache-2.0 di `LICENSE`. Paket sementara E3-v2 tidak diunduh.

### 2026-12-15 · DEP-02 · GGUF dan Ollama lokal

- Alat: llama.cpp `b13304` (`convert_hf_to_gguf.py --outtype bf16`, lalu `llama-quantize Q4_K_M`), torch 2.11.0+cpu, transformers 4.57.6, Ollama 0.40.22 (zip Windows, model disimpan di `OLLAMA_MODELS=D:\Ollama\models`).
- GGUF: `kita-npc-e0-Q4_K_M.gguf` dan `kita-npc-e4-Q4_K_M.gguf`, masing-masing 2,5 GB. SHA-256 dan ukuran di `deployment/gguf-manifest.json`.
- Alias Ollama stabil `kita-npc-e0` dan `kita-npc-ft` dari `deployment/models.json`. Modelfile dari `deployment/Modelfile.tmpl` memakai ChatML Qwen tanpa `SYSTEM`. Swap ke model lain cukup ganti GGUF di `models.json` lalu `python deployment/create_models.py`.
- Tes: `python -m unittest deployment/test_deployment.py` OK (4 tes). `python deployment/smoke_test.py <contoh.json>` LULUS. Keenam jawaban berbahasa Inggris, tetap sesuai kartu, dan menolak meminjamkan kunci.
- Latensi di laptop Debby (RTX 3050 Ti 4 GB, 16 GB RAM): panggilan pertama 86 detik (memuat model), selanjutnya 9–10 detik per jawaban. Model 3,2 GB, 2,3 GB di VRAM.
- Berikutnya: validasi dev set QA-05 lewat Ollama, lalu DEP-05.

[Checklist Debby](../tugas/debby.md) · [Log AI Debby](../log-ai/debby.md)
