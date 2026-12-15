<script setup>
import { ref, computed } from 'vue'
import { api } from '../services/api'
import {
  restoraStore,
  formatRp,
  tutupModalPro,
  aktifkanLanggananPro,
  resetLanggananBasic,
  showToast
} from '../stores/restora'

const daftarPaket = [
  {
    id: 'bulanan',
    nama: 'ReStora Pro Bulanan',
    harga: 49000,
    periode: '/ bulan',
    durasiHari: 30,
    keterangan: 'Akses penuh Rekomendasi Harga AI, ekspor laporan CSV, & proteksi laba toko.'
  },
  {
    id: 'tahunan',
    nama: 'ReStora Pro Tahunan',
    harga: 490000,
    periode: '/ tahun',
    durasiHari: 365,
    hemat: 'Hemat Rp98.000',
    keterangan: 'Langganan 12 bulan lebih hemat untuk operasional toko jangka panjang.'
  }
]

const grupMetode = [
  {
    kategori: 'Pembayaran Instan & Kartu',
    items: [
      { id: 'QRIS', label: 'QRIS', info: 'GoPay, OVO, DANA, ShopeePay, m-Banking' },
      { id: 'Kartu Kredit / Debit', label: 'Kartu Kredit / Debit', info: 'Visa / Mastercard' }
    ]
  },
  {
    kategori: 'Transfer Bank (Virtual Account)',
    items: [
      { id: 'VA BCA', label: 'VA BCA', info: '70012011241023' },
      { id: 'VA BRI', label: 'VA BRI (BRIVA)', info: '88810011241023' },
      { id: 'VA BNI', label: 'VA BNI', info: '98801011241023' },
      { id: 'VA Mandiri', label: 'Mandiri Bill', info: '70012-11241023' },
      { id: 'VA Permata', label: 'VA Permata', info: '85620011241023' },
      { id: 'VA BSI', label: 'VA BSI', info: '90012011241023' }
    ]
  }
]

const daftarMetode = grupMetode.flatMap((g) => g.items)

const paketDipilihId = ref('bulanan')
const metodeDipilih = ref('QRIS')
const sedangMemproses = ref(false)
const tagihanSandbox = ref(null)
const pesanErrorSandbox = ref('')

const paketAktif = computed(
  () => daftarPaket.find((p) => p.id === paketDipilihId.value) || daftarPaket[0]
)

const metodeAktifObj = computed(
  () => daftarMetode.find((m) => m.id === metodeDipilih.value) || daftarMetode[0]
)

// Pembentuk matriks QR visual 25x25 (pola Finder, Alignment, Timing + modul unik dari Order ID)
const buatMatriksQr = (benihTeks) => {
  const n = 25
  const grid = Array.from({ length: n }, () => Array(n).fill(false))
  const reserved = Array.from({ length: n }, () => Array(n).fill(false))

  const tandai = (r, c, hitam) => {
    if (r < 0 || r >= n || c < 0 || c >= n) return
    grid[r][c] = hitam
    reserved[r][c] = true
  }

  // 3 Finder Pattern 7x7 + pembatas putih 1 modul di tiga sudut
  const gambarFinder = (sr, sc) => {
    for (let dr = -1; dr <= 7; dr++) {
      for (let dc = -1; dc <= 7; dc++) {
        const r = sr + dr
        const c = sc + dc
        if (r < 0 || r >= n || c < 0 || c >= n) continue
        const diLuar = dr === -1 || dr === 7 || dc === -1 || dc === 7
        const bingkaiLuar = dr === 0 || dr === 6 || dc === 0 || dc === 6
        const pusat = dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4
        tandai(r, c, !diLuar && (bingkaiLuar || pusat))
      }
    }
  }
  gambarFinder(0, 0)
  gambarFinder(0, n - 7)
  gambarFinder(n - 7, 0)

  // Alignment Pattern 5x5 di kanan-bawah (QR Version 2)
  for (let dr = -2; dr <= 2; dr++) {
    for (let dc = -2; dc <= 2; dc++) {
      const hitam = Math.max(Math.abs(dr), Math.abs(dc)) !== 1
      tandai(n - 7 + dr, n - 7 + dc, hitam)
    }
  }

  // Timing Pattern baris ke-6 dan kolom ke-6
  for (let i = 8; i < n - 8; i++) {
    tandai(6, i, i % 2 === 0)
    tandai(i, 6, i % 2 === 0)
  }
  tandai(n - 8, 8, true)

  // Hash FNV-1a + PRNG deterministik agar setiap Order ID menghasilkan pola QR unik
  let seed = 2166136261
  const str = String(benihTeks || 'RESTORA-QRIS')
  for (let i = 0; i < str.length; i++) {
    seed ^= str.charCodeAt(i)
    seed = Math.imul(seed, 16777619)
  }
  let state = seed >>> 0 || 123456789
  const acakBerikut = () => {
    state ^= state << 13
    state ^= state >>> 17
    state ^= state << 5
    return state >>> 0
  }

  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      if (!reserved[r][c]) {
        grid[r][c] = (acakBerikut() & 1) === 1
      }
    }
  }
  return grid
}

