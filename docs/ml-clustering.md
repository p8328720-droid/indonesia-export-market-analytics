# K-Means clustering

## Masalah

K-Means digunakan untuk mengelompokkan kombinasi produk-negara yang memiliki
profil indikator serupa. Tujuannya adalah membantu pimpinan melihat segmen
bernilai tinggi, tumbuh konsisten, atau berkualitas data rendah, bukan
memprediksi nilai ekspor.

## Preprocessing

Empat fitur dipakai:

- nilai ekspor terakhir yang sudah dibatasi outlier/basis kecil;
- CAGR yang sudah dibatasi outlier;
- konsistensi pertumbuhan;
- kelengkapan data.

Nilai tak terhingga diganti NaN dan NaN diisi median fitur. Semua fitur
kemudian distandardkan dengan `StandardScaler`.

## Pemilihan k

Dilakukan evaluasi k=2 sampai k=6. Silhouette tertinggi dipakai sebagai
pemilihan utama, sementara inertia ditampilkan sebagai elbow diagnostic.
Pada snapshot terbaru, k=2 memiliki silhouette tertinggi (0.460151).

Parameter final:

- `n_clusters=2`;
- `n_init=20`;
- `random_state=42` untuk model final;
- seed tambahan `7` dan `2027` untuk stabilitas.

## Evaluasi dan stabilitas

Model dievaluasi dengan inertia, silhouette score, dan Adjusted Rand Index
(ARI) antar seed. Pada snapshot terbaru, inertia = 128.901869, silhouette = 0.460151,
dan ARI = 1.000 untuk ketiga seed, sehingga
label antar seed konsisten.

## Interpretasi

K-Means membagi snapshot menjadi dua segmen. Cluster mayoritas berisi
profil yang relatif lebih kuat berdasarkan fitur skor, sedangkan cluster
kedua berisi kombinasi dengan profil yang lebih lemah. Label cluster bukan
rekomendasi keputusan dan tidak memiliki arti sebab-akibat.

## Keterbatasan

- Dataset hanya 10 HS4 dan bukan 30 HS4 yang diwajibkan.
- K-Means sensitif terhadap skala, outlier, dan pemilihan fitur.
- Hasil cluster tidak menyatakan permintaan masa depan atau kualitas
  kebijakan.
- Cluster dapat berubah saat akuisi dilengkapi atau bobot skor diubah.
- ARI tinggi belum membuktikan bahwa cluster memiliki makna bisnis yang
  stabil jika jumlah observasi bertambah.
