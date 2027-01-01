# Akuisisi UN Comtrade

## Endpoint dan parameter

Akuisisi menggunakan endpoint publik resmi:

`GET https://comtradeapi.un.org/public/v1/preview/C/A/HS`

Parameter yang dipakai: `reporterCode=360`, `partnerCode`,
`period`, `flowCode=X/M`, `cmdCode` untuk HS4, dan `maxRecords=500`.
Endpoint ini dibuktikan dengan dokumentasi resmi UN Comtrade:
https://uncomtrade.org/en/api-docs (portal sekarang mengarahkan ke
https://comtrade.un.org/en/api-docs).

Public preview tidak memerlukan API key. Jika `COMTRADE_API_KEY` diisi,
header `Ocp-Apim-Subscription-Key` dikirim. Preview tetap dibatasi 500
baris per permintaan.

## Pemilihan 30 HS4

Tahap discovery mengambil ekspor Indonesia ke masing-masing lima partner
pada 2020-2024. Respons H6 agregat hanya dipakai jika kode komoditas terdiri
dari enam digit, sehingga baris level HS4 tidak dijumlahkan bersama baris H6.
HS4 dipilih jika tersedia untuk kelima partner setidaknya sekali pada rentang
periode tersebut, lalu diperingkat berdasarkan jumlah `primaryValue` agregat
2020-2024. Tiga puluh terbesar dipilih.

Jika respons public preview mencapai 500 baris, proses discovery menghentikan
pemilihan dan mencatat kegagalan karena respons mungkin terpotong. Public
preview tidak menyediakan pagination untuk permintaan ini. Untuk
menghilangkan keterbatasan tersebut diperlukan API berlangganan atau
mekanisme lain yang resmi dan tidak memakai fitur download file.

**Bias:** aturan ini mengutamakan komoditas yang tersedia di kelima negara
setidaknya sekali dan bernilai ekspor terbesar secara agregat. Komoditas
yang hanya populer pada satu negara atau tidak muncul dalam sampel preview yang tidak
terpotong dapat hilang. Jika API tidak cukup untuk menemukan 30 kode yang
memenuhi syarat, sistem berhenti dan melaporkan jumlah kode yang tersedia;
tidak ada data dummy yang dibuat.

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
gagal, dan kosong dicatat ke tabel `acquisition_log` dan
`data/logs/acquisition.log`.
