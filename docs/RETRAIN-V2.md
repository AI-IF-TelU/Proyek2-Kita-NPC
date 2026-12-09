# Keputusan ketua: training ulang E3 dan eksperimen E1

Tanggal 9 Desember 2026. Diputuskan oleh Darel sebagai ketua. Dokumen ini adalah mandat tim untuk tugas dan file yang disebut di bawah. Setiap pemilik meninjau perubahan pada checklist miliknya lewat PR sebelum mulai bekerja.

## Keputusan

1. **E3 v1 tidak dipakai sebagai kandidat demo.** Adapter ML-03 `run-20261208-170902` langkah 508 (`481b342b…`) tidak lulus banyak kasus khusus dan dinilai lebih buruk daripada E0. Rekomendasi QA-04 dibatalkan. Artefak E3 v1 tetap disimpan dan diberi label **E3-v1** sebagai pembanding.
2. **Data dinormalisasi ulang menjadi `data-v2.0`** sesuai [arahan data v2](ARAHAN-DATA-V2.md).
3. **Dua adapter dilatih ulang dari base yang sama:**
   - **E1** dilatih dari NPC-Dialogue v2 saja;
   - **E3-v2** dilatih dari NPC-Dialogue v2 dan LIGHT yang sudah diseleksi.
4. **Evaluasi akhir membandingkan tiga model, E0, E1, dan E3-v2**, dengan kasus khusus QA-01 yang sama. Kandidat demo dipilih dari ketiganya, dan E0 tetap boleh terpilih.
5. **Batas yang tidak berubah:**
   - model dasar `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f…`;
   - QLoRA 4-bit di PC GPU yang sama;
   - test tidak dipakai untuk tuning;
   - LIGHT hanya diolah lokal (keputusan DATA-01).

## Diagnosis E3 v1

Angka berikut diukur dari train `data-v1.0` dan prediksi batch ML-04. Test tidak dibaca.

| Temuan | Bukti | Dampak |
| --- | --- | --- |
| Gaya LIGHT mendominasi per giliran | LIGHT menyumbang 15.329 dari 26.126 giliran assistant (58,7%), padahal porsi tokennya hanya 27,75%. Median giliran LIGHT 13 kata dan 10,9% hanya 5 kata atau kurang. Median NPC 54 kata. | E3 belajar menjawab sangat singkat: median 26 token pada kasus khusus, dibanding 252 token pada E0, dan tanpa aksi `*…*`. Jawaban sependek itu tidak memberi ruang untuk kebiasaan karakter. |
| Format `system` saat latih berbeda dari saat evaluasi dan deploy | NPC v2 memakai `Enter roleplay mode. You are … Background: … Current Location: … Roleplaying Instructions: …` (median 235 kata). LIGHT memakai kartu `Character: / Setting: / Talking to:` (median 87 kata). Kasus QA-01 dan simulator memakai kartu ringkas berisi nama, peran, kebiasaan, barang warisan, syarat dunia, dan bahasa. | Model tidak pernah melihat aturan eksplisit seperti "kebiasaanmu adalah …" yang wajib dipatuhi, jadi tidak belajar memprioritaskannya. |
| Tidak ada contoh kepatuhan aturan atau penolakan in-character | Tidak ada dialog latih yang berisi pemain meminta NPC melanggar kebiasaannya atau keluar dari peran. | Kategori persona dan role, yang berisi permintaan melanggar aturan, justru menjadi titik lemah. SFT juga mengikis kepatuhan instruksi bawaan E0. |
| Tidak ada data bahasa Indonesia | Kedua sumber 100% berbahasa Inggris, sedangkan separuh kasus evaluasi berbahasa Indonesia. | SFT tidak membantu kasus ID, dan gaya jawabannya berasal dari data Inggris. |
| Mutu LIGHT rendah untuk peran NPC | Isinya obrolan crowdsourcing. Lawan bicara sering berupa peran generik (`Talking to: king/person/guard`), dan mirror tidak memuat aksi atau emote. | Sinyal persona lemah, sedangkan pola percakapan sehari-hari kuat. |
| Pemilihan checkpoint hanya memakai NLL valid | Langkah terbaik adalah langkah terakhir (508), dengan macro NLL 2,141. | NLL mengukur kemiripan dengan gaya data, bukan kepatuhan persona. Checkpoint "terbaik" bisa tetap buruk perilakunya. |