const qrRects = computed(() => {
  if (!tagihanSandbox.value || tagihanSandbox.value.metode !== 'QRIS') return []
  const benih = `${tagihanSandbox.value.order_id}|${tagihanSandbox.value.kode_bayar}|${tagihanSandbox.value.harga}`
  const grid = buatMatriksQr(benih)
  const rects = []
  for (let r = 0; r < grid.length; r++) {
    for (let c = 0; c < grid[r].length; c++) {
      if (grid[r][c]) rects.push({ x: c + 2, y: r + 2 })
    }
  }
  return rects
})

const tutupDanReset = () => {
  tagihanSandbox.value = null
  pesanErrorSandbox.value = ''
  tutupModalPro()
}

// Muat skrip Midtrans Snap Sandbox resmi jika server mengembalikan snap_token live
const muatMidtransSnapJs = (snapJsUrl, clientKey) =>
  new Promise((resolve, reject) => {
    if (window.snap) {
      resolve(window.snap)
      return
    }
    const existing = document.getElementById('midtrans-snap-sandbox-script')
    if (existing) {
      existing.addEventListener('load', () => resolve(window.snap))
      existing.addEventListener('error', reject)
      return
    }
    const script = document.createElement('script')
    script.id = 'midtrans-snap-sandbox-script'
    script.src = snapJsUrl || 'https://app.sandbox.midtrans.com/snap/snap.js'
    script.setAttribute('data-client-key', clientKey)
    script.onload = () => resolve(window.snap)
    script.onerror = reject
    document.head.appendChild(script)
  })

const bukaPopupMidtrans = async () => {
  const res = tagihanSandbox.value
  if (!res || res.mode !== 'midtrans_snap_sandbox' || !res.snap_token || !res.client_key) return
  try {
    const snap = await muatMidtransSnapJs(res.snap_js_url, res.client_key)
    snap.pay(res.snap_token, {
      onSuccess: async () => {
        await verifikasiSandbox('settlement')
      },
      onPending: () => {
        showToast(
          'Menunggu Pembayaran',
          `Order ${res.order_id} berstatus Pending di Midtrans Sandbox.`,
          'info'
        )
      },
      onError: async () => {
        await verifikasiSandbox('deny')
      },
      onClose: () => {
        showToast('Checkout Ditutup', 'Anda dapat membuka ulang popup Midtrans kapan saja.', 'info')
      }
    })
  } catch {
    showToast('Mode Simulator Aktif', 'Popup Snap gagal dimuat; gunakan tombol konfirmasi di bawah.', 'warning')
  }
}

const buatTagihanSandbox = async () => {
  pesanErrorSandbox.value = ''
  sedangMemproses.value = true

  const res = await api.buatTransaksiSandbox({
    paket_id: paketAktif.value.id,
    metode: metodeDipilih.value
  })
  sedangMemproses.value = false

  if (!res?.ok) {
    pesanErrorSandbox.value = res?.pesan || 'Gagal membuat transaksi pembayaran Sandbox.'
    showToast('Gagal Membuat Tagihan', pesanErrorSandbox.value, 'error')
    return
  }

  tagihanSandbox.value = res

  // Jika backend terhubung langsung ke Midtrans Snap Sandbox Live (MIDTRANS_SERVER_KEY aktif)
  if (res.mode === 'midtrans_snap_sandbox' && res.snap_token && res.client_key) {
    await bukaPopupMidtrans()
  }
}

