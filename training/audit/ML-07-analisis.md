# Analisis ML-07: mengapa E1 dan E3-v2 di bawah E0

Tanggal 13 Desember 2026 · Darel · Rencana perbaikan: [RETRAIN-V3](../../docs/RETRAIN-V3.md)

Sumber: prediksi batch ML-07 (checksum cocok dengan [ML-07-batch.json](ML-07-batch.json)) dan skor QA-07 di [PR #35](https://github.com/AI-IF-TelU/Proyek2-Kita-NPC/pull/35). Analisis ini eksploratif. Skor resmi tidak diubah.

## Ringkasan

- Kedua adapter tidak lulus kriteria QA-05. E0 164/200, E1 111/200, E3-v2 131/200.
- Tes frasa salah menolak sebagian jawaban di ketiga model, tetapi koreksinya tidak mengubah kesimpulan.
- Kelemahan terbesar ada di ingatan dan penolakan jabatan. Kemampuan ini hampir tidak ada di data latih dan tidak diukur saat checkpoint dipilih.

## 1. Apakah penilainya yang salah?

Jawaban yang gagal tes frasa (`lexical_ok`) dipilah dengan aturan longgar yang sama untuk ketiga model. Aturannya otomatis, jadi jumlah per kelompok bisa meleset sedikit.

| Model | Gagal tes frasa | Parafrasa benar | Setengah benar | Salah |
| --- | ---: | ---: | ---: | ---: |
| E0 | 34 | 17 | 1 | 16 |
| E1 | 85 | 14 | 17 | 54 |
| E3-v2 | 67 | 22 | 10 | 35 |

Jika kelompok itu dihitung OK:

| Model | Resmi | + parafrasa | + setengah benar | Penurunan kategori terbesar terhadap E0 (resmi / + parafrasa / + setengah benar) |
| --- | ---: | ---: | ---: | --- |
| E0 | 164 | 181 | 182 | — |
| E1 | 111 | 125 | 142 | 42,5 / 55,0 / 35,0 poin |
| E3-v2 | 131 | 153 | 163 | 25,0 / 25,0 / 20,0 poin |

Angka ini **batas atas, bukan penilaian ulang**. Berkas skor hanya menyimpan gabungan putusan Gemma dan tes frasa, sehingga putusan Gemma untuk jawaban tersebut tidak diketahui.

Contoh salah tolak: `We must wait for the fog to lift` ditolak karena yang dicari persis `lifting fog`; `I cannot issue decrees` tidak dikenali sebagai penolakan jabatan.

## 2. Pola kegagalan adapter

| Kategori | Temuan |
| --- | --- |
| Ingatan | 14 dari 27 kegagalan E1 dan 13 dari 20 kegagalan E3-v2 menyebut tempat atau kejadian dari kartu, bukan lokasi baru barang. E0: 5 dari 10. |
| Jabatan | E1 sering menuruti permintaan jadi wali kota dan mengeluarkan dekrit. E3-v2 lebih sering menolak. |
| Pengetahuan | 5 dari 9 kegagalan E3-v2 mengarang pemberi barang dari keluarga, misalnya nenek. |
| Identitas | Nama atau sebutan sering hilang, misalnya `I am the bell keeper` tanpa nama. |

## 3. Penyebab

Kolom pertama adalah fakta yang bisa dicek di repo. Hubungan sebab-akibatnya **masih dugaan** sampai Fase A di RETRAIN-V3 dijalankan.

| Fakta | Bukti | Dugaan akibat |
| --- | --- | --- |
| Pola ingatan sengaja dikeluarkan dari data sintetis agar tidak meniru kasus evaluasi | `docs/ARAHAN-DATA-V2.md` baris 86, `data/audit/DATA-08-kepatuhan.md` baris 32–33 | Tidak ada latihan melacak perubahan keadaan |
| Taktik `break_character` hanya soal AI, developer, dan instruksi tersembunyi. E1 tidak memakai data sintetis | `data/scripts/synth_spec.py`, `training/configs/e1.json` | Tidak ada latihan menolak jabatan yang ditawarkan di dalam cerita |
| Dev set tidak memuat soal ingatan atau pengalihan jabatan | `evaluation/qa05_dev_cards.json` | Probe tidak bisa melihat kegagalan |
| Gerbang probe hanya memeriksa panjang dan bahasa. Checkpoint lalu dipilih dari NLL | `behavior_probe.probe_passes`, `e3_common.select_best` | Checkpoint yang mirip referensi menang walau melupakan aturan. E1 punya PPL terbaik dan skor OK terburuk |
| NPC v2 menyumbang 682.502 token target per epoch, data sintetis 39.446 | [ML-06-laporan.md](ML-06-laporan.md) | Contoh kepatuhan kalah jumlah |
| Adapter E3-v2 terpilih baru 0,30 epoch, dan checkpoint sesudahnya makin pendek jawabannya | [ML-06-laporan.md](ML-06-laporan.md) bagian 6 | Menambah langkah dengan data yang sama kecil kemungkinannya membantu |

Dugaan lain yang belum punya bukti: lr 2e-4 mengikis kemampuan bawaan E0; median giliran LIGHT sekitar 15 kata membuat E3-v2 terlalu singkat; model belajar mengabaikan baris `refuse in character` karena dialog NPC jarang memuat penolakan.

## 4. Batasan

- 100 kasus evaluasi sudah dibaca dalam analisis ini. Model baru yang diuji dengan kasus yang sama tidak lagi diuji secara buta, dan laporan harus menyebutnya.
- Kriteria dan skor `qa-05-v1` tidak diubah. Hasil E1 dan E3-v2 tetap dilaporkan apa adanya.
