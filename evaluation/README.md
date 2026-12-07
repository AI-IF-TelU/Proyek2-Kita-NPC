# Paket QA-02 untuk Darel

## Smoke GPU sebelum batch

Pada checkout yang berisi environment GPU ML-01, smoke.ps1 langsung memakai `training\.venv\Scripts\python.exe`. Buka PowerShell dan jalankan dari root repo dengan direktori adapter E3 yang sebenarnya dan folder hasil baru.

```powershell
.\evaluation\smoke.ps1 -Adapter PATH_ADAPTER_E3 -Output training/runs/qa-smoke-v2
```

Perintah menjalankan E0 lalu E3 melalui runner batch, masing-masing pada dua percakapan sintetis. Kasus pertama hanya berisi persona sehingga model harus menyapa lebih dulu. Kasus kedua memuat sapaan NPC dan pertanyaan lanjutan pemain. Runner memakai AutoTokenizer dan model Qwen pada revisi yang sama dengan batch, memeriksa batas prompt dan token referensi, lalu menjalankan generasi maksimal 32 token dan menghitung loss. Hasil lulus memerlukan dua respons berisi teks per model, loss berhasil, dan penyebut token yang sama untuk E0 dan E3. Simpan run.json, predictions.jsonl, dan test_loss_results.csv dari kedua folder sebagai bukti ML-04. Jalankan kembali kedua model dengan paket baru bila sebelumnya sudah menggunakan qa-02-v1 untuk membandingkan skor memory.

## Batch evaluasi

Gunakan satu checkout versi paket untuk kedua eksperimen. Buat ulang DATA-04 secara lokal sesuai data/audit/DATA-04-serah-terima.md. Simpan seluruh keluaran secara lokal di training atau penyimpanan tim terbatas. Daftar SHA dalam manifest merujuk ke berkas LF. Template berasal dari tokenizer Qwen pada revisi yang dipatok di run.py. Gunakan environment GPU ML-01 yang sama untuk kedua run. Catat versi lingkungan bersama hasil. Siapkan adapter E3 terpilih di lokasi lokal.

Dari root repo, jalankan pemeriksaan berikut. Lanjut ke batch akhir setelah verifikasi data dan persetujuan batch tim.

```powershell
& .\training\.venv\Scripts\python.exe -B -m unittest discover -s evaluation -p test_runner.py -v
& .\training\.venv\Scripts\python.exe -I data/scripts/verify_data.py --scope yasser
& .\training\.venv\Scripts\python.exe evaluation/run.py --heldout data/packages/test_heldout.jsonl --experiment E0 --output training/runs/qa-e0-s42
& .\training\.venv\Scripts\python.exe evaluation/run.py --heldout data/packages/test_heldout.jsonl --experiment E3 --adapter PATH_ADAPTER_E3 --output training/runs/qa-e3-s42
```

Ganti PATH_ADAPTER_E3 dengan direktori checkpoint pilihan Darel. Folder hasil harus baru. Seed 42 diatur ulang per kasus agar urutan atau kegagalan kasus lain tidak menggeser sampel berikutnya. Maksimum 256 token baru, konteks 4096. Input terlalu panjang ditandai gagal. Loss hanya menilai isi jawaban terakhir dan EOS. Jumlah NLL dijumlahkan per sumber dan keseluruhan sebelum dibagi jumlah token target yang berhasil dinilai.

Harapkan 538 baris predictions.jsonl per model. Setiap baris memuat run_id, test_id, experiment_id, seed, response, input_tokens, output_tokens, latency_ms, status, error_code, serta loss_error jika terjadi kegagalan loss. CSV test_loss_results.csv mencatat jumlah NLL, penyebut, rata-rata, perplexity dan kegagalan per sumber serta agregat. run.json mencatat versi, checksum, dan status. Jika run terputus, simpan hasil parsial dan ulang ke folder baru. Serahkan satu run lengkap per model untuk audit QA-03.

Untuk penilaian buta, Darel mengacak posisi dua respons secara independen untuk tiap test_id. Berikan Yasser test_id, posisi dan teks respons saja dalam salinan penilaian. Simpan kunci posisi ke model dan metadata run terpisah sampai skor dibekukan.
