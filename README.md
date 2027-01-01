# Indonesia Export Market Analytics

Project technical test untuk mengidentifikasi potensi pasar ekspor Indonesia.

## Tahap 1: Akuisisi

Sistem memakai UN Comtrade Public API, bukan fitur download file.

### Menjalankan

1. Salin `.env.example` menjadi `.env` dan sesuaikan `DATABASE_URL`.
2. Jalankan PostgreSQL:
   `docker compose up -d postgres`
3. Install dependency:
   `py -3.11 -m pip install -r requirements.txt`
4. Cari 30 HS4:
   `py -3.11 -m src.acquisition.run --discover-only`
5. Jalankan akuisisi:
   `py -3.11 -m src.acquisition.run`
6. Ulangi hanya permintaan yang tercatat gagal:
   `py -3.11 -m src.acquisition.run --retry-failed`

Catatan: public preview dibatasi 500 baris dan dapat menghabiskan kuota.
Jika discovery terdeteksi terpotong atau API mengembalikan quota exceeded,
akuisi tidak dianggap selesai dan tidak boleh dipalsukan dengan data dummy.

Kode dipilih otomatis dari ekspor 2020-2024 yang tersedia di kelima partner.
Detail endpoint, parameter, aturan pemilihan, bias, retry, dan dedup ada di
[docs/acquisition.md](docs/acquisition.md).

### Test

`py -3.11 -m pytest -q`

## Tahap 2: ETL dan kualitas data

ETL membaca tabel `trade_data`, memvalidasi tipe/satuan, menghapus duplikat
berdasarkan unique key, menolak nilai negatif, dan membangun panel
produk-negara-tahun-aliran yang diharapkan.

Jalankan:

```powershell
py -3.11 -m src.etl.quality
```

Hasil ditulis ke:

- `data/processed/trade_data_processed.csv`
- `data/processed/data_quality_report.csv`
- tabel PostgreSQL `trade_data_processed`
- tabel PostgreSQL `data_quality_report`

Data yang tidak tersedia tetap bernilai `NULL` dan berstatus `missing`;
sistem tidak mengubahnya menjadi nol. Laporan kualitas saat ini juga
menandai 2025 tidak lengkap untuk kelima partner karena akuisi hanya
menghasilkan 10 dari 30 HS4 yang diperlukan.

## Tahap 3: Analisis potensi ekspor

Skor potensi dihitung untuk unit produk-negara dengan indikator nilai ekspor
terakhir, CAGR, konsistensi pertumbuhan, dan kelengkapan data. Rumus, bobot,
normalisasi, penanganan outlier/basis kecil, dan keterbatasan ada di
[docs/potential-analysis.md](docs/potential-analysis.md).

Jalankan:

```powershell
py -3.11 -m src.analysis.potential
```

Output:

- `data/processed/export_potential_scores.csv`
- `data/processed/export_recommendations.csv`

## Tahap 4: Machine learning

K-Means mengelompokkan kombinasi produk-negara dengan empat fitur skor.
Preprocessing, pemilihan k, parameter, stabilitas seed, interpretasi, dan
keterbatasan ada di [docs/ml-clustering.md](docs/ml-clustering.md).

Jalankan:

```powershell
py -3.11 -m src.ml.clustering
```

Output:

- `data/processed/kmeans_evaluation.csv`
- `data/processed/kmeans_clusters.csv`
- `data/processed/kmeans_cluster_summary.csv`
- `data/processed/kmeans_metrics.csv`
