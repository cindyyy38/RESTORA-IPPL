# ==============================================================================
# config/database.py — Koneksi & Query Database ReStora (MySQL + SQLite Fallback)
# ==============================================================================
# Cara kerja 2 mode database (diatur lewat variabel lingkungan DB_ENGINE):
#   - DB_ENGINE=auto   (default): Cek MySQL XAMPP dulu. Jika MySQL aktif, pakai
#                                 MySQL; jika tidak aktif (mis. di cloud gratis),
#                                 otomatis pakai SQLite (database/restora.sqlite).
#   - DB_ENGINE=mysql  : Paksa memakai MySQL Server (XAMPP lokal / MySQL cloud).
#   - DB_ENGINE=sqlite : Paksa memakai SQLite (dipakai saat automated testing).
#
# Catatan: Query SQL di seluruh folder api/ ditulis dalam gaya MySQL (%s, NOW()).
# Saat mode SQLite aktif, fungsi _terjemahkan_sql_ke_sqlite() otomatis mengubah
# sintaksnya agar seluruh kode API tetap berjalan tanpa perlu menulis ulang query.

import os
import re
import sqlite3
from werkzeug.security import generate_password_hash
from config import config as app_config

try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
except ImportError:
    mysql = None
    MySQLError = Exception

_active_engine = None


def _terjemahkan_sql_ke_sqlite(sql):
    """Menyesuaikan sintaks SQL MySQL tertentu agar berjalan mulus di SQLite."""
    q = sql.replace("%s", "?")
    q = re.sub(r"\bFOR\s+UPDATE\b", "", q, flags=re.IGNORECASE)
    q = re.sub(
        r"NOW\(\)\s*-\s*INTERVAL\s+(\d+)\s+DAY",
        r"datetime('now', 'localtime', '-\1 days')",
        q,
        flags=re.IGNORECASE,
    )
    q = re.sub(r"\bNOW\(\)", "datetime('now', 'localtime')", q, flags=re.IGNORECASE)
    q = re.sub(r"\bCURDATE\(\)", "date('now', 'localtime')", q, flags=re.IGNORECASE)
    q = re.sub(
        r"GROUP_CONCAT\(([^)]+?)\s+SEPARATOR\s+'([^']*)'\)",
        r"GROUP_CONCAT(\1, '\2')",
        q,
        flags=re.IGNORECASE,
    )
    return q


class _SQLiteCursorWrapper:
    """Wrapper cursor SQLite agar kompatibel dengan API cursor(dictionary=True) MySQL."""

    def __init__(self, raw_cursor, dictionary=False):
        self._cursor = raw_cursor
        self._dictionary = dictionary

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    def execute(self, sql, params=None):
        sql_sqlite = _terjemahkan_sql_ke_sqlite(sql)
        return self._cursor.execute(sql_sqlite, params or ())

    def executemany(self, sql, seq_params):
        sql_sqlite = _terjemahkan_sql_ke_sqlite(sql)
        return self._cursor.executemany(sql_sqlite, seq_params)

    def fetchone(self):
        row = self._cursor.fetchone()
        if row is None:
            return None
        return dict(row) if self._dictionary else tuple(row)

    def fetchall(self):
        rows = self._cursor.fetchall()
        if self._dictionary:
            return [dict(r) for r in rows]
        return [tuple(r) for r in rows]

    def close(self):
        self._cursor.close()


class _SQLiteConnectionWrapper:
    """Wrapper koneksi SQLite agar kompatibel dengan mysql.connector.connect()."""

    def __init__(self, sqlite_path):
        os.makedirs(os.path.dirname(os.path.abspath(sqlite_path)), exist_ok=True)
        self._conn = sqlite3.connect(sqlite_path, timeout=15)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")

    def cursor(self, dictionary=False):
        return _SQLiteCursorWrapper(self._conn.cursor(), dictionary=dictionary)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


def reset_engine_cache():
    """Mereset cache engine database (berguna saat pengujian atau pergantian env)."""
    global _active_engine
    _active_engine = None


def get_active_engine():
    """Menentukan engine database aktif ('mysql' atau 'sqlite')."""
    global _active_engine
    if _active_engine is not None:
        return _active_engine

    mode = os.environ.get("DB_ENGINE", app_config.DB_ENGINE).strip().lower()
    if mode == "sqlite":
        _active_engine = "sqlite"
        return _active_engine
    if mode == "mysql":
        _active_engine = "mysql"
        return _active_engine

    # Mode 'auto': gunakan MySQL jika tersedia, selain itu gunakan SQLite
    if mysql is not None:
        try:
            conn = mysql.connector.connect(
                host=app_config.DB_CONFIG["host"],
                port=app_config.DB_CONFIG["port"],
                user=app_config.DB_CONFIG["user"],
                password=app_config.DB_CONFIG["password"],
                connection_timeout=2,
            )
            conn.close()
            _active_engine = "mysql"
            return _active_engine
        except Exception:
            pass

    _active_engine = "sqlite"
    return _active_engine


