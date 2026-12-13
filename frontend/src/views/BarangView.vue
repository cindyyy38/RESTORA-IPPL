<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api, KATEGORI_LIST } from '../services/api'
import { formatRp, showToast } from '../stores/restora'
import ModalBarang from '../components/ModalBarang.vue'

const router = useRouter()
const daftarBarang = ref([])
const cari = ref('')
const filterKategori = ref('all')
const filterStatus = ref('all')

const modalOpen = ref(false)
const barangEdit = ref(null)

const muatBarang = async () => {
  daftarBarang.value = await api.getBarang()
}

const statusBarang = (b) => {
  if (Number(b.stok) <= 0) return 'habis'
  if (Number(b.stok) <= Number(b.stok_minimum)) return 'menipis'
  return 'tersedia'
}

const barangTersaring = computed(() => {
  const q = cari.value.trim().toLowerCase()
  return daftarBarang.value.filter((b) => {
    const cocokNama = !q || b.nama_barang.toLowerCase().includes(q)
    const cocokKat = filterKategori.value === 'all' || b.kategori === filterKategori.value
    const cocokStatus = filterStatus.value === 'all' || statusBarang(b) === filterStatus.value
    return cocokNama && cocokKat && cocokStatus
  })
})

const bukaTambah = () => {
  barangEdit.value = null
  modalOpen.value = true
}

const bukaEdit = (item) => {
  barangEdit.value = item
  modalOpen.value = true
}

const simpanBarang = async (payload) => {
  const target = daftarBarang.value.find((b) => String(b.id) === String(payload.barang_id))
  if (!target) {
    showToast('Gagal Menyimpan', 'Data barang tidak ditemukan.', 'error')
    return
  }

  const isTambahStok = payload.mode === 'tambah_stok'
  const stokBaru = isTambahStok
    ? Number(target.stok || 0) + Number(payload.jumlah_tambah || 0)
    : Number(payload.stok || 0)

  const res = await api.ubahBarang(target.id, {
    nama_barang: target.nama_barang,
    kategori: target.kategori,
    harga_modal: Number(target.harga_modal || 0),
    harga_jual: Number(target.harga_jual || 0),
    stok: stokBaru,
    stok_minimum: Number(payload.stok_minimum ?? target.stok_minimum ?? 5)
  })

  if (!res?.ok) {
    showToast('Gagal Menyimpan', res?.pesan || 'Terjadi kesalahan.', 'error')
    return
  }

  modalOpen.value = false
  if (isTambahStok) {
    showToast(
      'Stok Ditambahkan',
      `Stok "${target.nama_barang}" ditambah +${payload.jumlah_tambah} unit (total: ${stokBaru} unit).`,
      'success'
    )
  } else {
    showToast('Berhasil', `Stok "${target.nama_barang}" diperbarui menjadi ${stokBaru} unit.`, 'success')
  }
  await muatBarang()
}

const bukaRekomendasiHarga = (query = {}) => {
  modalOpen.value = false
  router.push({ path: '/harga', query })
}

const hapusItem = async (item) => {
  if (!window.confirm(`Hapus barang "${item.nama_barang}"?`)) return
  const res = await api.hapusBarang(item.id)
  if (!res?.ok) {
    showToast('Gagal Menghapus', res?.pesan || 'Terjadi kesalahan.', 'error')
    return
  }
  showToast('Barang Dihapus', res.pesan, 'info')
  await muatBarang()
}

onMounted(muatBarang)
</script>

<template>
  <div class="space-y-5">
    <!-- Header & Tombol Tambah -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
      <h2 class="text-xl font-bold text-slate-900">Data Barang</h2>
      <button
        type="button"
        @click="bukaTambah"
        class="px-4 py-2.5 rounded-xl bg-[#2563eb] hover:bg-blue-700 text-white text-xs font-semibold flex items-center justify-center gap-1.5 shadow-sm cursor-pointer"
      >
        <span class="material-symbols-outlined text-[18px]">add</span>
        <span>Tambah Barang</span>
      </button>
    </div>

    <!-- Kartu Tabel & Filter Bersih -->
    <div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
      <div class="p-4 border-b border-slate-100 flex flex-wrap items-center gap-3">
        <!-- Cari -->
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

        <!-- Kategori -->
        <select
          v-model="filterKategori"
          class="h-10 px-3 rounded-xl border border-slate-300 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb] cursor-pointer"
        >
          <option value="all">Semua Kategori</option>
          <option v-for="kat in KATEGORI_LIST" :key="kat" :value="kat">{{ kat }}</option>
        </select>

        <!-- Status -->
        <div class="flex items-center bg-slate-100 p-1 rounded-xl gap-0.5">
          <button
            v-for="st in [
              { id: 'all', label: 'Semua' },
              { id: 'tersedia', label: 'Tersedia' },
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
            class="px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors cursor-pointer"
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
              <th class="py-3.5 px-4 text-right">Harga Modal</th>
              <th class="py-3.5 px-4 text-right">Harga Jual</th>
              <th class="py-3.5 px-4 text-center">Stok</th>
              <th class="py-3.5 px-4 text-center">Status</th>
              <th class="py-3.5 px-5 text-right">Aksi</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="b in barangTersaring" :key="b.id" class="hover:bg-slate-50/70">
              <td class="py-3.5 px-5 font-semibold text-slate-900">{{ b.nama_barang }}</td>
              <td class="py-3.5 px-4 text-slate-600">{{ b.kategori }}</td>
              <td class="py-3.5 px-4 text-right text-slate-600">{{ formatRp(b.harga_modal) }}</td>
              <td class="py-3.5 px-4 text-right font-bold text-slate-900">{{ formatRp(b.harga_jual) }}</td>
              <td class="py-3.5 px-4 text-center font-semibold">{{ b.stok }}</td>
              <td class="py-3.5 px-4 text-center">
                <span
                  :class="
                    statusBarang(b) === 'habis'
                      ? 'bg-rose-50 text-rose-700'
                      : statusBarang(b) === 'menipis'
                        ? 'bg-amber-50 text-amber-700'
                        : 'bg-emerald-50 text-emerald-700'
                  "
                  class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold"
                >
                  {{ statusBarang(b) === 'habis' ? 'Habis' : statusBarang(b) === 'menipis' ? 'Menipis' : 'Tersedia' }}
                </span>
              </td>
              <td class="py-3.5 px-5 text-right space-x-1.5 whitespace-nowrap">
                <button
                  type="button"
                  @click="bukaEdit(b)"
                  class="px-2.5 py-1.5 rounded-lg bg-blue-50 text-[#2563eb] hover:bg-blue-100 text-xs font-semibold cursor-pointer"
                >
                  Ubah
                </button>
                <button
                  type="button"
                  @click="hapusItem(b)"
                  class="px-2.5 py-1.5 rounded-lg bg-rose-50 text-rose-600 hover:bg-rose-100 text-xs font-semibold cursor-pointer"
                >
                  Hapus
                </button>
              </td>
            </tr>
            <tr v-if="barangTersaring.length === 0">
              <td colspan="7" class="py-10 text-center text-xs text-slate-400">
                Tidak ada data barang yang sesuai.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <ModalBarang
      :isOpen="modalOpen"
      :barangEdit="barangEdit"
      :daftarBarang="daftarBarang"
      @close="modalOpen = false"
      @save="simpanBarang"
      @keRekomendasi="bukaRekomendasiHarga"
    />
  </div>
</template>
