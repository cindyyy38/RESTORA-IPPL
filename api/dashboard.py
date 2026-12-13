# ==============================================================================
# api/dashboard.py — RF-02 (Ringkasan Dashboard)
# ==============================================================================

from flask import Blueprint, jsonify
from config.database import query_all, query_one
from api.helpers import format_tgl, login_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/api/dashboard")
@login_required
def api_dashboard():
    rb = query_one("""
        SELECT
            COUNT(*) AS total_produk,
            COALESCE(SUM(stok), 0) AS total_stok,
            COALESCE(SUM(CASE WHEN stok <= 0 THEN 1 ELSE 0 END), 0) AS jumlah_habis,
            COALESCE(SUM(CASE WHEN stok > 0 AND stok <= stok_minimum THEN 1 ELSE 0 END), 0) AS jumlah_menipis
        FROM barang
    """) or {}

    rt = query_one("""
        SELECT
            COUNT(*) AS total_transaksi,
            COALESCE(SUM(total_harga), 0) AS total_pendapatan,
            COALESCE(SUM(CASE WHEN DATE(tanggal) = CURDATE() THEN 1 ELSE 0 END), 0) AS transaksi_hari_ini
        FROM transaksi
    """) or {}

    kritis = query_all("""
        SELECT id, nama_barang, kategori, stok, stok_minimum
        FROM barang
        WHERE stok <= stok_minimum
        ORDER BY stok ASC, nama_barang ASC
        LIMIT 6
    """)

    terbaru = query_all("""
        SELECT t.id, t.kode_transaksi, t.tanggal, t.nama_kasir, t.total_harga
        FROM transaksi t
        ORDER BY t.tanggal DESC, t.id DESC
        LIMIT 5
    """)
    for t in terbaru:
        t["tanggal_teks"] = format_tgl(t["tanggal"])
        t["total_harga"] = int(t["total_harga"] or 0)
        del t["tanggal"]

    return jsonify({
        "ok": True,
        "ringkasan_barang": {k: int(v or 0) for k, v in rb.items()},
        "ringkasan_trx": {k: int(v or 0) for k, v in rt.items()},
        "barang_kritis": kritis,
        "transaksi_terbaru": terbaru,
    })
