-- ============================================================================
-- database/restora.sql — Skema Database MySQL untuk Aplikasi ReStora (6 Tabel)
-- Mengacu pada Dokumen SRS ReStora (docs/SRS_11241023.pdf)
-- Cara import manual:
--   1. Buka phpMyAdmin (http://localhost/phpmyadmin)
--   2. Klik menu "Import" -> pilih file database/restora.sql -> klik "Go / Import"
--   (Atau jalankan: python config/setup_db.py untuk membuat database otomatis)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS restora_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE restora_db;

-- ----------------------------------------------------------------------------
-- 1. Tabel users (Akun Pemilik Usaha & Karyawan — RF-01, NFR-03, NFR-04)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('pemilik', 'karyawan') NOT NULL DEFAULT 'karyawan',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ----------------------------------------------------------------------------
-- 2. Tabel barang (Data Barang & Stok — RF-03, RF-04)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS barang (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nama_barang VARCHAR(150) NOT NULL,
    kategori VARCHAR(50) NOT NULL DEFAULT 'Lainnya',
    harga_modal INT NOT NULL DEFAULT 0,
    harga_jual INT NOT NULL DEFAULT 0,
    stok INT NOT NULL DEFAULT 0,
    stok_minimum INT NOT NULL DEFAULT 5,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ----------------------------------------------------------------------------
-- 3. Tabel transaksi (Header Transaksi Penjualan — RF-05, RF-06, RF-10)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS transaksi (
    id INT AUTO_INCREMENT PRIMARY KEY,
    kode_transaksi VARCHAR(30) NOT NULL UNIQUE,
    user_id INT NULL,
    nama_kasir VARCHAR(100) NOT NULL,
    tanggal DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total_harga INT NOT NULL DEFAULT 0,
    uang_bayar INT NOT NULL DEFAULT 0,
    kembalian INT NOT NULL DEFAULT 0,
    CONSTRAINT fk_transaksi_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ----------------------------------------------------------------------------
-- 4. Tabel detail_transaksi (Rincian Item per Transaksi — RF-05, RF-06)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS detail_transaksi (
    id INT AUTO_INCREMENT PRIMARY KEY,
    transaksi_id INT NOT NULL,
    barang_id INT NULL,
    nama_barang VARCHAR(150) NOT NULL,
    kategori VARCHAR(50) NOT NULL DEFAULT 'Lainnya',
    harga_modal INT NOT NULL DEFAULT 0,
    harga_satuan INT NOT NULL,
    jumlah INT NOT NULL,
    subtotal INT NOT NULL,
    CONSTRAINT fk_detail_transaksi
        FOREIGN KEY (transaksi_id) REFERENCES transaksi(id) ON DELETE CASCADE,
    CONSTRAINT fk_detail_barang
        FOREIGN KEY (barang_id) REFERENCES barang(id) ON DELETE SET NULL
);

-- ----------------------------------------------------------------------------
-- 5. Tabel riwayat_harga (Penyesuaian Harga Jual — SRS 3.2.1 & RF-09)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS riwayat_harga (
    id INT AUTO_INCREMENT PRIMARY KEY,
    barang_id INT NOT NULL,
    harga_lama INT NOT NULL,
    harga_rekomendasi INT NOT NULL,
    harga_baru INT NOT NULL,
    alasan VARCHAR(255) DEFAULT '',
    user_id INT NULL,
    tanggal DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_riwayat_harga_barang
        FOREIGN KEY (barang_id) REFERENCES barang(id) ON DELETE CASCADE,
    CONSTRAINT fk_riwayat_harga_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ----------------------------------------------------------------------------
-- 6. Tabel pembayaran_sandbox (Transaksi Langganan ReStora Pro — Midtrans Sandbox)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pembayaran_sandbox (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id VARCHAR(64) NOT NULL UNIQUE,
    user_id INT NULL,
    paket_id VARCHAR(30) NOT NULL,
    nama_paket VARCHAR(100) NOT NULL,
    harga INT NOT NULL,
    durasi_hari INT NOT NULL DEFAULT 30,
    metode VARCHAR(40) NOT NULL,
    mode_gateway VARCHAR(40) NOT NULL DEFAULT 'sandbox_simulator',
    status VARCHAR(30) NOT NULL DEFAULT 'pending',
    snap_token VARCHAR(255) DEFAULT '',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_pembayaran_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- DATA AWAL (SEED DATA) — Akun Demo, Contoh Barang, dan Contoh Transaksi
-- Password untuk kedua akun demo adalah: 123456
-- ============================================================================

INSERT IGNORE INTO users (id, nama, username, email, password, role) VALUES
(1, 'Cindy Aulia Renita', 'cindy', 'cindy@restora.com', 'pbkdf2:sha256:1000000$noMichUbOH0WaQfW$049e0a4158fd94bca1074c3e016481836628446f0c14750450d728d635639617', 'pemilik'),
(2, 'Kasir Toko', 'kasir', 'kasir@restora.com', 'pbkdf2:sha256:1000000$noMichUbOH0WaQfW$049e0a4158fd94bca1074c3e016481836628446f0c14750450d728d635639617', 'karyawan');

INSERT IGNORE INTO barang (id, nama_barang, kategori, harga_modal, harga_jual, stok, stok_minimum) VALUES
(1, 'Kopi Arabika', 'Minuman', 18000, 23000, 12, 8),
(2, 'Teh Melati', 'Minuman', 7000, 9500, 4, 8),
(3, 'Roti Cokelat', 'Makanan', 5000, 7000, 22, 10),
(4, 'Keripik Pisang', 'Snack', 9000, 12000, 0, 5),
(5, 'Susu UHT', 'Minuman', 6000, 8500, 15, 6),
(6, 'Kopi Gula Aren', 'Minuman', 8000, 11000, 6, 8);

INSERT IGNORE INTO transaksi (id, kode_transaksi, user_id, nama_kasir, tanggal, total_harga, uang_bayar, kembalian) VALUES
(1, 'TRX-20261126-001', 2, 'Kasir Toko', NOW() - INTERVAL 4 DAY, 42500, 50000, 7500),
(2, 'TRX-20261127-001', 2, 'Kasir Toko', NOW() - INTERVAL 3 DAY, 58000, 60000, 2000),
(3, 'TRX-20261128-001', 1, 'Cindy Aulia Renita', NOW() - INTERVAL 2 DAY, 69000, 70000, 1000),
(4, 'TRX-20261129-001', 2, 'Kasir Toko', NOW() - INTERVAL 1 DAY, 55000, 100000, 45000),
(5, 'TRX-20261130-001', 2, 'Kasir Toko', NOW(), 36000, 50000, 14000);

INSERT IGNORE INTO detail_transaksi (id, transaksi_id, barang_id, nama_barang, kategori, harga_modal, harga_satuan, jumlah, subtotal) VALUES
(1, 1, 2, 'Teh Melati', 'Minuman', 7000, 9500, 3, 28500),
(2, 1, 3, 'Roti Cokelat', 'Makanan', 5000, 7000, 2, 14000),
(3, 2, 1, 'Kopi Arabika', 'Minuman', 18000, 23000, 2, 46000),
(4, 2, 4, 'Keripik Pisang', 'Snack', 9000, 12000, 1, 12000),
(5, 3, 1, 'Kopi Arabika', 'Minuman', 18000, 23000, 3, 69000),
(6, 4, 6, 'Kopi Gula Aren', 'Minuman', 8000, 11000, 5, 55000),
(7, 5, 2, 'Teh Melati', 'Minuman', 7000, 9500, 2, 19000),
(8, 5, 5, 'Susu UHT', 'Minuman', 6000, 8500, 2, 17000);
