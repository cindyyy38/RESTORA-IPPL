# ==============================================================================
# config/config.py — Pengaturan Aplikasi, Database & Midtrans Sandbox ReStora
# ==============================================================================
# Jika menggunakan XAMPP standar di Windows, pengaturan MySQL ini langsung cocok
# (user = 'root', password kosong '').
# Untuk deploy cloud gratis (Render/Railway) tanpa server MySQL eksternal,
# sistem mendukung fallback otomatis ke SQLite (DB_ENGINE=auto / sqlite).

import os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SECRET_KEY = os.environ.get("RESTORA_SECRET_KEY", "restora-kunci-rahasia-2026")

# Mode database: "mysql" | "sqlite" | "auto" (coba MySQL dulu, fallback ke SQLite jika offline/cloud)
DB_ENGINE = os.environ.get("DB_ENGINE", "auto").strip().lower()
SQLITE_PATH = os.environ.get(
    "SQLITE_PATH",
    os.path.join(ROOT_DIR, "database", "restora.sqlite"),
)

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "127.0.0.1"),
    "port": int(os.environ.get("DB_PORT", 3306)),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "restora_db"),
}

# Konfigurasi Payment Gateway Midtrans Sandbox (isi di environment variable / .env)
# Daftar gratis di https://dashboard.sandbox.midtrans.com untuk mendapatkan kunci Sandbox.
MIDTRANS_IS_PRODUCTION = os.environ.get("MIDTRANS_IS_PRODUCTION", "false").lower() == "true"
MIDTRANS_SERVER_KEY = os.environ.get("MIDTRANS_SERVER_KEY", "").strip()
MIDTRANS_CLIENT_KEY = os.environ.get("MIDTRANS_CLIENT_KEY", "").strip()
MIDTRANS_MERCHANT_ID = os.environ.get("MIDTRANS_MERCHANT_ID", "").strip()

KATEGORI_BARANG = [
    "Minuman",
    "Makanan",
    "Snack",
    "Sembako",
    "Lainnya",
]
