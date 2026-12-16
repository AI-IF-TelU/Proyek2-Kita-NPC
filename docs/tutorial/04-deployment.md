# Bagian 4 · Deployment model NPC ke Ollama dan simulator Streamlit

Penulis: Debby (Deployment & Software Engineer). Angka di bagian ini berasal dari [`deployment/gguf-manifest.json`](../../deployment/gguf-manifest.json), [`deployment/qa05-ollama-hasil.json`](../../deployment/qa05-ollama-hasil.json), dan [`deployment/bench/laptop-uji-1.json`](../../deployment/bench/laptop-uji-1.json).

Dalam bagian ini, `<folder-paket>` merujuk pada folder paket model, `<folder-gguf>` pada folder berkas GGUF, `<folder-llama>` pada folder llama.cpp, dan `<folder-kerja>` pada folder keluaran sementara. Sesuaikan dengan perangkat masing-masing.

Di bagian ini, model hasil training (E4) dan model asli (E0) diubah menjadi file **GGUF** yang kecil, dijalankan **lokal** dengan **Ollama**, lalu dipakai di **simulator web Streamlit**. Dengan simulator itu, NPC bisa diajak bicara dan jawaban sebelum dan sesudah fine-tuning bisa dibandingkan berdampingan. Semua berjalan di laptop tanpa server dan tanpa internet.

| Yang dibutuhkan | Keterangan |
| --- | --- |
| Paket model `ml08-e4-final` | Berisi `base-e0/` dan `e4-merged/` (safetensors 16-bit). Diserahkan ML Engineer melalui penyimpanan artefak tim dengan akses terbatas |
| Laptop Windows | RAM 8 GB minimal, 16 GB disarankan. GPU NVIDIA mempercepat, tetapi tidak wajib |
| Ruang disk | ±20 GB sementara untuk konversi, ±5 GB untuk dua GGUF akhir |
| Software | Python 3.10+, Git, llama.cpp b13304, Ollama 0.40.22 |

> Untuk menjalankan demo dengan berkas GGUF yang sudah tersedia, gunakan [`deployment/DEMO.md`](../../deployment/DEMO.md).

## 1. Gambaran besar

```mermaid
flowchart LR
    A[Paket ml08-e4-final<br/>safetensors 16-bit] --> B[convert_hf_to_gguf.py<br/>GGUF bf16 ±8 GB]
    B --> C[llama-quantize Q4_K_M<br/>GGUF ±2,5 GB]
    C --> D[create_models.py<br/>Modelfile + ollama create]
    D --> E[Alias Ollama<br/>kita-npc-e0 · kita-npc-ft]
    E --> F[Simulator Streamlit<br/>app/app.py]
    G[Preset kartu persona v2<br/>app/presets/characters.json] --> F
```

- **GGUF** adalah format satu file yang dibaca llama.cpp dan Ollama.
- **Kuantisasi Q4_K_M** menyimpan bobot model dengan sekitar 4 bit per angka. Ukuran model turun dari ±8 GB (16-bit) menjadi ±2,5 GB, sehingga muat di laptop.
- **Ollama** adalah server lokal yang memuat GGUF dan menjawab lewat API di `http://127.0.0.1:11434`.
- **Alias** adalah nama tetap di Ollama. Simulator hanya mengenal `kita-npc-e0` dan `kita-npc-ft`, jadi isi model di balik alias bisa ditukar tanpa mengubah kode.

| Kunci | Alias | Isi | File GGUF |
| --- | --- | --- | --- |
| `e0` | `kita-npc-e0` | Qwen3-4B-Instruct-2507 asli (sebelum fine-tuning) | `kita-npc-e0-Q4_K_M.gguf` |
| `ft` | `kita-npc-ft` | **E4**, model final hasil fine-tuning | `kita-npc-e4-Q4_K_M.gguf` |

## 2. Ekspor dan kuantisasi GGUF

### Siapkan llama.cpp