const verifikasiSandbox = async (statusSimulasi = 'settlement') => {
  if (!tagihanSandbox.value) return
  pesanErrorSandbox.value = ''
  sedangMemproses.value = true

  const res = await api.verifikasiPembayaranSandbox({
    order_id: tagihanSandbox.value.order_id,
    status_simulasi: statusSimulasi,
    paket: tagihanSandbox.value.paket,
    harga: tagihanSandbox.value.harga,
    metode: tagihanSandbox.value.metode,
    durasi_hari: tagihanSandbox.value.durasi_hari || paketAktif.value.durasiHari,
    mode_gateway: tagihanSandbox.value.mode
  })
  sedangMemproses.value = false

  if (res?.ok && res.is_pro) {
    aktifkanLanggananPro({
      paket: res.pro_plan?.paket || tagihanSandbox.value.paket,
      harga: res.pro_plan?.harga || tagihanSandbox.value.harga,
      metode: res.pro_plan?.metode || tagihanSandbox.value.metode,
      durasiHari: tagihanSandbox.value.durasi_hari || paketAktif.value.durasiHari,
      kodeInvoice: res.pro_plan?.kodeInvoice || tagihanSandbox.value.order_id,
      aktifSampai: res.pro_plan?.aktifSampai || '',
      environment: res.pro_plan?.environment || 'Midtrans Sandbox'
    })
    tagihanSandbox.value = null
    tutupModalPro()
    showToast('ReStora Pro Aktif', 'Pembayaran berhasil dikonfirmasi. Fitur ReStora Pro kini aktif.', 'success')
    return
  }

  if (res?.status === 'pending') {
    showToast(
      'Menunggu Pembayaran',
      res?.pesan || 'Pembayaran masih Pending di Midtrans Sandbox. Selesaikan pembayaran lalu cek lagi.',
      'info'
    )
    return
  }

  pesanErrorSandbox.value = res?.pesan || 'Pembayaran gagal diproses.'
  showToast('Pembayaran Gagal', pesanErrorSandbox.value, 'error')
}

const salinKodeBayar = async () => {
  if (!tagihanSandbox.value?.kode_bayar) return
  try {
    await navigator.clipboard.writeText(tagihanSandbox.value.kode_bayar)
    showToast('Disalin', `Kode bayar ${tagihanSandbox.value.kode_bayar} disalin.`, 'info')
  } catch {
    showToast('Info', `Kode bayar: ${tagihanSandbox.value.kode_bayar}`, 'info')
  }
}

const kembaliKeBasic = async () => {
  await api.resetLangganan()
  resetLanggananBasic()
  tutupDanReset()
  showToast(
    'Paket Diubah ke Basic',
    'Status akun dikembalikan ke Paket Basic (Gratis). Fitur Pro kembali dikunci.',
    'info'
  )
}
</script>

