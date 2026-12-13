# ==============================================================================
# config/setup_db.py — Membuat Database MySQL ReStora Otomatis
# ==============================================================================
# Cara pakai:
#   1. Nyalakan MySQL di XAMPP Control Panel
#   2. Jalankan: python config/setup_db.py

import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from config.database import init_database

if __name__ == "__main__":
    print("Menyiapkan database ReStora...")
    try:
        engine = init_database()
        print(f"BERHASIL! Database aktif ({engine.upper()}), seluruh 6 tabel, dan data awal siap.")
        print("Akun login (kata sandi: 123456):")
        print("  - Pemilik Usaha : cindy (cindy@restora.com)")
        print("  - Karyawan      : kasir (kasir@restora.com)")
    except Exception as e:
        print("GAGAL menyiapkan database! Pastikan MySQL di XAMPP menyala (atau gunakan DB_ENGINE=sqlite).")
        print("Detail error:", e)
