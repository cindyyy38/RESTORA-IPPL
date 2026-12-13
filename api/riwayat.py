# ==============================================================================
# api/riwayat.py — RF-06 (Melihat Riwayat & Detail Transaksi)
# ==============================================================================

from flask import Blueprint, jsonify
from config.database import query_all, query_one
from api.helpers import format_tgl, format_tgl_iso, login_required

riwayat_bp = Blueprint("riwayat", __name__)


@riwayat_bp.route("/api/riwayat")
@login_required
def api_riwayat():
    rows = query_all("""
        SELECT
            t.id, t.kode_transaksi, t.tanggal, t.nama_kasir,
            t.total_harga, t.uang_bayar, t.kembalian,
            COALESCE(SUM(dt.jumlah), 0) AS total_item,
            GROUP_CONCAT(dt.nama_barang SEPARATOR ', ') AS daftar_nama_barang
        FROM transaksi t
        LEFT JOIN detail_transaksi dt ON dt.transaksi_id = t.id
        GROUP BY t.id
        ORDER BY t.tanggal DESC, t.id DESC
    """)
    for r in rows:
        r["tanggal_teks"] = format_tgl(r["tanggal"])
        r["tanggal_iso"] = format_tgl_iso(r["tanggal"])
        r["total_harga"] = int(r["total_harga"] or 0)
        r["uang_bayar"] = int(r["uang_bayar"] or 0)
        r["kembalian"] = int(r["kembalian"] or 0)
        r["total_item"] = int(r["total_item"] or 0)
        del r["tanggal"]
    return jsonify({"ok": True, "data": rows})


@riwayat_bp.route("/api/riwayat/<int:transaksi_id>")
@login_required
def api_detail_riwayat(transaksi_id):
    trx = query_one("SELECT * FROM transaksi WHERE id = %s", (transaksi_id,))
    if not trx:
        return jsonify({"ok": False, "pesan": "Transaksi tidak ditemukan."}), 404

    items = query_all(
        "SELECT * FROM detail_transaksi WHERE transaksi_id = %s ORDER BY id ASC",
        (transaksi_id,),
    )
    for it in items:
        it["harga_satuan"] = int(it["harga_satuan"] or 0)
        it["jumlah"] = int(it["jumlah"] or 0)
        it["subtotal"] = int(it["subtotal"] or 0)

    trx["tanggal_teks"] = format_tgl(trx["tanggal"])
    trx["total_harga"] = int(trx["total_harga"] or 0)
    trx["uang_bayar"] = int(trx["uang_bayar"] or 0)
    trx["kembalian"] = int(trx["kembalian"] or 0)
    del trx["tanggal"]
    trx["items"] = items

    return jsonify({"ok": True, "data": trx})
