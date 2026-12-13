# ==============================================================================
# api/barang.py — RF-03 (Mengelola Data Barang: CRUD)
# ==============================================================================

from flask import Blueprint, jsonify, request
from config.database import execute_query, query_all, query_one
from api.helpers import format_tgl, login_required

barang_bp = Blueprint("barang", __name__)


@barang_bp.route("/api/barang", methods=["GET"])
@login_required
def api_list_barang():
    rows = query_all("SELECT * FROM barang ORDER BY id DESC")
    for b in rows:
        b["harga_modal"] = int(b["harga_modal"] or 0)
        b["harga_jual"] = int(b["harga_jual"] or 0)
        b["stok"] = int(b["stok"] or 0)
        b["stok_minimum"] = int(b["stok_minimum"] or 0)
        if "updated_at" in b:
            b["updated_at"] = format_tgl(b["updated_at"])
    return jsonify({"ok": True, "data": rows})


@barang_bp.route("/api/barang", methods=["POST"])
@login_required
def api_tambah_barang():
    d = request.get_json(silent=True) or {}
    nama = (d.get("nama_barang") or "").strip()
    kategori = (d.get("kategori") or "Lainnya").strip()
    try:
        modal = int(d.get("harga_modal") or 0)
        jual = int(d.get("harga_jual") or 0)
        stok = int(d.get("stok") or 0)
        stok_min = int(d.get("stok_minimum") or 5)
    except (ValueError, TypeError):
        return jsonify({"ok": False, "pesan": "Harga dan stok harus berupa angka."}), 400

    if not nama:
        return jsonify({"ok": False, "pesan": "Nama barang wajib diisi."}), 400
    if modal < 0 or jual <= 0 or stok < 0 or stok_min < 0:
        return jsonify({"ok": False, "pesan": "Periksa kembali nilai harga dan stok."}), 400

    duplikat = query_one("SELECT id FROM barang WHERE LOWER(nama_barang) = LOWER(%s)", (nama,))
    if duplikat:
        return jsonify({"ok": False, "pesan": f"Barang dengan nama '{nama}' sudah ada di katalog."}), 400

    new_id = execute_query(
        """
        INSERT INTO barang (nama_barang, kategori, harga_modal, harga_jual, stok, stok_minimum)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (nama, kategori, modal, jual, stok, stok_min),
    )
    return jsonify({"ok": True, "id": new_id, "pesan": f"Barang '{nama}' ditambahkan."}), 201


@barang_bp.route("/api/barang/<int:barang_id>", methods=["PUT"])
@login_required
def api_ubah_barang(barang_id):
    d = request.get_json(silent=True) or {}
    nama = (d.get("nama_barang") or "").strip()
    kategori = (d.get("kategori") or "Lainnya").strip()
    try:
        modal = int(d.get("harga_modal") or 0)
        jual = int(d.get("harga_jual") or 0)
        stok = int(d.get("stok") or 0)
        stok_min = int(d.get("stok_minimum") or 5)
    except (ValueError, TypeError):
        return jsonify({"ok": False, "pesan": "Harga dan stok harus berupa angka."}), 400

    if not nama or jual <= 0 or modal < 0 or stok < 0 or stok_min < 0:
        return jsonify({"ok": False, "pesan": "Data barang tidak valid."}), 400

    ada = query_one("SELECT id FROM barang WHERE id = %s", (barang_id,))
    if not ada:
        return jsonify({"ok": False, "pesan": "Barang tidak ditemukan."}), 404

    execute_query(
        """
        UPDATE barang
        SET nama_barang = %s, kategori = %s, harga_modal = %s,
            harga_jual = %s, stok = %s, stok_minimum = %s
        WHERE id = %s
        """,
        (nama, kategori, modal, jual, stok, stok_min, barang_id),
    )
    return jsonify({"ok": True, "pesan": f"Barang '{nama}' diperbarui."})


@barang_bp.route("/api/barang/<int:barang_id>", methods=["DELETE"])
@login_required
def api_hapus_barang(barang_id):
    barang = query_one("SELECT nama_barang FROM barang WHERE id = %s", (barang_id,))
    if not barang:
        return jsonify({"ok": False, "pesan": "Barang tidak ditemukan."}), 404
    execute_query("DELETE FROM barang WHERE id = %s", (barang_id,))
    return jsonify({"ok": True, "pesan": f"Barang '{barang['nama_barang']}' dihapus."})
