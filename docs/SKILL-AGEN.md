# Panduan skill untuk agen

Aturan proyek tetap berasal dari [AGENTS.md](../AGENTS.md). Pedoman di bawah dipakai langsung dari repo, termasuk saat agen tidak mendukung mekanisme skill. Ketersediaan skill terpasang harus diperiksa di sesi agen masing-masing.

## Skill yang terpasang di repo (9 Desember 2026)

| Pedoman | Sumber yang dibaca | Ketersediaan |
| --- | --- | --- |
| Ponytail | [Skill upstream Dietrich Gebert](https://github.com/DietrichGebert/ponytail/blob/ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10/skills/ponytail/SKILL.md), revisi `ebd8654`, MIT | **Terpasang** di `.agents/skills/ponytail/` dan `.claude/skills/ponytail/`. |
| Karpathy Guidelines | [Skill upstream Multica, awalnya diterbitkan oleh forrestchang](https://github.com/multica-ai/andrej-karpathy-skills/blob/2c606141936f1eeef17fa3043a72095b4765b9c2/skills/karpathy-guidelines/SKILL.md), revisi `2c60614`, MIT | **Terpasang** di `.agents/skills/karpathy-guidelines/` dan `.claude/skills/karpathy-guidelines/`. |
| Pedoman kerja sesuai peran | [Kriteria data, ML, QA, dan deployment](RANCANGAN.md) | Tersedia sebagai aturan tertulis di repo. Gunakan checklist anggota dan dokumentasi resmi alat terkait. |

### Cara agen memuatnya

| Agen | Folder yang dibaca | Cara memakai |
| --- | --- | --- |
| Claude Code | `.claude/skills/` | Otomatis saat sesi dibuka di root repo, atau panggil `/ponytail` dan `/karpathy-guidelines`. |
| Codex CLI | `.agents/skills/` | Otomatis dari root repo. |
| Gemini CLI | `.agents/skills/` (alias `.gemini/skills/`) | Otomatis dari root repo. |
| Agen lain | — | Minta agen membaca `.agents/skills/*/SKILL.md` secara langsung. |

Setiap folder skill berisi `SKILL.md` (isi upstream ditambah bagian "Penyesuaian Proyek2-Kita-NPC"), `SOURCE.md` (repo, revisi, dan lisensi), serta `LICENSE` bila upstream menyediakannya. Kedua salinan harus identik. Periksa dengan perintah berikut, yang tidak boleh menghasilkan keluaran apa pun:

```bash
git diff --no-index .agents/skills .claude/skills
```

Untuk memperbarui skill: ambil revisi baru dari upstream, tinjau isinya, perbarui kedua salinan dan `SOURCE.md`, lalu ajukan lewat PR. Hanya `SKILL.md` yang dipasang. Plugin, hook, dan skrip upstream tidak dipasang.

## Penerapan yang portabel

- **Ponytail.** Baca kode dan jalur yang terdampak sebelum mengedit. Gunakan ulang pola proyek atau fasilitas bawaan. Pilih perubahan terkecil yang memenuhi seluruh kriteria tugas. Pertahankan validasi, penanganan kegagalan, keamanan data, dan pemeriksaan yang diperlukan.
- **Karpathy.** Nyatakan asumsi dan kriteria keberhasilan yang bisa diperiksa. Minta keputusan jika ruang lingkup atau identitas belum jelas. Jaga diff tetap terkait tugas, lalu jalankan pemeriksaan dan catat hasil yang benar-benar diamati.
- **Data dan ML.** Gunakan revisi dan manifest yang dapat dilacak. Periksa split, deduplikasi, konfigurasi pelatihan, anggaran token pelatihan gabungan, dan kondisi inferensi bersama.
- **Evaluasi dan deployment.** Kunci test, konfigurasi, dan rubrik sebelum pengujian. Audit cakupan hasil dan simpan bukti. Untuk deployment, verifikasi kandidat, template, versi GGUF/Ollama, dan smoke test lokal.

## Memuat aturan

- Buka sesi di root repo. Untuk agen yang mengenali `AGENTS.md`, periksa bahwa dokumen root telah dimuat. `CLAUDE.md` dan `GEMINI.md` hanya mengarah ke aturan pusat untuk klien yang memakai nama tersebut.
- Jika file instruksi tidak dimuat otomatis atau impor diabaikan, minta agen membuka `AGENTS.md` dan dokumen peran sebelum menjalankan tugas. Minta agen menyebut anggota aktif, ID tugas, dan jalur tulis. Hentikan perubahan jika agen tidak dapat membaca atau menerapkan aturan ini.
- Skill eksternal boleh dipakai bila benar-benar tersedia di sesi, sumber dan revisinya sudah ditinjau, dan isinya selaras dengan aturan repo. Jangan menjalankan pemasang, plugin, skrip unduhan, atau dependensi tak tepercaya. Prinsip lokal di atas tetap berlaku tanpa instalasi.

Rujukan pemuatan instruksi tersedia di [dokumentasi Claude Code](https://code.claude.com/docs/en/memory) dan [dokumentasi impor Gemini CLI](https://geminicli.com/docs/reference/memport/).
