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

Validasi pertanyaan bebas dicatat pada `data/processed/ai_validation.csv`.
Setiap jawaban dibandingkan dengan fakta yang diharapkan (kolom `expected`),
lalu diberi `correct` atau `incorrect`.

Kesalahan yang ditemukan pada versi sebelumnya dan sudah diperbaiki:

| Pertanyaan | Jawaban salah | Penyebab |
|---|---|---|
| Why is palm oil to China recommended? | Menjawab HS 2701 (batu bara) | Nama produk Inggris tidak dipetakan |
| Mengapa minyak sawit ke India? | Tidak dikenali | Nama produk tidak cocok dengan label data |
| Bandingkan India dan China untuk HS 2701 | Hanya India | Hanya satu negara yang dibaca |
| Apa rekomendasi untuk Amerika Serikat? | Tidak dikenali | Nama negara Indonesia tidak dipetakan |

Keterbatasan: chatbot berbasis aturan, hanya mengenal nama yang didaftarkan
dan hanya membaca daftar 10 rekomendasi teratas. Kasus uji di atas dipakai
saat memperbaiki kode, sehingga lulus semua tidak membuktikan chatbot benar
untuk pertanyaan lain.
