# ==============================================================================
# api/laporan.py — RF-10 & RF-11 (Laporan Penjualan & Ekspor CSV)
# ==============================================================================

import csv
import io
from datetime import datetime
from flask import Blueprint, Response, jsonify, request
from config.database import query_all
from api.helpers import format_tgl, pemilik_required

laporan_bp = Blueprint("laporan", __name__)


def _ambil_laporan(dari, sampai, kategori, q):
    sql = """
        SELECT
            t.id AS transaksi_id,
            t.kode_transaksi,
            t.tanggal,
            t.nama_kasir,
            dt.nama_barang,
            dt.kategori,
            dt.harga_modal,
            dt.harga_satuan,
            dt.jumlah,
            dt.subtotal,
            (dt.subtotal - (dt.harga_modal * dt.jumlah)) AS laba_kotor
        FROM detail_transaksi dt
        JOIN transaksi t ON t.id = dt.transaksi_id
        WHERE 1=1
    """
    params = []
    if dari:
        sql += " AND DATE(t.tanggal) >= %s"
        params.append(dari)
    if sampai:
        sql += " AND DATE(t.tanggal) <= %s"
        params.append(sampai)
    if kategori and kategori != "semua":
        sql += " AND dt.kategori = %s"
        params.append(kategori)
    if q:
        sql += " AND (t.kode_transaksi LIKE %s OR dt.nama_barang LIKE %s)"
        params.extend([f"%{q}%", f"%{q}%"])

    sql += " ORDER BY t.tanggal DESC, t.id DESC, dt.id ASC"
    rows = query_all(sql, params)
    for r in rows:
        r["tanggal_teks"] = format_tgl(r["tanggal"])
        r["harga_modal"] = int(r["harga_modal"] or 0)
        r["harga_satuan"] = int(r["harga_satuan"] or 0)
        r["jumlah"] = int(r["jumlah"] or 0)
        r["subtotal"] = int(r["subtotal"] or 0)
        r["laba_kotor"] = int(r["laba_kotor"] or 0)
        del r["tanggal"]
    return rows


@laporan_bp.route("/api/laporan")
@pemilik_required
def api_laporan():
    dari = (request.args.get("dari") or "").strip()
    sampai = (request.args.get("sampai") or "").strip()
    kategori = (request.args.get("kategori") or "semua").strip()
    q = (request.args.get("q") or "").strip()

    rows = _ambil_laporan(dari, sampai, kategori, q)
    return jsonify({
        "ok": True,
        "data": rows,
        "ringkasan": {
            "total_transaksi": len({r["transaksi_id"] for r in rows}),
            "total_terjual": sum(r["jumlah"] for r in rows),
            "total_pendapatan": sum(r["subtotal"] for r in rows),
            "total_laba": sum(r["laba_kotor"] for r in rows),
        },
    })


@laporan_bp.route("/api/laporan/csv")
@pemilik_required
def api_laporan_csv():
    dari = (request.args.get("dari") or "").strip()
    sampai = (request.args.get("sampai") or "").strip()
    kategori = (request.args.get("kategori") or "semua").strip()
    q = (request.args.get("q") or "").strip()

    rows = _ambil_laporan(dari, sampai, kategori, q)

    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output, delimiter=";")
    writer.writerow([
        "Kode", "Tanggal", "Kasir", "Nama Barang", "Kategori",
        "Jumlah", "Modal", "Harga Jual", "Subtotal", "Laba",
    ])
    for r in rows:
        writer.writerow([
            r["kode_transaksi"], r["tanggal_teks"], r["nama_kasir"],
            r["nama_barang"], r["kategori"], r["jumlah"],
            r["harga_modal"], r["harga_satuan"], r["subtotal"], r["laba_kotor"],
        ])

    nama_file = f"laporan_restora_{datetime.now().strftime('%Y%m%d')}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={nama_file}"},
    )
