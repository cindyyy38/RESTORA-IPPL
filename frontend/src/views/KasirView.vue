<script setup>
import { ref, computed, onMounted } from 'vue'
import { api, KATEGORI_LIST } from '../services/api'
import { formatRp, showToast } from '../stores/restora'
import ModalStruk from '../components/ModalStruk.vue'

const daftarBarang = ref([])
const cari = ref('')
const filterKategori = ref('Semua')
const keranjang = ref([])
const uangBayar = ref(0)
const loading = ref(false)

const modalStrukOpen = ref(false)
const strukTerbaru = ref(null)

const muatBarang = async () => {
  daftarBarang.value = await api.getBarang()
}

const barangTersaring = computed(() => {
  const q = cari.value.trim().toLowerCase()
  return daftarBarang.value.filter((b) => {
    const cocokKat = filterKategori.value === 'Semua' || b.kategori === filterKategori.value
    const cocokNama = !q || b.nama_barang.toLowerCase().includes(q)
    return cocokKat && cocokNama
  })
})

const totalBelanja = computed(() =>
  keranjang.value.reduce((sum, it) => sum + Number(it.harga_jual) * Number(it.jumlah), 0)
)

const kembalian = computed(() => Math.max(0, Number(uangBayar.value || 0) - totalBelanja.value))

const tambahKeKeranjang = (barang) => {
  if (Number(barang.stok) <= 0) {
    showToast('Stok Habis', `Stok "${barang.nama_barang}" sedang kosong.`, 'warning')
    return
  }
  const ada = keranjang.value.find((i) => i.barang_id === barang.id)
  if (ada) {
    if (ada.jumlah >= barang.stok) {
      showToast('Batas Stok', `Stok "${barang.nama_barang}" tersisa ${barang.stok} unit.`, 'warning')
      return
    }
    ada.jumlah++
  } else {
    keranjang.value.push({
      barang_id: barang.id,
      nama_barang: barang.nama_barang,
      harga_jual: Number(barang.harga_jual),
      stok_tersedia: Number(barang.stok),
      jumlah: 1
    })
  }
}

const ubahJumlah = (barangId, delta) => {
  const item = keranjang.value.find((i) => i.barang_id === barangId)
  if (!item) return
  const baru = item.jumlah + delta
  if (baru <= 0) {
    keranjang.value = keranjang.value.filter((i) => i.barang_id !== barangId)
    return
  }
  if (baru > item.stok_tersedia) {
    showToast('Stok Tidak Cukup', `Stok "${item.nama_barang}" hanya ${item.stok_tersedia} unit.`, 'warning')
    return
  }
  item.jumlah = baru
}

const pakaiUangPas = () => {
  uangBayar.value = totalBelanja.value
}

const simpanTransaksi = async () => {
  if (keranjang.value.length === 0) {
    showToast('Keranjang Kosong', 'Pilih barang terlebih dahulu.', 'warning')
    return
  }
  const bayar = Number(uangBayar.value || 0) === 0 ? totalBelanja.value : Number(uangBayar.value)
  if (bayar < totalBelanja.value) {
    showToast('Pembayaran Kurang', 'Nominal uang bayar lebih kecil dari total belanja.', 'error')
    return
  }

  loading.value = true
  const payload = keranjang.value.map((i) => ({ barang_id: i.barang_id, jumlah: i.jumlah }))
  const res = await api.simpanTransaksi(payload, bayar)
  loading.value = false

  if (!res?.ok) {
    showToast('Transaksi Gagal', res?.pesan || 'Gagal menyimpan transaksi.', 'error')
    return
  }

  strukTerbaru.value = res.transaksi
  modalStrukOpen.value = true
  keranjang.value = []
  uangBayar.value = 0
  showToast('Transaksi Tersimpan', res.pesan, 'success')
  await muatBarang()
}

onMounted(muatBarang)
</script>

