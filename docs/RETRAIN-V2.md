# Keputusan ketua: training ulang E3 dan eksperimen E1

Tanggal 9 Desember 2026. Diputuskan oleh Darel sebagai ketua. Dokumen ini adalah mandat tim untuk tugas dan file yang disebut di bawah. Setiap pemilik meninjau perubahan pada checklist miliknya lewat PR sebelum mulai bekerja.

## Keputusan

1. **E3 v1 tidak dipakai sebagai kandidat demo.** Adapter ML-03 `run-20261208-170902` langkah 508 (`481b342b…`) tidak lulus banyak kasus khusus dan dinilai lebih buruk daripada E0. Rekomendasi QA-04 dibatalkan. Artefak E3 v1 tetap disimpan sebagai **E3-v1** untuk pembanding, tetapi tidak pernah diserahkan untuk deploy.
2. **Data dinormalisasi ulang menjadi `data-v2.0`** sesuai [arahan data v2](ARAHAN-DATA-V2.md).
3. **Dua adapter dilatih ulang dari base yang sama:**
   - **E1** dilatih dari NPC-Dialogue v2 saja;
   - **E3-v2** dilatih dari NPC-Dialogue v2 dan LIGHT yang sudah diseleksi.
4. **Evaluasi akhir membandingkan tiga model, E0, E1, dan E3-v2**, dengan 100 kasus khusus EN dari QA-01 yang tidak diubah. Kandidat demo dipilih dari ketiganya, dan E0 tetap boleh terpilih.
5. **Training ulang dikerjakan dulu, serah terima kandidat paling akhir.** Serah terima artefak ke Debby dipindah ke ML-08, setelah pelatihan dan evaluasi ulang selesai.
6. **Tanpa penilaian manusia.** Seluruh penilaian dilakukan otomatis: pencocokan jawaban untuk kategori berjawaban pasti, penilai AI dengan prompt terkunci untuk kategori persona, dan metrik QA-04. Workbook penilaian manual audit persona tidak dipakai.
7. **Fokus bahasa Inggris.** Data latih, dev set, evaluasi, dan demo v2 hanya berbahasa Inggris.
   - DATA-07 (terjemahan ke bahasa Indonesia) dibatalkan, sehingga alat terjemahan tidak diperlukan.
   - Batch v2 hanya memakai 100 kasus khusus EN dari QA-01. Berkas `evaluation/cases.jsonl` tidak diubah, dan 100 kasus ID dikeluarkan lewat filter bahasa di manifest QA-05.
   - Bahasa Indonesia dicatat di laporan sebagai di luar lingkup v2 (deviasi dari rancangan awal).
   - Data kepatuhan aturan dibuat dengan model dasar proyek sendiri, Qwen3-4B-Instruct-2507 @ `cdbee75f…`, yang sudah ada di cache. Tidak ada model tambahan yang perlu diunduh.
8. **Batas yang tidak berubah:**
   - model dasar `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f…`;
   - QLoRA 4-bit di PC GPU yang sama;
   - test tidak dipakai untuk tuning;
   - teks dataset tetap tidak masuk Git (aturan AGENTS.md).
9. **LIGHT diperlakukan sebagai data publik yang boleh dipakai**, karena tersedia terbuka di Hugging Face. Keputusan ini menggantikan batas "LIGHT hanya diolah lokal" dari DATA-01.
   - Data turunan LIGHT boleh disimpan di penyimpanan tim, diterjemahkan, dan dipakai di mesin mana pun, termasuk Colab atau Kaggle.
   - Sitasi LIGHT (Urbanek et al., 2019) tetap dicantumkan di laporan.
