# Uji konsistensi dan prototipe AI

## Tiga skenario uji

Baseline memakai 477 baris valid dan skor potensi aktual. Skenario mengubah
satu kondisi pada satu waktu:

1. Tahun terakhir India HS 2701 (2025) dihapus.
2. Nilai ekspor India HS 2701 pada 2025 dinaikkan 100%.
3. Indikator kelengkapan dihapus dari pembobotan skor.

| Skenario | Overlap top-10 | Perubahan |
|---|---:|---|
| Tahun terakhir hilang | 10/10 | 3 peringkat berubah |
| Satu nilai naik 100% | 9/10 | South Korea HS 2701 diganti United States HS 1404 |
| Indikator dihapus | 9/10 | China HS 1513 diganti India HS 0304 |

Tahun terakhir hilang mengubah CAGR dan kelengkapan kombinasi target; meski
India HS 2701 tetap peringkat satu, skornya turun dari 72.31 menjadi 69.38.
Peningkatan 100% menaikkan skor India HS 2701 menjadi 79.58 dan mendorong
perubahan urutan yang cukup besar. Penghapusan kelengkapan meningkatkan bobot
indikator lain secara relatif, sehingga kombinasi pertumbuhan tinggi yang
sebelumnya tidak masuk dapat muncul.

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

Validasi lima rekomendasi teratas menghasilkan `all_actual_facts_present=True`
untuk semua jawaban. Kesalahan yang diketahui: chatbot belum memahami
pertanyaan bebas yang kompleks, tidak melakukan prediksi, dan tidak dapat
mengisi data yang tidak tersedia. Keterbatasan ini dicatat pada
`data/processed/ai_validation.csv`.
