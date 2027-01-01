# Analisis potensi ekspor

Unit analisis adalah kombinasi `hs_code` dan `partner`.

## Rumus

Untuk kombinasi produk-negara:

- Nilai ekspor terakhir: nilai tahun terbaru yang tersedia.
- CAGR:
  `(nilai_terakhir / nilai_awal)^(1 / jumlah_tahun) - 1`.
- Konsistensi pertumbuhan:
  proporsi perubahan tahunan positif dari perubahan tahunan yang tersedia.
- Kelengkapan:
  jumlah tahun ekspor yang tersedia dibagi enam tahun yang diwajibkan
  (2020-2025).

## Normalisasi dan bobot

Nilai dan CAGR yang mengandung outlier dibatasi pada persentil 1 dan 99.
CAGR missing diisi nol hanya untuk keperluan skor; nilai asli tetap dipertahankan
dan ditandai sebagai tidak tersedia. Nilai aktual di bawah USD 1 juta dinaikkan ke ambang tersebut saat skor
agar basis kecil tidak diberi penalti yang berlebihan oleh skala nilai
ekspor.
Empat indikator kemudian dinormalisasi min-max:

- Nilai ekspor terakhir: 35%
- CAGR: 25%
- Konsistensi pertumbuhan: 20%
- Kelengkapan data: 20%

Bobot ini menyeimbangkan skala ekonomi dan kualitas pertumbuhan. Nilai lebih
berat karena prioritas pimpinan adalah pasar bernilai signifikan, tetapi
pertumbuhan dan kelengkapan tetap mencegah nilai besar menjadi satu-satunya
penentu.

## Interpretasi dan risiko

Skor berada pada rentang 0-100. Skor tinggi bukan prediksi permintaan masa
depan dan tidak berarti pasar aman. Semua rekomendasi saat ini bersifat
sementara karena dataset hanya memiliki 10 HS4 dan bukan 30 HS4 yang
diperlukan. Nilai kecil dapat menghasilkan persentase pertumbuhan besar;
oleh karena itu ambang USD 1 juta dipakai untuk mengurangi dominasi basis
nilai kecil.

## Lima rekomendasi teratas

1. India - HS 2701 (skor 72.31)
2. China - HS 2701 (skor 67.33)
3. India - HS 1511 (skor 61.35)
4. Japan - HS 2701 (skor 58.72)
5. China - HS 1511 (skor 58.48)

Lima rekomendasi berikutnya adalah China - HS 1605 (58.25), China - HS
0901 (54.13), Japan - HS 1404 (51.91), South Korea - HS 2701 (51.59), dan
China - HS 1513 (49.85).

Status rekomendasi yang memiliki kelengkapan 100% adalah `data lengkap`;
status sementara dipakai jika kelengkapan kurang dari 100%.

Ini bukan bukti bahwa 30 HS4 telah dianalisis. Cakupan aktual harus ditambah
sebelum rekomendasi dipakai untuk keputusan investasi.