def _get_sqlite_path():
    return os.environ.get("SQLITE_PATH", app_config.SQLITE_PATH)


def get_connection():
    """Membuka koneksi baru ke database aktif (MySQL atau SQLite)."""
    engine = get_active_engine()
    if engine == "sqlite":
        return _SQLiteConnectionWrapper(_get_sqlite_path())
    return mysql.connector.connect(
        host=app_config.DB_CONFIG["host"],
        port=app_config.DB_CONFIG["port"],
        user=app_config.DB_CONFIG["user"],
        password=app_config.DB_CONFIG["password"],
        database=app_config.DB_CONFIG["database"],
    )


def query_all(sql, params=None):
    """Menjalankan SELECT dan mengembalikan semua baris (list of dict)."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params or ())
        hasil = cursor.fetchall()
        cursor.close()
        return hasil
    finally:
        conn.close()


def query_one(sql, params=None):
    """Menjalankan SELECT dan mengembalikan satu baris (dict / None)."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params or ())
        hasil = cursor.fetchone()
        cursor.close()
        return hasil
    finally:
        conn.close()


def execute_query(sql, params=None):
    """Menjalankan INSERT, UPDATE, atau DELETE lalu menyimpan (commit)."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params or ())
        conn.commit()
        last_id = cursor.lastrowid
        cursor.close()
        return last_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _seed_data_awal(cursor, engine):
    """Mengisi data awal contoh jika tabel masih kosong."""
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        pw_hash = generate_password_hash("123456", method="pbkdf2:sha256")
        cursor.executemany(
            "INSERT INTO users (nama, username, email, password, role) VALUES (%s, %s, %s, %s, %s)",
            [
                ("Cindy Aulia Renita", "cindy", "cindy@restora.com", pw_hash, "pemilik"),
                ("Kasir Toko", "kasir", "kasir@restora.com", pw_hash, "karyawan"),
            ],
        )

    cursor.execute("SELECT COUNT(*) FROM barang")
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            """
            INSERT INTO barang (nama_barang, kategori, harga_modal, harga_jual, stok, stok_minimum)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            [
                ("Kopi Arabika", "Minuman", 18000, 23000, 12, 8),
                ("Teh Melati", "Minuman", 7000, 9500, 4, 8),
                ("Roti Cokelat", "Makanan", 5000, 7000, 22, 10),
                ("Keripik Pisang", "Snack", 9000, 12000, 0, 5),
                ("Susu UHT", "Minuman", 6000, 8500, 15, 6),
                ("Kopi Gula Aren", "Minuman", 8000, 11000, 6, 8),
            ],
        )

    cursor.execute("SELECT COUNT(*) FROM transaksi")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
            INSERT INTO transaksi (kode_transaksi, user_id, nama_kasir, tanggal, total_harga, uang_bayar, kembalian) VALUES
            ('TRX-20261126-001', 2, 'Kasir Toko', NOW() - INTERVAL 4 DAY, 42500, 50000, 7500),
            ('TRX-20261127-001', 2, 'Kasir Toko', NOW() - INTERVAL 3 DAY, 58000, 60000, 2000),
            ('TRX-20261128-001', 1, 'Cindy Aulia Renita', NOW() - INTERVAL 2 DAY, 69000, 70000, 1000),
            ('TRX-20261129-001', 2, 'Kasir Toko', NOW() - INTERVAL 1 DAY, 55000, 100000, 45000),
            ('TRX-20261130-001', 2, 'Kasir Toko', NOW(), 36000, 50000, 14000)
        """)
        cursor.execute("""
            INSERT INTO detail_transaksi (transaksi_id, barang_id, nama_barang, kategori, harga_modal, harga_satuan, jumlah, subtotal) VALUES
            (1, 2, 'Teh Melati', 'Minuman', 7000, 9500, 3, 28500),
            (1, 3, 'Roti Cokelat', 'Makanan', 5000, 7000, 2, 14000),
            (2, 1, 'Kopi Arabika', 'Minuman', 18000, 23000, 2, 46000),
            (2, 4, 'Keripik Pisang', 'Snack', 9000, 12000, 1, 12000),
            (3, 1, 'Kopi Arabika', 'Minuman', 18000, 23000, 3, 69000),
            (4, 6, 'Kopi Gula Aren', 'Minuman', 8000, 11000, 5, 55000),
            (5, 2, 'Teh Melati', 'Minuman', 7000, 9500, 2, 19000),
            (5, 5, 'Susu UHT', 'Minuman', 6000, 8500, 2, 17000)
        """)


def _init_sqlite():
    """Membuat skema 6 tabel utama ReStora pada SQLite + data awal."""
    conn = _SQLiteConnectionWrapper(_get_sqlite_path())
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'karyawan' CHECK (role IN ('pemilik', 'karyawan')),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS barang (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama_barang TEXT NOT NULL,
            kategori TEXT NOT NULL DEFAULT 'Lainnya',
            harga_modal INTEGER NOT NULL DEFAULT 0,
            harga_jual INTEGER NOT NULL DEFAULT 0,
            stok INTEGER NOT NULL DEFAULT 0,
            stok_minimum INTEGER NOT NULL DEFAULT 5,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transaksi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_transaksi TEXT NOT NULL UNIQUE,
            user_id INTEGER NULL,
            nama_kasir TEXT NOT NULL,
            tanggal DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            total_harga INTEGER NOT NULL DEFAULT 0,
            uang_bayar INTEGER NOT NULL DEFAULT 0,
            kembalian INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detail_transaksi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaksi_id INTEGER NOT NULL,
            barang_id INTEGER NULL,
            nama_barang TEXT NOT NULL,
            kategori TEXT NOT NULL DEFAULT 'Lainnya',
            harga_modal INTEGER NOT NULL DEFAULT 0,
            harga_satuan INTEGER NOT NULL,
            jumlah INTEGER NOT NULL,
            subtotal INTEGER NOT NULL,
            FOREIGN KEY (transaksi_id) REFERENCES transaksi(id) ON DELETE CASCADE,
            FOREIGN KEY (barang_id) REFERENCES barang(id) ON DELETE SET NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS riwayat_harga (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            barang_id INTEGER NOT NULL,
            harga_lama INTEGER NOT NULL,
            harga_rekomendasi INTEGER NOT NULL,
            harga_baru INTEGER NOT NULL,
            alasan TEXT DEFAULT '',
            user_id INTEGER NULL,
            tanggal DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (barang_id) REFERENCES barang(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pembayaran_sandbox (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL UNIQUE,
            user_id INTEGER NULL,
            paket_id TEXT NOT NULL,
            nama_paket TEXT NOT NULL,
            harga INTEGER NOT NULL,
            durasi_hari INTEGER NOT NULL DEFAULT 30,
            metode TEXT NOT NULL,
            mode_gateway TEXT NOT NULL DEFAULT 'sandbox_simulator',
            status TEXT NOT NULL DEFAULT 'pending',
            snap_token TEXT DEFAULT '',
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        )
    """)

    _seed_data_awal(cursor, "sqlite")
    conn.commit()
    cursor.close()
    conn.close()


