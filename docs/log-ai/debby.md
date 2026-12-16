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
Lanjutkan validasi kuantisasi: jalankan dev set QA-05 pada model E0 dan E4 melalui Ollama, lalu nilai dengan scorer dan judge yang terkunci.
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
Kerjakan DEP-05: susun preset karakter simulator dalam format kartu persona v2 beserta aset visualnya, dan pastikan lolos validator card_v2.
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
Kerjakan DEP-03: bangun simulator Streamlit dengan Mode Bandingkan dan Roleplay, panggung visual, quick prompt, reset sesi, serta penanganan galat Ollama.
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
Catat sumber aset sebagai gambar hasil Google Gemini. Rapikan tampilan simulator: beri jarak antara panggung dan panel kartu persona, serta sesuaikan proporsi setiap elemen agar nyaman dilihat.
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
Ubah temperature demo dari 0,7 menjadi 0,5 sesuai arahan ketua kelompok.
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
Tindak lanjuti review PR #57: (1) folder GGUF jangan tertanam pada jalur mesin Debby, sediakan argumen --gguf-dir atau variabel lingkungan dengan nilai lama sebagai default; (2) ganti klaim 'tidak ada penurunan berarti' menjadi 'tidak terdeteksi penurunan'.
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
Kerjakan DEP-04: susun panduan demo, ukur latensi dan memori di laptop uji, serta uji penggantian model dan kondisi Ollama dihentikan.
```

## 2026-12-15 · DEP-04/DEP-06 · Bahasa formal dan perlindungan informasi

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: menulis ulang panduan demo dan merapikan tutorial dengan bahasa formal. Jalur folder pribadi, kanal distribusi berkas (flashdisk/Drive), dan nama anggota sebagai kontak diganti dengan penanda umum dan peran. Label hasil uji dibuat netral.
- File repo:
  - `deployment/DEMO.md`: bahasa formal. Akses GGUF lewat penyimpanan artefak tim dengan izin ketua. Penanda `<folder-gguf>` dan `<folder-repo>`.
  - `docs/tutorial/04-deployment.md`: penanda `<folder-paket>`, `<folder-gguf>`, `<folder-llama>`, dan `<folder-kerja>` menggantikan jalur lokal. Kontak memakai peran, bukan nama.
  - `deployment/demo_bench.py`: OS dicatat sebagai nama umum (`platform.system()` dan `platform.release()`), contoh label `laptop-uji-1`
  - `deployment/bench/laptop-debby.json` → `deployment/bench/laptop-uji-1.json`: label dan OS dinetralkan
- Tes: `python -m unittest deployment/test_deployment.py` → OK. Semua tautan relatif di panduan dan tutorial menunjuk ke berkas yang ada.
- Commit: `279c5a2` dan `8703cb3` di branch `debby/dep-06-tutorial` (PR #60).

### Prompt asli tersanitasi

```text
Tulis ulang panduan demo dan tutorial dengan bahasa formal, dan samarkan informasi yang perlu dilindungi seperti nama kontak, kanal distribusi berkas, dan jalur folder lokal.
```

## 2026-12-15 · DEP-06 · Tindak lanjut review Yasser

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: menindaklanjuti tiga catatan review PR #60 agar tutorial dapat direplikasi di QA-08
- File repo:
  - `docs/tutorial/04-deployment.md`:
    - `ml08_package.py verify <folder-paket>` (argumen folder ditambahkan)
    - bagian 5 ditulis ulang menjadi enam langkah: buat jawaban E0 dan E4 di Ollama 0.40.22, hentikan server, jalankan 0.17.7 dengan `OLLAMA_MODELS` terpisah, `pull gemma2:9b` dan cek versi, nilai E0 dan E4, kembali ke 0.40.22
    - contoh label benchmark diganti `<nama-perangkat>`
  - `deployment/demo_bench.py`: menolak menimpa `bench/<label>.json` yang sudah ada, contoh label dan bantuan diganti
- Tes: `python -m unittest deployment/test_deployment.py` → OK. `ml08_package.py verify <paket>` → LULUS (18 detik). `demo_bench.py --label laptop-uji-1` → ditolak karena berkas sudah ada (exit 1). `ollama.exe --version` 0.17.7 saat server 0.40.22 masih jalan → menampilkan versi server 0.40.22 dengan peringatan klien; catatan ini dimasukkan ke langkah 4.
- Commit: `22e756e` dan `676ace5` di branch `debby/dep-06-tutorial` (PR #60).

### Prompt asli tersanitasi

```text
Tindak lanjuti review Yasser pada PR #60: (1) lengkapi argumen folder pada perintah ml08_package.py verify; (2) tambahkan langkah pergantian Ollama 0.40.22 ke 0.17.7 sebelum penilaian QA-05, termasuk pemisahan folder model dan perintah untuk E0; (3) ganti contoh label benchmark agar hasil laptop-uji-1.json tidak tertimpa.
```

## 2026-12-15 · DEP-03 · Revisi tampilan: background tavern dan posisi karakter

- Anggota aktif: Debby, Deployment & Software Engineer
- Agen: Claude Code (desktop app), model Claude Opus 5.5
- Tindakan AI: memasang gambar tavern baru, mengatur posisi karakter dalam tiga putaran revisi (mirror per sisi, lalu Traveler kiri dan NPC kanan tanpa mirror, lalu memulihkan background Torvald dan Sylvara), dan mengecek setiap preset di browser.
- File repo:
  - `app/assets/bg-tavern.jpg`: gambar tavern baru (1280×720), hanya untuk Barnaby
  - `app/app.py`: panggung menempatkan Traveler di kiri dan NPC di kanan, bubble mengikuti sisi masing-masing
  - `app/assets/SUMBER.md`: sumber gambar tavern baru
- Tes: `python -m unittest app/test_app.py` (12 OK) dan `app/test_presets.py` (5 OK). Cek browser per preset: posisi, orientasi, dan background sesuai.
- Commit: `4b680fa` di branch `debby/dep-03-ui-tavern`.

### Prompt asli tersanitasi

```text
Lakukan revisi pada tampilan UI Kita-NPC Simulator berdasarkan arahan berikut.
1. Penggantian Background

