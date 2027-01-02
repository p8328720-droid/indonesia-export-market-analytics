# Indonesia Export Market Analytics

Project technical test untuk mengidentifikasi potensi pasar ekspor Indonesia.

## Tahap 1: Akuisisi

Sistem memakai UN Comtrade Public API, bukan fitur download file.

### Menjalankan

1. Salin `.env.example` menjadi `.env`, sesuaikan `DATABASE_URL`, dan isi
   `COMTRADE_API_KEY` dengan API key gratis UN Comtrade.
2. Jalankan PostgreSQL:
   `docker compose up -d postgres`
3. Install dependency:
   `py -3.11 -m pip install -r requirements.txt`
4. Opsional: cari ulang kandidat 30 HS4:
   `py -3.11 -m src.acquisition.run --discover-only`
5. Jalankan akuisisi untuk 30 HS4 yang sama dengan ETL:
   `py -3.11 -m src.acquisition.run`
6. Ulangi hanya permintaan yang tercatat gagal:
   `py -3.11 -m src.acquisition.run --retry-failed`

Catatan: endpoint `data/v1/get` memerlukan API key dan dibatasi 500 baris
per permintaan. Jika kuota habis atau permintaan gagal, kombinasi tersebut
dicatat sebagai gagal dan tidak boleh dipalsukan dengan data dummy.

Kode dipilih otomatis dari ekspor 2020-2024 yang tersedia di kelima partner.
Detail endpoint, parameter, aturan pemilihan, bias, retry, dan dedup ada di
[docs/acquisition.md](docs/acquisition.md).

Dataset mentah dan bukti log dapat diekspor dari database:

```powershell
py -3.11 -m src.acquisition.export_artifacts
```

Outputnya adalah `data/raw/trade_data_raw.csv` dan
`data/logs/acquisition_log.csv`. Keduanya dilacak oleh Git agar bukti
akuisisi dapat diperiksa.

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
menandai 2025 tidak lengkap untuk kelima partner karena akuisisi hanya
menghasilkan 10 dari 30 HS4 yang diperlukan. HS4 dibaca sebagai teks, termasuk

## Uji konsistensi dan chatbot

Hasil terbaru ada di `data/processed/consistency_scenario_summary.csv`.
Kenaikan satu nilai 100% menghasilkan overlap top-10 10/10 pada snapshot
saat ini. Penghapusan CAGR menghasilkan overlap 9/10; penghapusan kelengkapan
9/10; penghapusan nilai ekspor 4/10.

Evaluasi pertanyaan bebas chatbot ada di `data/processed/ai_validation.csv`.
Kolom `evaluation` berisi kategori benar/salah atau batasan, bukan
`manual_review` untuk kasus yang sudah dapat dikategorikan. HS4 dibaca sebagai teks, termasuk
kode berawalan nol seperti `0901`.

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

Snapshot terbaru menghasilkan 477 baris valid dan 1.323 baris missing dari
1.800 baris panel. Rekomendasi teratas adalah India - HS 2701 (72.31),
China - HS 2701 (67.33), India - HS 1511 (61.35), Japan - HS 2701 (58.72),
dan China - HS 1511 (58.48). Semua lima kombinasi berstatus `data lengkap`
pada snapshot ini, tetapi cakupan hanya 10 HS4 dan belum memenuhi target 30.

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

Pada snapshot terbaru, pemilihan silhouette menghasilkan k=2 dengan
silhouette 0.460151 dan inertia 128.901869. ARI antar seed 42, 7, dan 2027
masing-masing 1.000.

## Tahap 5: Dashboard dan fitur AI

Dashboard Streamlit dapat dijalankan:

```powershell
py -3.11 -m streamlit run app/dashboard.py
```

Dashboard menampilkan ringkasan valid/missing, tren per produk dan negara,
analisis potensi, cluster K-Means, rekomendasi beserta alasan, dan ringkasan
uji konsistensi.

Prototipe chatbot berbasis aturan dapat dijalankan:

```powershell
py -3.11 -m src.ai.chatbot
```

Jawaban chatbot dibangun hanya dari baris rekomendasi aktual dan diverifikasi
terhadap skor, nilai, partner, serta HS4. Karena bukan model generatif bebas,
risiko halusinasi teks berkurang, tetapi chatbot belum dapat menjawab pertanyaan
di luar fakta yang tersedia.

## Uji konsistensi

Jalankan tiga skenario:

```powershell
py -3.11 -m src.analysis.consistency
```

Outputnya adalah `data/processed/consistency_scenarios.csv` dan
`data/processed/consistency_scenario_summary.csv`. Ringkasan snapshot:

- Tahun terakhir India HS 2701 hilang: overlap top-10 tetap 10, tetapi tiga
  peringkat berubah.
- Nilai India HS 2701 naik 100%: overlap top-10 turun menjadi 9; South Korea
  HS 2701 keluar dan United States HS 1404 masuk.
- Indikator kelengkapan dihapus: overlap top-10 menjadi 9; China HS 1513
  keluar dan India HS 0304 masuk.

Kepercayaan hasil saat ini dinilai sedang-rendah karena cakupan hanya 10 dari
30 HS4 yang diwajibkan, meskipun lima rekomendasi teratas sebagian besar tetap
bertahan pada skenario sensitivitas. Hasil bukan prediksi permintaan masa
depan.
