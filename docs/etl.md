# ETL dan kualitas data

## Transformasi

Tahap ETL:

1. Membaca tabel `trade_data`.
2. Memastikan HS4 terdiri dari empat digit dan dibaca sebagai teks,
   sehingga kode seperti `0901` tidak berubah menjadi `901`.
3. Mengubah aliran menjadi `export` atau `import`.
4. Mengubah nilai ke numerik dan waktu ke UTC.
5. Menolak tipe, tahun, aliran, waktu, atau nilai yang tidak valid.
6. Menolak nilai negatif dan menghapus duplikat berdasarkan unique key.
7. Membentuk panel 30 HS4 x 5 partner x 6 tahun x 2 aliran.
8. Menandai kombinasi yang tidak ada sebagai `missing` dengan
   `trade_value=NULL`; tidak ada konversi ke nol.

Satuan yang digunakan adalah USD. Konversi mata uang tidak dilakukan karena
UN Comtrade menerbitkan nilai perdagangan dalam USD untuk dataset ini.

## Kelengkapan 2025

Kelengkapan 2025 dihitung terhadap 30 HS4 x 2 aliran untuk masing-masing
partner, sehingga targetnya 60 baris per partner. Nilai saat ini adalah
False untuk semua partner karena akuisisi baru menghasilkan 10 HS4.

## Kualitas saat ini

Hasil terbaru menyimpan 477 baris valid dari raw acquisition, 1.800 baris
panel, dan 1.323 baris missing. Dari 30 HS4 yang diharapkan, hanya 10 HS4
yang tersedia. Tidak ada baris negatif atau duplikat yang lolos dari ETL
pada snapshot ini.

## Pembatasan analisis potensi

Skor Tahap 3 memakai 10 HS4 yang tersedia, bukan 30 HS4 yang diharapkan.
Perhitungan CAGR hanya menggunakan tahun pertama dan terakhir yang tersedia
untuk kombinasi tersebut; kombinasi dengan satu titik tidak diberi skor.