* Ganti background tavern yang saat ini digunakan dengan gambar background tavern baru yang telah dilampirkan.
* Gunakan gambar tersebut secara konsisten pada seluruh skenario interaksi karakter.
* Sesuaikan ukuran dan posisi gambar agar memenuhi area background tanpa mengubah rasio aspek atau menyebabkan distorsi.
* Pastikan elemen karakter dan dialog tetap terlihat jelas.

2. Penyesuaian Layout Karakter
Terapkan dua aturan layout berdasarkan jenis interaksi:
A. Interaksi dengan Bartender

* Pertahankan susunan karakter seperti pada tampilan saat ini: karakter bartender berada di sebelah kiri dan karakter pemain berada di sebelah kanan.
* Sesuaikan orientasi sprite menggunakan horizontal flip (mirror) apabila diperlukan agar kedua karakter saling berhadapan.
* Pastikan arah pandang karakter sesuai dengan posisi masing-masing.

B. Interaksi dengan NPC Selain Bartender

* Atur karakter pemain agar selalu berada di sebelah kiri.
* Tempatkan karakter NPC di sebelah kanan.
* Pastikan orientasi sprite kedua karakter mengarah satu sama lain sehingga terlihat sedang melakukan percakapan.

3. Konsistensi Implementasi

* Terapkan aturan layout tersebut pada seluruh preset karakter dan skenario interaksi yang relevan.
* Pastikan perubahan posisi tidak menyebabkan karakter bertumpuk, terpotong, atau keluar dari area tampilan.
* Pertahankan ukuran dan proporsi sprite agar tetap seimbang dengan background.
* Pastikan komponen dialog, nama karakter, avatar, dan elemen UI lainnya tetap berfungsi dan tampil dengan baik.

