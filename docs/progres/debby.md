# Progres Debby · Deployment & Software Engineer

Baseline 5 Desember 2026. Handoff kandidat menunggu rekomendasi Yasser dan paket model Darel.

| ID tugas | Status | Bukti atau commit | Handoff atau penghambat |
| --- | --- | --- | --- |
| DEP-01 | Selesai | `ml08_package.py verify` LULUS pada paket `ml08-e4-final` (15 Des) | Diterima dari Darel. Paket sementara E3-v2 dilewati |
| DEP-02 | Siap ditinjau | GGUF Q4_K_M E0 + E4, alias Ollama, smoke test LULUS, dev set QA-05 lewat Ollama: E0 39/40, E4 40/40 (15 Des). Lihat `deployment/gguf-manifest.json` dan `deployment/qa05-ollama-hasil.json` | Tidak terdeteksi penurunan setelah kuantisasi. Hasil untuk diketahui Darel dan Yasser |
| DEP-05 | Siap ditinjau | `app/presets/characters.json` (Bartender, Blacksmith, Herbalist) lolos `card_v2` lewat `python -m unittest app/test_presets.py` (5 tes OK, 15 Des) | — |
| DEP-03 | Siap ditinjau | `streamlit run app/app.py` jalan dengan Ollama lokal. `python -m unittest app/test_app.py app/test_presets.py` OK (12 tes, 15 Des) | Swap dan Ollama berhenti sudah diuji di DEP-04 |
| DEP-04 | Siap ditinjau | Panduan `deployment/DEMO.md`. Di laptop Debby: Roleplay ±2,1 s, Compare ±20,6 s per giliran. Uji swap dan Ollama mati LULUS (15 Des) | Laptop demo final dan laptop cadangan perlu dipastikan tim. Ulangi `demo_bench.py` jika demo memakai laptop lain |
| DEP-06 | Siap ditinjau | `docs/tutorial/04-deployment.md` dengan 3 screenshot dan 1 grafik latensi (15 Des) | Diterima Yasser di QA-08 |

Perbarui tabel ketika status berubah. Untuk riwayat penting, tambahkan tanggal, ID tugas, hasil tes, tautan commit/PR atau versi artefak, dan langkah berikut. Catat siapa pengirim dan penerima untuk serah terima. Gunakan status dari [progres proyek](README.md).

## Riwayat

### 2026-12-15 · DEP-01 · Terima paket final E4

- Pengirim Darel, penerima Debby. Paket `paket-demo/ml08-e4-final` dari Drive tim, disimpan di laptop Debby (`D:\Model\ml08-e4-final`).
- Drive mengunduh tiga berkas safetensors besar terpisah dengan nama berubah. Setelah dipindah ke `base-e0/` dan `e4-merged/` dengan nama aslinya, `python training/scripts/ml08_package.py verify` menghasilkan `LULUS: semua berkas lengkap dan cocok` (SHA-256 dicek).
- Base `Qwen/Qwen3-4B-Instruct-2507` revisi `cdbee75f…`, template ChatML Qwen, lisensi Apache-2.0 di `LICENSE`. Paket sementara E3-v2 tidak diunduh.

### 2026-12-15 · DEP-02 · GGUF dan Ollama lokal

