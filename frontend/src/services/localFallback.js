// ==============================================================================
// localFallback.js — Penyimpanan Lokal Browser (Mode Cadangan / Deploy Statis)
// ==============================================================================
// Dipakai otomatis oleh api.js HANYA ketika server backend Python Flask tidak
// sedang menyala (misalnya saat membuka file index.html langsung atau deploy
// statis di Netlify Drop / GitHub Pages).

export const KATEGORI_LIST = ['Minuman', 'Makanan', 'Snack', 'Sembako', 'Lainnya']

const STORAGE_KEYS = {
  users: 'restora_v2_users',
  session: 'restora_v2_session',
  barang: 'restora_v2_barang',
  transaksi: 'restora_v2_transaksi',
  riwayatHarga: 'restora_v2_riwayat_harga',
  sandboxOrders: 'restora_v2_sandbox_orders'
}

const MARGIN_KATEGORI = {
  Minuman: 30,
  Makanan: 28,
  Snack: 25,
  Sembako: 15,
  Lainnya: 25
}

const PENYESUAIAN_STRATEGI = {
  seimbang: 0,
  cepat_laku: -8,
  maks_laba: 10
}

const KATALOG_PAKET_SANDBOX = {
  bulanan: { id: 'bulanan', nama: 'ReStora Pro Bulanan', harga: 49000, durasi_hari: 30 },
  tahunan: { id: 'tahunan', nama: 'ReStora Pro Tahunan', harga: 490000, durasi_hari: 365 }
}

const METODE_SANDBOX_LOKAL = {
  QRIS: {
    kode_bayar: 'NMID-ID2026RESTORA01',
    instruksi: 'Scan QR melalui aplikasi e-wallet/m-banking atau Midtrans Payment Simulator.'
  },
  'Kartu Kredit / Debit': {
    kode_bayar: '4811-1111-XXXX-1114',
    instruksi: 'Masukkan detail kartu Visa/Mastercard uji coba melalui Midtrans Sandbox.'
  },
  'VA BCA': {
    kode_bayar: '70012011241023',
    instruksi: 'Bayar nomor VA BCA melalui m-BCA, KlikBCA, atau Midtrans Payment Simulator.'
  },
  'VA BRI': {
    kode_bayar: '88810011241023',
    instruksi: 'Bayar nomor BRIVA melalui BRImo, ATM BRI, atau Midtrans Payment Simulator.'
  },
  'VA BNI': {
    kode_bayar: '98801011241023',
    instruksi: 'Bayar nomor VA BNI melalui BNI Mobile Banking atau Midtrans Payment Simulator.'
  },
  'VA Mandiri': {
    kode_bayar: '70012-11241023',
    instruksi: 'Bayar kode tagihan melalui Livin by Mandiri atau Midtrans Payment Simulator.'
  },
  'VA Permata': {
    kode_bayar: '85620011241023',
    instruksi: 'Bayar nomor VA Permata melalui PermataMobile X atau Midtrans Payment Simulator.'
  },
  'VA BSI': {
    kode_bayar: '90012011241023',
    instruksi: 'Bayar nomor VA BSI melalui BSI Mobile atau Midtrans Payment Simulator.'
  }
}

// Data awal contoh (sama persis dengan seed database/restora.sql)
const DEFAULT_USERS = [
  { id: 1, nama: 'Cindy Aulia Renita', username: 'cindy', email: 'cindy@restora.com', password: '123456', role: 'pemilik' },
  { id: 2, nama: 'Kasir Toko', username: 'kasir', email: 'kasir@restora.com', password: '123456', role: 'karyawan' }
]