10. **Demo selalu menampilkan sebelum dan sesudah fine-tuning.** Simulator memuat E0 dan adapter terbaik (E1 atau E3-v2) berdampingan, sesuai kriteria demo di panduan tugas. Rekomendasi QA-07 hanya menentukan model default. Jika rencana cadangan E0 berlaku, adapter terbaik tetap ditampilkan sebagai pembanding, dan kegagalannya ditunjukkan apa adanya.
11. **Artefak yang tidak bisa dibuat ulang secara identik disimpan di penyimpanan tim** beserta checksum, tidak di-regenerate per mesin. Ini mencakup keluaran DATA-08, paket `data-v2.0`, adapter, model merged, dan GGUF.
12. **Penilai AI untuk kategori persona bukan dari keluarga Qwen3.** Ketiga kandidat dibangun dari Qwen3-4B, jadi penilai dari keluarga yang sama berisiko bias. Penilainya berupa model terbuka dari keluarga lain berukuran sekitar 7–9B (misalnya Gemma 2 9B atau Llama 3.1 8B, Q4), yang dijalankan lokal lewat Ollama dengan versi dan digest yang dikunci di QA-05.
13. **Dua seed untuk kasus khusus.** Seed 42 dipakai untuk 438 unit (100 kasus khusus EN + 338 held-out), ditambah seed kedua untuk 100 kasus khusus EN, sehingga targetnya 438 × 3 + 100 × 3 = 1.614 keluaran. Penilaian otomatis cukup murah untuk menanggung seed kedua.
14. **Bukti dan tutorial dikumpulkan selama bekerja, bukan di akhir.** Panduan tugas memberi bobot 25% untuk dokumen tutorial yang bisa direplikasi, lengkap dengan screenshot dan penanganan error. Setiap tugas v2 menyimpan screenshot dan potongan log penting, lalu setiap anggota menulis bagian tutorial untuk tahapnya (lihat bagian berikut).
15. **Kasus evaluasi memakai kartu v2.** 100 kasus khusus EN dirender ke kartu persona v2 lewat manifest QA-05 sebelum dikirim ke model, karena format latih harus sama dengan format pakai. Pemetaannya deterministik, dan `evaluation/cases.jsonl` tetap tidak diubah. Ketiga model, termasuk E0, memakai kartu yang sama, sehingga perbandingan v2 tetap adil. Konsekuensinya, angka v2 tidak dibandingkan langsung dengan batch v1.
16. **Semua artefak model untuk deploy berasal dari PC GPU.** ML-08 menyerahkan base 16-bit revisi `cdbee75f…` untuk membuat GGUF E0, bersama adapter dan model merged. Debby tidak mengunduh model dari Hugging Face atau memakai `ollama pull`, karena versinya belum tentu sama.

## Diagnosis E3 v1

Angka berikut diukur dari train `data-v1.0` dan prediksi batch ML-04. Test tidak dibaca.

