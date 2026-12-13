# ==============================================================================
# app.py — Server Utama Python Flask untuk ReStora (Vue 3 + MySQL / SQLite)
# ==============================================================================
# Cara menjalankan lokal:
#   python app.py
# Cara menjalankan di cloud (Render / Railway):
#   gunicorn app:app

import os
import sys
from flask import Flask, jsonify, request, send_from_directory

try:
    from mysql.connector import Error as MySQLError
except ImportError:
    class MySQLError(Exception):
        pass

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
AI_SERVICE_DIR = os.path.join(ROOT_DIR, "ai-service")
FRONTEND_DIST_DIR = os.path.join(ROOT_DIR, "frontend", "dist")

for folder in (ROOT_DIR, AI_SERVICE_DIR):
    if folder not in sys.path:
        sys.path.insert(0, folder)

from config.config import SECRET_KEY
from config.database import get_active_engine, init_database
from api.auth import auth_bp
from api.dashboard import dashboard_bp
from api.barang import barang_bp
from api.stok import stok_bp
from api.transaksi import transaksi_bp
from api.riwayat import riwayat_bp
from api.ai_prediksi import ai_prediksi_bp
from api.ai_harga import ai_harga_bp
from api.laporan import laporan_bp
from api.payment import payment_bp

app = Flask(__name__, static_folder=None)
app.secret_key = SECRET_KEY
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Daftarkan seluruh modul REST API (sesuai RF-01 s/d RF-12 + Midtrans Sandbox)
for blueprint in (
    auth_bp,
    dashboard_bp,
    barang_bp,
    stok_bp,
    transaksi_bp,
    riwayat_bp,
    ai_prediksi_bp,
    ai_harga_bp,
    laporan_bp,
    payment_bp,
):
    app.register_blueprint(blueprint)

# Inisialisasi database otomatis saat server / Gunicorn dimuat
try:
    _engine_aktif = init_database()
except Exception as _init_err:
    _engine_aktif = "offline"
    print("[INFO] Inisialisasi database tertunda:", _init_err)


@app.after_request
def tambah_header_cors(response):
    """Izinkan akses API dari Vite dev server atau domain yang diizinkan."""
    origin = request.headers.get("Origin", "")
    allowed_origin = os.environ.get("CORS_ORIGIN", "").strip()
    if (
        origin.startswith("http://localhost:")
        or origin.startswith("http://127.0.0.1:")
        or (allowed_origin and origin == allowed_origin)
    ):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return response


@app.errorhandler(MySQLError)
def handle_mysql_error(err):
    """Respon JSON ramah jika MySQL belum aktif."""
    return jsonify({
        "ok": False,
        "db_error": True,
        "pesan": "Database MySQL belum aktif. Nyalakan MySQL di XAMPP lalu muat ulang.",
        "detail": str(err),
    }), 503


@app.route("/api/health")
def api_health():
    """Endpoint healthcheck untuk monitoring deployment cloud (Render/Railway)."""
    return jsonify({
        "ok": True,
        "app": "ReStora",
        "db_engine": get_active_engine(),
        "payment_environment": "sandbox",
    })


@app.route("/")
def index():
    index_file = os.path.join(FRONTEND_DIST_DIR, "index.html")
    if os.path.exists(index_file):
        return send_from_directory(FRONTEND_DIST_DIR, "index.html")
    standalone_index = os.path.join(ROOT_DIR, "index.html")
    if os.path.exists(standalone_index):
        return send_from_directory(ROOT_DIR, "index.html")
    return jsonify({"ok": True, "pesan": "API ReStora aktif."})


@app.route("/<path:path>")
def serve_vue_spa(path):
    if path.startswith("api/"):
        return jsonify({"ok": False, "pesan": "Endpoint API tidak ditemukan."}), 404
    file_path = os.path.join(FRONTEND_DIST_DIR, path)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        return send_from_directory(FRONTEND_DIST_DIR, path)
    index_file = os.path.join(FRONTEND_DIST_DIR, "index.html")
    if os.path.exists(index_file):
        return send_from_directory(FRONTEND_DIST_DIR, "index.html")
    standalone_index = os.path.join(ROOT_DIR, "index.html")
    if os.path.exists(standalone_index):
        return send_from_directory(ROOT_DIR, "index.html")
    return jsonify({"ok": False, "pesan": "Frontend belum di-build."}), 404


if __name__ == "__main__":
    engine = init_database()
    port = int(os.environ.get("PORT", 5000))
    host = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    print(f"[OK] Database aktif: {engine.upper()}")
    print(f"Backend ReStora berjalan di http://{host}:{port}")
    app.run(host=host, port=port, debug=debug)
