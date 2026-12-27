# Memasang demo publik di VPS

Panduan ini membuat simulator bisa dibuka lewat internet dan tetap aktif. Targetnya VPS Ubuntu 24.04 dengan 2 vCPU dan RAM 8 GB, misalnya Hostinger KVM 2.

> **Status:** belum dijalankan di VPS. Yang sudah diuji baru konfigurasi E4 saja (langkah 3), secara lokal dengan server Ollama tiruan. Kecepatan jawaban di CPU belum diketahui, jadi lakukan langkah 6 sebelum membagikan URL.

```mermaid
flowchart LR
    P[Pengunjung] -->|HTTPS 443| C[Caddy]
    C -->|lokal 8501| S[Streamlit]
    S -->|lokal 11434| O[Ollama<br/>kita-npc-ft]
```

VPS hanya menjalankan **E4**. Satu model memakai sekitar 3 GB memori, dan tanpa GPU dua model akan terlalu lambat. Perbandingan E0 dan E4 tetap ditunjukkan di laptop.

## Yang perlu disiapkan

| Kebutuhan | Keterangan |
| --- | --- |
| VPS Ubuntu 24.04 | Akses SSH dengan hak `sudo` |
| Domain atau subdomain | Data DNS tipe A mengarah ke IP VPS |
| `kita-npc-e4-Q4_K_M.gguf` | 2,5 GB, dari penyimpanan tim. Jangan taruh di Git atau tautan publik |

Ganti `<domain>`, `<user>`, dan `<ip-vps>` di semua perintah berikut.

## 0. Periksa VPS yang sudah dipakai

Lewati langkah ini bila VPS masih kosong. Perintah berikut hanya membaca:

```bash
lsb_release -ds; nproc; free -h; df -h /; sudo ss -tlnp; sudo ufw status; systemctl is-active caddy nginx apache2 docker ollama
```

| Temuan | Yang dilakukan |
| --- | --- |
| Port 80 atau 443 sudah dipakai | Jangan pasang Caddy. Tambahkan `<domain>` ke web server yang ada, diarahkan ke `127.0.0.1:8501` dengan dukungan WebSocket |
| Ada layanan lain yang diakses dari luar | Izinkan port-nya di `ufw` **sebelum** `ufw enable`, supaya tidak terputus |
| SSH tidak memakai port 22 | Izinkan port SSH itu dulu. Bila terlewat, kamu bisa terkunci dari server |
| Ollama sudah terpasang | Periksa versinya. Memasang 0.40.22 akan mengganti versi yang ada |
| RAM tersedia kurang dari 4 GB, atau disk kosong kurang dari 15 GB | Kosongkan dulu, atau pakai VPS lain |

## 1. Siapkan server

Di VPS:

```bash
sudo apt update && sudo apt install -y git python3-venv caddy ufw
sudo ufw allow OpenSSH && sudo ufw allow 80,443/tcp && sudo ufw enable
sudo useradd --system --create-home --home-dir /opt/kita-npc --shell /usr/sbin/nologin kitanpc
curl -fsSL https://ollama.com/install.sh | OLLAMA_VERSION=0.40.22 sh
```

Port 8501 dan 11434 sengaja **tidak** dibuka.

Agar model tidak dimuat ulang setiap kali, jalankan `sudo systemctl edit ollama`, lalu isi:

```ini
[Service]
Environment="OLLAMA_KEEP_ALIVE=-1"
Environment="OLLAMA_MAX_LOADED_MODELS=1"
```

Terapkan dengan `sudo systemctl restart ollama`.

## 2. Kirim model

Dari komputer yang menyimpan GGUF:

```powershell
scp kita-npc-e4-Q4_K_M.gguf <user>@<ip-vps>:/tmp/
```

Di VPS, cocokkan SHA-256 dengan [`gguf-manifest.json`](../deployment/gguf-manifest.json):

