# ==============================================================================
# api/ai_harga.py — RF-08 & RF-09 (Rekomendasi & Penyesuaian Harga AI)
# ==============================================================================

from flask import Blueprint, jsonify, request, session
from config.database import execute_query, query_all, query_one
from api.helpers import ambil_penjualan_7_hari, format_tgl, pemilik_required
from ai_pricing_service import hitung_rekomendasi_harga

ai_harga_bp = Blueprint("ai_harga", __name__)


@ai_harga_bp.route("/api/rekomendasi-harga")
@pemilik_required
def api_rekomendasi_harga():
    strategi = (request.args.get("strategi") or "seimbang").strip()
    if strategi not in ("seimbang", "cepat_laku", "maks_laba"):
        strategi = "seimbang"

    daftar_barang = query_all("SELECT * FROM barang ORDER BY nama_barang ASC")
    penjualan_map = ambil_penjualan_7_hari()
    hasil = [
        hitung_rekomendasi_harga(b, penjualan_map.get(b["id"], 0), strategi=strategi)
        for b in daftar_barang
    ]

    riwayat = query_all("""
        SELECT rh.id, rh.harga_lama, rh.harga_baru, rh.tanggal, b.nama_barang
        FROM riwayat_harga rh
        JOIN barang b ON b.id = rh.barang_id
        ORDER BY rh.tanggal DESC
        LIMIT 6
    """)
    for r in riwayat:
        r["harga_lama"] = int(r["harga_lama"] or 0)
        r["harga_baru"] = int(r["harga_baru"] or 0)
        r["tanggal_teks"] = format_tgl(r["tanggal"])
        del r["tanggal"]

    return jsonify({"ok": True, "data": hasil, "riwayat": riwayat})


@ai_harga_bp.route("/api/simulasi-harga")
@pemilik_required
def api_simulasi_harga():
    """Hanya menghitung simulasi AI — tidak mengubah harga di database (SRS Batasan 4)."""
    barang_id = request.args.get("barang_id", type=int)
    strategi = (request.args.get("strategi") or "seimbang").strip()
    margin = request.args.get("margin", type=int)

    barang = query_one("SELECT * FROM barang WHERE id = %s", (barang_id,))
    if not barang:
        return jsonify({"ok": False, "pesan": "Barang tidak ditemukan."}), 404

    penjualan_map = ambil_penjualan_7_hari()
    hasil = hitung_rekomendasi_harga(
        barang,
        penjualan_map.get(barang["id"], 0),
        strategi=strategi,
        margin_simulasi=margin,
    )
    return jsonify({"ok": True, "data": hasil})


@ai_harga_bp.route("/api/rekomendasi-harga/simpan", methods=["POST"])
@pemilik_required
def api_simpan_harga():
    d = request.get_json(silent=True) or {}
    try:
        barang_id = int(d.get("barang_id") or 0)
        harga_baru = int(d.get("harga_baru") or 0)
        harga_rekomendasi = int(d.get("harga_rekomendasi") or 0)
        harga_modal = d.get("harga_modal")
        harga_modal = int(harga_modal) if harga_modal is not None and str(harga_modal) != "" else None
    except (ValueError, TypeError):
        return jsonify({"ok": False, "pesan": "Harga harus berupa angka."}), 400

    alasan = (d.get("alasan") or "Penyesuaian harga").strip()[:250]
    barang = query_one("SELECT * FROM barang WHERE id = %s", (barang_id,))
    if not barang:
        return jsonify({"ok": False, "pesan": "Barang tidak ditemukan."}), 404
    if harga_baru <= 0:
        return jsonify({"ok": False, "pesan": "Harga jual harus lebih dari 0."}), 400

    harga_lama = int(barang["harga_jual"] or 0)
    if harga_modal is not None and harga_modal >= 0:
        execute_query(
            "UPDATE barang SET harga_modal = %s, harga_jual = %s WHERE id = %s",
            (harga_modal, harga_baru, barang_id),
        )
    else:
        execute_query("UPDATE barang SET harga_jual = %s WHERE id = %s", (harga_baru, barang_id))

    execute_query(
        """
        INSERT INTO riwayat_harga (barang_id, harga_lama, harga_rekomendasi, harga_baru, alasan, user_id)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (barang_id, harga_lama, harga_rekomendasi, harga_baru, alasan, session["user_id"]),
    )
    return jsonify({"ok": True, "pesan": f"Harga '{barang['nama_barang']}' berhasil disimpan."})