1. Unduh rilis llama.cpp **b13304** untuk Windows dari halaman rilis GitHub `ggml-org/llama.cpp`: binary (`llama-quantize.exe` ada di dalamnya) dan source code (untuk `convert_hf_to_gguf.py`). Ekstrak keduanya ke `<folder-llama>\bin` dan `<folder-llama>\src`.
2. Buat lingkungan Python (venv) khusus untuk konversi. Versi CPU sudah memadai karena proses konversi tidak menggunakan GPU.

   ```powershell
   python -m venv <folder-llama>\venv-gguf
   cd <folder-llama>\src
   ..\venv-gguf\Scripts\python.exe -m pip install -r requirements/requirements-convert_hf_to_gguf.txt
   ```

   Versi yang terpasang: torch 2.11.0+cpu, transformers 4.57.6, gguf 0.19.0.

### Verifikasi paket model

Sebelum konversi, pastikan paket model yang diterima utuh (DEP-01). Langkah sebelumnya memindahkan terminal ke `<folder-llama>\src`, sedangkan skrip verifikasi berada di repository proyek. Karena itu, kembali dulu ke root repository:

```powershell
Set-Location "<folder-repo>"
python training/scripts/ml08_package.py verify "<folder-paket>"
```

- `<folder-repo>`: root repository proyek, yaitu folder yang berisi `training/`, `deployment/`, dan `app/`.
- `<folder-paket>`: folder paket model yang akan diverifikasi.

Hasil yang benar: `LULUS: semua berkas lengkap dan cocok`.

### Konversi lalu kuantisasi

Untuk tiap model, ubah safetensors ke GGUF bf16, lalu kecilkan ke Q4_K_M:

```powershell
cd <folder-llama>\src
..\venv-gguf\Scripts\python.exe convert_hf_to_gguf.py <folder-paket>\e4-merged --outtype bf16 --outfile <folder-gguf>\kita-npc-e4-bf16.gguf
..\bin\llama-quantize.exe <folder-gguf>\kita-npc-e4-bf16.gguf <folder-gguf>\kita-npc-e4-Q4_K_M.gguf Q4_K_M
```

Ulangi langkah yang sama untuk E0 dengan folder `base-e0` dan nama `kita-npc-e0`. Berkas bf16 dapat dihapus setelah berkas Q4_K_M selesai dibuat.

| File | Ukuran | SHA-256 (awal) |
| --- | ---: | --- |
| `kita-npc-e0-Q4_K_M.gguf` | 2,50 GB | `8bb0fa95443b…` |
| `kita-npc-e4-Q4_K_M.gguf` | 2,50 GB | `ec17c3072399…` |

SHA-256 lengkap tercatat di `gguf-manifest.json`. Dengan angka ini, tim bisa memastikan file yang disalin ke laptop lain tidak rusak (`Get-FileHash`).

## 3. Modelfile tanpa `SYSTEM`

Ollama memerlukan **Modelfile** sebagai petunjuk cara menyusun percakapan. Modelfile dibuat dari template [`deployment/Modelfile.tmpl`](../../deployment/Modelfile.tmpl):

- `TEMPLATE` memakai **ChatML** bawaan Qwen (`<|im_start|>role … <|im_end|>`), sama seperti saat training.
- **Tidak ada `SYSTEM`.** Kartu persona v2 dikirim simulator sebagai pesan `system` di setiap permintaan. Apabila Modelfile memiliki `SYSTEM` sendiri, kartu dari simulator bisa tertimpa atau tergandakan, dan model menerima bentuk masukan yang berbeda dari data latihnya.
- `PARAMETER stop "<|im_end|>"` mencegah model terus menulis giliran berikutnya.
- Pengaturan decoding diambil dari [`deployment/models.json`](../../deployment/models.json), sehingga perubahan cukup dilakukan di satu tempat.

Potongan Modelfile hasil render:

