<script setup>
import { ref, computed, reactive, onMounted } from 'vue'
import { api } from '../services/api'
import { showToast } from '../stores/restora'

const daftarPrediksi = ref([])
const cari = ref('')
const jumlahRestockManual = reactive({})

const muatPrediksi = async () => {
  daftarPrediksi.value = await api.getPrediksiStok()
  for (const p of daftarPrediksi.value) {
    if (jumlahRestockManual[p.barang_id] === undefined) {
      jumlahRestockManual[p.barang_id] = ''
    }
  }
}

const jumlahMerah = computed(() => daftarPrediksi.value.filter((p) => p.level === 'merah').length)
const jumlahKuning = computed(() => daftarPrediksi.value.filter((p) => p.level === 'kuning').length)
const jumlahHijau = computed(() => daftarPrediksi.value.filter((p) => p.level === 'hijau').length)

const prediksiTersaring = computed(() => {
  const q = cari.value.trim().toLowerCase()
  if (!q) return daftarPrediksi.value
  return daftarPrediksi.value.filter(
    (p) => p.nama_barang.toLowerCase().includes(q) || p.kategori.toLowerCase().includes(q)
  )
})

const restockBarang = async (item) => {
  const raw = jumlahRestockManual[item.barang_id]
  const qty = raw !== '' && raw !== null && raw !== undefined ? Number(raw) : Number(item.saran_restock || 0)
  if (!Number.isFinite(qty) || qty <= 0) {
    showToast('Perhatian', 'Masukkan jumlah restock minimal 1 unit.', 'warning')
    return
  }
  const res = await api.restockBarang(item.barang_id, qty)
  if (res?.ok) {
    jumlahRestockManual[item.barang_id] = ''
    showToast('Restock Berhasil', res.pesan, 'success')
    await muatPrediksi()
  }
}

const cetakRencana = () => {
  window.print()
}

onMounted(muatPrediksi)
</script>

<template>
  <div class="space-y-5">
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <h2 class="text-xl font-bold text-slate-900">Prediksi Kebutuhan Stok</h2>
        <span class="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200">
          {{ jumlahMerah + jumlahKuning }} Perlu Restock
        </span>
      </div>
      <button
        type="button"
        @click="cetakRencana"
        class="px-4 py-2 rounded-xl bg-[#2563eb] hover:bg-blue-700 text-white text-xs font-semibold flex items-center gap-1.5 shadow-sm cursor-pointer w-fit no-print"
      >
        <span class="material-symbols-outlined text-[16px]">print</span>
        <span>Cetak Rencana Restock</span>
      </button>
    </div>

    <!-- 3 Stat Cards -->
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
      <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
        <p class="text-xs font-semibold text-slate-500">Segera Restock</p>
        <p class="text-2xl font-bold text-slate-900 mt-1">{{ jumlahMerah }}</p>
      </div>

      <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
        <p class="text-xs font-semibold text-slate-500">Perlu Restock</p>
        <p class="text-2xl font-bold text-slate-900 mt-1">{{ jumlahKuning }}</p>
      </div>

      <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
        <p class="text-xs font-semibold text-slate-500">Stok Aman</p>
        <p class="text-2xl font-bold text-slate-900 mt-1">{{ jumlahHijau }}</p>
      </div>
    </div>

    <!-- Tabel Prediksi AI -->
    <div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
      <div class="p-4 border-b border-slate-100 no-print">
        <div class="relative max-w-sm">
          <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-[18px]">
            search
          </span>
          <input
            v-model="cari"
            type="text"
            placeholder="Cari barang..."
            class="w-full h-10 pl-9 pr-3 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
          />
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse text-sm">
          <thead>
            <tr class="bg-slate-50 border-b border-slate-100 text-[11px] font-bold uppercase tracking-wider text-slate-500">
              <th class="py-3.5 px-5">Nama Barang</th>
              <th class="py-3.5 px-4 text-center">Stok</th>
              <th class="py-3.5 px-4 text-center">Terjual (7 Hari)</th>
              <th class="py-3.5 px-4 text-center">Estimasi Habis</th>
              <th class="py-3.5 px-4 text-center">Saran Restock</th>
              <th class="py-3.5 px-4 text-center">Status</th>
              <th class="py-3.5 px-5 text-right no-print">Aksi</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="p in prediksiTersaring" :key="p.barang_id" class="hover:bg-slate-50/70">
              <td class="py-3.5 px-5">
                <p class="font-semibold text-slate-900">{{ p.nama_barang }}</p>
                <p class="text-xs text-slate-500">{{ p.ringkasan }}</p>
              </td>
              <td class="py-3.5 px-4 text-center font-bold">{{ p.stok }}</td>
              <td class="py-3.5 px-4 text-center text-slate-600">{{ p.terjual_7_hari }} unit</td>
              <td class="py-3.5 px-4 text-center font-medium text-slate-700">{{ p.estimasi_teks }}</td>
              <td class="py-3.5 px-4 text-center">
                <span v-if="p.saran_restock > 0" class="font-bold text-[#2563eb]">
                  +{{ p.saran_restock }} unit
                </span>
                <span v-else class="text-slate-400">-</span>
              </td>
              <td class="py-3.5 px-4 text-center">
                <span
                  :class="
                    p.level === 'merah'
                      ? 'bg-rose-50 text-rose-700'
                      : p.level === 'kuning'
                        ? 'bg-amber-50 text-amber-700'
                        : 'bg-emerald-50 text-emerald-700'
                  "
                  class="px-2.5 py-1 rounded-full text-xs font-semibold whitespace-nowrap"
                >
                  {{ p.status }}
                </span>
              </td>
              <td class="py-3.5 px-5 text-right no-print">
                <div v-if="p.saran_restock > 0" class="inline-flex items-center gap-1.5">
                  <input
                    v-model="jumlahRestockManual[p.barang_id]"
                    type="number"
                    min="1"
                    :placeholder="String(p.saran_restock)"
                    title="Kosongkan untuk pakai saran AI, atau isi jumlah sendiri"
                    class="w-14 h-8 px-2 rounded-lg border border-slate-300 text-xs text-center font-semibold focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
                  />
                  <button
                    type="button"
                    @click="restockBarang(p)"
                    class="h-8 px-3 rounded-lg bg-[#2563eb] hover:bg-blue-700 text-white text-xs font-semibold cursor-pointer whitespace-nowrap"
                  >
                    Restock
                  </button>
                </div>
                <span v-else class="text-xs text-emerald-600 font-semibold">Aman</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