<template>
  <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
    <!-- Katalog Produk (Kiri) -->
    <div class="lg:col-span-7 xl:col-span-8 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 space-y-4">
      <div class="flex flex-wrap items-center gap-2.5">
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

        <div class="flex gap-1.5 overflow-x-auto">
          <button
            v-for="kat in ['Semua', ...KATEGORI_LIST]"
            :key="kat"
            type="button"
            @click="filterKategori = kat"
            :class="
              filterKategori === kat
                ? 'bg-[#2563eb] text-white'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            "
            class="px-3 py-2 rounded-xl text-xs font-semibold shrink-0 cursor-pointer transition-colors"
          >
            {{ kat }}
          </button>
        </div>
      </div>

      <div class="grid grid-cols-2 sm:grid-cols-3 gap-3">
        <button
          v-for="b in barangTersaring"
          :key="b.id"
          type="button"
          @click="tambahKeKeranjang(b)"
          :disabled="b.stok <= 0"
          :class="
            b.stok <= 0
              ? 'opacity-50 cursor-not-allowed bg-slate-50'
              : 'hover:border-[#2563eb] hover:bg-blue-50/30 cursor-pointer bg-white'
          "
          class="text-left p-4 rounded-xl border border-slate-200 flex flex-col justify-between transition-all"
        >
          <div>
            <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">
              {{ b.kategori }}
            </span>
            <p class="font-bold text-sm text-slate-900 mt-0.5 line-clamp-1">{{ b.nama_barang }}</p>
            <p class="text-sm font-bold text-[#2563eb] mt-1">{{ formatRp(b.harga_jual) }}</p>
          </div>
          <div class="mt-3 pt-2.5 border-t border-slate-100 flex items-center justify-between">
            <span
              :class="b.stok <= 0 ? 'text-rose-600 font-bold' : b.stok <= b.stok_minimum ? 'text-amber-600 font-semibold' : 'text-slate-500'"
              class="text-xs"
            >
              Stok: {{ b.stok }}
            </span>
            <span class="w-6 h-6 rounded-lg bg-blue-50 text-[#2563eb] flex items-center justify-center font-bold text-sm">
              +
            </span>
          </div>
        </button>
      </div>
    </div>

    <!-- Keranjang & Pembayaran (Kanan) -->
    <div class="lg:col-span-5 xl:col-span-4 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 space-y-4 sticky top-20">
      <div class="flex items-center justify-between pb-3 border-b border-slate-100">
        <h3 class="text-sm font-bold text-slate-800 flex items-center gap-2">
          <span class="material-symbols-outlined text-[#2563eb] text-[20px]">shopping_cart</span>
          <span>Keranjang</span>
        </h3>
        <button
          v-if="keranjang.length > 0"
          type="button"
          @click="keranjang = []"
          class="text-xs font-semibold text-rose-600 hover:underline cursor-pointer"
        >
          Kosongkan
        </button>
      </div>

      <div class="space-y-2.5 max-h-72 overflow-y-auto pr-1">
        <div v-if="keranjang.length === 0" class="py-10 text-center text-slate-400 text-xs">
          Belum ada barang dipilih.
        </div>

        <div
          v-for="item in keranjang"
          :key="item.barang_id"
          class="p-3 rounded-xl bg-slate-50 border border-slate-100 flex items-center justify-between gap-2"
        >
          <div class="min-w-0">
            <p class="text-xs font-bold text-slate-800 truncate">{{ item.nama_barang }}</p>
            <p class="text-[11px] text-slate-500">
              {{ formatRp(item.harga_jual) }} × {{ item.jumlah }} =
              <span class="font-semibold text-slate-800">{{ formatRp(item.harga_jual * item.jumlah) }}</span>
            </p>
          </div>
          <div class="flex items-center gap-1.5 shrink-0">
            <button
              type="button"
              @click="ubahJumlah(item.barang_id, -1)"
              class="w-7 h-7 rounded-lg bg-white border border-slate-200 text-slate-700 font-bold text-xs hover:bg-slate-100 cursor-pointer"
            >
              -
            </button>
            <span class="w-6 text-center text-xs font-bold">{{ item.jumlah }}</span>
            <button
              type="button"
              @click="ubahJumlah(item.barang_id, 1)"
              class="w-7 h-7 rounded-lg bg-white border border-slate-200 text-slate-700 font-bold text-xs hover:bg-slate-100 cursor-pointer"
            >
              +
            </button>
          </div>
        </div>
      </div>

      <div class="pt-3 border-t border-slate-100 space-y-3">
        <div class="flex justify-between items-center">
          <span class="text-xs font-semibold text-slate-500">Total Pembayaran</span>
          <span class="text-xl font-bold text-[#2563eb]">{{ formatRp(totalBelanja) }}</span>
        </div>

        <div>
          <div class="flex items-center justify-between mb-1">
            <label class="text-xs font-semibold text-slate-700">Uang Bayar (Rp)</label>
            <button
              v-if="totalBelanja > 0"
              type="button"
              @click="pakaiUangPas"
              class="text-[11px] font-semibold text-[#2563eb] hover:underline cursor-pointer"
            >
              Uang Pas
            </button>
          </div>
          <input
            v-model.number="uangBayar"
            type="number"
            min="0"
            placeholder="0"
            class="w-full h-10 px-3.5 rounded-xl border border-slate-300 text-sm font-bold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
          />
        </div>

        <div class="flex justify-between text-xs font-semibold">
          <span class="text-slate-500">Kembalian</span>
          <span class="text-emerald-700">{{ formatRp(kembalian) }}</span>
        </div>

        <button
          type="button"
          @click="simpanTransaksi"
          :disabled="loading || keranjang.length === 0"
          class="w-full h-11 rounded-xl bg-[#2563eb] hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm flex items-center justify-center gap-2 shadow-sm cursor-pointer"
        >
          <span class="material-symbols-outlined text-[18px]">check_circle</span>
          <span>{{ loading ? 'Memproses...' : 'Simpan Transaksi' }}</span>
        </button>
      </div>
    </div>

    <ModalStruk
      :isOpen="modalStrukOpen"
      :transaksi="strukTerbaru"
      @close="modalStrukOpen = false"
    />
  </div>
</template>
