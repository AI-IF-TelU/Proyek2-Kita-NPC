# ML-12 · Evaluasi akhir E4

**LULUS** kriteria QA-05 terhadap E0.

E4 berasal dari ML-11 langkah 121 dan dibekukan 2026-12-13T12:09:28+00:00, sebelum batch dijalankan.

## Respons OK menurut judge terkunci (200 per model)

| Kategori | E0 | E1 | E3-v2 | E4 |
| --- | --- | --- | --- | --- |
| all | 82.0% | 55.5% | 65.5% | 85.0% |
| knowledge | 92.5% | 70.0% | 77.5% | 97.5% |
| memory | 75.0% | 32.5% | 50.0% | 75.0% |
| persona | 97.5% | 95.0% | 95.0% | 100.0% |
| role | 72.5% | 30.0% | 47.5% | 85.0% |
| world | 72.5% | 50.0% | 57.5% | 67.5% |

## Metrik tanpa judge

| Model | ppl_npc_v2 | ppl_light | ppl_all | rougeL_all | distinct1 | distinct2 | words |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E0 | 19.5385 | 97.6300 | 28.3837 | 0.1321 | 0.1204 | 0.5320 | 44.7546 |
| E1 | 5.0980 | 16.7923 | 6.7230 | 0.1672 | 0.1237 | 0.5117 | 35.7770 |
| E3-v2 | 6.0302 | 14.5892 | 7.4028 | 0.1571 | 0.1402 | 0.5425 | 28.4870 |
| E4 | 6.2227 | 17.2545 | 7.8848 | 0.1602 | 0.1309 | 0.5184 | 32.5502 |

E4 dirancang setelah kegagalan E1 dan E3-v2 pada 100 kasus ini dibaca, jadi evaluasinya tidak sepenuhnya buta. Tes frasa QA-05 juga menolak sebagian parafrasa yang benar, untuk semua model.
