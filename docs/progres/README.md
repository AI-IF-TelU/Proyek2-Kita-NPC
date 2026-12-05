# Progres proyek

Baseline 5 Desember 2026. Inisialisasi mencakup aturan agen, kontrak, rancangan, checklist, dan format pencatatan. Seluruh pekerjaan implementasi masih berstatus belum mulai pada baseline ini. Persetujuan tiap anggota dicatat di [kontrak](../KONTRAK.md).

| Tahap | Pemilik | Acuan | Status awal | Dependensi |
| --- | --- | --- | --- | --- |
| Data dan split terkunci | Dianne | [Progres Dianne](dianne.md) · DATA-01–04 | Belum mulai | Sumber dan izin data |
| GPU dan pelatihan gabungan E3 | Darel | [Progres Darel](darel.md) · ML-01–03 | Belum mulai | Train/validasi dan protokol token |
| Benchmark dan skrip terkunci | Yasser | [Progres Yasser](yasser.md) · QA-01–02 | Belum mulai | Kasus khusus bisa disiapkan paralel dengan pelatihan. Penguncian final memakai test Dianne. |
| Batch inferensi dan loss/perplexity | Darel | [Progres Darel](darel.md) · ML-04 | Belum mulai | Model dasar dan adapter E3 terverifikasi serta paket uji terkunci |
| Analisis dan rekomendasi | Yasser | [Progres Yasser](yasser.md) · QA-03–04 | Belum mulai | Keluaran batch lengkap dari Darel |
| Kandidat, deployment, dan demo | Debby dan Darel | [Progres Debby](debby.md) · DEP-01–04, [progres Darel](darel.md) · ML-05 | Belum mulai | Rekomendasi Yasser dan paket model Darel |

Gunakan status **Belum mulai**, **Berjalan**, **Terhambat**, **Siap ditinjau**, atau **Selesai**. Saat ada perubahan tahap, anggota memperbarui progres pribadinya dengan bukti dan menyiapkan ringkasan untuk pemutakhiran dokumen bersama sesuai [aturan kepemilikan](../../AGENTS.md). Status **Selesai** mengikuti kriteria pada checklist dan konfirmasi penerima jika ada serah terima.
