<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../services/api'
import { formatRp } from '../stores/restora'
import ModalStruk from '../components/ModalStruk.vue'

const daftarRiwayat = ref([])
const cari = ref('')
const filterTanggal = ref('')

const modalOpen = ref(false)
const detailAktif = ref(null)

const muatRiwayat = async () => {
  daftarRiwayat.value = await api.getRiwayat()
}

const riwayatTersaring = computed(() => {
  const q = cari.value.trim().toLowerCase()
  const tgl = filterTanggal.value
  return daftarRiwayat.value.filter((r) => {
    const cocokTgl = !tgl || r.tanggal_iso === tgl
    const cocokTeks =
      !q ||
      r.kode_transaksi.toLowerCase().includes(q) ||
      (r.daftar_nama_barang || '').toLowerCase().includes(q) ||
      (r.nama_kasir || '').toLowerCase().includes(q)
    return cocokTgl && cocokTeks
  })
})

const bukaDetail = async (id) => {
  detailAktif.value = await api.getDetailRiwayat(id)
  if (detailAktif.value) modalOpen.value = true
}

onMounted(muatRiwayat)
</script>

<template>
  <div class="space-y-5">
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
      <h2 class="text-xl font-bold text-slate-900">Riwayat Transaksi</h2>
      <span class="text-xs font-semibold px-3 py-1.5 rounded-xl bg-white border border-slate-200 text-slate-700 w-fit">
        {{ riwayatTersaring.length }} Transaksi
      </span>
    </div>

    <div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
      <div class="p-4 border-b border-slate-100 flex flex-wrap items-center gap-2.5">
        <div class="relative flex-1 min-w-[200px] max-w-sm">
          <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-[18px]">
            search
          </span>
          <input
            v-model="cari"
            type="text"
            placeholder="Cari kode transaksi atau barang..."
            class="w-full h-10 pl-9 pr-3 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
          />
        </div>

        <div class="flex items-center gap-2">
          <label for="riwayat-tanggal" class="text-xs font-semibold text-slate-500">Tanggal</label>
          <input
            id="riwayat-tanggal"
            v-model="filterTanggal"
            type="date"
            class="h-10 px-3 rounded-xl border border-slate-300 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
          />
          <button
            v-if="filterTanggal"
            type="button"
            @click="filterTanggal = ''"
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
              <th class="py-3.5 px-5">Kode Transaksi</th>
              <th class="py-3.5 px-4">Waktu</th>
              <th class="py-3.5 px-4">Kasir</th>
              <th class="py-3.5 px-4">Barang</th>
              <th class="py-3.5 px-4 text-center">Jumlah</th>
              <th class="py-3.5 px-4 text-right">Total</th>
              <th class="py-3.5 px-5 text-right">Aksi</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="r in riwayatTersaring" :key="r.id" class="hover:bg-slate-50/70">
              <td class="py-3.5 px-5 font-bold text-slate-900 whitespace-nowrap">{{ r.kode_transaksi }}</td>
              <td class="py-3.5 px-4 text-slate-500 whitespace-nowrap">{{ r.tanggal_teks }}</td>
              <td class="py-3.5 px-4 text-slate-700">{{ r.nama_kasir }}</td>
              <td class="py-3.5 px-4 text-slate-600 max-w-xs truncate">{{ r.daftar_nama_barang }}</td>
              <td class="py-3.5 px-4 text-center font-semibold">{{ r.total_item }}</td>
              <td class="py-3.5 px-4 text-right font-bold text-[#2563eb] whitespace-nowrap">
                {{ formatRp(r.total_harga) }}
              </td>
              <td class="py-3.5 px-5 text-right">
                <button
                  type="button"
                  @click="bukaDetail(r.id)"
                  class="px-3 py-1.5 rounded-lg bg-blue-50 text-[#2563eb] hover:bg-blue-100 text-xs font-semibold cursor-pointer"
                >
                  Detail
                </button>
              </td>
            </tr>
            <tr v-if="riwayatTersaring.length === 0">
              <td colspan="7" class="py-10 text-center text-xs text-slate-400">
                Tidak ada riwayat transaksi yang sesuai.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <ModalStruk
      :isOpen="modalOpen"
      :transaksi="detailAktif"
      @close="modalOpen = false"
    />
  </div>
</template>
