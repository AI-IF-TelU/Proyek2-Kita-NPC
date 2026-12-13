# ML-08 · Serah terima model ke Debby

Dari Darel untuk Debby. Dipakai di [DEP-01 dan DEP-02](../docs/tugas/debby.md).

## Status paket

| Paket | Isi | Status |
| --- | --- | --- |
| `ml08-e3v2-sementara` | E0 + E3-v2 | **Siap diunduh** · [manifest](audit/ML-08-manifest.json) |
| `ml08-e4-final` | E0 + E4 | Menunggu [RETRAIN-V3](../docs/RETRAIN-V3.md) |

Lokasi: Drive tim, `Kita-NPC/paket-demo/`. Ukuran sekitar 16 GB per paket. Saat paket final tiba, `base-e0/` tidak perlu diunduh lagi karena isinya sama.

E3-v2 dipilih karena skornya lebih tinggi daripada E1 di [QA-07](../evaluation/QA-07.md) (65,5% dibanding 55,5%). Model default tetap E0 (82%). Demo menampilkan keduanya berdampingan.

## Isi

| Folder atau berkas | Kegunaan |
| --- | --- |
| `base-e0/` | Sumber GGUF **E0**, revisi `cdbee75f17c01a7cc42f958dc650907174af0554` |
| `e3v2-merged/` | Sumber GGUF **fine-tuning**. Adapter sudah digabung, 16-bit |
| `e3v2-adapter/` | Adapter asli, untuk arsip. Tidak perlu diekspor |
| `contoh.json` | Jawaban E0 dan E3-v2 untuk tiga prompt, pembanding sesudah kuantisasi |
| `manifest.json` | Revisi, pengaturan, dan SHA-256 semua berkas |

## Yang perlu Debby lakukan

1. Unduh folder paket, lalu cek kelengkapannya dari root repo. Tidak perlu GPU atau instalasi tambahan.

   ```powershell
   python training/scripts/ml08_package.py verify "D:\lokasi\ml08-e3v2-sementara"
   ```

   Hasilnya harus `LULUS`. Kalau ada yang gagal, unduh ulang berkas yang disebut.
2. Ekspor `base-e0/` dan `e3v2-merged/` ke GGUF dengan alat dan kuantisasi yang **sama**, supaya perbandingannya adil.
3. Coba tiga prompt di `contoh.json`. Jawabannya tidak harus sama persis, tetapi harus tetap berbahasa Inggris dan sesuai kartu.
4. Catat penerimaan di [progres Debby](../docs/progres/debby.md).

## Pengaturan model

- **Template:** ChatML bawaan Qwen, ada di `chat_template.jinja` atau `tokenizer_config.json`. Modelfile tidak boleh mengisi `SYSTEM`.
- **System prompt:** kartu persona v2 dari `data/scripts/card_v2.py`. Contohnya di `data/audit/DATA-05-kartu-contoh.json`.
- **Parameter evaluasi:** temperature 0,7, top-p 0,9, top-k 20, maksimal 256 token baru. Pakai nilai yang sama untuk E0 dan E3-v2.
- **Panjang konteks:** training memakai maksimal 2.048 token.

## Batas berbagi

Bagikan folder hanya ke anggota tim, jangan dibuat publik. E3-v2 dilatih dengan sebagian data LIGHT yang izin distribusinya tidak dinyatakan ([DATA-04](../data/audit/DATA-04-serah-terima.md)). Model tidak masuk Git.
