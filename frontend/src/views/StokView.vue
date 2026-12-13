<script setup>
import { ref, computed, reactive, onMounted } from 'vue'
import { api } from '../services/api'
import { showToast } from '../stores/restora'

const daftarBarang = ref([])
const cari = ref('')
const filterStatus = ref('all')
const inputRestock = reactive({})
const sedangSimpan = reactive({})

const muatBarang = async () => {
  daftarBarang.value = await api.getBarang()
  for (const b of daftarBarang.value) {
    if (inputRestock[b.id] === undefined) {
      inputRestock[b.id] = ''
    }
  }
}

const getStatus = (b) => {
  if (Number(b.stok) <= 0) return 'habis'
  if (Number(b.stok) <= Number(b.stok_minimum)) return 'menipis'
  return 'aman'
}

const statAman = computed(() => daftarBarang.value.filter((b) => getStatus(b) === 'aman').length)
const statMenipis = computed(() => daftarBarang.value.filter((b) => getStatus(b) === 'menipis').length)
const statHabis = computed(() => daftarBarang.value.filter((b) => getStatus(b) === 'habis').length)

const barangTersaring = computed(() => {
  const q = cari.value.trim().toLowerCase()
  return daftarBarang.value.filter((b) => {
    const cocokNama = !q || b.nama_barang.toLowerCase().includes(q)
    const cocokStatus = filterStatus.value === 'all' || getStatus(b) === filterStatus.value
    return cocokNama && cocokStatus
  })
})

const prosesRestock = async (b, dariAutoSave = false) => {
  if (sedangSimpan[b.id]) return

  const raw = inputRestock[b.id]
  if (dariAutoSave && (raw === '' || raw === null || raw === undefined)) {
    return
  }

  const qty = Number(raw || 0)
  if (!Number.isFinite(qty) || qty <= 0) {
    if (!dariAutoSave) {
      showToast('Perhatian', 'Masukkan jumlah stok masuk minimal 1 unit.', 'warning')
    } else {
      inputRestock[b.id] = ''
    }
    return
  }

  sedangSimpan[b.id] = true
  inputRestock[b.id] = ''
  const res = await api.restockBarang(b.id, qty)
  sedangSimpan[b.id] = false

  if (!res?.ok) {
    showToast('Gagal Restock', res?.pesan || 'Terjadi kesalahan.', 'error')
    return
  }
  showToast('Stok Tersimpan', res.pesan, 'success')
  await muatBarang()
}

onMounted(muatBarang)
</script>

<template>
  <div class="space-y-5">
    <h2 class="text-xl font-bold text-slate-900">Pantau Stok Barang</h2>

    <!-- 3 Kartu Status -->
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
      <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
        <p class="text-xs font-semibold text-slate-500">Stok Aman</p>
        <p class="text-2xl font-bold text-slate-900 mt-1">{{ statAman }}</p>
      </div>

      <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
        <p class="text-xs font-semibold text-slate-500">Stok Menipis</p>
        <p class="text-2xl font-bold text-slate-900 mt-1">{{ statMenipis }}</p>
      </div>

      <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
        <p class="text-xs font-semibold text-slate-500">Stok Habis</p>
        <p class="text-2xl font-bold text-slate-900 mt-1">{{ statHabis }}</p>
      </div>
    </div>

    <!-- Tabel Stok -->
    <div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
      <div class="p-4 border-b border-slate-100 flex flex-wrap items-center gap-3">
        <div class="relative flex-1 min-w-[200px]">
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

        <div class="flex items-center bg-slate-100 p-1 rounded-xl gap-0.5">
          <button
            v-for="st in [
              { id: 'all', label: 'Semua' },
              { id: 'aman', label: 'Aman' },
              { id: 'menipis', label: 'Menipis' },
              { id: 'habis', label: 'Habis' }
            ]"
            :key="st.id"
            type="button"
            @click="filterStatus = st.id"
            :class="
              filterStatus === st.id
                ? 'bg-[#2563eb] text-white shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            "
            class="px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer"
          >
            {{ st.label }}
          </button>
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse text-sm">
          <thead>
            <tr class="bg-slate-50 border-b border-slate-100 text-[11px] font-bold uppercase tracking-wider text-slate-500">
              <th class="py-3.5 px-5">Nama Barang</th>
              <th class="py-3.5 px-4">Kategori</th>
              <th class="py-3.5 px-4 text-center">Stok Saat Ini</th>
              <th class="py-3.5 px-4 text-center">Batas Minimum</th>
              <th class="py-3.5 px-4 text-center">Status</th>
              <th class="py-3.5 px-5 text-right">Tambah Stok</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="b in barangTersaring" :key="b.id" class="hover:bg-slate-50/70">
              <td class="py-3.5 px-5 font-semibold text-slate-900">{{ b.nama_barang }}</td>
              <td class="py-3.5 px-4 text-slate-600">{{ b.kategori }}</td>
              <td class="py-3.5 px-4 text-center font-bold">{{ b.stok }} unit</td>
              <td class="py-3.5 px-4 text-center text-slate-500">{{ b.stok_minimum }} unit</td>
              <td class="py-3.5 px-4 text-center">
                <span
                  :class="
                    getStatus(b) === 'habis'
                      ? 'bg-rose-50 text-rose-700'
                      : getStatus(b) === 'menipis'
                        ? 'bg-amber-50 text-amber-700'
                        : 'bg-emerald-50 text-emerald-700'
                  "
                  class="px-2.5 py-1 rounded-full text-xs font-semibold"
                >
                  {{ getStatus(b) === 'habis' ? 'Habis' : getStatus(b) === 'menipis' ? 'Menipis' : 'Aman' }}
                </span>
              </td>
              <td class="py-3.5 px-5 text-right">
                <div class="inline-flex items-center gap-1.5">
                  <input
                    v-model="inputRestock[b.id]"
                    type="number"
                    min="1"
                    placeholder="0"
                    title="Ketik jumlah stok masuk, otomatis tersimpan saat keluar kolom atau tekan Enter"
                    @blur="prosesRestock(b, true)"
                    @keyup.enter="$event.target.blur()"
                    class="w-16 h-8 px-2 rounded-lg border border-slate-300 text-xs text-center font-semibold focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
                  />
                  <button
                    type="button"
                    @mousedown.prevent
                    @click="prosesRestock(b, false)"
                    class="h-8 px-3 rounded-lg bg-[#2563eb] hover:bg-blue-700 text-white text-xs font-semibold cursor-pointer"
                  >
                    + Restock
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