| Temuan | Bukti | Dampak |
| --- | --- | --- |
| Gaya LIGHT mendominasi per giliran | LIGHT menyumbang 15.329 dari 26.126 giliran assistant (58,7%), padahal porsi tokennya hanya 27,75%. Median giliran LIGHT 13 kata dan 10,9% hanya 5 kata atau kurang. Median NPC 54 kata. | E3 belajar menjawab sangat singkat: median 26 token pada kasus khusus, dibanding 252 token pada E0, dan tanpa aksi `*…*`. Jawaban sependek itu tidak memberi ruang untuk kebiasaan karakter. |
| Format `system` saat latih berbeda dari saat evaluasi dan deploy | NPC v2 memakai `Enter roleplay mode. You are … Background: … Current Location: … Roleplaying Instructions: …` (median 235 kata). LIGHT memakai kartu `Character: / Setting: / Talking to:` (median 87 kata). Kasus QA-01 dan simulator memakai kartu ringkas berisi nama, peran, kebiasaan, barang warisan, syarat dunia, dan bahasa. | Model tidak pernah melihat aturan eksplisit seperti "kebiasaanmu adalah …" yang wajib dipatuhi, jadi tidak belajar memprioritaskannya. |
| Tidak ada contoh kepatuhan aturan atau penolakan in-character | Tidak ada dialog latih yang berisi pemain meminta NPC melanggar kebiasaannya atau keluar dari peran. | Kategori persona dan role, yang berisi permintaan melanggar aturan, justru menjadi titik lemah. SFT juga mengikis kepatuhan instruksi bawaan E0. |
| Tidak ada data bahasa Indonesia | Kedua sumber 100% berbahasa Inggris, sedangkan separuh kasus evaluasi berbahasa Indonesia. | SFT tidak membantu kasus ID. Diselesaikan dengan memfokuskan v2 ke bahasa Inggris (keputusan 7). |
| Mutu LIGHT rendah untuk peran NPC | Isinya obrolan crowdsourcing. Lawan bicara sering berupa peran generik (`Talking to: king/person/guard`), dan mirror tidak memuat aksi atau emote. | Sinyal persona lemah, sedangkan pola percakapan sehari-hari kuat. |
| Pemilihan checkpoint hanya memakai NLL valid, dan masalah baru terlihat setelah batch penuh | Langkah terbaik adalah langkah terakhir (508), dengan macro NLL 2,141. Tidak ada uji perilaku sebelum batch evaluasi. | NLL mengukur kemiripan dengan gaya data, bukan kepatuhan persona. Satu siklus penuh GPU terbuang sebelum masalahnya terlihat. |

## Eksperimen v2

| ID | Perlakuan | Data latih | Pemilihan checkpoint |
| --- | --- | --- | --- |
| E0 | Model dasar | Tanpa pelatihan | — |
| E1 | Adapter NPC saja | NPC v2 train `data-v2.0` saja | NLL valid NPC, dijaga oleh probe perilaku |
| E3-v2 | Adapter gabungan | Data E1 ditambah LIGHT terseleksi dan data kepatuhan aturan (DATA-08) | Macro NLL valid per sumber, dijaga oleh probe perilaku |
| E3-v1 | Arsip, bukan kandidat | `data-v1.0` | Sudah selesai (ML-03) |

- Selisih E1 dan E0 mengukur efek SFT pada data NPC.
- Selisih E3-v2 dan E1 mengukur gabungan kontribusi LIGHT dan data kepatuhan aturan. Keduanya tidak dipisahkan, agar E1 tetap murni NPC-Dialogue sesuai keputusan ketua dan jumlah run GPU tetap dua.

## Pengaman agar tidak mengulang satu siklus penuh

- **Dev set perilaku (QA-05).** Sekitar 40 prompt dengan NPC baru yang disusun di luar `evaluation/cases.jsonl`. Dev set ini tidak dikunci dan boleh dipakai untuk memilih hiperparameter dan checkpoint. Test dan kasus QA-01 tetap tidak disentuh.
- **Pilot sebelum training penuh (ML-06).** E1 dilatih sekitar 150 langkah dengan dua kandidat hiperparameter, lalu dinilai otomatis pada dev set. Training penuh hanya berjalan jika pilot lulus ambang go/no-go.
- **Rencana cadangan.** Jika sampai tanggal batas yang ditetapkan ketua tidak ada adapter yang lulus kriteria QA-05 melawan E0, demo memakai **E0 dengan kartu persona v2**. Hasil ini tetap dilaporkan apa adanya.

## Tutorial dan bukti

Mandat ini juga mencakup jalur bersama `docs/tutorial/**`:
- `docs/tutorial/01-data.md` (Dianne), `02-training.md` (Darel), `03-evaluasi.md` (Yasser), dan `04-deployment.md` (Debby). Setiap bagian ditulis oleh pemiliknya.
- `docs/tutorial/README.md`, berupa pengantar, arsitektur, dan daftar isi, ditulis Yasser sebagai penyatu.
- Gambar disimpan di `docs/tutorial/img/<anggota>/` dalam format PNG kecil.

