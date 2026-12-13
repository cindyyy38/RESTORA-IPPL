# ==============================================================================
# api/stok.py — RF-04 (Memantau Stok & Restock Cepat)
# ==============================================================================

from flask import Blueprint, jsonify, request
from config.database import execute_query, query_one
from api.helpers import login_required

stok_bp = Blueprint("stok", __name__)


@stok_bp.route("/api/stok/restock/<int:barang_id>", methods=["POST"])
@login_required
def api_restock(barang_id):
    d = request.get_json(silent=True) or {}
    try:
        jumlah = int(d.get("jumlah_tambah") or 0)
    except (ValueError, TypeError):
        jumlah = 0

    if jumlah <= 0:
        return jsonify({"ok": False, "pesan": "Jumlah tambah stok harus lebih dari 0."}), 400

    barang = query_one("SELECT nama_barang FROM barang WHERE id = %s", (barang_id,))
    if not barang:
        return jsonify({"ok": False, "pesan": "Barang tidak ditemukan."}), 404

    execute_query("UPDATE barang SET stok = stok + %s WHERE id = %s", (jumlah, barang_id))
    return jsonify({"ok": True, "pesan": f"Stok '{barang['nama_barang']}' ditambah +{jumlah}."})
