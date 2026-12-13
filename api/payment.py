# ==============================================================================
# api/payment.py — Integrasi Payment Gateway Midtrans Sandbox (ReStora Pro)
# ==============================================================================
# Mendukung 2 mode Sandbox:
#   1. Midtrans Snap Sandbox Live (https://app.sandbox.midtrans.com)
#      Aktif otomatis jika MIDTRANS_SERVER_KEY & MIDTRANS_CLIENT_KEY diisi di env.
#   2. Sandbox Simulator Terintegrasi (jika kunci Midtrans belum diisi)
#      Memungkinkan pengujian alur Pending -> Settlement / Deny / Expire secara
#      penuh tanpa memotong saldo asli (aman untuk demo & pengujian IPPL).

import base64
import hashlib
import json
import os
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request, session
from config import config as app_config
from config.database import execute_query, query_all, query_one
from api.helpers import format_tgl, pemilik_required

payment_bp = Blueprint("payment", __name__)

KATALOG_PAKET = {
    "bulanan": {
        "id": "bulanan",
        "nama": "ReStora Pro Bulanan",
        "harga": 49000,
        "durasi_hari": 30,
    },
    "tahunan": {
        "id": "tahunan",
        "nama": "ReStora Pro Tahunan",
        "harga": 490000,
        "durasi_hari": 365,
    },
}

METODE_SANDBOX = {
    "QRIS": {
        "label": "QRIS (GoPay, OVO, DANA, ShopeePay, m-Banking)",
        "channel_midtrans": ["gopay", "other_qris"],
        "instruksi": "Scan QR melalui aplikasi e-wallet/m-banking atau Midtrans Payment Simulator.",
        "kode_bayar": "NMID-ID2026RESTORA01",
    },
    "Kartu Kredit / Debit": {
        "label": "Kartu Kredit / Debit (Visa / Mastercard)",
        "channel_midtrans": ["credit_card"],
        "instruksi": "Masukkan detail kartu Visa/Mastercard uji coba melalui Midtrans Sandbox.",
        "kode_bayar": "4811-1111-XXXX-1114",
    },
    "VA BCA": {
        "label": "BCA Virtual Account",
        "channel_midtrans": ["bca_va"],
        "instruksi": "Bayar nomor VA BCA melalui m-BCA, KlikBCA, ATM BCA, atau Midtrans Simulator.",
        "kode_bayar": "70012011241023",
    },
    "VA BRI": {
        "label": "BRI Virtual Account (BRIVA)",
        "channel_midtrans": ["bri_va"],
        "instruksi": "Bayar nomor BRIVA melalui BRImo, ATM BRI, atau Midtrans Simulator.",
        "kode_bayar": "88810011241023",
    },
    "VA BNI": {
        "label": "BNI Virtual Account",
        "channel_midtrans": ["bni_va"],
        "instruksi": "Bayar nomor VA BNI melalui BNI Mobile Banking, ATM BNI, atau Midtrans Simulator.",
        "kode_bayar": "98801011241023",
    },
    "VA Mandiri": {
        "label": "Mandiri Bill Payment",
        "channel_midtrans": ["echannel"],
        "instruksi": "Bayar kode tagihan melalui Livin' by Mandiri atau Midtrans Simulator -> Mandiri Bill.",
        "kode_bayar": "70012-11241023",
    },
    "VA Permata": {
        "label": "Permata Virtual Account",
        "channel_midtrans": ["permata_va"],
        "instruksi": "Bayar nomor VA Permata melalui PermataMobile X atau Midtrans Simulator.",
        "kode_bayar": "85620011241023",
    },
    "VA BSI": {
        "label": "BSI Virtual Account",
        "channel_midtrans": ["bsi_va"],
        "instruksi": "Bayar nomor VA BSI melalui BSI Mobile atau Midtrans Simulator.",
        "kode_bayar": "90012011241023",
    },
}

MIDTRANS_SNAP_SANDBOX_URL = "https://app.sandbox.midtrans.com/snap/v1/transactions"
MIDTRANS_SNAP_JS_URL = "https://app.sandbox.midtrans.com/snap/snap.js"
MIDTRANS_STATUS_SANDBOX_URL = "https://api.sandbox.midtrans.com/v2/{order_id}/status"
MIDTRANS_SIMULATOR_URL = "https://simulator.sandbox.midtrans.com/"