const DEFAULT_BARANG = [
  { id: 1, nama_barang: 'Kopi Arabika', kategori: 'Minuman', harga_modal: 18000, harga_jual: 23000, stok: 12, stok_minimum: 8 },
  { id: 2, nama_barang: 'Teh Melati', kategori: 'Minuman', harga_modal: 7000, harga_jual: 9500, stok: 4, stok_minimum: 8 },
  { id: 3, nama_barang: 'Roti Cokelat', kategori: 'Makanan', harga_modal: 5000, harga_jual: 7000, stok: 22, stok_minimum: 10 },
  { id: 4, nama_barang: 'Keripik Pisang', kategori: 'Snack', harga_modal: 9000, harga_jual: 12000, stok: 0, stok_minimum: 5 },
  { id: 5, nama_barang: 'Susu UHT', kategori: 'Minuman', harga_modal: 6000, harga_jual: 8500, stok: 15, stok_minimum: 6 },
  { id: 6, nama_barang: 'Kopi Gula Aren', kategori: 'Minuman', harga_modal: 8000, harga_jual: 11000, stok: 6, stok_minimum: 8 }
]

function nowDateStr(daysAgo = 0) {
  const d = new Date()
  d.setDate(d.getDate() - daysAgo)
  const bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return {
    teks: `${String(d.getDate()).padStart(2, '0')} ${bulan[d.getMonth()]} ${d.getFullYear()}, ${hh}:${mm}`,
    iso: d.toISOString().slice(0, 10),
    ts: d.getTime()
  }
}

function buatTransaksiAwal() {
  const d4 = nowDateStr(4)
  const d3 = nowDateStr(3)
  const d2 = nowDateStr(2)
  const d1 = nowDateStr(1)
  const d0 = nowDateStr(0)
  return [
    {
      id: 5, kode_transaksi: 'TRX-20261130-001', nama_kasir: 'Kasir Toko',
      tanggal_teks: d0.teks, tanggal_iso: d0.iso, timestamp: d0.ts,
      total_harga: 36000, uang_bayar: 50000, kembalian: 14000,
      items: [
        { barang_id: 2, nama_barang: 'Teh Melati', kategori: 'Minuman', harga_modal: 7000, harga_satuan: 9500, jumlah: 2, subtotal: 19000 },
        { barang_id: 5, nama_barang: 'Susu UHT', kategori: 'Minuman', harga_modal: 6000, harga_satuan: 8500, jumlah: 2, subtotal: 17000 }
      ]
    },
    {
      id: 4, kode_transaksi: 'TRX-20261129-001', nama_kasir: 'Kasir Toko',
      tanggal_teks: d1.teks, tanggal_iso: d1.iso, timestamp: d1.ts,
      total_harga: 55000, uang_bayar: 100000, kembalian: 45000,
      items: [
        { barang_id: 6, nama_barang: 'Kopi Gula Aren', kategori: 'Minuman', harga_modal: 8000, harga_satuan: 11000, jumlah: 5, subtotal: 55000 }
      ]
    },
    {
      id: 3, kode_transaksi: 'TRX-20261128-001', nama_kasir: 'Cindy Aulia Renita',
      tanggal_teks: d2.teks, tanggal_iso: d2.iso, timestamp: d2.ts,
      total_harga: 69000, uang_bayar: 70000, kembalian: 1000,
      items: [
        { barang_id: 1, nama_barang: 'Kopi Arabika', kategori: 'Minuman', harga_modal: 18000, harga_satuan: 23000, jumlah: 3, subtotal: 69000 }
      ]
    },
    {
      id: 2, kode_transaksi: 'TRX-20261127-001', nama_kasir: 'Kasir Toko',
      tanggal_teks: d3.teks, tanggal_iso: d3.iso, timestamp: d3.ts,
      total_harga: 58000, uang_bayar: 60000, kembalian: 2000,
      items: [
        { barang_id: 1, nama_barang: 'Kopi Arabika', kategori: 'Minuman', harga_modal: 18000, harga_satuan: 23000, jumlah: 2, subtotal: 46000 },
        { barang_id: 4, nama_barang: 'Keripik Pisang', kategori: 'Snack', harga_modal: 9000, harga_satuan: 12000, jumlah: 1, subtotal: 12000 }
      ]
    },
    {
      id: 1, kode_transaksi: 'TRX-20261126-001', nama_kasir: 'Kasir Toko',
      tanggal_teks: d4.teks, tanggal_iso: d4.iso, timestamp: d4.ts,
      total_harga: 42500, uang_bayar: 50000, kembalian: 7500,
      items: [
        { barang_id: 2, nama_barang: 'Teh Melati', kategori: 'Minuman', harga_modal: 7000, harga_satuan: 9500, jumlah: 3, subtotal: 28500 },
        { barang_id: 3, nama_barang: 'Roti Cokelat', kategori: 'Makanan', harga_modal: 5000, harga_satuan: 7000, jumlah: 2, subtotal: 14000 }
      ]
    }
  ]
}