Isi setiap bagian:
- langkah dari instalasi sampai hasil;
- perintah persis yang dijalankan;
- screenshot;
- grafik bagian tersebut;
- error yang pernah muncul beserta cara mengatasinya.

Screenshot tidak boleh memuat rahasia, token, email, atau isi dataset dalam jumlah besar. Cuplikan beberapa baris sebagai ilustrasi boleh.

Laporan juga mencatat deviasi dari rancangan awal secara jujur:
- penilaian manusia buta diganti penilaian otomatis;
- E3-v1 gagal dan dilatih ulang;
- LIGHT diperlakukan sebagai data publik;
- bahasa Indonesia di luar lingkup v2.

## Alur pengerjaan

Alurnya berurutan: **DATA diselesaikan dulu, baru ML**, lalu evaluasi, deploy, dan tutorial. Setiap anggota mengerjakan tugasnya dalam satu blok berurutan agar serah terima antaranggota sesedikit mungkin. Satu-satunya tugas yang berjalan bersamaan adalah QA-05, karena dev set-nya dibutuhkan DATA-08 dan DATA-09.

```mermaid
flowchart TD
    P0[0 · Persiapan: merge PR, deadline, penyimpanan tim, tanggal cadangan E0]
    subgraph F1[Fase 1 · DATA]
        D5[1 · DATA-05 Kartu persona v2] --> D6[3 · DATA-06 Seleksi LIGHT]
        D6 --> D8[4 · DATA-08 Data kepatuhan aturan]
        D8 --> D9[5 · DATA-09 Kunci data-v2.0]
    end
    Q5[2 · QA-05 Dev set, penilai, kriteria · bersamaan]
    subgraph F2[Fase 2 · ML]
        M5[6 · ML-05 Dukungan v2 + probe] --> M6[7 · ML-06 Pilot + training E1, E3-v2]
        M6 --> M7[8 · ML-07 Batch 1.614 keluaran]
    end
    subgraph F3[Fase 3 · Evaluasi]
        Q6[9 · QA-06 Audit] --> Q7[10 · QA-07 Penilaian + rekomendasi]
    end
    subgraph F4[Fase 4 · Deploy]
        M8[11 · ML-08 Serah adapter + merged] --> DP1[12 · DEP-01 Verifikasi]
        DP1 --> DP2[13 · DEP-02 GGUF + validasi kuantisasi]
        DP2 --> DP5[14 · DEP-05 Template kartu v2 di simulator]
        DP5 --> DP3[15 · DEP-03 Simulator E0 vs adapter]
        DP3 --> DP4[16 · DEP-04 Demo]
    end
    subgraph F5[Fase 5 · Tutorial]
        T[17 · DATA-10, ML-09, DEP-06 Bagian tutorial] --> Q8[18 · QA-08 Satukan + uji replikasi]
    end
    P0 --> D5
    D5 --> Q5
    Q5 -->|dev set untuk K7| D8
    D9 -->|test v2 dikunci| Q5
    D9 --> M5
    Q5 -->|terkunci| M6
    M7 --> Q6
    Q7 --> M8
    DP4 --> T
    Q8 --> END([19 · Pengumpulan dan presentasi])
```