def validasi_paket_pembayaran(paket_id, metode):
    """Memvalidasi pilihan paket langganan & metode pembayaran sandbox."""
    paket_key = (paket_id or "").strip().lower()
    if paket_key not in KATALOG_PAKET:
        return False, None, None, "Paket langganan tidak valid (pilih bulanan atau tahunan)."

    metode_clean = (metode or "QRIS").strip()
    if metode_clean not in METODE_SANDBOX:
        return False, None, None, "Metode pembayaran sandbox tidak didukung."

    return True, KATALOG_PAKET[paket_key], METODE_SANDBOX[metode_clean], ""


def hitung_signature_midtrans(order_id, status_code, gross_amount, server_key):
    """Menghitung signature SHA-512 resmi sesuai spesifikasi webhook Midtrans."""
    raw = f"{order_id}{status_code}{gross_amount}{server_key}"
    return hashlib.sha512(raw.encode("utf-8")).hexdigest()


def evaluasi_status_pembayaran(status_transaksi):
    """
    Mengevaluasi status transaksi Midtrans Sandbox ke status internal ReStora.
    Mengembalikan tuple: (berhasil_aktifkan_pro, status_normalisasi, pesan).
    """
    st = (status_transaksi or "").strip().lower()
    if st in ("settlement", "capture"):
        return True, "settlement", "Pembayaran Sandbox berhasil dikonfirmasi (Settlement). ReStora Pro aktif!"
    if st == "pending":
        return False, "pending", "Pembayaran masih menunggu konfirmasi (Pending)."
    if st in ("deny", "failure"):
        return False, "deny", "Pembayaran ditolak oleh gateway Sandbox (Deny)."
    if st == "expire":
        return False, "expire", "Waktu pembayaran Sandbox telah kedaluwarsa (Expire)."
    if st == "cancel":
        return False, "cancel", "Transaksi pembayaran Sandbox dibatalkan (Cancel)."
    return False, "invalid", "Status pembayaran Sandbox tidak dikenal."


def _format_tanggal_berlaku(durasi_hari):
    bulan = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
    tgl = datetime.now() + timedelta(days=int(durasi_hari or 30))
    return f"{tgl.day:02d} {bulan[tgl.month - 1]} {tgl.year}"