// ==============================================================================
// Helper Baca / Tulis localStorage & Sesi
// ==============================================================================

function readLocal(key, fallbackFactory) {
  try {
    const raw = localStorage.getItem(key)
    if (raw) return JSON.parse(raw)
  } catch {
    // Abaikan jika JSON rusak
  }
  const initial = typeof fallbackFactory === 'function' ? fallbackFactory() : fallbackFactory
  localStorage.setItem(key, JSON.stringify(initial))
  return initial
}

function saveLocal(key, value) {
  localStorage.setItem(key, JSON.stringify(value))
}

export function getLocalSession() {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.session)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function setLocalSession(user) {
  if (user) {
    localStorage.setItem(STORAGE_KEYS.session, JSON.stringify(user))
  } else {
    localStorage.removeItem(STORAGE_KEYS.session)
  }
}

// ==============================================================================
// Logika AI Lokal (Sama persis dengan ai-service/ai_pricing_service.py)
// ==============================================================================

function bulatkanHarga(harga) {
  if (harga <= 0) return 0
  if (harga >= 10000) return Math.ceil(harga / 500) * 500
  return Math.ceil(harga / 100) * 100
}

function hitungPenjualan7HariLokal() {
  const transaksi = readLocal(STORAGE_KEYS.transaksi, buatTransaksiAwal)
  const batas = Date.now() - 7 * 24 * 60 * 60 * 1000
  const map = {}
  for (const t of transaksi) {
    if (!t.timestamp || t.timestamp >= batas) {
      for (const it of t.items || []) {
        map[it.barang_id] = (map[it.barang_id] || 0) + Number(it.jumlah || 0)
      }
    }
  }
  return map
}

export function hitungPrediksiStokLokal(b, terjual7Hari) {
  const stok = Number(b.stok || 0)
  const stokMin = Number(b.stok_minimum || 5)
  const terjual = Number(terjual7Hari || 0)
  const rataHarian = Number((terjual / 7).toFixed(2))

  let estimasiHari = 99
  let estimasiTeks = '> 14 hari'
  if (stok <= 0) {
    estimasiHari = 0
    estimasiTeks = 'Habis hari ini'
  } else if (rataHarian > 0) {
    estimasiHari = Math.floor(stok / rataHarian)
    estimasiTeks = `± ${estimasiHari} hari lagi`
  }

  const kebutuhan7 = Math.ceil(rataHarian * 7)
  const targetIdeal = terjual > 0 ? kebutuhan7 + stokMin : stokMin
  let saranRestock = Math.max(0, targetIdeal - stok)

  let status = 'Stok Aman'
  let level = 'hijau'
  let ringkasan = `Persediaan aman (${estimasiTeks}).`

  if (stok <= 0) {
    status = 'Segera Restock'
    level = 'merah'
    ringkasan = `Stok habis. Disarankan segera restock ${saranRestock} unit.`
  } else if (stok <= stokMin || estimasiHari <= 3) {
    status = 'Perlu Restock'
    level = 'kuning'
    ringkasan = `Stok menipis (${estimasiTeks}). Siapkan restock ${saranRestock} unit.`
  } else {
    saranRestock = 0
  }

  return {
    barang_id: b.id,
    nama_barang: b.nama_barang,
    kategori: b.kategori,
    stok,
    stok_minimum: stokMin,
    terjual_7_hari: terjual,
    rata_harian: rataHarian,
    estimasi_hari: estimasiHari,
    estimasi_teks: estimasiTeks,
    saran_restock: saranRestock,
    status,
    level,
    ringkasan
  }
}

