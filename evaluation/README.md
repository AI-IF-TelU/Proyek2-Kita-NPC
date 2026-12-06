# Paket QA-02 untuk Darel

Gunakan satu checkout versi paket untuk kedua eksperimen. Buat ulang DATA-04 secara lokal sesuai data/audit/DATA-04-serah-terima.md. Simpan seluruh keluaran secara lokal di training atau penyimpanan tim terbatas. Daftar SHA dalam manifest merujuk ke berkas LF. Template berasal dari tokenizer Qwen pada revisi yang dipatok di run.py. Gunakan environment GPU ML-01 yang sama untuk kedua run. Catat versi lingkungan bersama hasil. Siapkan adapter E3 terpilih di lokasi lokal.

Dari root repo, jalankan pemeriksaan berikut. Lanjut ke batch akhir setelah verifikasi data dan persetujuan batch tim.

```powershell
python -B -m unittest discover -s evaluation -p test_runner.py -v
python -I data/scripts/verify_data.py --scope yasser
python evaluation/run.py --heldout data/packages/test_heldout.jsonl --experiment E0 --output training/runs/qa-e0-s42
python evaluation/run.py --heldout data/packages/test_heldout.jsonl --experiment E3 --adapter PATH_ADAPTER_E3 --output training/runs/qa-e3-s42
```

Ganti PATH_ADAPTER_E3 dengan direktori checkpoint pilihan Darel. Folder hasil harus baru. Seed 42 diatur ulang per kasus agar urutan atau kegagalan kasus lain tidak menggeser sampel berikutnya. Maksimum 256 token baru, konteks 4096. Input terlalu panjang ditandai gagal. Loss hanya menilai isi jawaban terakhir dan EOS. Jumlah NLL dijumlahkan per sumber dan keseluruhan sebelum dibagi jumlah token target yang berhasil dinilai.

Harapkan 538 baris predictions.jsonl per model. Setiap baris memuat run_id, test_id, experiment_id, seed, response, input_tokens, output_tokens, latency_ms, status, error_code, serta loss_error jika terjadi kegagalan loss. CSV test_loss_results.csv mencatat jumlah NLL, penyebut, rata-rata, perplexity dan kegagalan per sumber serta agregat. run.json mencatat versi, checksum, dan status. Jika run terputus, simpan hasil parsial dan ulang ke folder baru. Serahkan satu run lengkap per model untuk audit QA-03.

Untuk penilaian buta, Darel mengacak posisi dua respons secara independen untuk tiap test_id. Berikan Yasser test_id, posisi dan teks respons saja dalam salinan penilaian. Simpan kunci posisi ke model dan metadata run terpisah sampai skor dibekukan.