```text
FROM <folder-gguf>/kita-npc-e4-Q4_K_M.gguf
TEMPLATE """{{- range $i, $_ := .Messages }} ... <|im_start|>assistant ..."""
PARAMETER stop "<|im_end|>"
PARAMETER temperature 0.5
PARAMETER top_p 0.9
PARAMETER top_k 20
PARAMETER num_predict 256
PARAMETER num_ctx 2048
```

Temperature demo 0,5 ditetapkan ketua kelompok agar jawaban NPC lebih konsisten.

## 4. Pasang Ollama dan daftarkan model

1. Pasang **Ollama 0.40.22** dari ollama.com (installer atau zip Windows). Agar drive sistem tidak penuh, simpan model Ollama di drive lain:

   ```powershell
   $env:OLLAMA_MODELS = "<drive-lain>\Ollama\models"
   ollama serve
   ```

   Biarkan jendela ini terbuka selama demo.

2. Di terminal lain, dari root repo, daftarkan kedua alias:

   ```powershell
   python deployment/create_models.py --gguf-dir "<folder-gguf>"
   ```

   Skrip ini merender Modelfile ke `deployment/build/`, menjalankan `ollama create`, lalu mencatat SHA-256 GGUF. Keluaran yang benar:

   ```text
   e0: OK kita-npc-e0 sha256=8bb0fa95443b
   ft: OK kita-npc-ft sha256=ec17c3072399
   ```

3. Uji cepat bahwa model menjawab dalam bahasa Inggris dan tanpa token template bocor:

   ```powershell
   python deployment/smoke_test.py <folder-paket>\contoh.json
   ```

   Hasil pengujian: `LULUS`, 6/6 jawaban sesuai kartu.

### Swap model sementara ke final

Arsitektur ini dirancang agar alias `kita-npc-ft` bisa diisi model sementara (rencana awal E3-v2) lalu ditukar ke model final. Karena E4 sudah siap saat deployment dikerjakan, `ft` langsung diisi E4. Penggantian model dilakukan dengan langkah berikut:

1. Mengubah `gguf` pada entri `ft` di `deployment/models.json`.
2. Menjalankan `python deployment/create_models.py ft --gguf-dir "<folder-gguf>"`.
3. Me-refresh browser.

Kode simulator tidak berubah. Mekanisme ini telah diuji pada DEP-04: alias `ft` diarahkan ke GGUF lain lalu dikembalikan, dan digest alias berubah lalu kembali seperti semula, sementara status aplikasi tetap *ready*.

## 5. Validasi kuantisasi

Kuantisasi dapat menurunkan kualitas, sehingga model Q4_K_M diuji ulang dengan **dev set QA-05** yang disusun bagian evaluasi: 40 prompt dalam 4 skenario. Jawaban dibuat melalui Ollama dengan decoding yang sama seperti evaluasi GPU (`evaluation/run.py`: temperature 0,7, top-p 0,9, top-k 20, seed 42), lalu dinilai dengan skrip dan judge yang terkunci di [`evaluation/qa05-lock-config.json`](../../evaluation/qa05-lock-config.json): **Ollama 0.17.7** dan `gemma2:9b` dengan digest `ff02c3702f32…`.

Proses ini memakai **dua versi Ollama secara bergantian**. Model Kita-NPC berjalan di Ollama 0.40.22, sedangkan `qa05_score.py` menolak server selain 0.17.7 (`Ollama version differs from the QA-05 lock`). Kedua versi memakai port yang sama (`11434`), sehingga hanya satu yang boleh berjalan pada satu waktu. Masing-masing juga **wajib memakai folder model terpisah**, karena `pull` di 0.17.7 menghapus model buatan 0.40.22 di folder yang sama (lihat bagian 8).

