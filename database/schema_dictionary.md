# Kamus Data & Skema Database ReStora (MySQL / SQLite)

Dokumen ini mendeskripsikan struktur basis data relasional `restora_db` (6 tabel utama) yang digunakan pada sistem **ReStora** sesuai dokumen spesifikasi [SRS_11241023.pdf](../docs/SRS_11241023.pdf).

- **Pengembang:** Cindy Aulia Renita (`11241023`)
- **File Skema SQL:** `database/restora.sql`
- **Adapter Database:** `config/database.py` (mendukung MySQL sebagai mesin utama dan SQLite sebagai fallback otomatis untuk cloud/pengujian).

---

## 1. Daftar Entitas & Tabel

| No | Nama Tabel | Deskripsi | Kebutuhan SRS / Modul |
|---|---|---|---|
| 1 | `users` | Menyimpan akun pengguna (Pemilik Usaha & Karyawan) beserta hak akses peran. | RF-01, RF-12, NFR-03, NFR-04 |
| 2 | `barang` | Menyimpan katalog barang, kategori, harga modal, harga jual, stok, dan batas minimum stok. | RF-02, RF-03, RF-04 |
| 3 | `transaksi` | Menyimpan header transaksi penjualan kasir, total pembayaran, uang bayar, dan kembalian. | RF-05, RF-06, RF-10 |
| 4 | `detail_transaksi` | Menyimpan rincian item barang yang terjual pada setiap transaksi. | RF-05, RF-06, RF-07, RF-10 |
| 5 | `riwayat_harga` | Menyimpan catatan riwayat penyesuaian harga jual beserta harga rekomendasi AI. | RF-08, RF-09 |
| 6 | `pembayaran_sandbox` | Menyimpan tagihan & status transaksi pembayaran langganan ReStora Pro (Midtrans Sandbox). | Monetisasi & Payment Sandbox |

---

## 2. Relasi Antartabel (ERD)

- `users.id` (1) → (N) `transaksi.user_id` (`ON DELETE SET NULL`)
- `transaksi.id` (1) → (N) `detail_transaksi.transaksi_id` (`ON DELETE CASCADE`)
- `barang.id` (1) → (N) `detail_transaksi.barang_id` (`ON DELETE SET NULL`)
- `barang.id` (1) → (N) `riwayat_harga.barang_id` (`ON DELETE CASCADE`)
- `users.id` (1) → (N) `riwayat_harga.user_id` (`ON DELETE SET NULL`)
- `users.id` (1) → (N) `pembayaran_sandbox.user_id` (`ON DELETE SET NULL`)

---

## 3. Rincian Kolom Tabel

### A. Tabel `users`
- `id` (`INT`, Primary Key, `AUTO_INCREMENT`): ID unik pengguna.
- `nama` (`VARCHAR(100)`, `NOT NULL`): Nama lengkap pengguna.
- `username` (`VARCHAR(50)`, `NOT NULL`, `UNIQUE`): Username untuk login.
- `email` (`VARCHAR(100)`, `NOT NULL`, `UNIQUE`): Alamat email akun.
- `password` (`VARCHAR(255)`, `NOT NULL`): Kata sandi terenkripsi (`pbkdf2:sha256`).
- `role` (`ENUM('pemilik', 'karyawan')`, `DEFAULT 'karyawan'`): Hak akses pengguna.
- `created_at` (`TIMESTAMP`, `DEFAULT CURRENT_TIMESTAMP`): Waktu akun dibuat.

### B. Tabel `barang`
- `id` (`INT`, Primary Key, `AUTO_INCREMENT`): ID unik barang.
- `nama_barang` (`VARCHAR(150)`, `NOT NULL`): Nama barang.
- `kategori` (`VARCHAR(50)`, `DEFAULT 'Lainnya'`): Kategori barang (`Minuman`, `Makanan`, `Snack`, `Sembako`, `Lainnya`).
- `harga_modal` (`INT`, `DEFAULT 0`): Harga beli/modal per unit (Rp).
- `harga_jual` (`INT`, `DEFAULT 0`): Harga jual aktif per unit (Rp).
- `stok` (`INT`, `DEFAULT 0`): Jumlah stok fisik barang saat ini.
- `stok_minimum` (`INT`, `DEFAULT 5`): Ambang batas peringatan stok menipis.
- `updated_at` (`TIMESTAMP`): Waktu pembaruan terakhir.