<template>
  <div
    v-if="restoraStore.modalProOpen"
    @click.self="tutupDanReset"
    class="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4 no-print"
  >
    <div class="w-full max-w-lg bg-white rounded-2xl shadow-xl border border-slate-200 overflow-hidden max-h-[92vh] flex flex-col">
      <!-- Header Modal -->
      <div class="px-5 py-4 border-b border-slate-100 flex items-center justify-between shrink-0">
        <div class="flex items-center gap-2">
          <h3 class="text-base font-bold text-slate-900">Langganan ReStora Pro</h3>
          <span class="text-[10px] font-bold px-2 py-0.5 rounded-md bg-blue-50 text-[#2563eb] border border-blue-200">
            PRO
          </span>
        </div>
        <button
          type="button"
          @click="tutupDanReset"
          class="w-8 h-8 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-600 flex items-center justify-center cursor-pointer"
        >
          <span class="material-symbols-outlined text-[19px]">close</span>
        </button>
      </div>

      <!-- Isi Modal Jika Sudah Pro -->
      <div v-if="restoraStore.isPro" class="p-5 space-y-4 overflow-y-auto">
        <div class="p-4 rounded-xl bg-slate-50 border border-slate-200/80 space-y-2.5">
          <div class="flex items-center justify-between">
            <span class="text-xs font-semibold text-slate-500">Status Paket</span>
            <span class="text-xs font-bold px-2.5 py-0.5 rounded-full bg-blue-50 text-[#2563eb] border border-blue-200">
              ReStora Pro Aktif
            </span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">Paket Terpilih</span>
            <span class="font-bold text-slate-900">{{ restoraStore.proPlan?.paket || 'ReStora Pro Bulanan' }}</span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">Biaya Langganan</span>
            <span class="font-bold text-slate-900">{{ formatRp(restoraStore.proPlan?.harga || 49000) }}</span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">Metode Pembayaran</span>
            <span class="font-semibold text-slate-800">{{ restoraStore.proPlan?.metode || 'QRIS' }}</span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">Berlaku Sampai</span>
            <span class="font-semibold text-slate-800">{{ restoraStore.proPlan?.aktifSampai || '-' }}</span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">No. Referensi</span>
            <span class="font-mono text-[11px] text-slate-600">{{ restoraStore.proPlan?.kodeInvoice || '-' }}</span>
          </div>
        </div>

        <div class="space-y-2">
          <p class="text-xs font-bold text-slate-800">Fitur Berbayar yang Aktif di Akun Anda:</p>
          <ul class="space-y-1.5 text-xs text-slate-600">
            <li class="flex items-center gap-2">
              <span class="material-symbols-outlined text-[16px] text-[#2563eb]">check_circle</span>
              <span>Rekomendasi &amp; Kalkulator Harga Jual AI (Tanpa Batas)</span>
            </li>
            <li class="flex items-center gap-2">
              <span class="material-symbols-outlined text-[16px] text-[#2563eb]">check_circle</span>
              <span>Pendaftaran Produk Baru &amp; Strategi Margin AI</span>
            </li>
            <li class="flex items-center gap-2">
              <span class="material-symbols-outlined text-[16px] text-[#2563eb]">check_circle</span>
              <span>Unduh Laporan Penjualan &amp; Laba Kotor (CSV)</span>
            </li>
            <li class="flex items-center gap-2">
              <span class="material-symbols-outlined text-[16px] text-[#2563eb]">check_circle</span>
              <span>Keamanan Hak Akses Kasir (Proteksi Modal) &amp; Cloud Backup</span>
            </li>
          </ul>
        </div>

        <div class="pt-3 border-t border-slate-100 flex items-center justify-between gap-3">
          <button
            type="button"
            @click="kembaliKeBasic"
            class="px-3.5 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-600 text-xs font-semibold cursor-pointer"
          >
            Reset ke Paket Basic (Gratis)
          </button>
          <button
            type="button"
            @click="tutupDanReset"
            class="px-4 py-2 rounded-xl bg-[#2563eb] hover:bg-blue-700 text-white text-xs font-semibold cursor-pointer"
          >
            Selesai
          </button>
        </div>
      </div>

      <!-- Langkah 2: Checkout Midtrans Sandbox (Setelah Order ID dibuat) -->
      <div v-else-if="tagihanSandbox" class="p-5 space-y-4 overflow-y-auto">
        <div
          v-if="pesanErrorSandbox"
          class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium"
        >
          {{ pesanErrorSandbox }}
        </div>

        <div class="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2.5">
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-bold text-slate-800">Detail Tagihan</span>
            <span class="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200">
              MENUNGGU PEMBAYARAN
            </span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">Order ID</span>
            <span class="font-mono text-[11px] font-semibold text-slate-800">{{ tagihanSandbox.order_id }}</span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">Paket</span>
            <span class="font-semibold text-slate-800">{{ tagihanSandbox.paket }}</span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-500">Metode</span>
            <span class="font-semibold text-slate-800">{{ tagihanSandbox.metode }}</span>
          </div>
          <div class="flex items-center justify-between text-xs pt-2 border-t border-slate-200/80">
            <span class="text-slate-500">Total Tagihan</span>
            <span class="text-base font-bold text-[#2563eb]">{{ formatRp(tagihanSandbox.harga) }}</span>
          </div>
        </div>

        <!-- Mode Live Midtrans Snap Sandbox (terhubung langsung ke server Midtrans) -->
        <div
          v-if="tagihanSandbox.mode === 'midtrans_snap_sandbox'"
          class="p-4 rounded-xl border border-blue-200 bg-blue-50/40 space-y-3"
        >
          <div class="flex items-center justify-between gap-2">
            <p class="text-xs font-bold text-slate-900">Halaman Pembayaran Resmi Midtrans</p>
            <span class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
              Terhubung
            </span>
          </div>

          <button
            v-if="tagihanSandbox.snap_token && tagihanSandbox.client_key"
            type="button"
            @click="bukaPopupMidtrans"
            class="w-full py-2.5 px-4 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold flex items-center justify-center gap-1.5 shadow-xs cursor-pointer"
          >
            <span class="material-symbols-outlined text-[16px]">qr_code_2</span>
            <span>Buka Popup Pembayaran Midtrans ({{ tagihanSandbox.metode }})</span>
          </button>

          <a
            v-else-if="tagihanSandbox.redirect_url"
            :href="tagihanSandbox.redirect_url"
            target="_blank"
            rel="noopener noreferrer"
            class="w-full py-2.5 px-4 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold flex items-center justify-center gap-1.5 shadow-xs"
          >
            <span class="material-symbols-outlined text-[16px]">qr_code_2</span>
            <span>Buka Halaman Pembayaran Midtrans ({{ tagihanSandbox.metode }})</span>
            <span class="material-symbols-outlined text-[14px]">open_in_new</span>
          </a>

          <ol
            v-if="tagihanSandbox.metode === 'QRIS'"
            class="list-decimal list-inside text-[11px] text-slate-600 space-y-1 leading-relaxed"
          >
            <li>Klik tombol hitam di atas untuk menampilkan <strong>kode QRIS asli dari Midtrans</strong>.</li>
            <li>Klik kanan gambar QR -> <strong>Salin alamat gambar</strong>, lalu tempel di Simulator Midtrans (menu QRIS -> Scan QR -> Pay).</li>
            <li>Kembali ke halaman ini lalu klik <strong>Cek Status Pembayaran Midtrans</strong> di bawah.</li>
          </ol>
          <ol
            v-else
            class="list-decimal list-inside text-[11px] text-slate-600 space-y-1 leading-relaxed"
          >
            <li>Klik tombol hitam di atas untuk melihat detail pembayaran resmi dari Midtrans.</li>
            <li>Selesaikan pembayaran uji coba melalui Simulator Midtrans.</li>
            <li>Kembali ke halaman ini lalu klik <strong>Cek Status Pembayaran Midtrans</strong> di bawah.</li>
          </ol>

          <div class="pt-1 border-t border-blue-200/70 flex flex-wrap items-center gap-3">
            <a
              :href="tagihanSandbox.simulator_url || 'https://simulator.sandbox.midtrans.com/'"
              target="_blank"
              rel="noopener noreferrer"
              class="inline-flex items-center gap-1 text-xs font-semibold text-[#2563eb] hover:underline"
            >
              <span>Buka Simulator Pembayaran Midtrans</span>
              <span class="material-symbols-outlined text-[14px]">open_in_new</span>
            </a>
            <a
              v-if="tagihanSandbox.redirect_url && tagihanSandbox.client_key"
              :href="tagihanSandbox.redirect_url"
              target="_blank"
              rel="noopener noreferrer"
              class="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:underline"
            >
              <span>Buka di Tab Baru</span>
              <span class="material-symbols-outlined text-[14px]">open_in_new</span>
            </a>
          </div>
        </div>

        <!-- Mode Lokal: Tampilan QRIS dengan Gambar QR Code -->
        <div
          v-else-if="tagihanSandbox.metode === 'QRIS'"
          class="p-4 rounded-xl border border-slate-200 bg-white space-y-3"
        >
          <div class="flex items-center justify-between border-b border-slate-100 pb-2">
            <div>
              <p class="text-xs font-extrabold tracking-wide text-slate-900">QRIS</p>
              <p class="text-[10px] text-slate-500">QR Code Standar Pembayaran Nasional</p>
            </div>
            <span class="text-[10px] font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
              ReStora Pro
            </span>
          </div>

          <div class="flex flex-col items-center gap-2">
            <div class="p-2.5 rounded-xl border border-slate-200 bg-white shadow-xs">
              <svg
                viewBox="0 0 29 29"
                width="176"
                height="176"
                shape-rendering="crispEdges"
                role="img"
                aria-label="Kode QR Pembayaran QRIS ReStora Pro"
                class="block"
              >
                <rect width="29" height="29" fill="#ffffff" />
                <rect
                  v-for="(cell, idx) in qrRects"
                  :key="idx"
                  :x="cell.x"
                  :y="cell.y"
                  width="1"
                  height="1"
                  fill="#0f172a"
                />
              </svg>
            </div>
            <p class="text-xs font-bold text-slate-900">
              Total: {{ formatRp(tagihanSandbox.harga) }}
            </p>
          </div>

          <div class="flex items-center justify-between gap-2 pt-2 border-t border-slate-100">
            <div>
              <p class="text-[10px] text-slate-500">NMID Merchant</p>
              <span class="font-mono text-xs font-bold text-slate-900">{{ tagihanSandbox.kode_bayar }}</span>
            </div>
            <button
              type="button"
              @click="salinKodeBayar"
              class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold cursor-pointer"
            >
              Salin
            </button>
          </div>

          <p class="text-[11px] text-slate-500 leading-relaxed">
            Scan kode QRIS di atas melalui e-wallet (GoPay, OVO, DANA, ShopeePay) atau m-Banking, lalu klik konfirmasi di bawah.
          </p>
        </div>

        <!-- Mode Lokal: Kode Bayar / Nomor VA (untuk selain QRIS) -->
        <div v-else class="p-3.5 rounded-xl border border-slate-200 bg-white space-y-2">
          <p class="text-[11px] font-semibold text-slate-500">Kode Pembayaran / Virtual Account</p>
          <div class="flex items-center justify-between gap-2">
            <span class="font-mono text-sm font-bold text-slate-900">{{ tagihanSandbox.kode_bayar }}</span>
            <button
              type="button"
              @click="salinKodeBayar"
              class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold cursor-pointer"
            >
              Salin
            </button>
          </div>
          <p class="text-[11px] text-slate-500 leading-relaxed">
            Pembayaran diproses melalui gateway uji coba (Midtrans) tanpa memotong saldo asli.
          </p>
        </div>

        <!-- Konfirmasi Pembayaran -->
        <div class="space-y-2">
          <button
            v-if="tagihanSandbox.mode === 'midtrans_snap_sandbox'"
            type="button"
            :disabled="sedangMemproses"
            @click="verifikasiSandbox('')"
            class="w-full py-2.5 px-4 rounded-xl bg-[#2563eb] hover:bg-blue-700 disabled:opacity-60 text-white text-xs font-semibold shadow-sm cursor-pointer"
          >
            {{ sedangMemproses ? 'Memeriksa Midtrans...' : 'Cek Status Pembayaran Midtrans' }}
          </button>
          <button
            v-else
            type="button"
            :disabled="sedangMemproses"
            @click="verifikasiSandbox('settlement')"
            class="w-full py-2.5 px-4 rounded-xl bg-[#2563eb] hover:bg-blue-700 disabled:opacity-60 text-white text-xs font-semibold shadow-sm cursor-pointer"
          >
            {{ sedangMemproses ? 'Memverifikasi...' : 'Konfirmasi Pembayaran Berhasil' }}
          </button>
          <div class="grid grid-cols-2 gap-2">
            <button
              type="button"
              :disabled="sedangMemproses"
              @click="verifikasiSandbox('deny')"
              class="py-2 px-3 rounded-xl border border-rose-200 bg-rose-50 hover:bg-rose-100 text-rose-700 text-xs font-semibold cursor-pointer"
            >
              Batalkan / Gagal
            </button>
            <button
              type="button"
              :disabled="sedangMemproses"
              @click="tagihanSandbox = null; pesanErrorSandbox = ''"
              class="py-2 px-3 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-600 text-xs font-semibold cursor-pointer"
            >
              Ubah Metode
            </button>
          </div>
        </div>
      </div>

      <!-- Langkah 1: Pemilihan Paket & Metode Pembayaran Sandbox -->
      <div v-else class="p-5 space-y-4 overflow-y-auto">
        <div
          v-if="pesanErrorSandbox"
          class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium"
        >
          {{ pesanErrorSandbox }}
        </div>

        <!-- 1. Pilihan Paket -->
        <div class="space-y-2">
          <label class="block text-xs font-bold text-slate-700">1. Pilih Paket Langganan</label>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <button
              v-for="p in daftarPaket"
              :key="p.id"
              type="button"
              @click="paketDipilihId = p.id"
              :class="
                paketDipilihId === p.id
                  ? 'border-2 border-[#2563eb] bg-blue-50/40'
                  : 'border border-slate-200 bg-white hover:bg-slate-50'
              "
              class="p-3.5 rounded-xl text-left transition-all cursor-pointer flex flex-col justify-between"
            >
              <div>
                <div class="flex items-center justify-between gap-1">
                  <span class="text-xs font-bold text-slate-900">{{ p.nama }}</span>
                  <span
                    v-if="p.hemat"
                    class="text-[10px] font-bold px-1.5 py-0.5 rounded bg-blue-100 text-[#2563eb]"
                  >
                    {{ p.hemat }}
                  </span>
                </div>
                <p class="text-lg font-bold text-[#2563eb] mt-1">
                  {{ formatRp(p.harga) }}
                  <span class="text-[11px] font-normal text-slate-500">{{ p.periode }}</span>
                </p>
              </div>
              <p class="text-[11px] text-slate-500 mt-1.5 leading-snug">{{ p.keterangan }}</p>
            </button>
          </div>
        </div>

        <!-- 2. Daftar Fitur Pro -->
        <div class="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 space-y-1.5">
          <p class="text-xs font-bold text-slate-800">Keuntungan Paket ReStora Pro:</p>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-xs text-slate-600">
            <div class="flex items-center gap-1.5">
              <span class="material-symbols-outlined text-[16px] text-[#2563eb]">check_circle</span>
              <span>Rekomendasi Harga AI (Tanpa Batas)</span>
            </div>
            <div class="flex items-center gap-1.5">
              <span class="material-symbols-outlined text-[16px] text-[#2563eb]">check_circle</span>
              <span>Strategi Margin &amp; Daftar Produk Baru</span>
            </div>
            <div class="flex items-center gap-1.5">
              <span class="material-symbols-outlined text-[16px] text-[#2563eb]">check_circle</span>
              <span>Unduh Laporan Penjualan CSV</span>
            </div>
            <div class="flex items-center gap-1.5">
              <span class="material-symbols-outlined text-[16px] text-[#2563eb]">check_circle</span>
              <span>Keamanan Akses &amp; Cloud Backup</span>
            </div>
          </div>
        </div>

        <!-- 3. Metode Pembayaran -->
        <div class="space-y-3">
          <label class="block text-xs font-bold text-slate-700">2. Pilih Metode Pembayaran</label>
          <div v-for="grup in grupMetode" :key="grup.kategori" class="space-y-1.5">
            <p class="text-[11px] font-semibold text-slate-500">{{ grup.kategori }}</p>
            <div class="grid grid-cols-2 gap-1.5">
              <button
                v-for="m in grup.items"
                :key="m.id"
                type="button"
                @click="metodeDipilih = m.id"
                :class="
                  metodeDipilih === m.id
                    ? 'border-[#2563eb] bg-blue-50/50 text-slate-900 ring-1 ring-[#2563eb]'
                    : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                "
                class="px-3 py-2 rounded-xl border text-left transition-colors cursor-pointer"
              >
                <p class="text-xs font-semibold leading-tight truncate">{{ m.label }}</p>
                <p class="text-[10px] text-slate-500 truncate mt-0.5">{{ m.info }}</p>
              </button>
            </div>
          </div>
        </div>

        <!-- Ringkasan Tagihan -->
        <div class="p-3.5 rounded-xl border border-slate-200 flex items-center justify-between bg-white">
          <div>
            <p class="text-[11px] text-slate-500">Total Tagihan ({{ metodeAktifObj.id }})</p>
            <p class="text-base font-bold text-slate-900">{{ formatRp(paketAktif.harga) }}</p>
          </div>
          <button
            type="button"
            :disabled="sedangMemproses"
            @click="buatTagihanSandbox"
            class="px-5 py-2.5 rounded-xl bg-[#2563eb] hover:bg-blue-700 disabled:opacity-60 text-white text-xs font-semibold shadow-sm cursor-pointer"
          >
            {{ sedangMemproses ? 'Memproses...' : 'Lanjut Bayar' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
