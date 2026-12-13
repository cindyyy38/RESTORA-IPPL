<script setup>
import { ref, onMounted } from 'vue'
import { api, KATEGORI_LIST } from '../services/api'
import {
  restoraStore,
  formatRp,
  showToast,
  bukaModalPro,
  bisaAksesPro,
  pakaiTrialPro,
  sisaTrialPro
} from '../stores/restora'

const rows = ref([])
const ringkasan = ref({
  total_transaksi: 0,
  total_terjual: 0,
  total_pendapatan: 0,
  total_laba: 0
})

const cari = ref('')
const kategori = ref('semua')
const dari = ref('')
const sampai = ref('')

const muatLaporan = async () => {
  const res = await api.getLaporan({
    dari: dari.value,
    sampai: sampai.value,
    kategori: kategori.value,
    q: cari.value
  })
  if (res?.ok) {
    rows.value = res.data || []
    ringkasan.value = res.ringkasan
  }
}

const cetakLaporan = () => {
  window.print()
}

// RF-11: Unduh laporan penjualan sebagai file CSV (3x masa percobaan gratis, lalu ReStora Pro)
const unduhCsv = () => {
  if (!bisaAksesPro()) {
    showToast(
      'Masa Percobaan Habis',
      '3x masa percobaan gratis telah habis. Berlangganan ReStora Pro untuk mengunduh laporan CSV.',
      'warning'
    )
    bukaModalPro()
    return
  }
  if (rows.value.length === 0) {
    showToast('Data Kosong', 'Tidak ada data penjualan untuk diunduh.', 'warning')
    return
  }
  if (!pakaiTrialPro()) return
  const header = ['Kode', 'Tanggal', 'Kasir', 'Nama Barang', 'Kategori', 'Jumlah', 'Harga Satuan', 'Subtotal', 'Laba Kotor']
  const lines = [
    header.join(';'),
    ...rows.value.map((r) =>
      [
        r.kode_transaksi,
        r.tanggal_teks,
        r.nama_kasir,
        r.nama_barang,
        r.kategori,
        r.jumlah,
        r.harga_satuan,
        r.subtotal,
        r.laba_kotor
      ].join(';')
    )
  ]
  const blob = new Blob(['\ufeff' + lines.join('\n')], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `laporan_restora_${new Date().toISOString().slice(0, 10)}.csv`
  link.click()
  URL.revokeObjectURL(url)
  showToast('Laporan Diunduh', 'File CSV laporan penjualan berhasil disimpan.', 'success')
}

onMounted(muatLaporan)
</script>

<template>
  <div class="space-y-5">
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
      <h2 class="text-xl font-bold text-slate-900">Laporan Penjualan</h2>
      <div class="flex items-center gap-2 no-print">
        <button
          type="button"
          @click="unduhCsv"
          class="px-3.5 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
        >
          <span class="material-symbols-outlined text-[16px]">download</span>
          <span>Simpan CSV</span>
          <span
            v-if="!restoraStore.isPro"
            class="text-[10px] font-bold px-1.5 py-0.5 rounded bg-blue-50 text-[#2563eb] border border-blue-200"
          >
            {{ sisaTrialPro() > 0 ? `TRIAL ${sisaTrialPro()}/3` : 'PRO' }}
          </span>
        </button>
        <button
          type="button"
          @click="cetakLaporan"
          class="px-4 py-2 rounded-xl bg-[#2563eb] hover:bg-blue-700 text-white text-xs font-semibold flex items-center gap-1.5 shadow-sm cursor-pointer"
        >
          <span class="material-symbols-outlined text-[16px]">print</span>
          <span>Cetak Laporan</span>
        </button>
      </div>
    </div>

    <!-- 4 Kartu Ringkasan -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
        <p class="text-xs font-semibold text-slate-500">Total Transaksi</p>
        <p class="text-2xl font-bold text-slate-900 mt-1">{{ ringkasan.total_transaksi }}</p>
      </div>
      <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
        <p class="text-xs font-semibold text-slate-500">Total Item Terjual</p>
        <p class="text-2xl font-bold text-slate-900 mt-1">{{ ringkasan.total_terjual }} unit</p>
      </div>
      <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
        <p class="text-xs font-semibold text-slate-500">Total Pendapatan</p>
        <p class="text-2xl font-bold text-[#2563eb] mt-1">{{ formatRp(ringkasan.total_pendapatan) }}</p>
      </div>
      <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
        <p class="text-xs font-semibold text-slate-500">Estimasi Laba Kotor</p>
        <p class="text-2xl font-bold text-emerald-700 mt-1">{{ formatRp(ringkasan.total_laba) }}</p>
      </div>
    </div>

    <!-- Tabel & Filter Bersih -->
    <div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
      <div class="p-4 border-b border-slate-100 flex flex-wrap items-center gap-2.5 no-print">
        <div class="relative flex-1 min-w-[190px]">
          <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-[18px]">
            search
          </span>
          <input
            v-model="cari"
            @input="muatLaporan"
            type="text"
            placeholder="Cari transaksi atau barang..."
            class="w-full h-10 pl-9 pr-3 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
          />
        </div>

        <select
          v-model="kategori"
          @change="muatLaporan"
          class="h-10 px-3 rounded-xl border border-slate-300 text-sm bg-white cursor-pointer"
        >
          <option value="semua">Semua Kategori</option>
          <option v-for="kat in KATEGORI_LIST" :key="kat" :value="kat">{{ kat }}</option>
        </select>

        <div class="flex flex-wrap items-center gap-2">
          <span class="text-xs font-semibold text-slate-500">Periode:</span>
          <input
            v-model="dari"
            @change="muatLaporan"
            type="date"
            title="Tanggal mulai periode laporan"
            class="h-10 px-3 rounded-xl border border-slate-300 text-sm bg-white"
          />
          <span class="text-xs font-semibold text-slate-400">s/d</span>
          <input
            v-model="sampai"
            @change="muatLaporan"
            type="date"
            title="Tanggal akhir periode laporan"
            class="h-10 px-3 rounded-xl border border-slate-300 text-sm bg-white"
          />
          <button
            v-if="dari || sampai"
            type="button"
            @click="dari = ''; sampai = ''; muatLaporan()"
            class="h-10 px-3 rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 text-xs font-semibold text-slate-600 cursor-pointer"
          >
            Reset
          </button>
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse text-sm">
          <thead>
            <tr class="bg-slate-50 border-b border-slate-100 text-[11px] font-bold uppercase tracking-wider text-slate-500">
              <th class="py-3.5 px-5">Tanggal</th>
              <th class="py-3.5 px-4">Kode</th>
              <th class="py-3.5 px-4">Nama Barang</th>
              <th class="py-3.5 px-4">Kategori</th>
              <th class="py-3.5 px-4 text-center">Jumlah</th>
              <th class="py-3.5 px-4 text-right">Subtotal</th>
              <th class="py-3.5 px-5 text-right">Laba</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="(r, idx) in rows" :key="idx" class="hover:bg-slate-50/70">
              <td class="py-3.5 px-5 text-slate-500 whitespace-nowrap">{{ r.tanggal_teks }}</td>
              <td class="py-3.5 px-4 font-semibold text-slate-800 whitespace-nowrap">{{ r.kode_transaksi }}</td>
              <td class="py-3.5 px-4 font-semibold text-slate-900">{{ r.nama_barang }}</td>
              <td class="py-3.5 px-4 text-slate-600">{{ r.kategori }}</td>
              <td class="py-3.5 px-4 text-center font-semibold">{{ r.jumlah }}</td>
              <td class="py-3.5 px-4 text-right font-bold text-slate-900">{{ formatRp(r.subtotal) }}</td>
              <td class="py-3.5 px-5 text-right font-bold text-emerald-700">+{{ formatRp(r.laba_kotor) }}</td>
            </tr>
            <tr v-if="rows.length === 0">
              <td colspan="7" class="py-10 text-center text-xs text-slate-400">
                Tidak ada data penjualan pada filter ini.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
