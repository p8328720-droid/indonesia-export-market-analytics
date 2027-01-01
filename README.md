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
