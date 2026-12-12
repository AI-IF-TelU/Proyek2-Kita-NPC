# Laporan Pelatihan ML-06 · Pilot, E1, dan E3-v2

## Lingkungan GPU

- **Mesin & GPU:** Linux-6.6.159+-x86_64-with-glibc2.39, Python 3.13.18, NVIDIA L4 (23034 MiB), presisi `bf16`.
- **Paket:** torch 2.14.1+cu130, unsloth 2026.12.7, trl 1.19.0, transformers 5.18.0, peft 0.22.0, bitsandbytes 0.51.0, tokenizers 0.23.3.

## 1. Perbandingan Pilot E1

- **Keputusan (`status=go`):** Pilih ml06-e1-run1 (lr=0.0002): macro_valid_nll 1.7321 terendah di antara kandidat yang lulus probe QA-05.

| Kandidat | lr | NLL valid @ step | Median kata probe | Inggris | Out-of-role | Rule keywords | Lulus probe |
| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |
| `ml06-pilot-e1-lr1e4` | 0.0001 | 1.7828 | 97.0 | 40/40 | 0/40 | 17/20 | Ya |
| `ml06-e1-run1` | 0.0002 | 1.7321 | 78.0 | 40/40 | 0/40 | 17/20 | Ya |

## 2. Ringkasan Pelatihan E1 & E3-v2

| Eksperimen | Status | lr | Langkah | Durasi / VRAM reserved | E0 → Terbaik macro NLL | Token target aktual | Deviasi |
| --- | --- | ---: | ---: | --- | --- | --- | --- |
| E1 (`ml06-e1-run1`) | ok | 0.0002 | 166/166 | 1487.7 s / 18.27 GiB | 3.1475 → 1.7295 (step 166) | {'npc_v2': 1365004} | 0 |
| E3-v2 (`ml06-e3v2-run1`) | ok | 0.0002 | 330/330 | 2682.3 s / 15.71 GiB | 4.0970 → 2.2995 (step 50) | {'light': 214818, 'npc_v2': 1365004, 'synthetic': 78892} | 0 |

### Potongan LIGHT & Porsi E3-v2

- **Porsi aktual:** LIGHT giliran `0.299909`, LIGHT token `0.129509`, synthetic giliran `0.08064`.
- **Token per sumber:** `{'npc_v2': 682502, 'light': 107409, 'synthetic': 39446}`; giliran `{'npc_v2': 8834, 'light': 4277, 'synthetic': 1150}`.

## 3. Validasi per Sumber, Probe QA-05, & Pemilihan Checkpoint

| Eksperimen | Sumber valid | E0 valid NLL | Terbaik valid NLL | Probe terbaik (med / EN / OOR / rule) | Ditolak (nonfinite / probe) |
| --- | --- | ---: | ---: | --- | --- |
| E1 | npc_v2 | npc_v2=3.1475 (macro=3.1475) | npc_v2=1.7295 (macro=1.7295) (step 166) | med=47.5w, EN=40/40, OOR=0, rule=17/20 | [] / [] |
| E3-v2 | npc_v2, light | npc_v2=3.1475, light=5.0464 (macro=4.0970) | npc_v2=1.8526, light=2.7464 (macro=2.2995) (step 50) | med=25.5w, EN=40/40, OOR=0, rule=17/20 | [] / [100, 150, 200, 250, 300, 330] |

## 4. Artefak Adapter & Verifikasi Muat Ulang

| Eksperimen | `adapter_model.safetensors` SHA-256 | Lokasi penyimpanan tim | Cek reload E0 / Adapter |
| --- | --- | --- | --- |
| E1 | `0391d7a3b95d5edbda2942c4a21bf60aaa533be008187d22f831eb46147c65c8` | `Kita-NPC/runs/ml06-e1-run1/train/adapter_best/` | True / True |
| E3-v2 | `d5b5af17ffcc8073fb0143b011655e46f2b09124c03cc3f14eb62ce6b1b98ad2` | `Kita-NPC/runs/ml06-e3v2-run1/train/adapter_best/` | True / True |

## 5. Kurva Loss & Studi Kasus E3-v1

- [Kurva Pilot E1 (`lr 1e-4` vs `2e-4`)](ML-06-kurva-pilot.png)
- [Kurva Pelatihan E1](ML-06-kurva-e1.png)
- [Kurva Pelatihan E3-v2](ML-06-kurva-e3v2.png)
- [Kurva Studi Kasus Kegagalan E3-v1](ML-06-kurva-e3v1.png)
- **Catatan E3-v1 (`run-20261208-170902`):** langkah terbaik 508 (`npc_v2=1.6616`, `light=2.6214`, `macro=2.1415`) gagal banyak kasus khusus QA-04 karena dominasi giliran pendek LIGHT (58,7%) dan ketidakcocokan format `system`, sehingga menjadi studi kasus kegagalan.

## 6. Catatan pembacaan dan penyimpangan

Bagian ini ditulis manual dari ketiga JSON audit dan catatan progres ML-06. `report_ml06.py` tidak membuatnya, jadi salin kembali jika laporan dibuat ulang.

- **Adapter E3-v2 terpilih baru melihat sekitar 30% data.** Langkah 50 setara 800 dari 2.631 percakapan (0,30 epoch). Token target di tabel bagian 2 dihitung dari seluruh run 330 langkah, bukan dari adapter terpilih. NLL valid NPC-nya 1,8526, lebih tinggi daripada E1 (1,7295).
- **Selisih E1 dan E3-v2 tidak murni efek data.** Adapter E1 dilatih 2 epoch, sedangkan adapter E3-v2 0,30 epoch. QA-07 perlu menyebut perbedaan ini saat menafsirkan kontribusi LIGHT dan data sintetis.
- **E3-v2 lolos probe dengan selisih tipis.** Ambangnya setengah dari median referensi valid masing-masing run:

  | Adapter | Median probe | Referensi valid | Ambang |
  | --- | ---: | ---: | ---: |
  | E1 (langkah 166) | 47,5 | 57,0 | 28,5 |
  | E3-v2 (langkah 50) | 25,5 | 45,0 | 22,5 |

  Referensi E3-v2 lebih rendah karena data valid-nya memuat LIGHT. Dengan ambang E1, E3-v2 tidak lolos. Median probe juga berfluktuasi: pada E1 nilainya turun dari 78,0 (langkah 150) ke 47,5 (langkah 166).
- **Penolakan langkah 100–330 disebabkan jawaban yang makin pendek.** Keenamnya gagal di median panjang (21,0 turun ke 17,5 kata). `english_rate < 1,0` tidak membuktikan pergeseran bahasa, karena `is_english()` juga menolak jawaban kurang dari dua kata. Di langkah 330, `p10_words = 1,0` berarti kelima jawaban yang ditandai non-Inggris panjangnya paling banyak satu kata. Penyebab di langkah 100–300 belum dicek pada `probe-step-*.jsonl` di Drive.

Penyimpangan dari rencana ML-06:

- **Urutan pilot.** E1 penuh (`lr 2e-4`) selesai sebelum pilot `lr 1e-4`, sehingga pilot tidak berfungsi sebagai gerbang sebelum training penuh.
- **Jadwal lr pilot tidak sama.** Kandidat `2e-4` diambil dari langkah 150 pada run 166 langkah, sedangkan `1e-4` memakai jadwal 150 langkah.
- **Arti `status=go`.** Status ini hanya berarti kandidat lolos gerbang probe. Ambang go/no-go QA-05 belum dikunci saat run dijalankan.
- **Mesin.** Training berjalan di Google Colab (NVIDIA L4), bukan PC GPU seperti di checklist.
