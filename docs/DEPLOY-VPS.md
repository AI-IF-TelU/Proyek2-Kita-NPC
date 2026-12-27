# Demo publik di VPS dengan Coolify

Panduan ini membuat simulator bisa dibuka lewat internet dan tetap aktif. Coolify membangun aplikasi dari repo ini, mengatur HTTPS, dan menyalakannya lagi setelah server restart.

> **Status:** aktif di [npc.chromazone.my.id](https://npc.chromazone.my.id) sejak 27 Desember 2026, di VPS 2 inti dengan RAM 8 GB. Empat pesan uji dijawab dalam 24,8 (pesan pertama), 5,5, 9,8, dan 6,2 detik. Pemakaian oleh beberapa pengunjung sekaligus belum diuji.

```mermaid
flowchart LR
    P[Pengunjung] -->|HTTPS| C[Proxy Coolify]
    C -->|port 8501| S[app<br/>Streamlit]
    S -->|jaringan internal| O[ollama<br/>kita-npc-ft]
    G[GGUF E4 di VPS] -->|sekali, saat pertama| O
```

Demo publik hanya memakai **E4**. Satu model memakai sekitar 3 GB memori, dan tanpa GPU dua model akan terlalu lambat. Perbandingan E0 dan E4 tetap ditunjukkan di laptop.

| Kebutuhan | Nilai |
| --- | --- |
| RAM bebas | Minimal 4 GB setelah Coolify dan aplikasi lain berjalan |
| Disk bebas | Minimal 20 GB (image Ollama, GGUF, dan salinannya) |
| CPU | x86-64. Makin banyak inti, makin cepat |

Cek di terminal VPS:

```bash
free -h; df -h /; nproc
```

## 1. Siapkan GGUF E4

Cari dulu `kita-npc-e4-Q4_K_M.gguf` di Drive tim. Kalau tidak ada, buat sendiri dari paket `ml08-e4-final`:

1. Buka [`colab_gguf.ipynb`](../training/notebooks/colab_gguf.ipynb) di Google Colab dengan runtime **CPU**.
2. Jalankan semua sel. Hasilnya tersimpan di Drive, `Kita-NPC/paket-demo/gguf/`.
3. Lihat sel terakhir. Bila tertulis `BERBEDA dari GGUF resmi`, simpan nilai SHA-256-nya untuk langkah 3.

Unduh berkasnya (2,5 GB). Jangan taruh di Git atau tautan publik.

## 2. Kirim GGUF ke VPS

Di VPS:

```bash
sudo mkdir -p /opt/kita-npc/gguf && sudo chown "$USER" /opt/kita-npc/gguf
```

Di laptop, dari folder berisi GGUF:

```powershell
scp kita-npc-e4-Q4_K_M.gguf <user>@<ip-vps>:/opt/kita-npc/gguf/
```

## 3. Buat aplikasi di Coolify

1. Buka proyek, lalu **+ New → Public Repository**.
2. Isi `https://github.com/AI-IF-TelU/Proyek2-Kita-NPC` dengan branch `main`.
3. Pilih build pack **Docker Compose**. Base Directory: `/`. Docker Compose Location: `/docker-compose.yml`.
4. Pada service `app`, isi domain dengan port-nya, misalnya `https://npc.domainmu.com:8501`. Angka 8501 hanya memberi tahu proxy port container, jadi pengunjung tetap membuka `https://npc.domainmu.com`.
5. Biarkan domain service `ollama` **kosong**, supaya Ollama tidak bisa diakses dari internet.
6. Hanya bila GGUF berbeda dari yang resmi: tambahkan variabel `GGUF_SHA256` dengan nilai dari Colab.
7. Tekan **Deploy**. Unduhan pertama sekitar 3,5 GB, jadi butuh waktu.

Subdomain perlu data DNS tipe A ke IP VPS. Tanpa domain, Coolify memberi alamat `sslip.io`, tetapi alamat itu memakai HTTP.

## 4. Periksa sebelum membagikan URL

1. Log service `ollama` harus berakhir dengan `OK: kita-npc-ft siap`.
2. Buka URL dari HP dengan data seluler. Sidebar harus menampilkan `Ollama 0.40.22 · ready`.
3. Kirim tiga pesan ke Barnaby dan catat waktunya, yang tampil di bawah setiap jawaban.
4. Buka dari dua perangkat sekaligus. Jawaban diproses bergantian, jadi yang kedua menunggu.
5. Pastikan `http://<ip-vps>:11434` **tidak** bisa dibuka.

Pilihan Mode tidak muncul di sidebar karena demo publik hanya punya satu model.

## Bila ada masalah

| Gejala | Tindakan |
| --- | --- |
| Log: `BELUM SIAP: ... tidak ada` | GGUF belum ada di `/opt/kita-npc/gguf/`, atau namanya berbeda. Salin, lalu restart |
| Log: `SHA-256 GGUF tidak cocok` | Salinan rusak, atau GGUF dibuat ulang. Salin ulang atau isi `GGUF_SHA256`, lalu deploy ulang |
| Sidebar: `missing: kita-npc-ft` | Model belum selesai didaftarkan. Lihat log `ollama` |
| URL menampilkan `502` atau `no available server` | Port domain belum `:8501`, atau `app` belum sehat |
| Service `ollama` mati berulang | RAM tidak cukup. Batasnya 5 GB di `docker-compose.yml` |
| Jawaban sangat lama | CPU terlalu lambat. Pakai VPS dengan inti lebih banyak |

Setelah log menampilkan `OK: kita-npc-ft terdaftar`, model tersimpan di volume Docker, sehingga GGUF di `/opt/kita-npc/gguf/` boleh dihapus. Bila volume dihapus, GGUF harus disalin lagi.

Aplikasi belum punya login atau batas pemakaian. Hentikan aplikasi di Coolify setelah penilaian selesai.

Setelah URL aktif, perbarui [info deployment](DEPLOYMENT.md), [README](../README.md), dan bagian 7 [laporan](laporan/laporan-akhir.md).