4. Batasan Perubahan

* Fokus pada penggantian background serta penyesuaian posisi dan orientasi karakter.
* Jangan mengubah mekanisme interaksi, logika percakapan, konfigurasi model, maupun fitur simulator lainnya.
* Gunakan implementasi yang sudah ada jika memungkinkan dan hindari perubahan yang tidak diperlukan.

Setelah selesai, lakukan pengujian pada interaksi bartender dan seluruh NPC lainnya untuk memastikan susunan karakter, arah pandang, serta background sudah sesuai dengan arahan.
```

```text
Ada pembaruan pada ketentuan layout karakter, khususnya untuk interaksi dengan Bartender.
Mohon sesuaikan implementasi sebelumnya dengan perubahan berikut:

1. Interaksi Bartender: Tukar posisi kedua karakter. Traveler harus berada di sebelah kiri, sedangkan Bartender berada di sebelah kanan.
2. Jangan melakukan mirror atau horizontal flip pada sprite karakter. Gunakan orientasi asli masing-masing sprite karena background yang digunakan sudah dalam kondisi mirrored.
3. Interaksi dengan NPC lainnya: Tetap gunakan ketentuan sebelumnya, yaitu karakter pemain di sebelah kiri dan NPC di sebelah kanan.

Jadi, untuk revisi ini cukup sesuaikan posisi karakter tanpa membalik orientasi sprite. Pertahankan perubahan background dan fungsionalitas UI yang sudah diimplementasikan sebelumnya.
Pastikan seluruh preset dan skenario interaksi mengikuti ketentuan tersebut, terutama layout khusus Bartender.
```

```text
Ada tambahan revisi untuk implementasi sebelumnya. Mohon perhatikan hal-hal berikut:
1. Pertahankan Background NPC ke-2 dan ke-3

* Background pada NPC preset ke-2 dan ke-3 sebelumnya sudah benar.
* Pertahankan background tersebut seperti implementasi sebelumnya.
* Jangan mengganti, menghapus, atau menyamakan background NPC ke-2 dan ke-3 dengan background tavern.
* Jika pada revisi terakhir background keduanya ikut berubah, kembalikan ke kondisi sebelumnya.

2. Penggantian Asset Background Tavern

* Saya akan menyediakan gambar background baru yang dibuat menggunakan Google Gemini.
* Gunakan gambar baru tersebut untuk menggantikan asset `tavern.jpg`.
* Jangan lagi menggunakan `tavern.jpg` sebagai background untuk skenario yang menggunakan asset tavern baru.
* Pastikan referensi asset pada kode diperbarui sesuai lokasi file gambar baru.

3. Keterangan Sumber Asset
Cantumkan keterangan sumber gambar sebagai berikut:
`Sumber: Google Gemini. Gambar baru dari Debby (15 Desember 2026), menggantikan tavern.jpg.`
Pastikan keterangan tersebut dicatat pada dokumentasi atau komentar sumber asset sesuai struktur proyek yang sudah ada.
4. Batasan Perubahan

* Jangan mengubah background NPC ke-2 dan ke-3 yang sebelumnya sudah benar.
* Jangan mengubah layout karakter dan ketentuan posisi yang telah disepakati pada instruksi sebelumnya.
* Fokus pada pemulihan background NPC ke-2 dan ke-3 serta penggantian asset tavern.
* Pertahankan seluruh fungsionalitas simulator yang sudah berjalan.

Setelah implementasi, verifikasi background setiap preset secara terpisah agar tidak terjadi perubahan pada background yang sebelumnya sudah benar.
```

Gunakan [format log dan aturan sanitasi](README.md) ketika AI menambah atau mengubah kode untuk tugas Debby.

[Checklist Debby](../tugas/debby.md) · [Progres Debby](../progres/debby.md)