### C. Tabel `transaksi`
- `id` (`INT`, Primary Key, `AUTO_INCREMENT`): ID transaksi.
- `kode_transaksi` (`VARCHAR(30)`, `NOT NULL`, `UNIQUE`): Kode unik transaksi (`TRX-YYYYMMDD-HHMMSS-XXXX`).
- `user_id` (`INT`, Foreign Key → `users.id`): ID kasir/pemilik yang mencatat transaksi.
- `nama_kasir` (`VARCHAR(100)`, `NOT NULL`): Nama kasir saat transaksi terjadi.
- `tanggal` (`DATETIME`, `DEFAULT CURRENT_TIMESTAMP`): Waktu transaksi disimpan.
- `total_harga` (`INT`, `DEFAULT 0`): Total belanja (Rp).
- `uang_bayar` (`INT`, `DEFAULT 0`): Nominal uang pembayaran (Rp).
- `kembalian` (`INT`, `DEFAULT 0`): Nominal uang kembalian (Rp).

### D. Tabel `detail_transaksi`
- `id` (`INT`, Primary Key, `AUTO_INCREMENT`): ID baris detail transaksi.
- `transaksi_id` (`INT`, Foreign Key → `transaksi.id`): Relasi ke tabel `transaksi`.
- `barang_id` (`INT`, Foreign Key → `barang.id`): Relasi ke tabel `barang`.
- `nama_barang` (`VARCHAR(150)`, `NOT NULL`): Salinan nama barang saat terjual.
- `kategori` (`VARCHAR(50)`, `DEFAULT 'Lainnya'`): Salinan kategori barang.
- `harga_modal` (`INT`, `DEFAULT 0`): Harga modal saat transaksi (untuk perhitungan laba kotor).
- `harga_satuan` (`INT`, `NOT NULL`): Harga jual satuan saat transaksi.
- `jumlah` (`INT`, `NOT NULL`): Jumlah unit terjual.
- `subtotal` (`INT`, `NOT NULL`): Hasil perkalian `harga_satuan × jumlah`.

### E. Tabel `riwayat_harga`
- `id` (`INT`, Primary Key, `AUTO_INCREMENT`): ID log perubahan harga.
- `barang_id` (`INT`, Foreign Key → `barang.id`): Barang yang diubah harganya.
- `harga_lama` (`INT`, `NOT NULL`): Harga jual sebelum diubah.
- `harga_rekomendasi` (`INT`, `NOT NULL`): Harga saran AI saat penyesuaian dilakukan.
- `harga_baru` (`INT`, `NOT NULL`): Harga jual baru yang disimpan Pemilik Usaha.
- `alasan` (`VARCHAR(255)`, `DEFAULT ''`): Catatan alasan penyesuaian harga.
- `user_id` (`INT`, Foreign Key → `users.id`): Pemilik Usaha yang menyimpan perubahan.
- `tanggal` (`DATETIME`, `DEFAULT CURRENT_TIMESTAMP`): Waktu perubahan harga.

### F. Tabel `pembayaran_sandbox`
- `id` (`INT`, Primary Key, `AUTO_INCREMENT`): ID transaksi pembayaran langganan.
- `order_id` (`VARCHAR(64)`, `NOT NULL`, `UNIQUE`): Kode order unik (`RESTORA-SB-YYYYMMDDHHMMSS-XXXX`).
- `user_id` (`INT`, Foreign Key → `users.id`): Pemilik Usaha yang membuat tagihan langganan.
- `paket_id` (`VARCHAR(30)`, `NOT NULL`): ID paket (`bulanan` atau `tahunan`).
- `nama_paket` (`VARCHAR(100)`, `NOT NULL`): Nama paket (`ReStora Pro Bulanan` / `ReStora Pro Tahunan`).
- `harga` (`INT`, `NOT NULL`): Nominal tagihan (Rp49.000 atau Rp490.000).
- `durasi_hari` (`INT`, `DEFAULT 30`): Masa aktif paket (`30` atau `365` hari).
- `metode` (`VARCHAR(40)`, `NOT NULL`): Kanal pembayaran (`QRIS`, `VA BCA`, `VA Mandiri`, `GoPay`).
- `mode_gateway` (`VARCHAR(40)`, `DEFAULT 'sandbox_simulator'`): Mode gateway aktif (`midtrans_snap_sandbox` atau `sandbox_simulator`).
- `status` (`VARCHAR(30)`, `DEFAULT 'pending'`): Status transaksi (`pending`, `settlement`, `deny`, `expire`, `cancel`).
- `snap_token` (`VARCHAR(255)`, `DEFAULT ''`): Token Snap Midtrans Sandbox (terisi jika memakai kunci Midtrans live sandbox).
- `created_at` (`DATETIME`, `DEFAULT CURRENT_TIMESTAMP`): Waktu tagihan dibuat.
- `updated_at` (`DATETIME`, `DEFAULT CURRENT_TIMESTAMP`): Waktu status pembayaran terakhir diperbarui.
