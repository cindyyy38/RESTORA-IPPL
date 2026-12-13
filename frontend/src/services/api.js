// ==============================================================================
// api.js — Penghubung Frontend Vue 3 ke Backend REST API Python Flask
// ==============================================================================
// Alur komunikasi:
//   1. Setiap fungsi memanggil endpoint backend Python Flask (/api/...).
//   2. Jika server Flask/MySQL sedang tidak aktif (misalnya dibuka langsung
//      lewat file index.html atau deploy statis Netlify), otomatis beralih
//      ke penyimpanan lokal browser di localFallback.js agar semua fitur tetap jalan.

import {
  KATEGORI_LIST,
  getLocalSession,
  setLocalSession,
  hitungPrediksiStokLokal,
  hitungRekomendasiHargaLokal,
  localFallback
} from './localFallback'

export { KATEGORI_LIST, hitungPrediksiStokLokal, hitungRekomendasiHargaLokal }

// Helper pengiriman HTTP JSON ke backend Flask
async function kirimKeBackend(url, options = {}) {
  if (
    typeof window !== 'undefined' &&
    (window.location.protocol === 'file:' || window.location.hostname.endsWith('github.io'))
  ) {
    return { offline: true }
  }
  try {
    const res = await fetch(url, {
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
      ...options
    })
    if (res.status >= 502 && res.status <= 504) return { offline: true }
    const contentType = res.headers.get('content-type') || ''
    if (!contentType.includes('application/json')) return { offline: true }
    const data = await res.json()
    if (data && data.db_error) return { offline: true }
    return { offline: false, status: res.status, data }
  } catch {
    return { offline: true }
  }
}

// ==============================================================================
// Daftar Endpoint API ReStora (Sesuai RF-01 s/d RF-12 + Midtrans Sandbox)
// ==============================================================================

