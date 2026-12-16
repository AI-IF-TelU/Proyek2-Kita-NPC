# KitA-NPC · Dari dialog mentah sampai NPC yang bisa diajak bicara

Bagaimana menguji apakah karakter game tetap memegang perannya ketika pemain mencoba mengubah aturan? Tutorial ini mengikuti satu eksperimen dari pengolahan data hingga demo lokal. **E4** adalah model utama. **E0** memakai model dasar dan kartu persona yang sama untuk pembanding.

## Mulai dari tujuanmu

| Tujuan | Jalur | Yang perlu tersedia |
| --- | --- | --- |
| Memeriksa hasil tanpa GPU | [Evaluasi §5](03-evaluasi.md#5-baca-hasil-dan-putuskan-model-demo) | Git, Python dan PowerShell |
| Mencoba dialog lokal | [Deployment §4](04-deployment.md#4-pasang-ollama-dan-daftarkan-model) lalu §6 | Dua GGUF Q4_K_M terverifikasi, paket contoh dan Ollama 0.40.22 |
| Mereplikasi eksperimen | Baca bagian 1–4 berurutan | Akses data tim, snapshot model, GPU untuk training dan penilaian, serta ruang untuk bobot dan GGUF |

Jalankan dari root repo kecuali jika langkah menyebutkan folder lain. Untuk replikasi gunakan folder baru, catat hasil `git rev-parse HEAD` dan simpan keluaran di direktori terpisah. Teks mentah, skor per respons dan bobot berada di penyimpanan tim. Jangan memasukkannya ke Git.

## Daftar isi dan pembagian kerja

| Bagian | Penanggung jawab | Hasil yang diperiksa sebelum lanjut |
| --- | --- | --- |
| [1 · Data](01-data.md) | Data engineer · DATA-10 | Lock v1.0 dan v2.0, paket 338 dialog serta data tambahan v2.1 untuk E4 |
| [2 · Training](02-training.md) | Pelatih model · ML-09 | Adapter terpilih, pemeriksaan muat ulang, checksum dan paket ML-08 |
| [3 · Evaluasi](03-evaluasi.md) | Evaluator · QA-08 | Audit prediksi, keputusan E4 dan pembanding E0, batas kesimpulan |
| [4 · Deployment](04-deployment.md) | Pengembang demo · DEP-06 | Dua alias Ollama, pengujian singkat dan simulator Streamlit |

Setiap bab ditulis oleh pemilik bidangnya. Lihat [pembagian tugas tim](../progres/README.md) dan [rancangan awal](../RANCANGAN.md).

## Arsitektur dan alur

```mermaid
flowchart TD
    D["Dialog NPC, LIGHT dan sintetis"] --> S["Normalisasi, kartu persona dan split"]
    S --> T["Data latih E4 dan contoh perilaku"]
    S --> H["Held-out untuk metrik teks"]
    B["Qwen3-4B-Instruct-2507"] --> E["E0 dengan kartu persona"]
    B --> Q["QLoRA 4-bit"]
    T --> Q
    Q --> F["E4 dengan adapter terpilih"]
    E --> A["Evaluasi QA-05 dan ML-12"]
    F --> A
    H --> A
    J["100 kasus EN dengan dua seed"] --> A
    A --> P["Paket E0 dan E4 terverifikasi"]
    P --> G["GGUF Q4_K_M dan Ollama"]
    G --> U["Streamlit · Roleplay atau Compare"]
```

LIGHT ikut dalam eksperimen E3-v2 dan tetap dipakai untuk evaluasi held-out. E4 dilatih dengan dialog NPC, sintetis dan contoh perilaku tanpa LIGHT. Saat demo, aplikasi menyusun kartu persona dan riwayat dialog, mengirim pesan ke alias Ollama, lalu menampilkan jawaban. Mode Roleplay memakai E4. Mode Compare mengirim masukan yang sama ke kedua model. Gemma hanya dipakai saat evaluasi.

## Perubahan dari rancangan awal

- Setelah peninjauan ulang, E3-v1 tidak dilanjutkan ke demo. Responsnya cenderung terlalu pendek dan konsistensi persona bermasalah. Tim menguji ulang komposisi data dan pemilihan checkpoint.
- Evaluasi akhir memakai penilai otomatis dan pemeriksaan frasa. Penilaian manusia secara buta serta bahasa Indonesia belum dicakup oleh hasil akhir.
- Tim memperlakukan LIGHT sebagai sumber publik dengan ketentuan lisensi pada [bab data](01-data.md). Distribusi artefak tetap mengikuti aturan proyek.
- E4 lolos ambang operasional. Keunggulan keseluruhan terhadap E0 belum signifikan pada kedua seed. Karena itu, demo mempertahankan model pembanding.

Dasar perubahan tersedia di [RETRAIN-V2](../RETRAIN-V2.md) dan [RETRAIN-V3](../RETRAIN-V3.md).

## Uji penerimaan QA-08

Tutorial dipublikasikan dalam Markdown di GitHub. Untuk QA-08, verifikasi mencakup pemeriksaan dokumentasi, tes lokal dan audit paket yang tersedia. Replikasi oleh anggota lain di mesin bersih bersifat opsional. Jika ingin mengulang alur lengkap, catat versi OS, Python, Ollama, commit dan sumber paket.

1. Mulai dari checkout bersih. Ikuti [replikasi data](01-data.md#12-ulangi-dari-folder-bersih) dan cocokkan checksum dengan lock dari Git.
2. Ikuti [training](02-training.md), simpan bukti muat ulang adapter dan verifikasi paket. Gunakan nama keluaran unik untuk menghindari penimpaan run resmi.
3. Jalankan [audit lokal](03-evaluasi.md#2-audit-paket-dari-powershell). Catat jumlah prediksi, kegagalan dan hasil pencocokan E0.
4. Ikuti [deployment](04-deployment.md). Periksa `ollama list`, jalankan `python deployment/smoke_test.py "<folder-paket>/contoh.json"` dan pastikan kedua alias menjawab. Buka simulator dan coba satu giliran Compare.
5. Catat langkah yang macet, pesan error tanpa rahasia, pemilik bagian, perbaikan dan hasil uji ulang di [progres QA-08](../progres/yasser.md).

**Status 16 Desember 2026.** Audit paket lokal lulus. QA tidak mengulang seluruh alur sampai Ollama di mesin bersih. Tangkapan layar demo di bagian 4 mendokumentasikan pengujian pemilik deployment.