export function hitungRekomendasiHargaLokal(b, terjual7Hari, strategi = 'seimbang', marginSimulasi = null) {
  const kategori = b.kategori || 'Lainnya'
  const modal = Number(b.harga_modal || 0)
  const hargaSekarang = Number(b.harga_jual || 0)
  const stok = Number(b.stok || 0)
  const stokMin = Number(b.stok_minimum || 5)
  const terjual = Number(terjual7Hari || 0)

  const marginDasar = MARGIN_KATEGORI[kategori] ?? 25
  const penyesuaian = PENYESUAIAN_STRATEGI[strategi] ?? 0

  let faktorAi = 0
  let catatanFaktor = 'Permintaan stabil'
  if (terjual >= 5) {
    faktorAi += 3
    catatanFaktor = `Produk laris (${terjual} terjual/7 hari)`
  } else if (terjual === 0 && stok > stokMin * 2) {
    faktorAi -= 3
    catatanFaktor = 'Stok tinggi, disarankan harga kompetitif'
  } else if (stok <= stokMin && terjual > 0) {
    faktorAi += 2
    catatanFaktor = 'Stok terbatas dengan permintaan aktif'
  }

  const marginAi = Math.max(10, Math.min(60, marginDasar + penyesuaian + faktorAi))
  const marginAktif =
    marginSimulasi !== null && marginSimulasi !== undefined
      ? Math.max(5, Math.min(70, Number(marginSimulasi)))
      : marginAi

  const hargaRekomendasi = bulatkanHarga(modal * (1 + marginAktif / 100))
  const estimasiLaba = Math.max(0, hargaRekomendasi - modal)
  const marginSekarang =
    modal > 0 && hargaSekarang > 0 ? Number((((hargaSekarang - modal) / modal) * 100).toFixed(1)) : 0

  let statusHarga = 'Bisa Dioptimalkan'
  let levelHarga = 'kuning'
  if (hargaSekarang <= 0) {
    statusHarga = 'Belum Diatur'
    levelHarga = 'merah'
  } else if (hargaSekarang < modal) {
    statusHarga = 'Di Bawah Modal'
    levelHarga = 'merah'
  } else if (Math.abs(hargaSekarang - hargaRekomendasi) <= 500 || hargaSekarang >= hargaRekomendasi) {
    statusHarga = 'Sudah Optimal'
    levelHarga = 'hijau'
  }

  return {
    barang_id: b.id,
    nama_barang: b.nama_barang,
    kategori,
    harga_modal: modal,
    harga_sekarang: hargaSekarang,
    stok,
    terjual_7_hari: terjual,
    strategi,
    margin_ai: marginAi,
    margin_aktif: marginAktif,
    margin_sekarang: marginSekarang,
    harga_rekomendasi: hargaRekomendasi,
    estimasi_laba: estimasiLaba,
    status_harga: statusHarga,
    level_harga: levelHarga,
    ringkasan: `${catatanFaktor}. Benchmark AI (${kategori}): margin ${marginAi}%.`
  }
}

// ==============================================================================
// Implementasi Handler Lokal untuk Seluruh Fitur ReStora
// ==============================================================================

