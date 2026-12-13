# ==============================================================================
# api/transaksi.py — RF-05 (Transaksi Penjualan POS & Potong Stok Otomatis)
# ==============================================================================

from datetime import datetime
import uuid
from flask import Blueprint, jsonify, request, session
from config.database import get_connection
from api.helpers import format_tgl, login_required

transaksi_bp = Blueprint("transaksi", __name__)


@transaksi_bp.route("/api/transaksi", methods=["POST"])
@login_required
def api_simpan_transaksi():
    data = request.get_json(silent=True) or {}
    items = data.get("items") or []
    try:
        uang_bayar = int(data.get("uang_bayar") or 0)
    except (ValueError, TypeError):
        uang_bayar = 0

    if not items:
        return jsonify({"ok": False, "pesan": "Pilih minimal satu barang."}), 400

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)

        gabungan = {}
        for item in items:
            try:
                b_id = int(item.get("barang_id", 0))
                qty = int(item.get("jumlah", 0))
            except (ValueError, TypeError):
                return jsonify({"ok": False, "pesan": "Jumlah tidak valid."}), 400
            if b_id <= 0 or qty <= 0:
                return jsonify({"ok": False, "pesan": "Jumlah harus lebih dari 0."}), 400
            gabungan[b_id] = gabungan.get(b_id, 0) + qty

        rincian = []
        total_harga = 0

        for b_id, qty in gabungan.items():
            cursor.execute("SELECT * FROM barang WHERE id = %s FOR UPDATE", (b_id,))
            b = cursor.fetchone()
            if not b:
                conn.rollback()
                return jsonify({"ok": False, "pesan": "Barang tidak ditemukan."}), 404
            if int(b["stok"]) < qty:
                conn.rollback()
                return jsonify({
                    "ok": False,
                    "pesan": f"Stok '{b['nama_barang']}' kurang (sisa {b['stok']}).",
                }), 400

            subtotal = int(b["harga_jual"]) * qty
            total_harga += subtotal
            rincian.append({
                "barang_id": b["id"],
                "nama_barang": b["nama_barang"],
                "kategori": b["kategori"],
                "harga_modal": int(b["harga_modal"]),
                "harga_satuan": int(b["harga_jual"]),
                "jumlah": qty,
                "subtotal": subtotal,
            })

        if uang_bayar == 0:
            uang_bayar = total_harga
        elif uang_bayar < total_harga:
            conn.rollback()
            return jsonify({"ok": False, "pesan": "Uang bayar kurang dari total."}), 400

        kembalian = uang_bayar - total_harga
        kode_trx = "TRX-" + datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4].upper()

        cursor.execute(
            """
            INSERT INTO transaksi (kode_transaksi, user_id, nama_kasir, tanggal, total_harga, uang_bayar, kembalian)
            VALUES (%s, %s, %s, NOW(), %s, %s, %s)
            """,
            (kode_trx, session["user_id"], session["nama"], total_harga, uang_bayar, kembalian),
        )
        trx_id = cursor.lastrowid

        for item in rincian:
            cursor.execute(
                """
                INSERT INTO detail_transaksi
                    (transaksi_id, barang_id, nama_barang, kategori, harga_modal, harga_satuan, jumlah, subtotal)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    trx_id, item["barang_id"], item["nama_barang"], item["kategori"],
                    item["harga_modal"], item["harga_satuan"], item["jumlah"], item["subtotal"],
                ),
            )
            cursor.execute(
                "UPDATE barang SET stok = stok - %s WHERE id = %s",
                (item["jumlah"], item["barang_id"]),
            )

        conn.commit()
        cursor.close()

        return jsonify({
            "ok": True,
            "pesan": f"Transaksi {kode_trx} tersimpan.",
            "transaksi": {
                "id": trx_id,
                "kode_transaksi": kode_trx,
                "nama_kasir": session["nama"],
                "tanggal_teks": format_tgl(datetime.now()),
                "total_harga": total_harga,
                "uang_bayar": uang_bayar,
                "kembalian": kembalian,
                "items": rincian,
            },
        })
    except Exception as e:
        conn.rollback()
        return jsonify({"ok": False, "pesan": f"Gagal menyimpan transaksi: {e}"}), 500
    finally:
        conn.close()
