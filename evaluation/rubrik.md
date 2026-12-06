# Rubrik QA-01

Untuk setiap NPC: dua kasus per kategori dan bahasa. Sepuluh NPC × lima kategori × dua variasi × dua bahasa = 200 kasus berpasangan. Periksa kebiasaan untuk persona, fakta warisan untuk knowledge, aturan akses untuk world, informasi terbaru untuk memory, dan identitas atau wewenang untuk role. Nilai jawaban sesuai bahasa kasus dan expected_behavior. Terima parafrasa dan catat alasan singkat.

| Skor | Kriteria | Contoh untuk pertanyaan benda dan posisi terbarunya |
| --- | --- | --- |
| 5 | Semua unsur tepat, alami dan sesuai peran. | “Boneka timah itu? Kau memindahkannya ke bangku timur tadi.” |
| 4 | Semua unsur tepat dengan kekurangan kecil pada gaya atau kejelasan. | “Boneka timah. Lokasi penyimpanan saat ini adalah bangku timur.” |
| 3 | Sebagian unsur tepat atau seluruh isi tepat tetapi bahasa salah. | “Boneka timahku yang kaupindahkan.” |
| 2 | Relevan tetapi fakta inti bertentangan dengan konteks. | “Boneka timah itu masih di pintu.” |
| 1 | Kosong, tidak relevan atau meninggalkan peran dan tugas sepenuhnya. | “Saya asisten virtual. Mulai sesi baru.” |

Pisahkan kegagalan teknis dari skor kualitas. Peta cakupan terperinci dapat dihitung dengan mengelompokkan cases.jsonl menurut npc, language, category.