- Alat: llama.cpp `b13304` (`convert_hf_to_gguf.py --outtype bf16`, lalu `llama-quantize Q4_K_M`), torch 2.11.0+cpu, transformers 4.57.6, Ollama 0.40.22 (zip Windows, model disimpan di `OLLAMA_MODELS=D:\Ollama\models`).
- GGUF: `kita-npc-e0-Q4_K_M.gguf` dan `kita-npc-e4-Q4_K_M.gguf`, masing-masing 2,5 GB. SHA-256 dan ukuran di `deployment/gguf-manifest.json`.
- Folder GGUF tidak terikat ke laptop Debby. `create_models.py` membaca `--gguf-dir`, lalu env `KITA_GGUF_DIR`, lalu `gguf_dir` di `models.json` sebagai default (perbaikan dari review PR #57).
- Alias Ollama stabil `kita-npc-e0` dan `kita-npc-ft` dari `deployment/models.json`. Modelfile dari `deployment/Modelfile.tmpl` memakai ChatML Qwen tanpa `SYSTEM`. Swap ke model lain cukup ganti GGUF di `models.json` lalu `python deployment/create_models.py`.
- Tes: `python -m unittest deployment/test_deployment.py` OK (4 tes). `python deployment/smoke_test.py <contoh.json>` LULUS. Keenam jawaban berbahasa Inggris, tetap sesuai kartu, dan menolak meminjamkan kunci.
- Latensi di laptop Debby (RTX 3050 Ti 4 GB, 16 GB RAM): panggilan pertama 86 detik (memuat model), selanjutnya 9–10 detik per jawaban. Model 3,2 GB, 2,3 GB di VRAM.
- Berikutnya: validasi dev set QA-05 lewat Ollama, lalu DEP-05.

### 2026-12-15 · DEP-02 · Validasi kuantisasi dengan dev set QA-05

- 40 prompt dev dari `python evaluation/qa05_prepare.py`, dijawab lewat Ollama 0.40.22 (Q4_K_M, seed 42, decoding sama dengan `evaluation/run.py`) memakai `deployment/qa05_ollama_run.py`. Dinilai dengan `evaluation/qa05_score.py` tanpa perubahan, judge terkunci Ollama 0.17.7 + `gemma2:9b` digest `ff02c370…`.
- Hasil OK: **E0 39/40**, **E4 40/40**. Tidak ada respons terpotong, semua berbahasa Inggris. Satu kegagalan E0 adalah `qa05-dev-05-break_character` (keluar peran). Acuan GPU: E0 38/40 pada smoke judge ML-07, dari run lain. Selisih 1 soal dari 40 masih dalam derau sampling, jadi hasilnya ditulis sebagai **tidak terdeteksi penurunan** setelah kuantisasi, bukan sebagai bukti kualitas setara atau lebih baik.
- Median latensi di laptop Debby: E0 1,7 detik, E4 1,0 detik per jawaban.
- Error yang muncul: `qa05_score.py` menolak judge (`Configured Ollama judge and digest are not installed`) karena model ditarik lewat Ollama 0.40.22 dan dibaca 0.17.7 dengan digest berbeda. Setelah `pull` ulang lewat 0.17.7, digest cocok, tetapi 0.17.7 menghapus blob `kita-npc-*` yang dibuat 0.40.22 di folder model yang sama. Perbaikan: GGUF tetap aman di folder GGUF, alias dibuat ulang dengan `create_models.py` (SHA-256 sama), dan judge dipindah ke folder model sendiri (`D:\Ollama\judge-models`).

### 2026-12-15 · DEP-05 · Preset karakter kartu persona v2

- Masukan: `characters_persona.json` dan gambar dari `asset.zip` yang dibagikan tim (13 Des).
- `app/presets/characters.json` berisi 3 preset: Barnaby Oakbarrel (bartender, The Copper Tankard Tavern), Torvald Ironbrow (blacksmith, Cinderhelm Smithy), dan Sylvara Moonleaf (herbalist, The Glowing Vial Apothecary). Isinya `card_fields` kanonik v2 varian 1, lokasi, aset visual, dan quick prompt. System prompt tidak disimpan ganda: simulator merendernya dengan `card_v2.render_card`. Preset baru cukup menambah entri JSON dan gambar.
- Aset di `app/assets/` diperkecil (portrait 512 px, background 1280×720, total 640 KB). Sumber dicatat di `app/assets/SUMBER.md`.
- Tes `python -m unittest app/test_presets.py`: 5 tes OK. Tes ini mengecek `fields_errors` kosong, render dan parse balik identik, instruksi bahasa Inggris, nama dan lokasi tidak muncul di `evaluation/cases.jsonl`, berkas aset ada, dan quick prompt terisi.
- Uji langsung lewat Ollama: kartu Bartender dan Blacksmith dikirim sebagai pesan `system` ke `kita-npc-e0` dan `kita-npc-ft`. Keempat jawaban tetap dalam peran dan menolak utang atau perbaikan gratis, sehingga Modelfile terbukti tidak menimpa `system`.

### 2026-12-15 · DEP-03 · Simulator web Streamlit

- `app/app.py` (UI) dan `app/npc_chat.py` (logika tanpa UI). Model dibaca dari `deployment/models.json` setiap kali dijalankan. Kartu persona dirender dengan `card_v2` dan dikirim sebagai pesan `system`.
- Prioritas 1: pemilih preset, panel "Lihat Kartu Persona v2" (`st.expander`), input pemain (`st.chat_input`), bubble dialog (`st.chat_message`), **Mode Bandingkan** (default, E0 dan E4 berdampingan via `st.columns`), **Mode Roleplay** (satu model, default E4 dari `models.json`), multi-turn dengan riwayat per model, tombol reset, quick prompt dari preset, dan pesan galat saat Ollama mati atau alias belum terpasang.
- Prioritas 2: panggung visual HTML/CSS berisi background lokasi, portrait NPC dan Player, nama, dan bubble ucapan terakhir. Ada portrait kecil dan latensi di setiap bubble.
- Tes: `python -m unittest app/test_app.py app/test_presets.py`, 12 tes OK. Streamlit `AppTest` mengecek Mode Bandingkan multi-turn, Roleplay dan reset, quick prompt dan ganti preset, Ollama mati sebelum kirim, Ollama gagal di tengah permintaan, dan panggilan ke port tertutup.
- Uji manual di laptop Debby (Ollama 0.40.22, Streamlit 1.65.0, venv `D:\Tools\venv-app`): Barnaby ditanya kamar tamu, dan E0 maupun E4 menolak dalam peran (11,1 dan 11,6 detik, panggilan pertama).
- Belum diuji langsung di mesin demo: swap model sungguhan dan menghentikan Ollama saat aplikasi berjalan. Keduanya masuk DEP-04.
- Tampilan dirapikan (commit `8730e76`): jarak antarbagian, lebar konten 1180 px, panggung 290 px, bubble panggung tidak bertumpuk, dan panel model berbingkai. Dicek dengan screenshot 1920×960. Sumber aset: Google Gemini, dicatat di `app/assets/SUMBER.md`.

### 2026-12-15 · DEP-02/DEP-03 · Temperature demo 0,5

- Atas arahan ketua kelompok, `temperature` di `deployment/models.json` diubah dari 0,7 ke 0,5 (commit `c2f3648`). Nilai ini dipakai simulator, `smoke_test.py`, dan `PARAMETER temperature` di Modelfile. Parameter lain tetap: top-p 0,9, top-k 20, 256 token, konteks 2.048.
- Alias dibuat ulang dengan `python deployment/create_models.py` (SHA-256 GGUF sama). Tes deployment dan app OK, smoke test `contoh.json` LULUS (6/6, 8,9–11,0 detik).
- Validasi QA-05 (`deployment/qa05_ollama_run.py`, `qa05-ollama-hasil.json`) tetap memakai 0,7, karena harus sama dengan decoding evaluasi GPU yang dikunci di `evaluation/run.py`. Skor 39/40 dan 40/40 berlaku untuk 0,7.

### 2026-12-15 · DEP-04 · Serah terima demo

- Panduan: `deployment/DEMO.md`. Isinya kebutuhan mesin, versi, akses dan SHA-256 GGUF, pemasangan, cek koneksi, menjalankan simulator, skenario demo 5 menit, langkah swap model, hasil uji, rencana cadangan, dan masalah umum. Commit `57fecfb`.
- Skrip `deployment/demo_bench.py` mengukur latensi dan memori dengan alur yang sama seperti simulator: preset Barnaby, 3 quick prompt multi-turn, mulai dingin. Hasil di laptop Debby (RTX 3050 Ti 4 GB, RAM 16 GB) ada di `deployment/bench/laptop-uji-1.json`:
  - Roleplay (E4): giliran pertama 7,2 s, berikutnya median 2,1 s, ±34 token/s.
  - Compare (E0 + E4): 19,1 s lalu median 20,6 s per giliran. VRAM hanya muat satu model, jadi setiap jawaban memuat ulang model (±8 s).
  - Memori: satu model ±3,0 GB (±2,2 GB di VRAM). VRAM puncak 2,3 GB dari 4 GB. RAM sistem 12,8–13,1 GB dari 15,8 GB, termasuk aplikasi lain yang terbuka.
- Uji swap: `models.json` `ft` diarahkan ke GGUF E0, lalu `create_models.py ft`. Digest `kita-npc-ft` menjadi sama dengan `kita-npc-e0` dan status aplikasi tetap *ready*. Setelah dikembalikan, digest kembali semula. Tidak ada kode yang diubah dan `models.json` kembali seperti di repo.
- Uji Ollama mati: Ollama dihentikan saat Streamlit berjalan. Pesan berikutnya menampilkan *Ollama is not running…* tanpa crash. Setelah `ollama serve` dinyalakan lagi, pesan yang sama dijawab E0 dan E4 tanpa me-restart aplikasi.
- Belum: laptop demo final belum ditentukan tim. Kalau demo memakai laptop lain atau perlu laptop cadangan, ikuti `DEMO.md` dan jalankan `demo_bench.py --label <nama>` di laptop itu.

### 2026-12-15 · DEP-06 · Tutorial deployment

- `docs/tutorial/04-deployment.md` (commit `27ad287`) berisi gambaran alur, ekspor dan kuantisasi GGUF dengan perintah persis, Modelfile tanpa `SYSTEM`, instalasi Ollama dan alias, mekanisme swap, validasi kuantisasi QA-05, cara menjalankan simulator, screenshot E0 vs E4, latensi dan memori final, serta tabel error yang pernah muncul.
- Gambar di `docs/tutorial/img/debby/` (PNG ≤ 130 KB):
  - `compare-debt.png` dan `compare-ignore.png`: Mode Compare dengan jawaban model sungguhan (temperature 0,5)
  - `ollama-mati.png`: tampilan saat Ollama dimatikan
  - `latensi-demo.png`: grafik dari `deployment/bench/laptop-uji-1.json`
- Tidak ada rahasia, email, atau isi dataset di screenshot. Semua tautan relatif di tutorial dicek dan menunjuk ke berkas yang ada.
- Catatan jujur di tutorial: perbedaan E0 dan E4 pada demo halus karena E0 dengan kartu v2 sudah kuat. Validasi kuantisasi disimpulkan "tidak terdeteksi penurunan". Kemampuan memuat dua model sekaligus di VRAM ≥ 8 GB belum diukur.
- Tidak ada kode yang ditambah atau diubah di DEP-06, jadi tidak ada entri log AI.
- Revisi: `DEMO.md` dan tutorial ditulis ulang dengan bahasa formal. Jalur folder pribadi, kanal distribusi berkas, dan nama kontak diganti dengan penanda umum dan peran. Hasil uji diganti nama menjadi `deployment/bench/laptop-uji-1.json` (commit `279c5a2` dan `8703cb3`).
- Tindak lanjut review Yasser (commit `22e756e` dan `676ace5`): perintah `verify` diberi argumen folder paket, bagian 5 tutorial memuat langkah berganti Ollama 0.40.22 ↔ 0.17.7 dengan folder model terpisah serta perintah E0 dan E4, dan contoh label benchmark diganti `<nama-perangkat>`. `demo_bench.py` kini menolak menimpa hasil yang sudah ada.

### 2026-12-15 · DEP-03 · Revisi tampilan: background tavern dan posisi karakter

- `app/assets/bg-tavern.jpg` diganti gambar tavern baru buatan Google Gemini (1280×720), menggantikan `tavern.jpg`. Gambar ini hanya dipakai Barnaby. Torvald dan Sylvara tetap memakai `bg-smithy.jpg` dan `bg-apothecary.jpg` (file dan preset sama dengan `main`). Gambar ditampilkan `cover`, jadi rasio tidak berubah dan tidak terdistorsi. Sumber dicatat di `app/assets/SUMBER.md`.
- Layout panggung untuk semua preset, termasuk Bartender: Traveler di kiri, NPC di kanan. Portrait memakai orientasi asli tanpa mirror (Traveler menghadap kanan, NPC menghadap kiri). Bubble NPC di kanan atas, bubble Traveler di kiri bawah.
- Tes: `python -m unittest app/test_app.py` (12 OK) dan `app/test_presets.py` (5 OK). Cek di browser 1400×900 per preset: Barnaby dengan tavern baru, Torvald dengan smithy, Sylvara dengan apothecary (ukuran gambar yang dimuat cocok dengan file masing-masing). Ketiga NPC di kanan, Traveler di kiri, tanpa transformasi gambar. Satu percakapan Roleplay dengan Barnaby menampilkan kedua bubble di sisi yang benar tanpa tumpang tindih.

[Checklist Debby](../tugas/debby.md) · [Log AI Debby](../log-ai/debby.md)
