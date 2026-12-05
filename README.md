# Proyek2-Kita-NPC

Tugas besar ini membandingkan model dasar E0 dan satu adaptasi QLoRA E3 yang dilatih dengan gabungan NPC-Dialogue v2 dan LIGHT untuk dialog NPC. Pengujian mengukur konsistensi persona, pengetahuan karakter, konteks dunia, ingatan percakapan, dan kepatuhan pada peran dalam bahasa Inggris dan Indonesia. Model yang direkomendasikan kemudian diuji pada simulator web dengan Ollama lokal.

## Mulai bekerja

1. Baca [aturan agen](AGENTS.md) dan [kontrak tim](docs/KONTRAK.md).
2. Buka checklist dan progres sesuai anggota pada tabel. Saat memakai agen, sebutkan nama anggota aktif, ID tugas, keluaran yang diminta, dan jalur tulis.
3. Lihat [rancangan teknis](docs/RANCANGAN.md) untuk target data, protokol E0 dan E3, format serah terima, dan pembagian kerja GPU.
4. Pantau [progres proyek](docs/progres/README.md). Jika AI mengubah kode, isi [log interaksi AI](docs/log-ai/README.md).

| Anggota | Peran | Mulai di sini |
| --- | --- | --- |
| Dianne | Data Engineer | [Checklist](docs/tugas/dianne.md) · [Progres](docs/progres/dianne.md) · [Log AI](docs/log-ai/dianne.md) |
| Darel | ML Engineer | [Checklist](docs/tugas/darel.md) · [Progres](docs/progres/darel.md) · [Log AI](docs/log-ai/darel.md) |
| Yasser | Evaluation & QA | [Checklist](docs/tugas/yasser.md) · [Progres](docs/progres/yasser.md) · [Log AI](docs/log-ai/yasser.md) |
| Debby | Deployment & Software Engineer | [Checklist](docs/tugas/debby.md) · [Progres](docs/progres/debby.md) · [Log AI](docs/log-ai/debby.md) |

Tahap awal repo berisi dokumentasi, checklist, dan aturan kerja. Jalur implementasi mengikuti kepemilikan di [AGENTS.md](AGENTS.md). [Panduan skill](docs/SKILL-AGEN.md) menjelaskan cara memakai aturan yang sama di berbagai agen.
