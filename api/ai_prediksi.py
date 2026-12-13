# ==============================================================================
# api/ai_prediksi.py — RF-07 (Prediksi Kebutuhan Stok AI — Khusus Pemilik Usaha)
# ==============================================================================

from flask import Blueprint, jsonify
from config.database import query_all
from api.helpers import ambil_penjualan_7_hari, pemilik_required
from ai_pricing_service import hitung_prediksi_stok

ai_prediksi_bp = Blueprint("ai_prediksi", __name__)


@ai_prediksi_bp.route("/api/prediksi-stok")
@pemilik_required
def api_prediksi_stok():
    daftar_barang = query_all("SELECT * FROM barang ORDER BY stok ASC, nama_barang ASC")
    penjualan_map = ambil_penjualan_7_hari()
    hasil = [hitung_prediksi_stok(b, penjualan_map.get(b["id"], 0)) for b in daftar_barang]
    return jsonify({"ok": True, "data": hasil})
