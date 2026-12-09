# Kontrak kerja tim

Kontrak ini mencatat ruang lingkup, serah terima, dan kewajiban anggota. Kepemilikan jalur mengikuti [AGENTS.md](../AGENTS.md). Persetujuan dicatat oleh masing-masing anggota setelah meninjau dokumen.

## Tanggung jawab dan persetujuan

| Anggota | Tanggung jawab | Batas koordinasi | Persetujuan |
| --- | --- | --- | --- |
| Dianne | Menyiapkan data, lisensi, format dialog, split, dan manifest | Serahkan train/validasi kepada Darel dan split test terkunci kepada Yasser. | Menunggu konfirmasi Dianne |
| Darel | Melatih E1 (NPC saja) dan E3-v2 (data gabungan), menyiapkan E0, menjalankan skrip batch GPU untuk E0, E1, dan E3-v2, dan menyediakan artefak model ([revisi 9 Desember 2026](RETRAIN-V2.md)) | Jalankan skrip yang diserahkan Yasser. Catat kegagalan dan minta Yasser memperbaiki skrip evaluasi bila perlu. | Menunggu konfirmasi Darel |
| Yasser | Menyusun kasus, skrip inferensi, skrip loss/perplexity, rubrik, analisis, dan QA | Serahkan paket uji terkunci kepada Darel untuk eksekusi GPU. Nilai hasil di laptop dan rekomendasikan kandidat deploy. | Menunggu konfirmasi Yasser |
| Debby | Mengekspor model terpilih ke GGUF, menyiapkan Ollama lokal, dan mengembangkan simulator web | Gunakan keputusan evaluasi dari Yasser dan artefak model dari Darel. Tangani QA deployment pada jalur miliknya. | Menunggu konfirmasi Debby |

## Serah terima

- Pengirim mencatat ID tugas, commit atau versi artefak, lokasi akses dalam tim, jumlah atau skema data, checksum artefak bila ada, pemeriksaan yang lulus, dan kendala. Penerima memeriksa kelengkapan dan mencatat penerimaan atau pengembalian berikut alasannya di progres miliknya.
- Perubahan setelah penguncian dikirim sebagai versi baru. Catat versi lama, alasan, dan eksperimen yang perlu diulang. Untuk kasus lintas peran, setiap anggota hanya mengedit jalur miliknya dan mengaitkan ID tugas terkait.
- Saat ada keterlambatan atau kebutuhan perubahan ruang lingkup, perbarui status, penghambat, pemilik penyelesaian, dan dampak pada penerima. Pengalihan kepemilikan harus disepakati tim dan dicatat sebelum agen mengubah file.
- Jaga lisensi dan hak akses data. Anggota bertanggung jawab meninjau diff, menjalankan pengecekan, menjaga kredensial, dan memakai identitas Git masing-masing. AI mengikuti batas anggota aktif dan tidak menandatangani persetujuan.

## Kriteria selesai

Sebuah tugas selesai setelah keluaran dan bukti lulus memenuhi checklist, diff tetap dalam lingkup, commit terverifikasi, progres diperbarui, dan penerima mengonfirmasi serah terima bila relevan. Jika AI menambah atau mengubah kode, kaitkan [log AI](log-ai/README.md) dengan commit kode.