export const api = {
  // RF-01: Cek Sesi Login
  async cekSesi() {
    const res = await kirimKeBackend('/api/me')
    if (!res.offline && res.data?.ok) {
      setLocalSession(res.data.user || null)
      return res.data.user || null
    }
    return getLocalSession()
  },

  // RF-01: Login (validasi akun, kata sandi, dan kesesuaian peran)
  async login(identifier, password, targetRole = '') {
    const idTrim = (identifier || '').trim().toLowerCase()
    const pw = password || ''
    const roleDipilih = (targetRole || '').trim().toLowerCase()

    if (!idTrim || !pw) {
      return { ok: false, pesan: 'Silakan masukkan email dan kata sandi terlebih dahulu.' }
    }

    const res = await kirimKeBackend('/api/login', {
      method: 'POST',
      body: JSON.stringify({ identifier: idTrim, password: pw, target_role: roleDipilih })
    })
    if (!res.offline) {
      if (res.data?.ok && res.data.user) setLocalSession(res.data.user)
      return res.data
    }
    return localFallback.login(idTrim, pw, roleDipilih)
  },

  // RF-01: Daftar Akun Baru
  async register(payload) {
    const res = await kirimKeBackend('/api/register', {
      method: 'POST',
      body: JSON.stringify(payload)
    })
    return res.offline ? localFallback.register(payload) : res.data
  },

  // RF-12: Logout
  async logout() {
    await kirimKeBackend('/api/logout', { method: 'POST' })
    setLocalSession(null)
    return { ok: true, pesan: 'Berhasil keluar dari sistem.' }
  },

  // RF-02: Ringkasan Dashboard
  async getDashboard() {
    const res = await kirimKeBackend('/api/dashboard')
    return !res.offline && res.data?.ok ? res.data : localFallback.getDashboard()
  },

  // RF-03: Data Barang (CRUD)
  async getBarang() {
    const res = await kirimKeBackend('/api/barang')
    return !res.offline && res.data?.ok ? res.data.data : localFallback.getBarang()
  },

  async tambahBarang(payload) {
    const res = await kirimKeBackend('/api/barang', {
      method: 'POST',
      body: JSON.stringify(payload)
    })
    return res.offline ? localFallback.tambahBarang(payload) : res.data
  },

  async ubahBarang(id, payload) {
    const res = await kirimKeBackend(`/api/barang/${id}`, {
      method: 'PUT',
      body: JSON.stringify(payload)
    })
    return res.offline ? localFallback.ubahBarang(id, payload) : res.data
  },

  async hapusBarang(id) {
    const res = await kirimKeBackend(`/api/barang/${id}`, { method: 'DELETE' })
    return res.offline ? localFallback.hapusBarang(id) : res.data
  },

  // RF-04: Memantau Stok & Restock Cepat
  async restockBarang(id, jumlahTambah) {
    const res = await kirimKeBackend(`/api/stok/restock/${id}`, {
      method: 'POST',
      body: JSON.stringify({ jumlah_tambah: Number(jumlahTambah) })
    })
    return res.offline ? localFallback.restockBarang(id, jumlahTambah) : res.data
  },

  // RF-05: Mencatat Transaksi Penjualan POS
  async simpanTransaksi(items, uangBayar) {
    const res = await kirimKeBackend('/api/transaksi', {
      method: 'POST',
      body: JSON.stringify({ items, uang_bayar: Number(uangBayar || 0) })
    })
    return res.offline ? localFallback.simpanTransaksi(items, uangBayar) : res.data
  },

  // RF-06: Riwayat & Detail Transaksi
  async getRiwayat() {
    const res = await kirimKeBackend('/api/riwayat')
    return !res.offline && res.data?.ok ? res.data.data : localFallback.getRiwayat()
  },

  async getDetailRiwayat(id) {
    const res = await kirimKeBackend(`/api/riwayat/${id}`)
    return !res.offline && res.data?.ok ? res.data.data : localFallback.getDetailRiwayat(id)
  },

  // RF-07: Prediksi Kebutuhan Stok AI
  async getPrediksiStok() {
    const res = await kirimKeBackend('/api/prediksi-stok')
    return !res.offline && res.data?.ok ? res.data.data : localFallback.getPrediksiStok()
  },

  // RF-08: Rekomendasi Harga Jual AI
  async getRekomendasiHarga(strategi = 'seimbang') {
    const res = await kirimKeBackend(`/api/rekomendasi-harga?strategi=${encodeURIComponent(strategi)}`)
    return !res.offline && res.data?.ok ? res.data : localFallback.getRekomendasiHarga(strategi)
  },

  // RF-09: Simpan Penyesuaian Harga Jual
  async simpanHarga(payload) {
    const res = await kirimKeBackend('/api/rekomendasi-harga/simpan', {
      method: 'POST',
      body: JSON.stringify(payload)
    })
    return res.offline ? localFallback.simpanHarga(payload) : res.data
  },

  // RF-10 & RF-11: Laporan Penjualan
  async getLaporan({ dari = '', sampai = '', kategori = 'semua', q = '' } = {}) {
    const params = new URLSearchParams({ dari, sampai, kategori, q })
    const res = await kirimKeBackend(`/api/laporan?${params.toString()}`)
    return !res.offline && res.data?.ok ? res.data : localFallback.getLaporan({ dari, sampai, kategori, q })
  },

  // Payment Gateway Midtrans Sandbox (Langganan ReStora Pro)
  async buatTransaksiSandbox(payload) {
    const res = await kirimKeBackend('/api/payment/sandbox/create', {
      method: 'POST',
      body: JSON.stringify(payload)
    })
    return res.offline ? localFallback.buatTransaksiSandbox(payload) : res.data
  },

  async verifikasiPembayaranSandbox(payload) {
    const res = await kirimKeBackend('/api/payment/sandbox/verify', {
      method: 'POST',
      body: JSON.stringify(payload)
    })
    return res.offline ? localFallback.verifikasiPembayaranSandbox(payload) : res.data
  },

  async resetLangganan() {
    const res = await kirimKeBackend('/api/langganan', {
      method: 'POST',
      body: JSON.stringify({ aksi: 'reset' })
    })
    return res.offline ? { ok: true, is_pro: false, pesan: 'Kembali ke Paket Basic (Gratis).' } : res.data
  }
}
