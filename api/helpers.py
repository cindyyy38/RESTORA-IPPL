# ==============================================================================
# api/helpers.py — Fungsi Bantu Format Tanggal & Hak Akses (NFR-03 & NFR-04)
# ==============================================================================

from datetime import datetime
from functools import wraps
from flask import jsonify, session
from config.database import query_all


def format_tgl(dt):
    """Ubah datetime MySQL/SQLite ke teks '30 Nov 2026, 09:15'."""
    if not dt:
        return "-"
    if isinstance(dt, str):
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(dt[:19], fmt)
                break
            except ValueError:
                continue
        else:
            return dt
    bulan = [
        "", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
        "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
    ]
    return f"{dt.day:02d} {bulan[dt.month]} {dt.year}, {dt.hour:02d}:{dt.minute:02d}"


def format_tgl_iso(dt):
    """Ubah datetime MySQL ke 'YYYY-MM-DD' untuk filter laporan."""
    if not dt:
        return ""
    if isinstance(dt, str):
        return dt[:10]
    return dt.strftime("%Y-%m-%d")


def login_required(fungsi):
    """Memastikan pengguna sudah login sebelum memanggil API."""
    @wraps(fungsi)
    def cek(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"ok": False, "pesan": "Silakan login terlebih dahulu."}), 401
        return fungsi(*args, **kwargs)
    return cek


def pemilik_required(fungsi):
    """Memastikan hanya Pemilik Usaha yang bisa mengakses fitur khusus."""
    @wraps(fungsi)
    def cek(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"ok": False, "pesan": "Silakan login terlebih dahulu."}), 401
        if session.get("role") != "pemilik":
            return jsonify({"ok": False, "pesan": "Khusus Pemilik Usaha."}), 403
        return fungsi(*args, **kwargs)
    return cek


def ambil_penjualan_7_hari():
    """Mengambil jumlah unit terjual per barang dalam 7 hari terakhir."""
    rows = query_all("""
        SELECT dt.barang_id, COALESCE(SUM(dt.jumlah), 0) AS total_terjual
        FROM detail_transaksi dt
        JOIN transaksi t ON t.id = dt.transaksi_id
        WHERE dt.barang_id IS NOT NULL
          AND t.tanggal >= NOW() - INTERVAL 7 DAY
        GROUP BY dt.barang_id
    """)
    return {row["barang_id"]: int(row["total_terjual"]) for row in rows}
