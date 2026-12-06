# Log AI Yasser · Evaluation & QA

Belum ada entri perubahan kode pada baseline inisialisasi.

Gunakan [format log dan aturan sanitasi](README.md) ketika AI menambah atau mengubah kode untuk tugas Yasser.

[Checklist Yasser](../tugas/yasser.md) · [Progres Yasser](../progres/yasser.md)

## 2026-12-07 — QA-01 dan QA-02

- Yasser, Evaluation & QA. Agen Codex.
- QA-01, commit `26334fa`. evaluation/cases.jsonl memuat 200 kasus bilingual untuk 10 NPC. evaluation/rubrik.md memuat kriteria dan contoh skor. evaluation/.gitattributes mengunci LF.
- QA-02, commit `bbcc597`. evaluation/run.py menjalankan generasi dan loss token target. evaluation/manifest.json mengikat checksum, evaluation/test_runner.py menguji batas input, agregasi dan cakupan, evaluation/README.md mencatat perintah, konfigurasi dan cara penilaian buta.
- Tiga tes lulus melalui python -B -m unittest discover -s evaluation -p test_runner.py -v. CLI --help berhasil. Verifikasi DATA-04 lingkup Yasser gagal karena tiga artefak lokal belum ada. GPU belum dijalankan. Commit lokal, belum push atau PR.

### Prompt asli tersanitasi

```text
untuk sekarang, kerjakan QA-01 dan QA-02
ya saya Yasser mengonfirmasi anggota yang bertugas dalam mengevaluasi model, silahkan kerjakan
```