## Eksperimen v2

| ID | Perlakuan | Data latih | Pemilihan checkpoint |
| --- | --- | --- | --- |
| E0 | Model dasar | Tanpa pelatihan | — |
| E1 | Adapter NPC saja | NPC v2 train `data-v2.0` (EN + terjemahan ID) | NLL valid NPC (rerata EN/ID), dijaga oleh probe perilaku valid |
| E3-v2 | Adapter gabungan | NPC v2 + LIGHT terseleksi `data-v2.0` | Macro NLL valid per sumber, dijaga oleh probe perilaku valid |
| E3-v1 | Arsip, bukan kandidat | `data-v1.0` | Sudah selesai (ML-03) |

Selisih E3-v2 dan E1 mengukur kontribusi LIGHT. Selisih E1 dan E0 mengukur efek SFT pada data NPC.

## Tugas baru dan urutan

| Urutan | Tugas | Pemilik | Mulai setelah |
| --- | --- | --- | --- |
| 1 | DATA-05 Kartu persona dan normalisasi v2 | Dianne | Dokumen ini di-merge |
| 1 | DEP-05 Selaraskan template simulator dengan kartu persona v2 | Debby | Spesifikasi kartu DATA-05 disepakati |
| 1 | QA-05 Paket evaluasi tiga model dan kriteria lulus | Yasser | Dokumen ini di-merge. Penguncian menunggu test DATA-09. |
| 1 | ML-06 Dukungan `data-v2.0`, E1, dan masking per giliran | Darel | Dokumen ini di-merge. Bisa memakai fixture lebih dulu. |
| 2 | DATA-06 Seleksi mutu LIGHT dan penanda target | Dianne | DATA-05 |
| 2 | DATA-07 Augmentasi bahasa Indonesia NPC v2 | Dianne | DATA-05 |
| 2 | DATA-08 Data kepatuhan aturan (opsional, butuh persetujuan ketua) | Dianne | DATA-05 |
| 3 | DATA-09 Split v2, audit kebocoran, kunci `data-v2.0` | Dianne | DATA-06, DATA-07, dan DATA-08 bila dipakai |
| 4 | ML-07 Rencana token, kelayakan, dan pelatihan E1 serta E3-v2 | Darel | DATA-09, ML-06 |
| 5 | ML-08 Batch evaluasi GPU E0/E1/E3-v2 | Darel | ML-07, QA-05 |
| 6 | QA-06 Audit paket ML-08 | Yasser | ML-08 |
| 7 | QA-07 Penilaian manusia dan rekomendasi kandidat | Yasser | QA-06 |
| 8 | ML-05 Serahkan artefak kandidat (direvisi) | Darel | QA-07 |
| 9 | DEP-01 sampai DEP-04 (memakai QA-07, bukan QA-04) | Debby | ML-05 |

Rincian kriteria ada di checklist masing-masing anggota: [Dianne](tugas/dianne.md), [Darel](tugas/darel.md), [Yasser](tugas/yasser.md), [Debby](tugas/debby.md).

## Keputusan terbuka (ketua)

- **DATA-08 data kepatuhan aturan.** Pilihan generator (manual, model lokal, atau API), lisensi keluarannya, dan jumlah maksimum perlu disetujui sebelum Dianne mulai.
- **Alat terjemahan DATA-07.** Dianne mengusulkan alat beserta lisensinya. Ketua menyetujui sebelum terjemahan penuh dijalankan.
- **Porsi LIGHT di E3-v2.** Ditetapkan di ML-07 dari statistik DATA-06, dengan batas atas pada arahan data.
