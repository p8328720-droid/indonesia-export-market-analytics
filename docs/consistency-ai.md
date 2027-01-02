# Uji konsistensi dan prototipe AI

## Tiga skenario uji

Baseline memakai snapshot aktual dan skor potensi. Skenario mengubah satu
kondisi pada satu waktu:

1. Seluruh ekspor tahun terakhir (2025) dihapus.
2. Satu nilai ekspor terbesar dinaikkan 100%.
3. Indikator kelengkapan, CAGR, atau nilai ekspor dihapus secara terpisah.
   Bobot indikator tersisa dinormalisasi ulang.

| Skenario | Overlap top-10 | Perubahan |
|---|---:|---|
| Tahun terakhir hilang | 9/10 | 6 peringkat berubah |
| Satu nilai naik 100% | 10/10 | tidak ada perubahan top-10 |
| Kelengkapan dihapus | 9/10 | 5 peringkat berubah |
| CAGR dihapus | 9/10 | 7 peringkat berubah |
| Nilai ekspor dihapus | 4/10 | 10 peringkat berubah |

Penghapusan seluruh 2025 mengubah banyak kombinasi karena tahun terakhir
merupakan input CAGR, nilai terakhir, dan kelengkapan. Peningkatan satu nilai
100% tidak mengubah top-10 pada snapshot saat ini. Penghapusan indikator
menunjukkan bahwa nilai ekspor paling berpengaruh: tanpa indikator tersebut
hanya 4 dari 10 rekomendasi baseline yang bertahan.

## Tingkat kepercayaan

Tingkat kepercayaan ditetapkan **sedang-rendah**: beberapa rekomendasi tetap
bertahan, tetapi cakupan aktual hanya 10 dari 30 HS4 dan setiap partner belum
memiliki semua kombinasi yang diharapkan. Dampaknya, hasil sensitif terhadap
nilai tunggal dan indikator, sehingga tidak layak dipakai sebagai keputusan
investasi tanpa validasi sumber pasar tambahan.

## Chatbot

Prototipe chatbot adalah sistem berbasis aturan, bukan model generatif.
Jawaban mengambil partner, HS4, skor, nilai, CAGR, konsistensi, kelengkapan,
dan status langsung dari `export_recommendations.csv`. Karena jawaban
dibatasi pada fakta yang ada, risiko hallucination berkurang.

Validasi pertanyaan bebas dicatat pada `data/processed/ai_validation.csv`
dengan kolom `evaluation` dan `explanation`, bukan `manual_review`. Pertanyaan
di luar snapshot ditolak sebagai tidak diketahui. Pertanyaan dengan kode atau
partner yang tidak tersedia juga ditolak. Sistem tidak melakukan prediksi
dan tidak mengisi data yang tidak tersedia.