def _panggil_midtrans_snap_sandbox(order_id, paket, metode_info, user_nama, user_email):
    """Membuat Snap Token ke API Midtrans Sandbox menggunakan urllib bawaan Python."""
    server_key = os.environ.get("MIDTRANS_SERVER_KEY", app_config.MIDTRANS_SERVER_KEY).strip()
    if not server_key:
        return None, "MIDTRANS_SERVER_KEY belum dikonfigurasi."

    auth_token = base64.b64encode(f"{server_key}:".encode("utf-8")).decode("utf-8")
    payload = {
        "transaction_details": {
            "order_id": order_id,
            "gross_amount": int(paket["harga"]),
        },
        "item_details": [
            {
                "id": f"RESTORA-{paket['id'].upper()}",
                "price": int(paket["harga"]),
                "quantity": 1,
                "name": paket["nama"],
            }
        ],
        "customer_details": {
            "first_name": user_nama or "Pemilik ReStora",
            "email": user_email or "owner@restora.local",
        },
        "enabled_payments": metode_info["channel_midtrans"],
    }

    req = urllib.request.Request(
        MIDTRANS_SNAP_SANDBOX_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Basic {auth_token}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return body, ""
    except urllib.error.HTTPError as e:
        return None, f"Midtrans Sandbox HTTP {e.code}"
    except Exception as e:
        return None, f"Gagal menghubungi Midtrans Sandbox: {e}"


def _cek_status_midtrans_sandbox(order_id):
    """Mengecek status transaksi langsung ke API Midtrans Sandbox v2."""
    server_key = os.environ.get("MIDTRANS_SERVER_KEY", app_config.MIDTRANS_SERVER_KEY).strip()
    if not server_key:
        return None, "MIDTRANS_SERVER_KEY belum dikonfigurasi."

    auth_token = base64.b64encode(f"{server_key}:".encode("utf-8")).decode("utf-8")
    url = MIDTRANS_STATUS_SANDBOX_URL.format(order_id=order_id)
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "Authorization": f"Basic {auth_token}",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8")), ""
    except Exception as e:
        return None, str(e)


@payment_bp.route("/api/payment/sandbox/config", methods=["GET"])
def api_payment_config():
    """Mengembalikan informasi mode payment gateway sandbox yang aktif."""
    server_key = os.environ.get("MIDTRANS_SERVER_KEY", app_config.MIDTRANS_SERVER_KEY).strip()
    client_key = os.environ.get("MIDTRANS_CLIENT_KEY", app_config.MIDTRANS_CLIENT_KEY).strip()
    live_sandbox = bool(server_key and client_key)
    return jsonify({
        "ok": True,
        "environment": "sandbox",
        "gateway": "Midtrans Sandbox",
        "mode": "midtrans_snap_sandbox" if live_sandbox else "sandbox_simulator",
        "client_key": client_key if live_sandbox else "",
        "snap_js_url": MIDTRANS_SNAP_JS_URL,
        "simulator_url": MIDTRANS_SIMULATOR_URL,
    })


@payment_bp.route("/api/payment/sandbox/create", methods=["POST"])
@pemilik_required
def api_payment_sandbox_create():
    """Membuat transaksi pembayaran langganan ReStora Pro (Mode Sandbox)."""
    data = request.get_json(silent=True) or {}
    paket_id = data.get("paket_id") or "bulanan"
    metode = data.get("metode") or "QRIS"

    valid, paket, metode_info, err_msg = validasi_paket_pembayaran(paket_id, metode)
    if not valid:
        return jsonify({"ok": False, "pesan": err_msg}), 400

    order_id = f"RESTORA-SB-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"
    server_key = os.environ.get("MIDTRANS_SERVER_KEY", app_config.MIDTRANS_SERVER_KEY).strip()
    client_key = os.environ.get("MIDTRANS_CLIENT_KEY", app_config.MIDTRANS_CLIENT_KEY).strip()

    mode_gateway = "sandbox_simulator"
    snap_token = ""
    redirect_url = ""

    if server_key and client_key:
        snap_res, snap_err = _panggil_midtrans_snap_sandbox(
            order_id=order_id,
            paket=paket,
            metode_info=metode_info,
            user_nama=session.get("nama", "Pemilik ReStora"),
            user_email=session.get("email", "owner@restora.local"),
        )
        if snap_res and snap_res.get("token"):
            mode_gateway = "midtrans_snap_sandbox"
            snap_token = snap_res["token"]
            redirect_url = snap_res.get("redirect_url", "")

    execute_query(
        """
        INSERT INTO pembayaran_sandbox
            (order_id, user_id, paket_id, nama_paket, harga, durasi_hari, metode, mode_gateway, status, snap_token)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            order_id,
            session["user_id"],
            paket["id"],
            paket["nama"],
            paket["harga"],
            paket["durasi_hari"],
            metode,
            mode_gateway,
            "pending",
            snap_token,
        ),
    )

    return jsonify({
        "ok": True,
        "environment": "sandbox",
        "mode": mode_gateway,
        "order_id": order_id,
        "status": "pending",
        "paket": paket["nama"],
        "paket_id": paket["id"],
        "harga": paket["harga"],
        "durasi_hari": paket["durasi_hari"],
        "metode": metode,
        "kode_bayar": metode_info["kode_bayar"],
        "instruksi": metode_info["instruksi"],
        "snap_token": snap_token,
        "redirect_url": redirect_url,
        "client_key": client_key if mode_gateway == "midtrans_snap_sandbox" else "",
        "snap_js_url": MIDTRANS_SNAP_JS_URL,
        "simulator_url": MIDTRANS_SIMULATOR_URL,
        "pesan": f"Tagihan Sandbox {order_id} berhasil dibuat. Selesaikan pembayaran di mode Sandbox.",
    }), 201


@payment_bp.route("/api/payment/sandbox/verify", methods=["POST"])
@pemilik_required
def api_payment_sandbox_verify():
    """Memverifikasi status pembayaran Sandbox (Live Midtrans / Simulator) & mengaktifkan Pro."""
    data = request.get_json(silent=True) or {}
    order_id = (data.get("order_id") or "").strip()
    status_simulasi = (data.get("status_simulasi") or "").strip().lower()

    if not order_id:
        return jsonify({"ok": False, "pesan": "Order ID wajib disertakan."}), 400

    order = query_one("SELECT * FROM pembayaran_sandbox WHERE order_id = %s", (order_id,))
    if not order:
        return jsonify({"ok": False, "pesan": "Transaksi Sandbox tidak ditemukan."}), 404

    if order["mode_gateway"] == "midtrans_snap_sandbox" and not status_simulasi:
        remote, err = _cek_status_midtrans_sandbox(order_id)
        if not remote:
            return jsonify({"ok": False, "pesan": f"Gagal memeriksa status ke Midtrans Sandbox: {err}"}), 502
        status_aktual = remote.get("transaction_status", "pending")
    else:
        status_aktual = status_simulasi or "settlement"

    aktif_pro, status_norm, pesan = evaluasi_status_pembayaran(status_aktual)
    if status_norm == "invalid":
        return jsonify({"ok": False, "pesan": pesan}), 400

    execute_query(
        "UPDATE pembayaran_sandbox SET status = %s, updated_at = NOW() WHERE order_id = %s",
        (status_norm, order_id),
    )

    if aktif_pro:
        plan = {
            "paket": order["nama_paket"],
            "harga": int(order["harga"]),
            "metode": order["metode"],
            "aktifSampai": _format_tanggal_berlaku(order["durasi_hari"]),
            "kodeInvoice": order_id,
            "environment": "Midtrans Sandbox",
        }
        session["is_pro"] = True
        session["pro_plan"] = plan
        return jsonify({
            "ok": True,
            "is_pro": True,
            "status": status_norm,
            "pro_plan": plan,
            "pesan": pesan,
        })

    return jsonify({
        "ok": False,
        "is_pro": bool(session.get("is_pro", False)),
        "status": status_norm,
        "pesan": pesan,
    }), 400 if status_norm in ("deny", "expire", "cancel") else 200


@payment_bp.route("/api/payment/sandbox/webhook", methods=["POST"])
def api_payment_sandbox_webhook():
    """Endpoint HTTP Notification Webhook resmi Midtrans Sandbox (verifikasi SHA-512)."""
    data = request.get_json(silent=True) or {}
    order_id = str(data.get("order_id") or "")
    status_code = str(data.get("status_code") or "")
    gross_amount = str(data.get("gross_amount") or "")
    signature_key = str(data.get("signature_key") or "")
    transaction_status = str(data.get("transaction_status") or "")

    server_key = os.environ.get("MIDTRANS_SERVER_KEY", app_config.MIDTRANS_SERVER_KEY).strip()
    if server_key:
        expected = hitung_signature_midtrans(order_id, status_code, gross_amount, server_key)
        if not signature_key or signature_key != expected:
            return jsonify({"ok": False, "pesan": "Signature Midtrans tidak valid."}), 403

    order = query_one("SELECT * FROM pembayaran_sandbox WHERE order_id = %s", (order_id,))
    if not order:
        return jsonify({"ok": False, "pesan": "Order Sandbox tidak ditemukan."}), 404

    _, status_norm, pesan = evaluasi_status_pembayaran(transaction_status)
    if status_norm == "invalid":
        return jsonify({"ok": False, "pesan": pesan}), 400

    execute_query(
        "UPDATE pembayaran_sandbox SET status = %s, updated_at = NOW() WHERE order_id = %s",
        (status_norm, order_id),
    )
    return jsonify({"ok": True, "order_id": order_id, "status": status_norm, "pesan": pesan})


@payment_bp.route("/api/payment/sandbox/riwayat", methods=["GET"])
@pemilik_required
def api_payment_sandbox_riwayat():
    """Menampilkan riwayat transaksi pembayaran Sandbox milik toko."""
    rows = query_all(
        """
        SELECT order_id, nama_paket, harga, metode, mode_gateway, status, created_at
        FROM pembayaran_sandbox
        ORDER BY id DESC
        LIMIT 10
        """
    )
    for r in rows:
        r["harga"] = int(r["harga"] or 0)
        r["tanggal_teks"] = format_tgl(r["created_at"])
        del r["created_at"]
    return jsonify({"ok": True, "data": rows})


@payment_bp.route("/api/langganan", methods=["GET", "POST"])
def api_langganan():
    """Melihat status langganan Pro aktif atau mereset kembali ke Paket Basic (untuk demo/uji)."""
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        aksi = (data.get("aksi") or "aktifkan").strip().lower()
        if aksi == "reset":
            session["is_pro"] = False
            session["pro_plan"] = None
            return jsonify({"ok": True, "is_pro": False, "pesan": "Kembali ke Paket Basic (Gratis)."})

        paket = data.get("paket") or "ReStora Pro Bulanan"
        harga = int(data.get("harga") or 49000)
        metode = data.get("metode") or "QRIS"
        info = {
            "paket": paket,
            "harga": harga,
            "metode": metode,
            "aktifSampai": _format_tanggal_berlaku(30),
        }
        session["is_pro"] = True
        session["pro_plan"] = info
        return jsonify({
            "ok": True,
            "is_pro": True,
            "pro_plan": info,
            "pesan": f"Langganan {paket} melalui {metode} berhasil diaktifkan.",
        })

    return jsonify({
        "ok": True,
        "is_pro": bool(session.get("is_pro", False)),
        "pro_plan": session.get("pro_plan"),
    })