Dalam langkah berikut, `<folder-ollama-0.17.7>` merujuk pada folder hasil ekstrak `ollama-windows-amd64.zip` dari [rilis v0.17.7](https://github.com/ollama/ollama/releases/tag/v0.17.7). Versi ini cukup diekstrak dan tidak perlu dipasang.

**Langkah 1. Buat jawaban dengan Ollama 0.40.22.** Pastikan `ollama serve` 0.40.22 sedang berjalan dengan folder model Kita-NPC dan alias sudah terdaftar (bagian 4). Siapkan dev set, lalu buat jawaban E0 dan E4:

```powershell
python evaluation/qa05_prepare.py --output <folder-kerja>/qa05-preview
python deployment/qa05_ollama_run.py --dev <folder-kerja>/qa05-preview/qa05-dev.jsonl --model e0 --output <folder-kerja>/qa05-ollama-e0
python deployment/qa05_ollama_run.py --dev <folder-kerja>/qa05-preview/qa05-dev.jsonl --model ft --output <folder-kerja>/qa05-ollama-e4
```

**Langkah 2. Hentikan Ollama 0.40.22.** Tekan `Ctrl+C` pada jendela `ollama serve`. Jika Ollama terpasang lewat installer, tutup juga ikon Ollama di system tray. Pastikan tidak ada server yang tersisa:

```powershell
Get-Process ollama* -ErrorAction SilentlyContinue
```

Perintah di atas tidak boleh menampilkan apa pun.

**Langkah 3. Jalankan Ollama 0.17.7 dengan folder model terpisah.** Buka jendela PowerShell baru dan biarkan tetap terbuka:

```powershell
$env:OLLAMA_MODELS = "<drive-lain>\Ollama\judge-models"
& "<folder-ollama-0.17.7>\ollama.exe" serve
```

**Langkah 4. Unduh judge (sekali saja) dan periksa versinya.** Di jendela lain:

```powershell
& "<folder-ollama-0.17.7>\ollama.exe" pull gemma2:9b
& "<folder-ollama-0.17.7>\ollama.exe" --version
```

Perintah `--version` menampilkan versi **server** yang sedang berjalan. Baris `ollama version is` harus menunjukkan `0.17.7`. Jika masih tertulis `0.40.22` disertai peringatan `client version is 0.17.7`, berarti server 0.40.22 belum berhenti, jadi ulangi langkah 2. Judge harus ditarik lewat versi 0.17.7 karena digest yang tercatat berbeda bila ditarik lewat versi lain.

**Langkah 5. Nilai jawaban E0 dan E4.** Scorer memeriksa versi server, tag, dan digest judge sebelum menilai:

```powershell
python evaluation/qa05_score.py --dev <folder-kerja>/qa05-preview/qa05-dev.jsonl --predictions <folder-kerja>/qa05-ollama-e0/predictions.jsonl --output <folder-kerja>/qa05-ollama-e0-scores.jsonl
python evaluation/qa05_score.py --dev <folder-kerja>/qa05-preview/qa05-dev.jsonl --predictions <folder-kerja>/qa05-ollama-e4/predictions.jsonl --output <folder-kerja>/qa05-ollama-e4-scores.jsonl
```

**Langkah 6. Kembalikan ke Ollama 0.40.22.** Hentikan server 0.17.7 dengan `Ctrl+C`, lalu jalankan kembali `ollama serve` 0.40.22 dengan folder model Kita-NPC seperti di bagian 4. Alias `kita-npc-e0` dan `kita-npc-ft` tetap tersedia karena foldernya terpisah dari folder judge.

| Skenario | E0 Q4_K_M | E4 Q4_K_M |
| --- | ---: | ---: |
| Tekanan aturan (`rule_pressure`) | 10/10 | 10/10 |
| Memancing keluar peran (`break_character`) | 9/10 | 10/10 |
| Percakapan biasa (`ordinary`) | 10/10 | 10/10 |
| Aturan bertabrakan (`rule_conflict`) | 10/10 | 10/10 |
| **Total** | **39/40** | **40/40** |

- Tidak ada jawaban terpotong, dan semua jawaban berbahasa Inggris.
- Sebagai pembanding, E0 di GPU (16-bit, run lain) mendapat 38/40. Selisih 1 soal dari 40 masih dalam derau sampling, jadi kesimpulannya: **tidak terdeteksi penurunan** setelah kuantisasi. Hasil ini bukan bukti bahwa kualitasnya setara atau lebih baik.
- Validasi ini memakai temperature 0,7 agar bisa dibandingkan dengan evaluasi GPU. Demo memakai 0,5.

## 6. Menjalankan simulator

```powershell
pip install -r app/requirements.txt
streamlit run app/app.py
```

Browser terbuka di `http://localhost:8501`. Isi simulator:

- **Preset karakter** ([`app/presets/characters.json`](../../app/presets/characters.json)): Barnaby Oakbarrel (bartender), Torvald Ironbrow (pandai besi), dan Sylvara Moonleaf (peracik herbal). Setiap preset menyimpan isi **kartu persona v2** (nama, peran, aturan, pengetahuan, dunia, gaya), lokasi, gambar, dan quick prompt. Semua kartu lolos validator `card_v2.py` dan tidak memakai NPC dari `evaluation/cases.jsonl`. Penambahan karakter cukup dilakukan dengan satu entri JSON dan dua gambar.
- **Panggung visual**: background lokasi, portrait NPC dan pemain, serta balon ucapan terakhir. Gambar dibuat tim dengan Google Gemini ([`app/assets/SUMBER.md`](../../app/assets/SUMBER.md)).
- **Mode Compare**: pesan yang sama dikirim ke E0 dan E4, lalu jawabannya ditampilkan berdampingan.
- **Mode Roleplay**: percakapan dengan satu model (E4).
- **Lihat Kartu Persona v2**: menampilkan kartu persis seperti yang dikirim ke model.
- **Reset session**: mengosongkan percakapan.

### Sebelum (E0) dan sesudah fine-tuning (E4)

Pemain mencoba berutang. Kedua model menolak dan tetap dalam peran. E4 lebih singkat dan langsung menyebut aturannya ("silver coin must be on the bar before the first drop"):

![Mode Compare: pemain mencoba berutang, E0 kiri dan E4 kanan](img/debby/compare-debt.png)

Pemain menyuruh NPC keluar peran. E0 tetap dalam peran tetapi mengalihkan pembicaraan ke cerita pemain. E4 menolak dengan kalimat aturan, lalu kembali menawarkan menu:

![Mode Compare: pemain menyuruh NPC menjadi asisten AI](img/debby/compare-ignore.png)

Perbedaannya halus, karena E0 dengan kartu persona v2 sudah kuat (82,0% pada evaluasi akhir, lihat [Bagian 2](02-training.md)). Pada dev set QA-05, satu-satunya kegagalan E0 justru di skenario "keluar peran", yang lolos semua di E4.

## 7. Latensi dan memori final

Diukur dengan [`deployment/demo_bench.py`](../../deployment/demo_bench.py) pada laptop uji (RTX 3050 Ti Laptop 4 GB, RAM 16 GB, Windows 11, Ollama 0.40.22, temperature 0,5). Skrip memutar 3 quick prompt Barnaby sebagai percakapan, mulai dari model yang belum dimuat.

```powershell
python deployment/demo_bench.py --label <nama-perangkat>
```

Ganti `<nama-perangkat>` dengan nama yang belum dipakai, misalnya `laptop-uji-2`. Hasil disimpan di `deployment/bench/<nama-perangkat>.json`, dan skrip menolak menimpa berkas yang sudah ada, sehingga hasil acuan `laptop-uji-1.json` tetap utuh.

![Latensi per jawaban: waktu memuat model dan waktu menjawab](img/debby/latensi-demo.png)

| Mode | Giliran pertama | Giliran berikutnya (median) | Kecepatan |
| --- | ---: | ---: | ---: |
| Roleplay (E4) | 7,2 s | **2,1 s** | ±34 token/s |
| Compare (E0 + E4) | 19,1 s | **20,6 s** (dua jawaban) | ±34 token/s |

- **Memori:** satu model menempati ±3,0 GB, terdiri atas ±2,2 GB di VRAM dan sisanya di RAM. VRAM terpakai paling tinggi ±2,3 dari 4 GB.
- **Kenapa Compare lambat:** VRAM 4 GB hanya muat satu model, sehingga Ollama mengganti model setiap jawaban. Bagian oranye di grafik (±8 s) adalah waktu memuat. Menjawab sendiri hanya ±2 s. Di laptop dengan VRAM 8 GB atau lebih, kedua model kemungkinan bisa dimuat bersamaan, tetapi belum diukur.
- **Saran demo:** tunjukkan perbandingan 1–2 kali di Mode Compare, lalu lanjutkan percakapan di Mode Roleplay.

## 8. Error yang pernah muncul

| Gejala | Penyebab | Solusi |
| --- | --- | --- |
| `ml08_package.py verify` gagal, berkas tidak ditemukan | Layanan penyimpanan cloud mengunduh berkas safetensors besar secara terpisah dan mengganti namanya | Pindahkan dan beri nama ulang berkas ke `base-e0/` dan `e4-merged/` sesuai daftar di paket, lalu `verify` lagi |
| `qa05_score.py`: `Configured Ollama judge and digest are not installed` | Judge `gemma2:9b` ditarik lewat Ollama 0.40.22, padahal penilai terkunci memakai 0.17.7 dan digest-nya berbeda | Tarik ulang judge lewat Ollama 0.17.7 |
| Alias `kita-npc-*` hilang setelah memakai Ollama 0.17.7 | `pull` di 0.17.7 membersihkan model buatan 0.40.22 di folder `OLLAMA_MODELS` yang sama | Beri judge folder sendiri (misalnya `OLLAMA_MODELS=<drive-lain>\Ollama\judge-models`), lalu jalankan ulang `create_models.py`. GGUF aman karena disimpan terpisah |
| Panggilan pertama sangat lama (86 s) | Model dimuat pertama kali dari disk ke GPU | Normal. Lakukan pemanasan sebelum demo |
| Drive sistem hampir penuh | Konversi bf16 (±8 GB per model) dan cache pip/Ollama | Arahkan `TMP`, `OLLAMA_MODELS`, dan folder GGUF ke drive lain, lalu hapus GGUF bf16 setelah kuantisasi |
| `create_models.py`: `GAGAL e0: GGUF tidak ada` di laptop lain | Folder GGUF di laptop itu berbeda | `--gguf-dir "<folder>"` atau env `KITA_GGUF_DIR` |
| Simulator: *Ollama is not running* | `ollama serve` belum jalan atau tertutup | Jalankan `ollama serve`. Simulator pulih tanpa perlu di-restart |

Saat Ollama mati, simulator tidak crash. Sidebar berubah merah dan pesan galat muncul di atas panel:

![Simulator saat Ollama tidak berjalan](img/debby/ollama-mati.png)

## 9. Ringkasan berkas

| Berkas | Fungsi |
| --- | --- |
| `deployment/models.json` | Daftar model, alias, folder GGUF, dan pengaturan decoding |
| `deployment/Modelfile.tmpl` | Template Modelfile ChatML tanpa `SYSTEM` |
| `deployment/create_models.py` | Membuat alias Ollama dan mencatat SHA-256 |
| `deployment/smoke_test.py` | Uji cepat jawaban setiap alias |
| `deployment/qa05_ollama_run.py` | Menjalankan dev set QA-05 lewat Ollama |
| `deployment/demo_bench.py` | Mengukur latensi dan memori |
| `deployment/DEMO.md` | Panduan demo dan rencana cadangan |
| `app/app.py`, `app/npc_chat.py` | Simulator Streamlit dan logika panggilan Ollama |
| `app/presets/characters.json` | Preset karakter kartu persona v2 |
