# Proyek2-Kita-NPC

Proyek ini melatih **Qwen3-4B-Instruct** menjadi karakter NPC game yang bisa diajak bicara. NPC harus tetap pada perannya, mengingat percakapan, menaati aturan dunianya, dan menolak permintaan yang tidak sesuai karakternya. Training memakai QLoRA, dan hasilnya dibandingkan dengan model asli tanpa training (E0).

## Dokumen pengumpulan

| Dokumen | Buka |
| --- | --- |
| Info deployment | [Cara menjalankan, arsitektur, dan status akses](docs/DEPLOYMENT.md) |
| Laporan | [Laporan akhir](docs/laporan/laporan-akhir.md) |
| Slide presentasi | [PDF](docs/presentasi/Kita-NPC-slide.pdf) · [PPTX](docs/presentasi/Kita-NPC-slide.pptx) |

## Hasil

| Model | Data latih | Respons OK (200) |
| --- | --- | ---: |
| E0 | Tanpa training | 82,0% |
| E1 | Dialog NPC | 55,5% |
| E3-v2 | Dialog NPC, LIGHT, dan sintetis | 65,5% |
| **E4** | Dialog NPC, sintetis, dan perilaku | **85,0%** |

E4 memenuhi kriteria yang dikunci sebelum evaluasi, sehingga menjadi model default untuk demo. E0 ditampilkan sebagai pembanding.

Selisih E4 dan E0 hanya 6 dari 200 respons dan belum signifikan (McNemar p = 0,146 untuk seed 42 dan p = 1,000 untuk seed 43). Penilaian dilakukan otomatis dengan Gemma 2 9B dan tes frasa, dalam bahasa Inggris. Rincian dan batas lainnya ada di [laporan evaluasi E4](training/audit/ML-12-laporan.md).

## Alur proyek

```mermaid
flowchart LR
    A[Dataset dialog] --> B[Bersihkan dan kunci data]
    B --> C[Training QLoRA]
    C --> D[Uji terhadap E0]
    D --> E[Gabungkan adapter]
    E --> F[GGUF dan Ollama]
    F --> G[Simulator NPC]
```

Tahap GGUF, Ollama, dan simulator adalah bagian deployment. Demo E4 bisa dicoba di [npc.chromazone.my.id](https://npc.chromazone.my.id). Perbandingan E0 dan E4 dijalankan lokal.

## Struktur repo

| Folder | Isi |
| --- | --- |
| [`data/`](data/) | Skrip pengolahan data, tes, dan audit |
| [`training/`](training/README.md) | Konfigurasi, skrip, notebook, dan hasil training |
| [`evaluation/`](evaluation/README.md) | Kasus uji, penilai otomatis, dan laporan evaluasi |
| [`deployment/`](deployment/) | Konfigurasi Ollama, uji GGUF, dan [panduan demo](deployment/DEMO.md) |
| [`app/`](app/) | Simulator Streamlit dan preset karakter |
| [`docs/`](docs/) | Rancangan, keputusan, checklist, progres, dan log |
| [`docs/tutorial/`](docs/tutorial/) | Tutorial untuk menjalankan ulang proyek |

Teks dataset mentah, adapter, dan model **tidak disimpan di Git**. Anggota tim mengambilnya dari folder Drive `Kita-NPC`, lalu mencocokkannya dengan checksum di repo.

## Mulai dari sini

| Tujuan | Buka |
| --- | --- |
| Menjalankan simulator | [Info deployment](docs/DEPLOYMENT.md) |
| Mengikuti semua tahap | [Daftar tutorial](docs/tutorial/README.md) |
| Menjalankan ulang training | [Tutorial training](docs/tutorial/02-training.md) |
| Memakai model E4 | [Panduan serah terima model](training/ML-08-serah-terima.md) |
| Memahami rancangan | [Rancangan teknis](docs/RANCANGAN.md), lalu [RETRAIN-V2](docs/RETRAIN-V2.md) dan [RETRAIN-V3](docs/RETRAIN-V3.md) |
| Melihat evaluasi E0, E1, dan E3-v2 | [Laporan QA-07](evaluation/QA-07.md) |

Tes training bisa dijalankan tanpa GPU:

```powershell
git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git
cd Proyek2-Kita-NPC
python -B -m unittest discover -s training/tests
```

## Tim

| Anggota | Peran | Dokumen |
| --- | --- | --- |
| Dianne | Data Engineer | [Checklist](docs/tugas/dianne.md) · [Progres](docs/progres/dianne.md) · [Log AI](docs/log-ai/dianne.md) |
| Darel | ML Engineer | [Checklist](docs/tugas/darel.md) · [Progres](docs/progres/darel.md) · [Log AI](docs/log-ai/darel.md) |
| Yasser | Evaluation & QA | [Checklist](docs/tugas/yasser.md) · [Progres](docs/progres/yasser.md) · [Log AI](docs/log-ai/yasser.md) |
| Debby | Deployment & Software Engineer | [Checklist](docs/tugas/debby.md) · [Progres](docs/progres/debby.md) · [Log AI](docs/log-ai/debby.md) |

## Aturan kerja

1. Baca [aturan repo](AGENTS.md) dan [kontrak tim](docs/KONTRAK.md) sebelum mengubah berkas.
2. Ubah hanya folder milikmu, lewat branch dan pull request. Saat memakai agen, sebutkan nama anggota, ID tugas, dan jalur yang boleh diubah.
3. Catat bukti di progres pribadi. Jika AI mengubah kode, isi [log interaksi AI](docs/log-ai/README.md).

[Panduan skill](docs/SKILL-AGEN.md) menjelaskan cara memakai aturan yang sama di berbagai agen.
