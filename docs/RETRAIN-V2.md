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

```mermaid
flowchart TD
    M([PR keputusan di-merge]) --> D5[DATA-05 Kartu persona v2]
    M --> ML5[ML-05 Dukungan v2 + probe]
    M --> Q5[QA-05 Dev set, penilai otomatis, kriteria lulus]
    D5 --> DP5[DEP-05 Template simulator v2]
    D5 --> D6[DATA-06 Seleksi LIGHT]
    D5 --> D8[DATA-08 Skrip data kepatuhan aturan]
    D8 -->|dijalankan di PC GPU| D8R[Generasi DATA-08 oleh Darel]
    D6 --> D9[DATA-09 Split, audit, kunci data-v2.0]
    D8R --> D9
    D9 --> ML6[ML-06 Pilot lalu training E1 dan E3-v2]
    ML5 --> ML6
    Q5 --> ML6
    ML6 --> ML7[ML-07 Batch E0/E1/E3-v2]
    ML7 --> Q6[QA-06 Audit paket]
    Q6 --> Q7[QA-07 Penilaian otomatis + rekomendasi]
    Q7 --> ML8[ML-08 Serahkan adapter + model merged]
    ML8 --> DEP[DEP-01..04 GGUF, validasi kuantisasi, simulator, demo]
    DP5 --> DEP
    DEP --> T[DATA-10, ML-09, DEP-06 Bagian tutorial]
    T --> Q8[QA-08 Satukan tutorial + uji replikasi]
    Q8 --> F([Pengumpulan dan presentasi])
```

| Fase | Tugas | Pemilik | Mulai setelah | Hasil |
| --- | --- | --- | --- | --- |
| 0 · Persiapan | Merge PR keputusan. Tetapkan deadline, lokasi penyimpanan tim, dan tanggal cadangan E0. | Ketua dan semua anggota | — | Semua checklist v2 disetujui pemiliknya |
| 1 · Fondasi (paralel) | DATA-05 Kartu persona kanonik dan normalisasi v2 | Dianne | Fase 0 | Kartu v2 dan validator |
| | ML-05 Dukungan `data-v2.0`, E1, masking per giliran, dan probe | Darel | Fase 0. Memakai fixture lebih dulu. | Kode training v2 teruji tanpa GPU |
| | QA-05 Dev set perilaku, penilai otomatis, manifest EN, kriteria lulus | Yasser | Fase 0. Penguncian test menunggu DATA-09. | Dev set diserahkan lebih awal, kriteria dikunci |
| | DEP-05 Template simulator dengan kartu v2 | Debby | Spesifikasi kartu DATA-05 | Simulator mengirim kartu v2 |
| 2 · Data | DATA-06 Seleksi mutu LIGHT dan penanda target | Dianne | DATA-05 | Peringkat grounding LIGHT |
| | DATA-08 Data kepatuhan aturan (Qwen3-4B base) | Dianne menulis skrip, Darel menjalankannya di PC GPU | DATA-05, dev set QA-05 | 300–400 dialog tersaring |
| | DATA-09 Split v2, audit kebocoran, kunci `data-v2.0`, grafik data | Dianne | DATA-06, DATA-08 | Paket E1, E3-v2, test v2 |
| 3 · Training | ML-06 Rencana token, pilot, lalu training E1 dan E3-v2, kurva loss | Darel | DATA-09, ML-05, dev set QA-05 | Dua adapter dan laporan training |
| 4 · Evaluasi | ML-07 Batch GPU (1.614 keluaran) | Darel | ML-06, QA-05 terkunci | Paket hasil batch |
| | QA-06 Audit paket | Yasser | ML-07 | Daftar rerun bila ada |
| | QA-07 Penilaian otomatis dan rekomendasi | Yasser | QA-06 | Rekomendasi kandidat |
| 5 · Deploy | ML-08 Serahkan adapter dan model merged | Darel | QA-07 | Paket serah terima |
| | DEP-01–04 Verifikasi, GGUF dan validasi kuantisasi, simulator E0 vs adapter, demo | Debby | ML-08 | Demo lokal siap |
| 6 · Tutorial | DATA-10, ML-09, DEP-06, dan bagian evaluasi QA-08 | Semua | Tugas masing-masing. Draf boleh mulai sejak fase 1. | Bagian tutorial per anggota |
| | QA-08 Satukan tutorial dan uji replikasi | Yasser | Semua bagian tutorial | Tutorial final |

Jalur kritisnya: DATA-05 → DATA-08 → DATA-09 → ML-06 → ML-07 → QA-06 → QA-07 → ML-08 → DEP-01..04 → QA-08. ML-05, QA-05, DEP-05, DATA-06, dan draf tutorial berjalan paralel, sehingga tidak ada anggota yang menganggur.

**Jadwal PC GPU** (satu-satunya bottleneck): generasi DATA-08 → pilot ML-06 → training E1 dan E3-v2 → batch ML-07 → penilai persona QA-07 → merge adapter ML-08.

Di setiap fase, simpan screenshot dan log untuk tutorial, lalu catat status di progres masing-masing.

Rincian kriteria ada di checklist masing-masing anggota: [Dianne](tugas/dianne.md), [Darel](tugas/darel.md), [Yasser](tugas/yasser.md), [Debby](tugas/debby.md).

## Keputusan terbuka (ketua)

- **Tanggal batas rencana cadangan E0.**
- **Deadline resmi pengumpulan dan presentasi.** Belum tercantum di panduan tugas. Jadwal dan tanggal cadangan baru bisa dikunci setelah deadline ini diketahui.
- **Lokasi penyimpanan tim** untuk artefak keputusan 11 (misalnya folder Drive tim dengan akses terbatas).
- **Porsi LIGHT di E3-v2.** Ditetapkan di ML-06 dari statistik DATA-06, dengan batas atas pada arahan data.
