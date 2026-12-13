# ==============================================================================
# api/auth.py — RF-01 (Login, Register, Cek Sesi) & RF-12 (Logout)
# ==============================================================================

from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from config.config import KATEGORI_BARANG
from config.database import execute_query, query_one
from api.helpers import login_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/api/me")
def api_me():
    if "user_id" not in session:
        return jsonify({"ok": True, "user": None, "kategori": KATEGORI_BARANG})
    return jsonify({
        "ok": True,
        "user": {
            "id": session["user_id"],
            "nama": session["nama"],
            "username": session["username"],
            "email": session.get("email", ""),
            "role": session["role"],
        },
        "is_pro": bool(session.get("is_pro", False)),
        "pro_plan": session.get("pro_plan"),
        "kategori": KATEGORI_BARANG,
    })


@auth_bp.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    identifier = (data.get("identifier") or "").strip().lower()
    password = data.get("password") or ""
    target_role = (data.get("target_role") or "").strip().lower()

    if not identifier or not password:
        return jsonify({"ok": False, "pesan": "Email/username dan kata sandi wajib diisi."}), 400

    user = query_one(
        "SELECT * FROM users WHERE LOWER(username) = %s OR LOWER(email) = %s LIMIT 1",
        (identifier, identifier),
    )

    if not user:
        return jsonify({"ok": False, "pesan": "Email atau akun belum terdaftar. Silakan daftar akun baru terlebih dahulu."}), 401

    if not check_password_hash(user["password"], password):
        return jsonify({"ok": False, "pesan": "Kata sandi yang Anda masukkan salah!"}), 401

    if target_role == "pemilik" and user["role"] != "pemilik":
        return jsonify({
            "ok": False,
            "pesan": "Akun ini terdaftar sebagai Karyawan (Kasir), tidak memiliki izin masuk sebagai Pemilik Usaha.",
        }), 403

    if target_role == "karyawan" and user["role"] != "karyawan":
        return jsonify({
            "ok": False,
            "pesan": "Akun ini terdaftar sebagai Pemilik Usaha. Silakan masuk melalui tombol Pemilik Usaha.",
        }), 403

    session["user_id"] = user["id"]
    session["nama"] = user["nama"]
    session["username"] = user["username"]
    session["email"] = user.get("email", "")
    session["role"] = user["role"]

    return jsonify({
        "ok": True,
        "pesan": f"Selamat datang, {user['nama']}!",
        "user": {
            "id": user["id"],
            "nama": user["nama"],
            "username": user["username"],
            "email": user.get("email", ""),
            "role": user["role"],
        },
    })


@auth_bp.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    nama = (data.get("nama") or "").strip()
    username = (data.get("username") or "").strip().lower()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    role = (data.get("role") or "karyawan").strip().lower()

    if role not in ("pemilik", "karyawan"):
        role = "karyawan"
    if not nama or not email or not password:
        return jsonify({"ok": False, "pesan": "Nama, email, dan kata sandi wajib diisi."}), 400
    if len(password) < 4:
        return jsonify({"ok": False, "pesan": "Kata sandi minimal 4 karakter."}), 400

    if not username:
        username = email.split("@")[0]

    existing = query_one(
        "SELECT id FROM users WHERE email = %s OR username = %s LIMIT 1",
        (email, username),
    )
    if existing:
        return jsonify({"ok": False, "pesan": "Email atau username sudah terdaftar."}), 400

    pw_hash = generate_password_hash(password, method="pbkdf2:sha256")
    execute_query(
        "INSERT INTO users (nama, username, email, password, role) VALUES (%s, %s, %s, %s, %s)",
        (nama, username, email, pw_hash, role),
    )
    return jsonify({"ok": True, "pesan": f"Akun '{nama}' berhasil didaftarkan. Silakan masuk."}), 201


@auth_bp.route("/api/logout", methods=["POST"])
@login_required
def api_logout():
    session.clear()
    return jsonify({"ok": True, "pesan": "Berhasil keluar dari sistem."})

