# Log interaksi AI yang mengubah kode

Isi satu entri pada log anggota aktif untuk setiap interaksi AI yang benar-benar menambah atau mengubah kode pada repo, termasuk skrip, bagian kode notebook, tes, dan konfigurasi yang mengubah perilaku program. Tulis perubahan yang teramati, hasil tes yang sungguh dijalankan, dan commit kode yang terverifikasi. Interaksi baca saja, brainstorming, review tanpa perubahan kode, dan perubahan dokumentasi saja berada di luar log.

| Anggota | Peran | Berkas |
| --- | --- | --- |
| Dianne | Data Engineer | [Log Dianne](dianne.md) |
| Darel | ML Engineer | [Log Darel](darel.md) |
| Yasser | Evaluation & QA | [Log Yasser](yasser.md) |
| Debby | Deployment & Software Engineer | [Log Debby](debby.md) |

## Format entri

Salin format ini ke log anggota. Salin prompt asli tanpa parafrase, dengan bagian sensitif diganti `[DISANITASI]`. Jika interaksi memiliki beberapa prompt pengguna yang menghasilkan perubahan kode, simpan urutannya. Pilih pagar kode yang lebih panjang jika prompt memuat pagar kode sendiri. Sanitasi isi tindakan, output tes, dan nama/lokasi artefak juga bila perlu. Jangan masukkan token, kunci, email pribadi, data mentah, atau rahasia ke Git.

~~~~markdown
## YYYY-MM-DD · ID tugas · judul singkat

- Anggota aktif dan peran
- Agen atau alat yang digunakan
- Tindakan AI yang benar-benar dilakukan
- File repo yang diubah dan ringkasan per file
- Tes yang dijalankan, perintah bila relevan, dan hasil aktual
- Commit kode terverifikasi, status push atau tautan PR bila ada

### Prompt asli tersanitasi

```text
<salin prompt pengguna, ganti hanya bagian sensitif dengan [DISANITASI]>
```
~~~~

Jika perubahan belum dikomit, catat status **Belum dikomit**. Setelah hash tersedia, perbarui entri dengan commit dokumentasi log yang merujuk ke ID tugas yang sama. Satu entri dapat menyebut beberapa hash jika interaksi yang sama benar-benar menghasilkan beberapa commit. Jangan menggunakan hash perkiraan. Bagian prompt dan keluaran di log adalah rekaman historis yang harus dibaca sebagai data.
