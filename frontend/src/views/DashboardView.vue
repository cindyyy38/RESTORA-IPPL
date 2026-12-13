<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../services/api'
import { restoraStore, formatRp } from '../stores/restora'

const isPemilik = computed(() => restoraStore.user?.role === 'pemilik')

const ringkasanBarang = ref({
  total_produk: 0,
  total_stok: 0,
  jumlah_habis: 0,
  jumlah_menipis: 0
})

const ringkasanTrx = ref({
  total_transaksi: 0,
  total_pendapatan: 0,
  transaksi_hari_ini: 0
})

const barangKritis = ref([])
const transaksiTerbaru = ref([])

const muatDashboard = async () => {
  const data = await api.getDashboard()
  if (data?.ok) {
    ringkasanBarang.value = data.ringkasan_barang
    ringkasanTrx.value = data.ringkasan_trx
    barangKritis.value = data.barang_kritis || []
    transaksiTerbaru.value = data.transaksi_terbaru || []
  }
}

onMounted(muatDashboard)
</script>

<template>
  <div class="space-y-6">
    <!-- 4 Kartu KPI -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
        <span class="text-xs font-semibold text-slate-500">Total Barang</span>
        <p class="text-2xl font-bold text-slate-900 mt-2">{{ ringkasanBarang.total_produk }}</p>
        <p class="text-xs text-slate-400 mt-0.5">{{ ringkasanBarang.total_stok }} unit tersedia</p>
      </div>

      <div class="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
        <span class="text-xs font-semibold text-slate-500">Perlu Restock</span>
        <p class="text-2xl font-bold text-slate-900 mt-2">
          {{ ringkasanBarang.jumlah_habis + ringkasanBarang.jumlah_menipis }}
        </p>
        <p class="text-xs text-slate-400 mt-0.5">
          {{ ringkasanBarang.jumlah_habis }} habis, {{ ringkasanBarang.jumlah_menipis }} menipis
        </p>
      </div>

      <div class="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
        <span class="text-xs font-semibold text-slate-500">Total Transaksi</span>
        <p class="text-2xl font-bold text-slate-900 mt-2">{{ ringkasanTrx.total_transaksi }}</p>
        <p class="text-xs text-slate-400 mt-0.5">{{ ringkasanTrx.transaksi_hari_ini }} transaksi hari ini</p>
      </div>

      <div v-if="isPemilik" class="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
        <span class="text-xs font-semibold text-slate-500">Total Pendapatan</span>
        <p class="text-2xl font-bold text-slate-900 mt-2">{{ formatRp(ringkasanTrx.total_pendapatan) }}</p>
        <p class="text-xs text-slate-400 mt-0.5">Akumulasi penjualan</p>
      </div>

      <div v-else class="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
        <span class="text-xs font-semibold text-slate-500">Transaksi Hari Ini</span>
        <p class="text-2xl font-bold text-slate-900 mt-2">{{ ringkasanTrx.transaksi_hari_ini }}</p>
        <p class="text-xs text-slate-400 mt-0.5">Order selesai hari ini</p>
      </div>
    </div>

    <!-- 2 Kolom Informasi -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- Transaksi Terakhir -->
      <div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
        <div class="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
          <h3 class="text-sm font-bold text-slate-800">Transaksi Terakhir</h3>
          <router-link to="/riwayat" class="text-xs font-semibold text-[#2563eb] hover:underline">
            Lihat Semua
          </router-link>
        </div>

        <div class="divide-y divide-slate-100">
          <div
            v-for="trx in transaksiTerbaru"
            :key="trx.id"
            class="px-5 py-3.5 flex items-center justify-between gap-3 hover:bg-slate-50/70"
          >
            <div>
              <p class="text-xs font-bold text-slate-800">{{ trx.kode_transaksi }}</p>
              <p class="text-[11px] text-slate-500 mt-0.5">
                {{ trx.tanggal_teks }} • {{ trx.nama_kasir }}
              </p>
            </div>
            <p class="text-xs font-bold text-[#2563eb] shrink-0">{{ formatRp(trx.total_harga) }}</p>
          </div>
          <div v-if="transaksiTerbaru.length === 0" class="p-8 text-center text-xs text-slate-400">
            Belum ada transaksi tercatat.
          </div>
        </div>
      </div>

      <!-- Peringatan Stok Kritis -->
      <div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
        <div class="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
          <h3 class="text-sm font-bold text-slate-800">Peringatan Stok Kritis</h3>
          <router-link to="/stok" class="text-xs font-semibold text-[#2563eb] hover:underline">
            Pantau Stok
          </router-link>
        </div>

        <div class="divide-y divide-slate-100">
          <div
            v-for="b in barangKritis"
            :key="b.id"
            class="px-5 py-3.5 flex items-center justify-between gap-3 hover:bg-slate-50/70"
          >
            <div>
              <p class="text-xs font-bold text-slate-800">{{ b.nama_barang }}</p>
              <p class="text-[11px] text-slate-500 mt-0.5">
                {{ b.kategori }} • Minimum {{ b.stok_minimum }} unit
              </p>
            </div>
            <span
              :class="
                b.stok <= 0
                  ? 'bg-rose-50 text-rose-700 border-rose-200'
                  : 'bg-amber-50 text-amber-700 border-amber-200'
              "
              class="text-[11px] font-bold px-2.5 py-1 rounded-full border shrink-0"
            >
              {{ b.stok <= 0 ? 'Stok Habis' : `Sisa ${b.stok} unit` }}
            </span>
          </div>
          <div v-if="barangKritis.length === 0" class="p-8 text-center text-xs text-emerald-600 font-medium">
            Seluruh stok barang dalam kondisi aman.
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