export const localFallback = {
  login(idTrim, pw, roleDipilih) {
    const users = readLocal(STORAGE_KEYS.users, () => DEFAULT_USERS)
    const found = users.find((u) => u.username.toLowerCase() === idTrim || u.email.toLowerCase() === idTrim)
    if (!found) {
      return { ok: false, pesan: 'Email atau akun belum terdaftar. Silakan daftar akun baru terlebih dahulu.' }
    }
    if (found.password !== pw) {
      return { ok: false, pesan: 'Kata sandi yang Anda masukkan salah!' }
    }
    if (roleDipilih === 'pemilik' && found.role !== 'pemilik') {
      return {
        ok: false,
        pesan: 'Akun ini terdaftar sebagai Karyawan (Kasir), tidak memiliki izin masuk sebagai Pemilik Usaha.'
      }
    }
    if (roleDipilih === 'karyawan' && found.role !== 'karyawan') {
      return {
        ok: false,
        pesan: 'Akun ini terdaftar sebagai Pemilik Usaha. Silakan masuk melalui tombol Pemilik Usaha.'
      }
    }
    const sessionUser = { id: found.id, nama: found.nama, username: found.username, email: found.email, role: found.role }
    setLocalSession(sessionUser)
    return { ok: true, pesan: `Selamat datang, ${found.nama}!`, user: sessionUser }
  },

  register({ nama, username, email, password, role }) {
    const users = readLocal(STORAGE_KEYS.users, () => DEFAULT_USERS)
    const emailClean = (email || '').trim().toLowerCase()
    const userClean = ((username || '').trim() || emailClean.split('@')[0]).toLowerCase()

    if (!nama || !emailClean || !password) return { ok: false, pesan: 'Nama, email, dan kata sandi wajib diisi.' }
    if (password.length < 4) return { ok: false, pesan: 'Kata sandi minimal 4 karakter.' }
    if (users.some((u) => u.email.toLowerCase() === emailClean || u.username.toLowerCase() === userClean)) {
      return { ok: false, pesan: 'Email atau username sudah terdaftar.' }
    }
    users.push({
      id: Date.now(),
      nama: nama.trim(),
      username: userClean,
      email: emailClean,
      password,
      role: role === 'pemilik' ? 'pemilik' : 'karyawan'
    })
    saveLocal(STORAGE_KEYS.users, users)
    return { ok: true, pesan: `Akun '${nama.trim()}' berhasil didaftarkan. Silakan masuk.` }
  },

  getDashboard() {
    const barang = readLocal(STORAGE_KEYS.barang, () => DEFAULT_BARANG)
    const transaksi = readLocal(STORAGE_KEYS.transaksi, buatTransaksiAwal)
    const todayIso = new Date().toISOString().slice(0, 10)
    return {
      ok: true,
      ringkasan_barang: {
        total_produk: barang.length,
        total_stok: barang.reduce((s, b) => s + Number(b.stok || 0), 0),
        jumlah_habis: barang.filter((b) => Number(b.stok) <= 0).length,
        jumlah_menipis: barang.filter((b) => Number(b.stok) > 0 && Number(b.stok) <= Number(b.stok_minimum)).length
      },
      ringkasan_trx: {
        total_transaksi: transaksi.length,
        total_pendapatan: transaksi.reduce((s, t) => s + Number(t.total_harga || 0), 0),
        transaksi_hari_ini: transaksi.filter((t) => t.tanggal_iso === todayIso).length
      },
      barang_kritis: [...barang].filter((b) => Number(b.stok) <= Number(b.stok_minimum)).sort((a, b) => a.stok - b.stok).slice(0, 6),
      transaksi_terbaru: transaksi.slice(0, 5)
    }
  },

  getBarang() {
    return readLocal(STORAGE_KEYS.barang, () => DEFAULT_BARANG)
  },

  tambahBarang(payload) {
    const list = readLocal(STORAGE_KEYS.barang, () => DEFAULT_BARANG)
    const namaClean = (payload.nama_barang || '').trim()
    if (!namaClean) return { ok: false, pesan: 'Nama barang wajib diisi.' }
    if (list.some((b) => b.nama_barang.trim().toLowerCase() === namaClean.toLowerCase())) {
      return { ok: false, pesan: `Barang dengan nama "${namaClean}" sudah ada di katalog.` }
    }
    const item = {
      id: Date.now(),
      nama_barang: namaClean,
      kategori: payload.kategori || 'Lainnya',
      harga_modal: Number(payload.harga_modal || 0),
      harga_jual: Number(payload.harga_jual || 0),
      stok: Number(payload.stok || 0),
      stok_minimum: Number(payload.stok_minimum || 5)
    }
    list.unshift(item)
    saveLocal(STORAGE_KEYS.barang, list)
    return { ok: true, id: item.id, pesan: `Barang '${item.nama_barang}' berhasil ditambahkan.` }
  },

  ubahBarang(id, payload) {
    const list = readLocal(STORAGE_KEYS.barang, () => DEFAULT_BARANG)
    const idx = list.findIndex((b) => b.id === Number(id))
    if (idx === -1) return { ok: false, pesan: 'Barang tidak ditemukan.' }
    list[idx] = {
      ...list[idx],
      nama_barang: payload.nama_barang.trim(),
      kategori: payload.kategori || 'Lainnya',
      harga_modal: Number(payload.harga_modal || 0),
      harga_jual: Number(payload.harga_jual || 0),
      stok: Number(payload.stok || 0),
      stok_minimum: Number(payload.stok_minimum || 5)
    }
    saveLocal(STORAGE_KEYS.barang, list)
    return { ok: true, pesan: `Barang '${list[idx].nama_barang}' berhasil diperbarui.` }
  },

  hapusBarang(id) {
    const list = readLocal(STORAGE_KEYS.barang, () => DEFAULT_BARANG)
    const target = list.find((b) => b.id === Number(id))
    if (!target) return { ok: false, pesan: 'Barang tidak ditemukan.' }
    saveLocal(STORAGE_KEYS.barang, list.filter((b) => b.id !== Number(id)))
    return { ok: true, pesan: `Barang '${target.nama_barang}' berhasil dihapus.` }
  },

  restockBarang(id, jumlahTambah) {
    const list = readLocal(STORAGE_KEYS.barang, () => DEFAULT_BARANG)
    const item = list.find((b) => b.id === Number(id))
    if (!item) return { ok: false, pesan: 'Barang tidak ditemukan.' }
    if (Number(jumlahTambah) <= 0) return { ok: false, pesan: 'Jumlah tambah harus lebih dari 0.' }
    item.stok = Number(item.stok) + Number(jumlahTambah)
    saveLocal(STORAGE_KEYS.barang, list)
    return { ok: true, pesan: `Stok '${item.nama_barang}' berhasil ditambah +${jumlahTambah}.` }
  },

  simpanTransaksi(items, uangBayar) {
    if (!items || items.length === 0) return { ok: false, pesan: 'Pilih minimal satu barang.' }
    const barangList = readLocal(STORAGE_KEYS.barang, () => DEFAULT_BARANG)
    const rincian = []
    let totalHarga = 0

    for (const it of items) {
      const b = barangList.find((x) => x.id === Number(it.barang_id))
      if (!b) return { ok: false, pesan: 'Barang tidak ditemukan.' }
      const qty = Number(it.jumlah || 0)
      if (qty <= 0) return { ok: false, pesan: 'Jumlah barang tidak valid.' }
      if (Number(b.stok) < qty) return { ok: false, pesan: `Stok '${b.nama_barang}' tidak mencukupi (sisa ${b.stok}).` }
      const subtotal = Number(b.harga_jual) * qty
      totalHarga += subtotal
      rincian.push({
        barang_id: b.id,
        nama_barang: b.nama_barang,
        kategori: b.kategori,
        harga_modal: Number(b.harga_modal),
        harga_satuan: Number(b.harga_jual),
        jumlah: qty,
        subtotal
      })
    }

    const bayar = Number(uangBayar || 0) === 0 ? totalHarga : Number(uangBayar)
    if (bayar < totalHarga) return { ok: false, pesan: 'Uang bayar kurang dari total belanja.' }

    for (const r of rincian) {
      const b = barangList.find((x) => x.id === r.barang_id)
      if (b) b.stok = Math.max(0, Number(b.stok) - r.jumlah)
    }
    saveLocal(STORAGE_KEYS.barang, barangList)

    const user = getLocalSession()
    const now = nowDateStr(0)
    const transaksiList = readLocal(STORAGE_KEYS.transaksi, buatTransaksiAwal)
    const trxBaru = {
      id: Date.now(),
      kode_transaksi: 'TRX-' + new Date().toISOString().replace(/\D/g, '').slice(0, 14) + '-' + Math.random().toString(16).slice(2, 6).toUpperCase(),
      nama_kasir: user?.nama || 'Kasir',
      tanggal_teks: now.teks,
      tanggal_iso: now.iso,
      timestamp: now.ts,
      total_harga: totalHarga,
      uang_bayar: bayar,
      kembalian: bayar - totalHarga,
      items: rincian
    }
    transaksiList.unshift(trxBaru)
    saveLocal(STORAGE_KEYS.transaksi, transaksiList)
    return { ok: true, pesan: `Transaksi ${trxBaru.kode_transaksi} berhasil disimpan.`, transaksi: trxBaru }
  },

  getRiwayat() {
    const list = readLocal(STORAGE_KEYS.transaksi, buatTransaksiAwal)
    return list.map((t) => ({
      ...t,
      total_item: (t.items || []).reduce((s, i) => s + Number(i.jumlah || 0), 0),
      daftar_nama_barang: (t.items || []).map((i) => i.nama_barang).join(', ')
    }))
  },

  getDetailRiwayat(id) {
    const list = readLocal(STORAGE_KEYS.transaksi, buatTransaksiAwal)
    return list.find((t) => t.id === Number(id)) || null
  },

  getPrediksiStok() {
    const barang = readLocal(STORAGE_KEYS.barang, () => DEFAULT_BARANG)
    const terjualMap = hitungPenjualan7HariLokal()
    return [...barang].sort((a, b) => a.stok - b.stok).map((b) => hitungPrediksiStokLokal(b, terjualMap[b.id] || 0))
  },

  getRekomendasiHarga(strategi = 'seimbang') {
    const barang = readLocal(STORAGE_KEYS.barang, () => DEFAULT_BARANG)
    const terjualMap = hitungPenjualan7HariLokal()
    const riwayat = readLocal(STORAGE_KEYS.riwayatHarga, () => [])
    return {
      ok: true,
      data: barang.map((b) => hitungRekomendasiHargaLokal(b, terjualMap[b.id] || 0, strategi)),
      riwayat: riwayat.slice(0, 6)
    }
  },

  simpanHarga({ barang_id, harga_modal, harga_baru }) {
    const list = readLocal(STORAGE_KEYS.barang, () => DEFAULT_BARANG)
    const item = list.find((b) => b.id === Number(barang_id))
    if (!item) return { ok: false, pesan: 'Barang tidak ditemukan.' }
    if (Number(harga_baru) <= 0) return { ok: false, pesan: 'Harga jual harus lebih dari 0.' }

    const hargaLama = Number(item.harga_jual)
    if (harga_modal !== undefined && harga_modal !== null && Number(harga_modal) >= 0) {
      item.harga_modal = Number(harga_modal)
    }
    item.harga_jual = Number(harga_baru)
    saveLocal(STORAGE_KEYS.barang, list)

    const riwayat = readLocal(STORAGE_KEYS.riwayatHarga, () => [])
    riwayat.unshift({
      id: Date.now(),
      nama_barang: item.nama_barang,
      harga_lama: hargaLama,
      harga_baru: Number(harga_baru),
      tanggal_teks: nowDateStr(0).teks
    })
    saveLocal(STORAGE_KEYS.riwayatHarga, riwayat.slice(0, 20))
    return { ok: true, pesan: `Harga '${item.nama_barang}' berhasil disimpan.` }
  },

  getLaporan({ dari = '', sampai = '', kategori = 'semua', q = '' } = {}) {
    const transaksi = readLocal(STORAGE_KEYS.transaksi, buatTransaksiAwal)
    const rows = []
    const qLower = q.trim().toLowerCase()

    for (const t of transaksi) {
      if (dari && t.tanggal_iso < dari) continue
      if (sampai && t.tanggal_iso > sampai) continue
      for (const it of t.items || []) {
        if (kategori && kategori !== 'semua' && it.kategori !== kategori) continue
        if (qLower && !t.kode_transaksi.toLowerCase().includes(qLower) && !it.nama_barang.toLowerCase().includes(qLower)) {
          continue
        }
        const laba = Number(it.subtotal) - Number(it.harga_modal || 0) * Number(it.jumlah || 0)
        rows.push({
          transaksi_id: t.id,
          kode_transaksi: t.kode_transaksi,
          tanggal_teks: t.tanggal_teks,
          nama_kasir: t.nama_kasir,
          nama_barang: it.nama_barang,
          kategori: it.kategori,
          harga_modal: Number(it.harga_modal || 0),
          harga_satuan: Number(it.harga_satuan || 0),
          jumlah: Number(it.jumlah || 0),
          subtotal: Number(it.subtotal || 0),
          laba_kotor: laba
        })
      }
    }

    return {
      ok: true,
      data: rows,
      ringkasan: {
        total_transaksi: new Set(rows.map((r) => r.transaksi_id)).size,
        total_terjual: rows.reduce((s, r) => s + r.jumlah, 0),
        total_pendapatan: rows.reduce((s, r) => s + r.subtotal, 0),
        total_laba: rows.reduce((s, r) => s + r.laba_kotor, 0)
      }
    }
  },

  buatTransaksiSandbox({ paket_id = 'bulanan', metode = 'QRIS' } = {}) {
    const paket = KATALOG_PAKET_SANDBOX[paket_id]
    const metodeInfo = METODE_SANDBOX_LOKAL[metode]
    if (!paket || !metodeInfo) return { ok: false, pesan: 'Paket atau metode pembayaran tidak valid.' }

    const orderId =
      'RESTORA-SB-' +
      new Date().toISOString().replace(/\D/g, '').slice(0, 14) +
      '-' +
      Math.random().toString(16).slice(2, 6).toUpperCase()

    const order = {
      order_id: orderId,
      paket_id: paket.id,
      paket: paket.nama,
      harga: paket.harga,
      durasi_hari: paket.durasi_hari,
      metode,
      kode_bayar: metodeInfo.kode_bayar,
      instruksi: metodeInfo.instruksi,
      status: 'pending',
      mode: 'sandbox_simulator',
      environment: 'sandbox',
      simulator_url: 'https://simulator.sandbox.midtrans.com/'
    }

    const orders = readLocal(STORAGE_KEYS.sandboxOrders, () => [])
    orders.unshift(order)
    saveLocal(STORAGE_KEYS.sandboxOrders, orders.slice(0, 20))
    return { ok: true, ...order, pesan: `Tagihan ${orderId} berhasil dibuat.` }
  },

  verifikasiPembayaranSandbox({ order_id, status_simulasi = 'settlement' } = {}) {
    const orders = readLocal(STORAGE_KEYS.sandboxOrders, () => [])
    const order = orders.find((o) => o.order_id === order_id)
    if (!order) return { ok: false, pesan: 'Transaksi tidak ditemukan.' }

    const st = (status_simulasi || 'settlement').toLowerCase()
    order.status = st
    saveLocal(STORAGE_KEYS.sandboxOrders, orders)

    if (st === 'settlement' || st === 'capture') {
      const tgl = new Date()
      tgl.setDate(tgl.getDate() + Number(order.durasi_hari || 30))
      const bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
      const aktifSampai = `${String(tgl.getDate()).padStart(2, '0')} ${bulan[tgl.getMonth()]} ${tgl.getFullYear()}`
      return {
        ok: true,
        is_pro: true,
        status: 'settlement',
        pro_plan: {
          paket: order.paket,
          harga: order.harga,
          metode: order.metode,
          aktifSampai,
          kodeInvoice: order.order_id,
          environment: 'Midtrans Sandbox'
        },
        pesan: 'Pembayaran berhasil dikonfirmasi. ReStora Pro aktif!'
      }
    }

    const pesanGagal =
      st === 'expire'
        ? 'Waktu pembayaran telah kedaluwarsa.'
        : st === 'cancel'
          ? 'Transaksi pembayaran dibatalkan.'
          : 'Pembayaran gagal atau ditolak.'
    return { ok: false, is_pro: false, status: st, pesan: pesanGagal }
  }
}
