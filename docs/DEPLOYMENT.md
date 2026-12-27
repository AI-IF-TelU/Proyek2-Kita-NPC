# Info deployment

**Demo publik: [npc.chromazone.my.id](https://npc.chromazone.my.id)**

Kita-NPC adalah simulator web: Streamlit untuk tampilan dan Ollama untuk menjalankan model. Demo publik memakai E4 saja di VPS. Versi lokal bisa membandingkan E0 dan E4.

| Hal | Status |
| --- | --- |
| Kode dan panduan | Publik di repo ini |
| Demo daring | Aktif sejak 27 Desember 2026, E4 saja. Pesan pertama sekitar 25 detik, berikutnya 5 sampai 10 detik (diuji satu pengguna). Cara pasang: [demo publik dengan Coolify](DEPLOY-VPS.md) |
| Berkas model GGUF | Terbatas untuk anggota tim, tidak disimpan di Git |

## Arsitektur

```mermaid
flowchart LR
    P[Browser pemain] --> S[Streamlit<br/>port 8501]
    S --> O[Ollama<br/>port 11434]
    O --> A[kita-npc-e0<br/>model asli]
    O --> B[kita-npc-ft<br/>model E4]
```

| Komponen | Versi atau isi |
| --- | --- |
| Model | Qwen3-4B-Instruct-2507, GGUF Q4_K_M, ±2,5 GB per model |
| Server model | Ollama 0.40.22 |
| Aplikasi | Streamlit 1.65.0, Python 3.10+ |
| Kebutuhan perangkat | RAM 8 GB (disarankan 16 GB), disk kosong 10 GB. GPU tidak wajib |

## Menjalankan

Dari folder kosong, dengan Ollama 0.40.22 terpasang:

```powershell
git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git
cd Proyek2-Kita-NPC
python -m venv .venv
.venv\Scripts\activate
pip install -r app/requirements.txt
```

Jalankan `ollama serve` di terminal lain. Setelah itu, daftarkan model dan buka aplikasinya:

```powershell
python deployment/create_models.py --gguf-dir "<folder-gguf>"
streamlit run app/app.py
```

Aplikasi terbuka di `http://localhost:8501`. Sidebar harus menampilkan `Ollama 0.40.22 · ready`.

## Berkas model

- **Anggota tim** mengambil kedua GGUF dari penyimpanan tim, lalu mencocokkan SHA-256 dengan [`gguf-manifest.json`](../deployment/gguf-manifest.json).
- **Pembaca di luar tim** bisa membaca kode dan membuat GGUF E0 sendiri dari [model publik Qwen](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) dengan [tutorial deployment](tutorial/04-deployment.md#2-ekspor-dan-kuantisasi-gguf). Bobot E4 belum dibagikan ke publik, jadi E4 hanya bisa dicoba lewat [demo publik](https://npc.chromazone.my.id).

## Hasil uji

| Uji | Hasil |
| --- | --- |
| 40 soal pengembangan setelah kuantisasi | E0 39/40, E4 40/40 |
| Roleplay (E4), median giliran berikutnya | 2,1 detik |
| Compare (E0 dan E4), median giliran berikutnya | 20,6 detik |

Waktu diukur pada laptop RTX 3050 Ti 4 GB dengan RAM 16 GB. Data lengkapnya ada di [hasil pengukuran](../deployment/bench/laptop-uji-1.json).

![Simulator dalam Mode Compare](tutorial/img/debby/compare-debt.png)

## Dokumen terkait

- [Demo publik di VPS dengan Coolify](DEPLOY-VPS.md): pemasangan E4 dengan HTTPS
- [Panduan demo](../deployment/DEMO.md): langkah lengkap, skenario, dan rencana cadangan
- [Tutorial deployment](tutorial/04-deployment.md): ekspor GGUF, Modelfile, dan daftar error
- [Serah terima model](../training/ML-08-serah-terima.md): asal paket E4
