# Serah terima ML-04 → QA-03 (Darel → Yasser)

Paket hasil batch evaluasi GPU E0/E3. Paket ini bisa diaudit langsung setelah `git pull` pada branch `darel/ml-04-batch`, atau setelah branch tersebut di-merge ke `main`.

| Butir | Nilai |
| --- | --- |
| ID tugas | ML-04 (pengirim Darel), untuk QA-03 dan QA-04 (penerima Yasser) |
| Paket evaluasi | `qa-02-v2.1`, `evaluation/` commit `07eed7a`, manifest `cbf2baf4…`. `evaluation/run.py` dijalankan tanpa perubahan |
| Data test | `data-v1.0` held-out `test_heldout.jsonl` SHA-256 `3647ea50…` dan 200 kasus `evaluation/cases.jsonl` |
| Model | E0 = `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554`. E3 = E0 + adapter ML-03 `run-20261208-170902` langkah 508 (`adapter_model.safetensors` `481b342b…`) |
| Pengaturan | seed 42, bf16, sampling T 0.7 / top-p 0.9 / top-k 20, maks 256 token baru, template `64f85b19…`, torch 2.14.1+cu130, transformers 5.17.0, RTX 5060 Ti 16 GB |
| Cakupan | 538 kasus × 2 model = **1.076/1.076** keluaran, semua `ok`, 0 kegagalan generasi atau loss, tanpa test_id ganda |
| Pemeriksaan lulus | `evaluation/test_runner.py` 4/4. Smoke `qa-smoke-v2` lulus. Rekonsiliasi `training/scripts/ml04_package.py` 17/17 cek |

## Isi folder

| Berkas | Isi |
| --- | --- |
| `qa-e0-s42/`, `qa-e3-s42/` | `predictions.jsonl` (538 baris per model, skema dari `evaluation/README.md`), `test_loss_results.csv`, dan `run.json` |
| `smoke/E0/`, `smoke/E3/` | bukti smoke `qa-smoke-v2` (`evaluation/smoke.ps1`, dua fixture sintetis): `run.json`, `predictions.jsonl`, dan `test_loss_results.csv` |
| `paket/reconcile.json` | hasil 17 cek, cakupan, versi, dan SHA-256 setiap berkas run |
| `paket/failures.csv` | daftar kegagalan (kosong) |
| `paket/blind/blind_responses.jsonl` | salinan penilaian: `test_id`, `A`, dan `B`. Posisi E0/E3 diacak per `test_id` |
| `../ML-04-batch.json` | ringkasan audit yang sama dengan `reconcile.json` |

Kunci posisi A/B (`blind_key.json`) tidak ada di repo. Darel memegangnya sampai skor QA-04 dibekukan.

`.gitattributes` menyimpan berkas di folder ini byte-identik, sehingga SHA-256 cocok dengan `paket/reconcile.json`.

## Loss test

| Sumber | Token target | E0 mean NLL / PPL | E3 mean NLL / PPL |
| --- | --- | --- | --- |
| light | 3.696 | 4.882 / 131.85 | 2.584 / 13.25 |
| npc_v2 | 12.823 | 2.948 / 19.06 | 1.565 / 4.78 |
| all | 16.519 | 3.380 / 29.38 | 1.793 / 6.01 |

## Verifikasi ulang

Jalankan dari root repo. Arahkan `--heldout` ke clone `data-v1.0` milik masing-masing anggota.

```powershell
Get-FileHash training\audit\ML-04\qa-e3-s42\predictions.jsonl -Algorithm SHA256   # bandingkan dengan reconcile.json
python -I training/scripts/ml04_package.py --e0 training/audit/ML-04/qa-e0-s42 --e3 training/audit/ML-04/qa-e3-s42 `
    --cases evaluation/cases.jsonl --heldout <clone data-v1.0>/data/packages/test_heldout.jsonl --out <folder baru di luar repo>
```

Skrip memerlukan Python 3.11 atau lebih baru, tanpa paket tambahan. Folder `--out` harus belum ada. Salinan buta yang dibuat ulang memakai acakan baru.

## Keterbatasan

- `predictions.jsonl` berlabel model ada di repo yang sama dengan salinan buta, sehingga penilai bisa mencocokkan teks. Gaya respons E0 (panjang dan bergaya asisten, 161 jawaban mencapai 256 token) juga mudah dikenali. Penyamaran hanya sebagian.
- `predictions.jsonl` dan salinan buta memuat turunan teks LIGHT. Keduanya masuk repo private atas keputusan Darel (8 Desember 2026), menyimpang dari batas lisensi DATA-04. Handoff ke Dianne tercatat di `docs/progres/darel.md`.
- Hasil hanya untuk seed 42.

## Yang diminta kembali dari Yasser

- QA-03: konfirmasi bahwa paket dapat diaudit, atau daftar kasus yang perlu diulang beserta alasannya. ML-04 selesai setelah konfirmasi ini.
- QA-04: kabari Darel setelah skor dibekukan agar kunci posisi bisa diserahkan.