```bash
sha256sum /tmp/kita-npc-e4-Q4_K_M.gguf
# ec17c30723996f66519be6ef0a132c1bfa161428b219c02a205f8e23bd8a311c
```

## 3. Pasang aplikasi dengan E4 saja

```bash
sudo -u kitanpc git clone https://github.com/AI-IF-TelU/Proyek2-Kita-NPC.git /opt/kita-npc/repo
cd /opt/kita-npc/repo
sudo -u kitanpc python3 -m venv /opt/kita-npc/venv
sudo -u kitanpc /opt/kita-npc/venv/bin/pip install -r app/requirements.txt
```

Ubah `models.json` di server supaya hanya memuat E4. Tanpa langkah ini aplikasi menunggu E0 dan tidak pernah berstatus *ready*. Perubahan ini hanya untuk server, jangan di-commit.

```bash
sudo -u kitanpc python3 - <<'PY'
import json, pathlib
p = pathlib.Path("deployment/models.json")
c = json.loads(p.read_text(encoding="utf-8"))
c["models"] = {"ft": c["models"]["ft"]}
c["compare"] = ["ft"]
p.write_text(json.dumps(c, indent=2) + "\n", encoding="utf-8")
PY
```

Pilihan Mode di sidebar tetap ada, tetapi keduanya hanya menampilkan E4.

Daftarkan model, lalu hapus salinan sementaranya:

```bash
sudo -u kitanpc python3 deployment/create_models.py ft --gguf-dir /tmp
ollama list
rm /tmp/kita-npc-e4-Q4_K_M.gguf
```

Hapus salinan hanya setelah `ollama list` menampilkan `kita-npc-ft`.

## 4. Jalankan sebagai layanan

Buat `/etc/systemd/system/kita-npc.service`:

```ini
[Unit]
Description=Kita-NPC Simulator
After=network-online.target ollama.service
Wants=network-online.target

[Service]
User=kitanpc
WorkingDirectory=/opt/kita-npc/repo
ExecStart=/opt/kita-npc/venv/bin/streamlit run app/app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now kita-npc
```

## 5. Pasang domain dan HTTPS

Tambahkan blok ini ke `/etc/caddy/Caddyfile`. Pada pemasangan baru, hapus dulu blok contoh `:80`:

```text
<domain> {
    reverse_proxy 127.0.0.1:8501
}
```

Jalankan `sudo systemctl reload caddy`. Caddy mengurus sertifikat HTTPS sendiri, asalkan DNS sudah mengarah ke VPS dan port 80 serta 443 terbuka.

## 6. Periksa sebelum membagikan URL

1. Buka `https://<domain>` dari HP dengan data seluler. Sidebar harus menampilkan `Ollama 0.40.22 · ready`.
2. Kirim tiga pesan ke Barnaby dan catat waktunya, yang tampil di bawah setiap jawaban.
3. Buka dari dua perangkat sekaligus dan bandingkan waktunya.
4. Pastikan `http://<ip-vps>:8501` dan `http://<ip-vps>:11434` **tidak** bisa dibuka.
5. Jalankan `sudo reboot`, lalu pastikan URL aktif lagi tanpa perintah tambahan.

Bila jawaban terlalu lama untuk dipakai, gunakan VPS dengan CPU lebih banyak.

## Perawatan

| Kebutuhan | Perintah |
| --- | --- |
| Melihat log | `sudo journalctl -u kita-npc -n 50` |
| Memulai ulang aplikasi | `sudo systemctl restart kita-npc` |
| Mematikan demo | `sudo systemctl disable --now kita-npc` |

Aplikasi belum punya login atau batas pemakaian, sehingga siapa pun yang tahu URL-nya bisa memakainya. Matikan demo setelah penilaian selesai.

Setelah URL aktif, perbarui [info deployment](DEPLOYMENT.md), [README](../README.md), dan bagian 7 [laporan](laporan/laporan-akhir.md).
