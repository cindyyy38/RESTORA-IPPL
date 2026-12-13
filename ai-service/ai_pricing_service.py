# ==============================================================================
# ai-service/ai_pricing_service.py — Layanan AI Prediksi Stok & Rekomendasi Harga
# ==============================================================================
# Mengacu pada Dokumen SRS ReStora (docs/SRS_11241023.pdf):
#   - RF-07 / UC-7 : Prediksi Kebutuhan Stok (Moving Average 7 hari terakhir)
#   - RF-08 / UC-8 : Rekomendasi Harga Jual (Rule-Based AI + Benchmark Kategori)
#   - Batasan 3 & 4: Hasil AI hanya bahan pertimbangan, tidak mengubah harga otomatis.
#
# Catatan untuk presentasi:
#   1. bulatkan_harga()           -> Merapikan angka harga retail (kelipatan Rp100 / Rp500).
#   2. hitung_prediksi_stok()     -> Menghitung estimasi hari habis & saran jumlah restock.
#   3. hitung_rekomendasi_harga() -> Menghitung margin & saran harga jual sesuai kategori,
#                                    strategi harga, kondisi stok, dan penjualan 7 hari.

import math

# Benchmark margin keuntungan standar (%) per kategori barang retail
MARGIN_KATEGORI = {
    "Minuman": 30,
    "Makanan": 28,
    "Snack": 25,
    "Sembako": 15,
    "Lainnya": 25,
}

# Penyesuaian margin (%) berdasarkan pilihan strategi harga
PENYESUAIAN_STRATEGI = {
    "seimbang": 0,      # Seimbang antara laba dan daya saing (Default AI)
    "cepat_laku": -8,   # Harga lebih kompetitif agar cepat terjual
    "maks_laba": 10,    # Margin lebih tinggi untuk memaksimalkan keuntungan
}


def bulatkan_harga(harga):
    """Membulatkan harga ke angka retail yang rapi (kelipatan Rp500 atau Rp100)."""
    if harga <= 0:
        return 0
    if harga >= 10000:
        return int(math.ceil(harga / 500.0) * 500)
    return int(math.ceil(harga / 100.0) * 100)


def hitung_prediksi_stok(barang, total_terjual_7_hari):
    """
    Menganalisis stok dan riwayat penjualan 7 hari terakhir untuk menghasilkan
    prediksi kebutuhan stok dan waktu restock (RF-07 / UC-7).
    """
    stok = int(barang.get("stok", 0))
    stok_min = int(barang.get("stok_minimum", 5))
    terjual = int(total_terjual_7_hari or 0)

    # Rata-rata penjualan per hari (Moving Average 7 hari)
    rata_harian = round(terjual / 7.0, 2)

    # Estimasi berapa hari lagi stok akan habis
    if stok <= 0:
        estimasi_hari = 0
        estimasi_teks = "Habis hari ini"
    elif rata_harian > 0:
        estimasi_hari = int(math.floor(stok / rata_harian))
        estimasi_teks = f"± {estimasi_hari} hari lagi"
    else:
        estimasi_hari = 99
        estimasi_teks = "> 14 hari (penjualan lambat)"

    # Target stok ideal: cukup untuk kebutuhan 7 hari ke depan + cadangan batas minimum.
    # Jika penjualan 7 hari = 0 (lambat), cukup penuhi sampai batas minimum agar tidak menumpuk.
    kebutuhan_7_hari = int(math.ceil(rata_harian * 7))
    target_stok_ideal = (kebutuhan_7_hari + stok_min) if terjual > 0 else stok_min
    saran_restock = max(0, target_stok_ideal - stok)

    # Tentukan status urgensi dan ringkasan singkat (1 kalimat)
    if stok <= 0:
        status = "Segera Restock"
        level = "merah"
        ringkasan = f"Stok habis. Disarankan segera restock {saran_restock} unit."
    elif stok <= stok_min or estimasi_hari <= 3:
        status = "Perlu Restock"
        level = "kuning"
        ringkasan = f"Stok menipis ({estimasi_teks}). Siapkan restock {saran_restock} unit."
    else:
        status = "Stok Aman"
        level = "hijau"
        saran_restock = 0
        ringkasan = f"Persediaan aman untuk kebutuhan minggu ini ({estimasi_teks})."

    return {
        "barang_id": barang["id"],
        "nama_barang": barang["nama_barang"],
        "kategori": barang["kategori"],
        "stok": stok,
        "stok_minimum": stok_min,
        "terjual_7_hari": terjual,
        "rata_harian": rata_harian,
        "estimasi_hari": estimasi_hari,
        "estimasi_teks": estimasi_teks,
        "saran_restock": saran_restock,
        "status": status,
        "level": level,
        "ringkasan": ringkasan,
    }


