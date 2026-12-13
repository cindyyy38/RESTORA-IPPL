# ==============================================================================
# tests/test_whitebox.py — Pengujian White Box (Basis Path & Branch Coverage)
# ==============================================================================
# Mata Kuliah : Implementasi Perangkat Lunak (IPPL)
# Mahasiswa   : Cindy Aulia Renita (11241023)
# Aplikasi    : ReStora
# Jalankan    : python -m unittest tests/test_whitebox.py -v

import os
import sys
import unittest
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AI_SERVICE_DIR = os.path.join(ROOT_DIR, "ai-service")
for p in (ROOT_DIR, AI_SERVICE_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from ai_pricing_service import (
    bulatkan_harga,
    hitung_prediksi_stok,
    hitung_rekomendasi_harga,
)
from api.helpers import format_tgl, format_tgl_iso
from api.payment import (
    evaluasi_status_pembayaran,
    hitung_signature_midtrans,
    validasi_paket_pembayaran,
)
from config.database import _terjemahkan_sql_ke_sqlite


class TestWhiteBoxBulatkanHarga(unittest.TestCase):
    """Modul 1: bulatkan_harga(harga) — Cyclomatic Complexity V(G) = 3."""

    def test_wb_bh_path1_harga_nol_dan_negatif(self):
        """Path 1: harga <= 0 mengembalikan 0."""
        self.assertEqual(bulatkan_harga(0), 0)
        self.assertEqual(bulatkan_harga(-1500), 0)

    def test_wb_bh_path2_harga_di_bawah_10000_kelipatan_100(self):
        """Path 2: 0 < harga < 10000 dibulatkan ke atas kelipatan Rp100."""
        self.assertEqual(bulatkan_harga(7350), 7400)
        self.assertEqual(bulatkan_harga(8000), 8000)
        self.assertEqual(bulatkan_harga(9901), 10000)

    def test_wb_bh_path3_harga_minimal_10000_kelipatan_500(self):
        """Path 3: harga >= 10000 dibulatkan ke atas kelipatan Rp500."""
        self.assertEqual(bulatkan_harga(10000), 10000)
        self.assertEqual(bulatkan_harga(12100), 12500)
        self.assertEqual(bulatkan_harga(23400), 23500)


class TestWhiteBoxPrediksiStok(unittest.TestCase):
    """Modul 2: hitung_prediksi_stok(barang, total_terjual_7_hari) — V(G) = 6."""

    def _barang(self, stok, stok_min=5):
        return {
            "id": 1,
            "nama_barang": "Kopi Arabika",
            "kategori": "Minuman",
            "stok": stok,
            "stok_minimum": stok_min,
        }

    def test_wb_ps_path1_stok_habis(self):
        """Path 1: stok <= 0 -> estimasi 0 hari, status Segera Restock (merah)."""
        hasil = hitung_prediksi_stok(self._barang(stok=0, stok_min=5), total_terjual_7_hari=14)
        self.assertEqual(hasil["estimasi_hari"], 0)
        self.assertEqual(hasil["status"], "Segera Restock")
        self.assertEqual(hasil["level"], "merah")
        self.assertGreater(hasil["saran_restock"], 0)

    def test_wb_ps_path2_stok_menipis_dengan_penjualan(self):
        """Path 2: 0 < stok <= stok_min dan rata_harian > 0 -> Perlu Restock (kuning)."""
        hasil = hitung_prediksi_stok(self._barang(stok=4, stok_min=8), total_terjual_7_hari=7)
        self.assertEqual(hasil["estimasi_hari"], 4)
        self.assertEqual(hasil["status"], "Perlu Restock")
        self.assertEqual(hasil["level"], "kuning")
        self.assertGreater(hasil["saran_restock"], 0)

    def test_wb_ps_path3_stok_di_atas_min_tapi_estimasi_3_hari(self):
        """Path 3: stok > stok_min namun estimasi_hari <= 3 -> Perlu Restock (kuning)."""
        hasil = hitung_prediksi_stok(self._barang(stok=9, stok_min=5), total_terjual_7_hari=21)
        self.assertEqual(hasil["estimasi_hari"], 3)
        self.assertEqual(hasil["status"], "Perlu Restock")
        self.assertEqual(hasil["level"], "kuning")
        self.assertGreater(hasil["saran_restock"], 0)

    def test_wb_ps_path4_stok_aman_dengan_penjualan(self):
        """Path 4: stok > stok_min dan estimasi_hari > 3 -> Stok Aman (hijau), saran 0."""
        hasil = hitung_prediksi_stok(self._barang(stok=30, stok_min=5), total_terjual_7_hari=7)
        self.assertGreater(hasil["estimasi_hari"], 3)
        self.assertEqual(hasil["status"], "Stok Aman")
        self.assertEqual(hasil["level"], "hijau")
        self.assertEqual(hasil["saran_restock"], 0)

    def test_wb_ps_path5_stok_aman_tanpa_penjualan(self):
        """Path 5: stok > stok_min dan terjual == 0 -> estimasi 99, Stok Aman (hijau)."""
        hasil = hitung_prediksi_stok(self._barang(stok=20, stok_min=5), total_terjual_7_hari=0)
        self.assertEqual(hasil["estimasi_hari"], 99)
        self.assertEqual(hasil["status"], "Stok Aman")
        self.assertEqual(hasil["level"], "hijau")
        self.assertEqual(hasil["saran_restock"], 0)

    def test_wb_ps_path6_stok_menipis_tanpa_penjualan(self):
        """Path 6: 0 < stok <= stok_min dan terjual == 0 -> estimasi 99, Perlu Restock (kuning)."""
        hasil = hitung_prediksi_stok(self._barang(stok=3, stok_min=5), total_terjual_7_hari=0)
        self.assertEqual(hasil["estimasi_hari"], 99)
        self.assertEqual(hasil["status"], "Perlu Restock")
        self.assertEqual(hasil["level"], "kuning")
        self.assertEqual(hasil["saran_restock"], 2)


class TestWhiteBoxRekomendasiHarga(unittest.TestCase):
    """Modul 3: hitung_rekomendasi_harga(...) — Cyclomatic Complexity V(G) = 11."""

    def _barang(self, kategori="Minuman", modal=10000, jual=13000, stok=10, stok_min=5):
        return {
            "id": 1,
            "nama_barang": "Kopi Gula Aren",
            "kategori": kategori,
            "harga_modal": modal,
            "harga_jual": jual,
            "stok": stok,
            "stok_minimum": stok_min,
        }

    def test_wb_rh_path1_strategi_invalid_fallback_seimbang(self):
        """Path 1: strategi tidak dikenal otomatis fallback ke 'seimbang'."""
        res = hitung_rekomendasi_harga(self._barang(), total_terjual_7_hari=2, strategi="ngawur")
        self.assertEqual(res["strategi"], "seimbang")
        self.assertEqual(res["margin_ai"], 30)

    def test_wb_rh_path2_produk_laris_tambah_3_persen(self):
        """Path 2: terjual >= 5 menambah faktor AI +3%."""
        res = hitung_rekomendasi_harga(self._barang(kategori="Minuman"), total_terjual_7_hari=6, strategi="seimbang")
        self.assertEqual(res["margin_ai"], 33)
        self.assertIn("Produk laris", res["ringkasan"])

    def test_wb_rh_path3_stok_tinggi_tanpa_penjualan_kurang_3_persen(self):
        """Path 3: terjual == 0 dan stok > stok_min * 2 menurunkan margin -3%."""
        res = hitung_rekomendasi_harga(
            self._barang(kategori="Snack", stok=25, stok_min=5),
            total_terjual_7_hari=0,
            strategi="seimbang",
        )
        self.assertEqual(res["margin_ai"], 22)
        self.assertIn("Stok tinggi", res["ringkasan"])

    def test_wb_rh_path4_stok_terbatas_permintaan_aktif_tambah_2_persen(self):
        """Path 4: stok <= stok_min dan 0 < terjual < 5 menambah +2%."""
        res = hitung_rekomendasi_harga(
            self._barang(kategori="Makanan", stok=4, stok_min=5),
            total_terjual_7_hari=3,
            strategi="seimbang",
        )
        self.assertEqual(res["margin_ai"], 30)
        self.assertIn("Stok terbatas", res["ringkasan"])

    def test_wb_rh_path5_strategi_cepat_laku_dan_maks_laba(self):
        """Path 5: strategi cepat_laku (-8%) dan maks_laba (+10%) + batas clamping 10%-60%."""
        cepat = hitung_rekomendasi_harga(self._barang(kategori="Sembako"), 0, strategi="cepat_laku")
        maks = hitung_rekomendasi_harga(self._barang(kategori="Minuman"), 10, strategi="maks_laba")
        self.assertEqual(cepat["margin_ai"], 10)  # 15 - 8 = 7 -> clamp ke 10
        self.assertEqual(maks["margin_ai"], 43)   # 30 + 10 + 3 = 43

    def test_wb_rh_path6_margin_simulasi_slider_dan_clamping(self):
        """Path 6: margin_simulasi dipakai untuk hitung preview dengan batas 5%-70%."""
        res_low = hitung_rekomendasi_harga(self._barang(modal=10000), 0, margin_simulasi=1)
        res_high = hitung_rekomendasi_harga(self._barang(modal=10000), 0, margin_simulasi=99)
        self.assertEqual(res_low["margin_aktif"], 5)
        self.assertEqual(res_high["margin_aktif"], 70)
        self.assertEqual(res_high["harga_rekomendasi"], 17000)

    def test_wb_rh_path7_status_belum_diatur_dan_modal_nol(self):
        """Path 7: harga_jual <= 0 -> status Belum Diatur (merah), margin_sekarang 0.0."""
        res = hitung_rekomendasi_harga(self._barang(modal=0, jual=0), 0)
        self.assertEqual(res["margin_sekarang"], 0.0)
        self.assertEqual(res["status_harga"], "Belum Diatur")
        self.assertEqual(res["level_harga"], "merah")

    def test_wb_rh_path8_status_di_bawah_modal(self):
        """Path 8: 0 < harga_jual < modal -> status Di Bawah Modal (merah)."""
        res = hitung_rekomendasi_harga(self._barang(modal=10000, jual=8000), 0)
        self.assertEqual(res["status_harga"], "Di Bawah Modal")
        self.assertEqual(res["level_harga"], "merah")

    def test_wb_rh_path9_status_sudah_optimal(self):
        """Path 9: harga_jual >= harga_rekomendasi atau selisih <= 500 -> Sudah Optimal (hijau)."""
        res = hitung_rekomendasi_harga(self._barang(kategori="Minuman", modal=10000, jual=13000), 2)
        self.assertEqual(res["status_harga"], "Sudah Optimal")
        self.assertEqual(res["level_harga"], "hijau")

    def test_wb_rh_path10_status_bisa_dioptimalkan(self):
        """Path 10: modal <= harga_jual < harga_rekomendasi - 500 -> Bisa Dioptimalkan (kuning)."""
        res = hitung_rekomendasi_harga(self._barang(kategori="Minuman", modal=10000, jual=11000), 2)
        self.assertEqual(res["status_harga"], "Bisa Dioptimalkan")
        self.assertEqual(res["level_harga"], "kuning")


class TestWhiteBoxPaymentSandbox(unittest.TestCase):
    """Modul 4: api/payment.py — Validasi Paket, Evaluasi Status & Signature SHA-512."""

    def test_wb_pay_validasi_paket_dan_metode(self):
        """Path 1-3: validasi_paket_pembayaran (paket invalid, metode invalid, keduanya valid)."""
        ok1, _, _, msg1 = validasi_paket_pembayaran("gratis", "QRIS")
        self.assertFalse(ok1)
        self.assertIn("tidak valid", msg1)

        ok2, _, _, msg2 = validasi_paket_pembayaran("bulanan", "BITCOIN")
        self.assertFalse(ok2)
        self.assertIn("tidak didukung", msg2)

        ok3, paket, metode, _ = validasi_paket_pembayaran("tahunan", "VA BCA")
        self.assertTrue(ok3)
        self.assertEqual(paket["harga"], 490000)
        self.assertEqual(metode["channel_midtrans"], ["bca_va"])

    def test_wb_pay_evaluasi_status_seluruh_cabang(self):
        """Path 1-6: evaluasi_status_pembayaran (settlement, capture, pending, deny, expire, cancel, invalid)."""
        self.assertEqual(evaluasi_status_pembayaran("settlement")[:2], (True, "settlement"))
        self.assertEqual(evaluasi_status_pembayaran("capture")[:2], (True, "settlement"))
        self.assertEqual(evaluasi_status_pembayaran("pending")[:2], (False, "pending"))
        self.assertEqual(evaluasi_status_pembayaran("deny")[:2], (False, "deny"))
        self.assertEqual(evaluasi_status_pembayaran("failure")[:2], (False, "deny"))
        self.assertEqual(evaluasi_status_pembayaran("expire")[:2], (False, "expire"))
        self.assertEqual(evaluasi_status_pembayaran("cancel")[:2], (False, "cancel"))
        self.assertEqual(evaluasi_status_pembayaran("aneh")[:2], (False, "invalid"))

    def test_wb_pay_signature_sha512_midtrans(self):
        """Verifikasi deterministik SHA-512 webhook Midtrans."""
        sig1 = hitung_signature_midtrans("RESTORA-SB-001", "200", "49000.00", "SB-Mid-server-test")
        sig2 = hitung_signature_midtrans("RESTORA-SB-001", "200", "49000.00", "SB-Mid-server-test")
        sig_wrong = hitung_signature_midtrans("RESTORA-SB-001", "200", "49000.00", "KUNCI-SALAH")
        self.assertEqual(len(sig1), 128)
        self.assertEqual(sig1, sig2)
        self.assertNotEqual(sig1, sig_wrong)


class TestWhiteBoxHelpersDanDatabaseAdapter(unittest.TestCase):
    """Modul 5: api/helpers.py & config/database.py SQLite SQL translator."""

    def test_wb_format_tanggal(self):
        self.assertEqual(format_tgl(None), "-")
        self.assertEqual(format_tgl("2026-12-03 14:30:00"), "03 Des 2026, 14:30")
        self.assertEqual(format_tgl("format-bebas"), "format-bebas")
        self.assertEqual(format_tgl(datetime(2026, 11, 30, 9, 5)), "30 Nov 2026, 09:05")
        self.assertEqual(format_tgl_iso(None), "")
        self.assertEqual(format_tgl_iso("2026-12-03 14:30:00"), "2026-12-03")
        self.assertEqual(format_tgl_iso(datetime(2026, 12, 3, 9, 5)), "2026-12-03")

    def test_wb_terjemahkan_sql_ke_sqlite(self):
        q1 = _terjemahkan_sql_ke_sqlite("SELECT * FROM barang WHERE id = %s FOR UPDATE")
        self.assertIn("?", q1)
        self.assertNotIn("FOR UPDATE", q1)

        q2 = _terjemahkan_sql_ke_sqlite("WHERE t.tanggal >= NOW() - INTERVAL 7 DAY")
        self.assertIn("datetime('now', 'localtime', '-7 days')", q2)

        q3 = _terjemahkan_sql_ke_sqlite("SELECT GROUP_CONCAT(dt.nama_barang SEPARATOR ', ') FROM dt")
        self.assertIn("GROUP_CONCAT(dt.nama_barang, ', ')", q3)

        q4 = _terjemahkan_sql_ke_sqlite("WHERE DATE(tanggal) = CURDATE()")
        self.assertIn("date('now', 'localtime')", q4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
