# ==============================================================================
# tests/test_blackbox.py — Pengujian Black Box End-to-End (RF-01 s/d RF-12 + Sandbox)
# ==============================================================================
# Mata Kuliah : Implementasi Perangkat Lunak (IPPL)
# Mahasiswa   : Cindy Aulia Renita (11241023)
# Aplikasi    : ReStora
# Metode      : Functional Testing & Equivalence Partitioning via Flask test_client
# Jalankan    : python -m unittest tests/test_blackbox.py -v

import os
import sys
import tempfile
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AI_SERVICE_DIR = os.path.join(ROOT_DIR, "ai-service")
for p in (ROOT_DIR, AI_SERVICE_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

# Siapkan database SQLite terisolasi sebelum memuat app agar tidak mengubah data asli
_TEST_DB_FD, _TEST_DB_PATH = tempfile.mkstemp(prefix="restora_test_", suffix=".sqlite")
os.close(_TEST_DB_FD)
os.environ["DB_ENGINE"] = "sqlite"
os.environ["SQLITE_PATH"] = _TEST_DB_PATH
os.environ["MIDTRANS_SERVER_KEY"] = ""
os.environ["MIDTRANS_CLIENT_KEY"] = ""

from config.database import init_database, reset_engine_cache
from api.payment import hitung_signature_midtrans
import app as restora_app


class TestBlackBoxReStora(unittest.TestCase):
    """Pengujian fungsional Black Box lengkap terhadap seluruh RF-01..RF-12 & Payment Sandbox."""

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(_TEST_DB_PATH):
            try:
                os.remove(_TEST_DB_PATH)
            except OSError:
                pass

    def setUp(self):
        if os.path.exists(_TEST_DB_PATH):
            os.remove(_TEST_DB_PATH)
        reset_engine_cache()
        init_database()
        restora_app.app.config["TESTING"] = True
        self.client = restora_app.app.test_client()

    def _login(self, identifier="cindy", password="123456", target_role="pemilik"):
        return self.client.post(
            "/api/login",
            json={"identifier": identifier, "password": password, "target_role": target_role},
        )

    # --------------------------------------------------------------------------
    # RF-01: Login & Register + NFR-03 (Security)
    # --------------------------------------------------------------------------
    def test_bb_01_login_valid_pemilik_dan_case_insensitive_email(self):
        res = self._login("CINDY@RESTORA.COM", "123456", "pemilik")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["user"]["role"], "pemilik")

    def test_bb_02_login_valid_karyawan(self):
        res = self._login("kasir", "123456", "karyawan")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["user"]["role"], "karyawan")

    def test_bb_03_login_invalid_kosong_tidak_terdaftar_dan_password_salah(self):
        r_empty = self._login("", "", "pemilik")
        self.assertEqual(r_empty.status_code, 400)

        r_unknown = self._login("tidakada@mail.com", "123456", "pemilik")
        self.assertEqual(r_unknown.status_code, 401)

        r_wrong_pw = self._login("cindy", "salah123", "pemilik")
        self.assertEqual(r_wrong_pw.status_code, 401)
        self.assertIn("salah", r_wrong_pw.get_json()["pesan"].lower())

    def test_bb_04_login_ditolak_jika_peran_tidak_sesuai_rbac(self):
        r1 = self._login("kasir", "123456", "pemilik")
        self.assertEqual(r1.status_code, 403)

        r2 = self._login("cindy", "123456", "karyawan")
        self.assertEqual(r2.status_code, 403)

    def test_bb_05_register_valid_dan_validasi_gagal(self):
        r_short = self.client.post(
            "/api/register",
            json={"nama": "Budi", "email": "budi@toko.com", "password": "123", "role": "karyawan"},
        )
        self.assertEqual(r_short.status_code, 400)

        r_ok = self.client.post(
            "/api/register",
            json={"nama": "Budi Santoso", "username": "budi", "email": "budi@toko.com", "password": "secret", "role": "karyawan"},
        )
        self.assertEqual(r_ok.status_code, 201)

        r_dup = self.client.post(
            "/api/register",
            json={"nama": "Budi Duplikat", "email": "budi@toko.com", "password": "secret", "role": "karyawan"},
        )
        self.assertEqual(r_dup.status_code, 400)

        r_login = self._login("budi", "secret", "karyawan")
        self.assertEqual(r_login.status_code, 200)

    # --------------------------------------------------------------------------
    # RF-02: Melihat Dashboard
    # --------------------------------------------------------------------------
    def test_bb_06_dashboard_wajib_login_dan_tampil_ringkasan(self):
        r_unauth = self.client.get("/api/dashboard")
        self.assertEqual(r_unauth.status_code, 401)

        self._login("cindy", "123456", "pemilik")
        r_ok = self.client.get("/api/dashboard")
        self.assertEqual(r_ok.status_code, 200)
        body = r_ok.get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["ringkasan_barang"]["total_produk"], 6)
        self.assertEqual(body["ringkasan_trx"]["total_transaksi"], 5)

    # --------------------------------------------------------------------------
    # RF-03: Mengelola Data Barang (CRUD + Validasi)
    # --------------------------------------------------------------------------
    def test_bb_07_crud_data_barang_valid_dan_invalid(self):
        self._login("cindy", "123456", "pemilik")

        # Tambah valid
        r_add = self.client.post(
            "/api/barang",
            json={
                "nama_barang": "Matcha Latte",
                "kategori": "Minuman",
                "harga_modal": 10000,
                "harga_jual": 15000,
                "stok": 12,
                "stok_minimum": 5,
            },
        )
        self.assertEqual(r_add.status_code, 201)
        new_id = r_add.get_json()["id"]

        # Tolak duplikat nama
        r_dup = self.client.post(
            "/api/barang",
            json={
                "nama_barang": "matcha latte",
                "kategori": "Minuman",
                "harga_modal": 10000,
                "harga_jual": 15000,
                "stok": 5,
                "stok_minimum": 5,
            },
        )
        self.assertEqual(r_dup.status_code, 400)

        # Tolak harga jual <= 0
        r_invalid = self.client.post(
            "/api/barang",
            json={"nama_barang": "Produk Nol", "kategori": "Snack", "harga_modal": 5000, "harga_jual": 0, "stok": 5},
        )
        self.assertEqual(r_invalid.status_code, 400)

        # Ubah valid
        r_upd = self.client.put(
            f"/api/barang/{new_id}",
            json={
                "nama_barang": "Matcha Latte",
                "kategori": "Minuman",
                "harga_modal": 10000,
                "harga_jual": 15000,
                "stok": 25,
                "stok_minimum": 6,
            },
        )
        self.assertEqual(r_upd.status_code, 200)

        # Ubah ID tidak ada -> 404
        r_upd_404 = self.client.put(
            "/api/barang/99999",
            json={"nama_barang": "X", "kategori": "Snack", "harga_modal": 1000, "harga_jual": 2000, "stok": 1},
        )
        self.assertEqual(r_upd_404.status_code, 404)

        # Hapus valid & hapus ulang -> 404
        r_del = self.client.delete(f"/api/barang/{new_id}")
        self.assertEqual(r_del.status_code, 200)
        r_del_404 = self.client.delete(f"/api/barang/{new_id}")
        self.assertEqual(r_del_404.status_code, 404)

    # --------------------------------------------------------------------------
    # RF-04: Memantau Stok & Restock Cepat
    # --------------------------------------------------------------------------
    def test_bb_08_restock_cepat_valid_dan_invalid(self):
        self._login("kasir", "123456", "karyawan")

        r_bad = self.client.post("/api/stok/restock/4", json={"jumlah_tambah": 0})
        self.assertEqual(r_bad.status_code, 400)

        r_404 = self.client.post("/api/stok/restock/99999", json={"jumlah_tambah": 5})
        self.assertEqual(r_404.status_code, 404)

        # Keripik Pisang (id=4) stok awal 0 -> restock +10 -> stok menjadi 10
        r_ok = self.client.post("/api/stok/restock/4", json={"jumlah_tambah": 10})
        self.assertEqual(r_ok.status_code, 200)
        barang_list = self.client.get("/api/barang").get_json()["data"]
        keripik = next(b for b in barang_list if b["id"] == 4)
        self.assertEqual(keripik["stok"], 10)

    # --------------------------------------------------------------------------
    # RF-05: Mencatat Transaksi Penjualan & Potong Stok Otomatis
    # --------------------------------------------------------------------------
    def test_bb_09_transaksi_penjualan_potong_stok_dan_validasi(self):
        self._login("kasir", "123456", "karyawan")

        # Keranjang kosong -> 400
        self.assertEqual(self.client.post("/api/transaksi", json={"items": [], "uang_bayar": 0}).status_code, 400)

        # Stok kurang (Keripik Pisang id=4 stok 0) -> 400
        r_kurang = self.client.post(
            "/api/transaksi",
            json={"items": [{"barang_id": 4, "jumlah": 1}], "uang_bayar": 20000},
        )
        self.assertEqual(r_kurang.status_code, 400)

        # Uang bayar kurang (Kopi Arabika id=1 harga 23000 x 2 = 46000, bayar 20000) -> 400
        r_bayar_kurang = self.client.post(
            "/api/transaksi",
            json={"items": [{"barang_id": 1, "jumlah": 2}], "uang_bayar": 20000},
        )
        self.assertEqual(r_bayar_kurang.status_code, 400)

        # Transaksi valid 1 & 2 berturut-turut (uji kode transaksi unik & potongan stok akurat)
        r_trx1 = self.client.post(
            "/api/transaksi",
            json={"items": [{"barang_id": 1, "jumlah": 2}, {"barang_id": 3, "jumlah": 1}], "uang_bayar": 60000},
        )
        self.assertEqual(r_trx1.status_code, 200)
        trx1 = r_trx1.get_json()["transaksi"]
        self.assertEqual(trx1["total_harga"], 53000)  # (23000*2) + 7000
        self.assertEqual(trx1["kembalian"], 7000)

        r_trx2 = self.client.post(
            "/api/transaksi",
            json={"items": [{"barang_id": 1, "jumlah": 1}], "uang_bayar": 0},  # uang pas
        )
        self.assertEqual(r_trx2.status_code, 200)
        trx2 = r_trx2.get_json()["transaksi"]
        self.assertNotEqual(trx1["kode_transaksi"], trx2["kode_transaksi"])

        # Verifikasi stok Kopi Arabika (awal 12 - 2 - 1 = 9)
        barang_list = self.client.get("/api/barang").get_json()["data"]
        kopi = next(b for b in barang_list if b["id"] == 1)
        self.assertEqual(kopi["stok"], 9)

    # --------------------------------------------------------------------------
    # RF-06: Riwayat & Detail Transaksi
    # --------------------------------------------------------------------------
    def test_bb_10_riwayat_dan_detail_transaksi(self):
        self._login("kasir", "123456", "karyawan")
        r_list = self.client.get("/api/riwayat")
        self.assertEqual(r_list.status_code, 200)
        self.assertGreaterEqual(len(r_list.get_json()["data"]), 5)

        r_det = self.client.get("/api/riwayat/1")
        self.assertEqual(r_det.status_code, 200)
        self.assertGreaterEqual(len(r_det.get_json()["data"]["items"]), 1)

        r_404 = self.client.get("/api/riwayat/99999")
        self.assertEqual(r_404.status_code, 404)

    # --------------------------------------------------------------------------
    # RF-07, RF-08, RF-09, RF-10, RF-11 + NFR-04 (Hak Akses Karyawan vs Pemilik)
    # --------------------------------------------------------------------------
    def test_bb_11_pembatasan_hak_akses_karyawan_nfr04(self):
        self._login("kasir", "123456", "karyawan")
        for url in (
            "/api/prediksi-stok",
            "/api/rekomendasi-harga",
            "/api/laporan",
            "/api/laporan/csv",
        ):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 403, f"Karyawan seharusnya ditolak pada {url}")

        r_pay = self.client.post("/api/payment/sandbox/create", json={"paket_id": "bulanan", "metode": "QRIS"})
        self.assertEqual(r_pay.status_code, 403)

    def test_bb_12_prediksi_stok_dan_rekomendasi_harga_ai_pemilik(self):
        self._login("cindy", "123456", "pemilik")

        # RF-07: Prediksi stok
        r_pred = self.client.get("/api/prediksi-stok")
        self.assertEqual(r_pred.status_code, 200)
        data_pred = r_pred.get_json()["data"]
        self.assertEqual(len(data_pred), 6)
        self.assertEqual(data_pred[0]["status"], "Segera Restock")  # Keripik Pisang stok 0

        # RF-08: Rekomendasi harga & simulasi tidak mengubah DB
        r_rec = self.client.get("/api/rekomendasi-harga?strategi=maks_laba")
        self.assertEqual(r_rec.status_code, 200)
        r_sim = self.client.get("/api/simulasi-harga?barang_id=1&margin=40")
        self.assertEqual(r_sim.status_code, 200)
        self.assertEqual(r_sim.get_json()["data"]["margin_aktif"], 40)

        # RF-09: Simpan penyesuaian harga
        r_bad_price = self.client.post(
            "/api/rekomendasi-harga/simpan",
            json={"barang_id": 1, "harga_modal": 18000, "harga_baru": 0, "harga_rekomendasi": 24000},
        )
        self.assertEqual(r_bad_price.status_code, 400)

        r_save = self.client.post(
            "/api/rekomendasi-harga/simpan",
            json={
                "barang_id": 1,
                "harga_modal": 18000,
                "harga_baru": 24500,
                "harga_rekomendasi": 24500,
                "alasan": "Terapkan saran AI",
            },
        )
        self.assertEqual(r_save.status_code, 200)

        # Pastikan harga tersimpan di DB & tercatat di riwayat_harga
        r_rec_after = self.client.get("/api/rekomendasi-harga").get_json()
        kopi = next(d for d in r_rec_after["data"] if d["barang_id"] == 1)
        self.assertEqual(kopi["harga_sekarang"], 24500)
        self.assertGreaterEqual(len(r_rec_after["riwayat"]), 1)

    def test_bb_13_laporan_penjualan_dan_ekspor_csv(self):
        self._login("cindy", "123456", "pemilik")

        r_lap = self.client.get("/api/laporan?kategori=Minuman")
        self.assertEqual(r_lap.status_code, 200)
        body = r_lap.get_json()
        self.assertGreater(body["ringkasan"]["total_pendapatan"], 0)
        self.assertGreater(body["ringkasan"]["total_laba"], 0)

        r_csv = self.client.get("/api/laporan/csv")
        self.assertEqual(r_csv.status_code, 200)
        self.assertIn("text/csv", r_csv.content_type)
        csv_text = r_csv.get_data(as_text=True)
        self.assertIn("Kode;Tanggal;Kasir;Nama Barang", csv_text)

    # --------------------------------------------------------------------------
    # Payment Gateway Midtrans Sandbox (ReStora Pro)
    # --------------------------------------------------------------------------
    def test_bb_14_payment_gateway_midtrans_sandbox_lengkap(self):
        self._login("cindy", "123456", "pemilik")

        # Cek konfigurasi sandbox & healthcheck
        self.assertEqual(self.client.get("/api/payment/sandbox/config").get_json()["environment"], "sandbox")
        self.assertTrue(self.client.get("/api/health").get_json()["ok"])

        # Buat order invalid -> 400
        r_bad = self.client.post("/api/payment/sandbox/create", json={"paket_id": "invalid", "metode": "QRIS"})
        self.assertEqual(r_bad.status_code, 400)

        # Buat order valid 1 -> simulasi GAGAL (deny) -> Pro TIDAK boleh aktif
        r_order1 = self.client.post("/api/payment/sandbox/create", json={"paket_id": "bulanan", "metode": "VA BCA"})
        self.assertEqual(r_order1.status_code, 201)
        oid1 = r_order1.get_json()["order_id"]

        r_deny = self.client.post(
            "/api/payment/sandbox/verify",
            json={"order_id": oid1, "status_simulasi": "deny"},
        )
        self.assertEqual(r_deny.status_code, 400)
        self.assertFalse(r_deny.get_json()["is_pro"])

        # Buat order valid 2 -> simulasi BERHASIL (settlement) -> Pro AKTIF
        r_order2 = self.client.post("/api/payment/sandbox/create", json={"paket_id": "tahunan", "metode": "QRIS"})
        self.assertEqual(r_order2.status_code, 201)
        oid2 = r_order2.get_json()["order_id"]

        r_settle = self.client.post(
            "/api/payment/sandbox/verify",
            json={"order_id": oid2, "status_simulasi": "settlement"},
        )
        self.assertEqual(r_settle.status_code, 200)
        settle_body = r_settle.get_json()
        self.assertTrue(settle_body["is_pro"])
        self.assertEqual(settle_body["pro_plan"]["kodeInvoice"], oid2)

        # Uji Webhook Midtrans Sandbox dengan verifikasi SHA-512
        os.environ["MIDTRANS_SERVER_KEY"] = "SB-Mid-server-TESTKEY123"
        try:
            r_hook_bad = self.client.post(
                "/api/payment/sandbox/webhook",
                json={
                    "order_id": oid2,
                    "status_code": "200",
                    "gross_amount": "490000.00",
                    "signature_key": "SIGNATURE-PALSU",
                    "transaction_status": "settlement",
                },
            )
            self.assertEqual(r_hook_bad.status_code, 403)

            valid_sig = hitung_signature_midtrans(oid2, "200", "490000.00", "SB-Mid-server-TESTKEY123")
            r_hook_ok = self.client.post(
                "/api/payment/sandbox/webhook",
                json={
                    "order_id": oid2,
                    "status_code": "200",
                    "gross_amount": "490000.00",
                    "signature_key": valid_sig,
                    "transaction_status": "settlement",
                },
            )
            self.assertEqual(r_hook_ok.status_code, 200)
        finally:
            os.environ["MIDTRANS_SERVER_KEY"] = ""

        # Riwayat transaksi sandbox tercatat
        r_riwayat = self.client.get("/api/payment/sandbox/riwayat")
        self.assertEqual(r_riwayat.status_code, 200)
        self.assertEqual(len(r_riwayat.get_json()["data"]), 2)

        # Reset ke Basic
        r_reset = self.client.post("/api/langganan", json={"aksi": "reset"})
        self.assertEqual(r_reset.status_code, 200)
        self.assertFalse(r_reset.get_json()["is_pro"])

    # --------------------------------------------------------------------------
    # RF-12: Logout
    # --------------------------------------------------------------------------
    def test_bb_15_logout_mengakhiri_sesi(self):
        self._login("cindy", "123456", "pemilik")
        r_out = self.client.post("/api/logout")
        self.assertEqual(r_out.status_code, 200)
        self.assertIsNone(self.client.get("/api/me").get_json()["user"])
        self.assertEqual(self.client.get("/api/dashboard").status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