def hitung_rekomendasi_harga(barang, total_terjual_7_hari, strategi="seimbang", margin_simulasi=None):
    """
    Menganalisis data barang (modal, kategori, harga sekarang), stok, dan
    penjualan untuk menghasilkan rekomendasi harga jual AI (RF-08 / UC-8).
    """
    kategori = barang.get("kategori", "Lainnya")
    modal = int(barang.get("harga_modal", 0))
    harga_sekarang = int(barang.get("harga_jual", 0))
    stok = int(barang.get("stok", 0))
    stok_min = int(barang.get("stok_minimum", 5))
    terjual = int(total_terjual_7_hari or 0)

    # 1. Margin dasar dari kategori
    margin_dasar = MARGIN_KATEGORI.get(kategori, 25)

    # 2. Penyesuaian dari strategi yang dipilih
    if strategi not in PENYESUAIAN_STRATEGI:
        strategi = "seimbang"
    penyesuaian_strat = PENYESUAIAN_STRATEGI[strategi]

    # 3. Faktor AI berbasis data penjualan & kondisi stok
    faktor_ai = 0
    catatan_faktor = "Permintaan stabil"

    if terjual >= 5:
        faktor_ai += 3
        catatan_faktor = f"Produk laris ({terjual} terjual/7 hari)"
    elif terjual == 0 and stok > stok_min * 2:
        faktor_ai -= 3
        catatan_faktor = "Stok tinggi, disarankan harga kompetitif"
    elif stok <= stok_min and terjual > 0:
        faktor_ai += 2
        catatan_faktor = "Stok terbatas dengan permintaan aktif"

    # Margin rekomendasi murni dari AI (dibatasi 10% - 60% agar wajar)
    margin_ai = max(10, min(60, margin_dasar + penyesuaian_strat + faktor_ai))

    # Jika user menggeser slider simulasi, gunakan nilai margin simulasi untuk hitung preview
    if margin_simulasi is not None:
        margin_aktif = max(5, min(70, int(margin_simulasi)))
    else:
        margin_aktif = margin_ai

    harga_rekomendasi = bulatkan_harga(modal * (1 + margin_aktif / 100.0))
    estimasi_laba = max(0, harga_rekomendasi - modal)

    # Margin aktual dari harga jual saat ini
    if modal > 0 and harga_sekarang > 0:
        margin_sekarang = round(((harga_sekarang - modal) / modal) * 100, 1)
    else:
        margin_sekarang = 0.0

    # Status perbandingan harga saat ini vs rekomendasi AI
    if harga_sekarang <= 0:
        status_harga = "Belum Diatur"
        level_harga = "merah"
    elif harga_sekarang < modal:
        status_harga = "Di Bawah Modal"
        level_harga = "merah"
    elif abs(harga_sekarang - harga_rekomendasi) <= 500 or harga_sekarang >= harga_rekomendasi:
        status_harga = "Sudah Optimal"
        level_harga = "hijau"
    else:
        status_harga = "Bisa Dioptimalkan"
        level_harga = "kuning"

    # Ringkasan singkat 1 baris (sesuai preferensi user agar tidak terlalu banyak kalimat)
    ringkasan = f"{catatan_faktor}. Benchmark AI ({kategori}): margin {margin_ai}%."

    return {
        "barang_id": barang["id"],
        "nama_barang": barang["nama_barang"],
        "kategori": kategori,
        "harga_modal": modal,
        "harga_sekarang": harga_sekarang,
        "stok": stok,
        "terjual_7_hari": terjual,
        "strategi": strategi,
        "margin_ai": margin_ai,
        "margin_aktif": margin_aktif,
        "margin_sekarang": margin_sekarang,
        "harga_rekomendasi": harga_rekomendasi,
        "estimasi_laba": estimasi_laba,
        "status_harga": status_harga,
        "level_harga": level_harga,
        "ringkasan": ringkasan,
    }
