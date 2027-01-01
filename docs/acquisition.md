# Akuisisi UN Comtrade

## Endpoint dan parameter

Akuisisi menggunakan endpoint berautentikasi resmi:

`GET https://comtradeapi.un.org/data/v1/get/C/A/HS`

Parameter yang dipakai: `reporterCode=360`, `partnerCode`,
`period`, `flowCode=X/M`, `cmdCode` untuk HS4, dan `maxRecords=500`.
Endpoint ini dibuktikan dengan dokumentasi resmi UN Comtrade:
https://uncomtrade.org/en/api-docs (portal sekarang mengarahkan ke
https://comtrade.un.org/en/api-docs).

Daftarkan akun UN Comtrade, buat subscription/API key gratis, lalu isi
`COMTRADE_API_KEY` pada `.env`. Header `Ocp-Apim-Subscription-Key` dikirim
ke endpoint data/v1. Permintaan dibatasi 500 baris per permintaan.

## Pemilihan 30 HS4

Tahap discovery tetap tersedia melalui `--discover-only`, tetapi akuisisi
normal memakai daftar 30 HS4 yang disimpan sebagai `SELECTED_HS4` pada
`config/settings.py`. Daftar itu juga dipakai ETL, sehingga akuisisi dan ETL
selalu memiliki cakupan yang sama. Daftar dipilih dari komoditas dengan
ketersediaan lintas kelima partner pada periode seleksi dan nilai ekspor
agregat terbesar, lalu ditetapkan sebagai konfigurasi agar hasil antar-run
stabil dan dapat direproduksi.

Jika discovery mencapai 500 baris, proses discovery menghentikan pemilihan
dan mencatat kegagalan karena respons mungkin terpotong. API data/v1
memungkinkan akuisisi dengan API key dan tetap harus diawasi terhadap limit
kuota.

**Bias:** aturan ini mengutamakan komoditas yang tersedia di kelima negara
setidaknya sekali dan bernilai ekspor terbesar secara agregat. Komoditas
yang hanya populer pada satu negara dapat hilang. Tidak ada data dummy yang
dibuat; kombinasi yang memang kosong dicatat sebagai `empty`.

## Dedup dan agregasi

Unique key database adalah
`(reporter, partner, hs_code, year, trade_flow, source)`. Upsert
menimpa nilai lama dengan respons terbaru. Preview dipilih pada tingkat
agregat: hanya baris dengan `partner2Code=0`, `customsCode=C00`, dan
`motCode=0`. Filter ini mencegah rincian moda transportasi, partner kedua,
dan prosedur bea cukai terjumlah ganda.

## Kegagalan

Timeout dan error koneksi diulang dengan exponential backoff. HTTP 429
menghormati `Retry-After`; HTTP 5xx diulang. Kombinasi yang gagal dicatat
sebagai `failed`, sedangkan respons tanpa data dicatat `empty`. Sukses,
gagal, dan kosong dicatat ke tabel `acquisition_log`,
`data/logs/acquisition.log`, serta snapshot audit
`data/logs/acquisition_log.csv` yang dihasilkan oleh
`python -m src.acquisition.export_artifacts`.