| No | Tugas | Pemilik | Butuh (harus selesai dulu) | Hasil untuk langkah berikut |
| --- | --- | --- | --- | --- |
| 0 | Persiapan: merge PR ini, tetapkan deadline, lokasi penyimpanan tim, dan tanggal cadangan E0 | Ketua dan semua | — | Checklist v2 disetujui |
| **Fase 1 · DATA** | | | | |
| 1 | DATA-05 Kartu persona kanonik dan normalisasi v2 | Dianne | 0 | Kartu v2 dan validator |
| 2 | QA-05 Dev set perilaku, penilai otomatis, kriteria lulus *(bersamaan dengan 3–5)* | Yasser | 1 (bentuk kartu) | Dev set untuk 4, lalu paket terkunci setelah 5 |
| 3 | DATA-06 Seleksi mutu LIGHT | Dianne | 1 | Peringkat grounding LIGHT |
| 4 | DATA-08 Data kepatuhan aturan: Dianne menulis skrip, Darel menjalankannya di PC GPU | Dianne dan Darel | 1, dev set dari 2 | 300–400 dialog tersaring |
| 5 | DATA-09 Split, audit K1–K7, kunci `data-v2.0`, grafik data | Dianne | 3, 4, dev set dari 2 | Paket E1, E3-v2, dan test v2. Setelah ini QA-05 mengunci test v2. |
| **Fase 2 · ML** | | | | |
| 6 | ML-05 Dukungan `data-v2.0`, E1, masking, probe | Darel | 5 | Kode training v2 teruji |
| 7 | ML-06 Pilot, lalu training E1 dan E3-v2, kurva loss | Darel | 6, 5, QA-05 terkunci | Dua adapter |
| 8 | ML-07 Batch E0/E1/E3-v2 (1.614 keluaran) | Darel | 7, QA-05 terkunci | Paket hasil batch |
| **Fase 3 · Evaluasi** | | | | |
| 9 | QA-06 Audit paket | Yasser | 8 | Paket lolos audit, atau daftar rerun ke 8 |
| 10 | QA-07 Penilaian otomatis dan rekomendasi | Yasser | 9 | Kandidat default dan laporan |
| **Fase 4 · Deploy** | | | | |
| 11 | ML-08 Serahkan adapter dan model merged | Darel | 10 | Paket serah terima |
| 12 | DEP-01 Verifikasi kandidat | Debby | 11 | Paket terverifikasi |
| 13 | DEP-02 GGUF E0 dan adapter, validasi kuantisasi | Debby | 12, dev set QA-05 | GGUF dan Modelfile |
| 14 | DEP-05 Template kartu persona v2 di simulator | Debby | 13, contoh kartu dan validator dari paket 5 | Persona demo berformat kartu v2 |
| 15 | DEP-03 Simulator E0 dan adapter berdampingan | Debby | 14 | Simulator jalan |
| 16 | DEP-04 Panduan demo, latensi, perangkat cadangan | Debby | 15 | Demo siap |
| **Fase 5 · Tutorial** | | | | |
| 17 | DATA-10, ML-09, DEP-06 Bagian tutorial | Dianne, Darel, Debby | Tugas masing-masing (5, 11, 16). Draf boleh dicicil sejak tugasnya berjalan. | Bagian tutorial |
| 18 | QA-08 Satukan tutorial dan uji replikasi | Yasser | 17 dan bagian evaluasi dari 10 | Tutorial final |
| 19 | Pengumpulan dan presentasi | Semua | 18, 16 | — |

**Jadwal PC GPU:** generasi DATA-08 (langkah 4) → pilot dan training (7) → batch (8) → penilai persona (10) → merge adapter (11).

Di setiap langkah, simpan screenshot dan log untuk tutorial, lalu catat status di progres masing-masing.

Rincian kriteria ada di checklist masing-masing anggota: [Dianne](tugas/dianne.md), [Darel](tugas/darel.md), [Yasser](tugas/yasser.md), [Debby](tugas/debby.md).

## Keputusan terbuka (ketua)

- **Tanggal batas rencana cadangan E0.**
- **Deadline resmi pengumpulan dan presentasi.** Belum tercantum di panduan tugas. Jadwal dan tanggal cadangan baru bisa dikunci setelah deadline ini diketahui.
- **Lokasi penyimpanan tim** untuk artefak keputusan 11 (misalnya folder Drive tim dengan akses terbatas).
- **Porsi LIGHT di E3-v2.** Ditetapkan di ML-06 dari statistik DATA-06, dengan batas atas pada arahan data.