def _init_mysql():
    """Membuat database 'restora_db', 6 tabel utama, dan data awal otomatis pada MySQL."""
    conn = mysql.connector.connect(
        host=app_config.DB_CONFIG["host"],
        port=app_config.DB_CONFIG["port"],
        user=app_config.DB_CONFIG["user"],
        password=app_config.DB_CONFIG["password"],
    )
    cursor = conn.cursor()

    db_name = app_config.DB_CONFIG["database"]
    cursor.execute(
        f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    cursor.execute(f"USE `{db_name}`")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nama VARCHAR(100) NOT NULL,
            username VARCHAR(50) NOT NULL UNIQUE,
            email VARCHAR(100) NOT NULL UNIQUE,
            password VARCHAR(255) NOT NULL,
            role ENUM('pemilik', 'karyawan') NOT NULL DEFAULT 'karyawan',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS barang (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nama_barang VARCHAR(150) NOT NULL,
            kategori VARCHAR(50) NOT NULL DEFAULT 'Lainnya',
            harga_modal INT NOT NULL DEFAULT 0,
            harga_jual INT NOT NULL DEFAULT 0,
            stok INT NOT NULL DEFAULT 0,
            stok_minimum INT NOT NULL DEFAULT 5,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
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
        )
    """)

    cursor.execute("""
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
        )
    """)

    cursor.execute("""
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
        )
    """)

    cursor.execute("""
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
        )
    """)

    _seed_data_awal(cursor, "mysql")
    conn.commit()
    cursor.close()
    conn.close()


def init_database():
    """Inisialisasi skema database sesuai engine aktif (MySQL atau SQLite)."""
    engine = get_active_engine()
    if engine == "sqlite":
        _init_sqlite()
    else:
        _init_mysql()
    return engine


def cek_koneksi_mysql():
    """Mengecek apakah server MySQL aktif."""
    if mysql is None:
        return False, "mysql-connector-python tidak terpasang."
    try:
        conn = mysql.connector.connect(
            host=app_config.DB_CONFIG["host"],
            port=app_config.DB_CONFIG["port"],
            user=app_config.DB_CONFIG["user"],
            password=app_config.DB_CONFIG["password"],
            database=app_config.DB_CONFIG["database"],
        )
        conn.close()
        return True, ""
    except MySQLError as e:
        return False, str(e)
