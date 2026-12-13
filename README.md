# Proyek2-Kita-NPC

Tugas besar ini melatih Qwen3-4B-Instruct menjadi NPC game dengan QLoRA, lalu membandingkannya dengan model dasar tanpa training (E0). Pengujian mengukur konsistensi persona, pengetahuan karakter, konteks dunia, ingatan percakapan, dan kepatuhan pada peran dalam bahasa Inggris. Model terpilih dipakai di simulator web dengan Ollama lokal.

## Hasil

| Model | Data latih | Respons OK (200) |
| --- | --- | ---: |
| E0 | Tanpa training | 82,0% |
| E1 | NPC-Dialogue v2 | 55,5% |
| E3-v2 | NPC-Dialogue v2, LIGHT, dan sintetis | 65,5% |
| **E4** | NPC-Dialogue v2 (400 dialog), sintetis, dan perilaku | **85,0%** |

E4 memenuhi kriteria yang dikunci sebelum evaluasi. Selisihnya dengan E0 belum diuji signifikansinya. Rincian dan batasnya ada di [laporan evaluasi E4](training/audit/ML-12-laporan.md).

## Struktur repo

| Folder | Isi |
| --- | --- |
| [`data/`](data/) | Skrip pengolahan data, tes, dan audit. Teks dataset tidak disimpan di Git |
| [`training/`](training/README.md) | Konfigurasi, skrip, dan notebook training, beserta hasilnya |
| [`evaluation/`](evaluation/README.md) | Kasus uji, penilai otomatis, dan laporan evaluasi |
| [`docs/`](docs/) | Rancangan, keputusan, checklist, progres, dan log |
| [`docs/tutorial/`](docs/tutorial/) | Tutorial untuk menjalankan ulang proyek |

## Mulai bekerja

1. Baca [aturan agen](AGENTS.md) dan [kontrak tim](docs/KONTRAK.md).
2. Buka checklist dan progres sesuai anggota pada tabel. Saat memakai agen, sebutkan nama anggota aktif, ID tugas, keluaran yang diminta, dan jalur tulis.
3. Lihat [rancangan teknis](docs/RANCANGAN.md) untuk target data, protokol evaluasi, format serah terima, dan pembagian kerja GPU.
4. Pantau [progres proyek](docs/progres/README.md). Jika AI mengubah kode, isi [log interaksi AI](docs/log-ai/README.md).

| Anggota | Peran | Mulai di sini |
| --- | --- | --- |
| Dianne | Data Engineer | [Checklist](docs/tugas/dianne.md) · [Progres](docs/progres/dianne.md) · [Log AI](docs/log-ai/dianne.md) |
| Darel | ML Engineer | [Checklist](docs/tugas/darel.md) · [Progres](docs/progres/darel.md) · [Log AI](docs/log-ai/darel.md) |
| Yasser | Evaluation & QA | [Checklist](docs/tugas/yasser.md) · [Progres](docs/progres/yasser.md) · [Log AI](docs/log-ai/yasser.md) |
| Debby | Deployment & Software Engineer | [Checklist](docs/tugas/debby.md) · [Progres](docs/progres/debby.md) · [Log AI](docs/log-ai/debby.md) |

Jalur implementasi mengikuti kepemilikan di [AGENTS.md](AGENTS.md). [Panduan skill](docs/SKILL-AGEN.md) menjelaskan cara memakai aturan yang sama di berbagai agen.
