<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { api, KATEGORI_LIST } from '../services/api'
import {
  restoraStore,
  formatRp,
  showToast,
  bukaModalPro,
  bisaAksesPro,
  pakaiTrialPro,
  sisaTrialPro,
  PRO_TRIAL_LIMIT
} from '../stores/restora'
import PaywallPro from '../components/PaywallPro.vue'

const route = useRoute()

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

const daftarRekomendasi = ref([])
const riwayatHarga = ref([])
const strategi = ref('seimbang')

// State kalkulator atas
const selectedId = ref(null)
const namaBaru = ref('')
const kategoriBaru = ref('Minuman')
const stokAwalBaru = ref(10)
const inputNamaBaruRef = ref(null)

const modalInput = ref(0)
const marginSlider = ref(25)
const hargaFinalInput = ref(0) // TIDAK berubah otomatis saat slider digeser
const highlightFinal = ref(false)
const highlightCard = ref(false)

const isModeBaru = computed(() => selectedId.value === 'NEW')

const bulatkanHarga = (harga) => {
  if (harga <= 0) return 0
  if (harga >= 10000) return Math.ceil(harga / 500) * 500
  return Math.ceil(harga / 100) * 100
}

const muatData = async (pertahankanPilihan = true) => {
  const res = await api.getRekomendasiHarga(strategi.value)
  if (!res?.ok) return

  daftarRekomendasi.value = res.data || []
  riwayatHarga.value = res.riwayat || []

  if (pertahankanPilihan && selectedId.value === 'NEW') return

  if (daftarRekomendasi.value.length > 0) {
    const ada =
      pertahankanPilihan &&
      daftarRekomendasi.value.find((d) => String(d.barang_id) === String(selectedId.value))
    const target = ada || daftarRekomendasi.value[0]
    pilihProdukKeForm(target, false)
  } else {
    pilihModeBaru(false)
  }
}

const produkAktif = computed(() =>
  isModeBaru.value
    ? null
    : daftarRekomendasi.value.find((d) => String(d.barang_id) === String(selectedId.value)) || null
)

const benchmarkMarginAI = computed(() => {
  if (!isModeBaru.value && produkAktif.value) {
    return Number(produkAktif.value.margin_ai || 25)
  }
  const dasar = MARGIN_KATEGORI[kategoriBaru.value] ?? 25
  const adj = PENYESUAIAN_STRATEGI[strategi.value] ?? 0
  return Math.max(10, Math.min(60, dasar + adj))
})

const simulasiHargaAI = computed(() => {
  const modal = Number(modalInput.value || 0)
  const margin = Number(marginSlider.value || 25)
  if (modal <= 0) return 0
  return bulatkanHarga(modal * (1 + margin / 100))
})

const simulasiLaba = computed(() => {
  const modal = Number(modalInput.value || 0)
  return Math.max(0, Math.round(modal * (Number(marginSlider.value || 0) / 100)))
})

const rataRataMargin = computed(() => {
  const valid = daftarRekomendasi.value.filter((d) => d.harga_modal > 0 && d.harga_sekarang > 0)
  if (valid.length === 0) return '0.0'
  const total = valid.reduce((s, d) => s + ((d.harga_sekarang - d.harga_modal) / d.harga_modal) * 100, 0)
  return (total / valid.length).toFixed(1)
})

const potensiLabaKotor = computed(() =>
  daftarRekomendasi.value.reduce((sum, d) => {
    const selisih = Math.max(0, Number(d.harga_sekarang) - Number(d.harga_modal))
    return sum + selisih * Math.max(1, Number(d.stok || 0))
  }, 0)
)

const pilihModeBaru = (scrollKeAtas = true) => {
  selectedId.value = 'NEW'
  namaBaru.value = ''
  kategoriBaru.value = 'Minuman'
  stokAwalBaru.value = 10
  modalInput.value = 6000
  const dasar = MARGIN_KATEGORI[kategoriBaru.value] ?? 25
  const adj = PENYESUAIAN_STRATEGI[strategi.value] ?? 0
  marginSlider.value = Math.max(10, Math.min(60, dasar + adj))
  hargaFinalInput.value = bulatkanHarga(modalInput.value * (1 + marginSlider.value / 100))
  if (scrollKeAtas) {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
  nextTick(() => {
    inputNamaBaruRef.value?.focus()
  })
}

const onKategoriBaruChange = () => {
  marginSlider.value = benchmarkMarginAI.value
}

const pilihProdukKeForm = (item, scrollKeAtas = true) => {
  if (!item) return
  selectedId.value = item.barang_id
  modalInput.value = Number(item.harga_modal || 0)
  marginSlider.value = Number(item.margin_ai || 25)
  hargaFinalInput.value = Number(item.harga_sekarang || 0)
  if (scrollKeAtas) {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
}

const onDropdownProdukChange = () => {
  if (selectedId.value === 'NEW') {
    pilihModeBaru(false)
    return
  }
  const item = daftarRekomendasi.value.find((d) => String(d.barang_id) === String(selectedId.value))
  if (item) pilihProdukKeForm(item, false)
}

const pilihStrategi = async (kodeStrategi) => {
  strategi.value = kodeStrategi
  const res = await api.getRekomendasiHarga(strategi.value)
  if (res?.ok) {
    daftarRekomendasi.value = res.data || []
    riwayatHarga.value = res.riwayat || []
    if (isModeBaru.value) {
      marginSlider.value = benchmarkMarginAI.value
    } else {
      const item = daftarRekomendasi.value.find((d) => String(d.barang_id) === String(selectedId.value))
      if (item) {
        marginSlider.value = Number(item.margin_ai || 25)
      }
    }
  }
}

// Tombol "Terapkan Saran AI" -> otomatis mengisi Harga Jual Final & menyimpan
const terapkanSaranAILangsung = async () => {
  const saran = simulasiHargaAI.value
  if (saran <= 0) {
    showToast('Perhatian', 'Masukkan harga modal terlebih dahulu.', 'warning')
    return
  }
  hargaFinalInput.value = saran
  highlightFinal.value = true
  setTimeout(() => (highlightFinal.value = false), 700)

  if (isModeBaru.value) {
    if (!namaBaru.value.trim()) {
      showToast(
        'Saran AI Diterapkan',
        `Harga jual final diisi ${formatRp(saran)}. Isi Nama Barang Baru lalu klik Simpan.`,
        'info'
      )
      inputNamaBaruRef.value?.focus()
      return
    }
    await simpanHargaProduk('Menerapkan saran AI untuk barang baru')
  } else {
    if (!produkAktif.value) return
    await simpanHargaProduk('Menerapkan saran AI')
  }

  highlightCard.value = true
  setTimeout(() => (highlightCard.value = false), 700)
}

const simpanHargaProduk = async (alasan = 'Penyesuaian harga oleh Pemilik Usaha') => {
  if (!bisaAksesPro()) {
    bukaModalPro()
    return
  }

  const modal = Number(modalInput.value || 0)
  const hargaBaru = Number(hargaFinalInput.value || 0)

  if (modal <= 0 || hargaBaru <= 0) {
    showToast('Validasi Gagal', 'Harga modal dan harga jual final harus lebih dari Rp0.', 'error')
    return
  }
  if (hargaBaru < modal) {
    const lanjut = window.confirm(
      `Harga jual (${formatRp(hargaBaru)}) lebih rendah dari modal (${formatRp(modal)}). Tetap simpan?`
    )
    if (!lanjut) return
  }

  if (isModeBaru.value) {
    const nama = namaBaru.value.trim()
    if (!nama) {
      showToast('Validasi Gagal', 'Nama barang baru wajib diisi.', 'error')
      inputNamaBaruRef.value?.focus()
      return
    }
    const duplikat = daftarRekomendasi.value.some(
      (d) => d.nama_barang.trim().toLowerCase() === nama.toLowerCase()
    )
    if (duplikat) {
      showToast('Peringatan', `Barang dengan nama "${nama}" sudah ada di katalog.`, 'warning')
      inputNamaBaruRef.value?.focus()
      return
    }

    if (!pakaiTrialPro()) return

    const res = await api.tambahBarang({
      nama_barang: nama,
      kategori: kategoriBaru.value || 'Minuman',
      harga_modal: modal,
      harga_jual: hargaBaru,
      stok: Math.max(0, Number(stokAwalBaru.value || 0)),
      stok_minimum: 5
    })

    if (!res?.ok) {
      showToast('Gagal Menyimpan', res?.pesan || 'Terjadi kesalahan.', 'error')
      return
    }

    restoraStore.lastAddedPricingProductId = res.id
    selectedId.value = res.id
    namaBaru.value = ''
    showToast(
      'Barang & Harga Disimpan',
      `Barang "${nama}" terdaftar (Modal: ${formatRp(modal)}, Jual: ${formatRp(hargaBaru)}).`,
      'success'
    )
    await muatData(true)
    return
  }

  if (!produkAktif.value) return
  if (!pakaiTrialPro()) return

  const res = await api.simpanHarga({
    barang_id: produkAktif.value.barang_id,
    harga_modal: modal,
    harga_baru: hargaBaru,
    harga_rekomendasi: simulasiHargaAI.value,
    alasan
  })

  if (!res?.ok) {
    showToast('Gagal Menyimpan', res?.pesan || 'Terjadi kesalahan.', 'error')
    return
  }

  restoraStore.lastAddedPricingProductId = produkAktif.value.barang_id
  showToast('Harga Disimpan', res.pesan, 'success')
  await muatData(true)
}

const terapkanSaranBarisTabel = async (item) => {
  if (!bisaAksesPro()) {
    bukaModalPro()
    return
  }
  if (!item || item.harga_rekomendasi <= 0) {
    showToast('Perhatian', 'Harga modal belum diatur untuk barang ini.', 'warning')
    return
  }
  if (!pakaiTrialPro()) return

  const res = await api.simpanHarga({
    barang_id: item.barang_id,
    harga_modal: item.harga_modal,
    harga_baru: item.harga_rekomendasi,
    harga_rekomendasi: item.harga_rekomendasi,
    alasan: `Terapkan saran AI (${strategi.value})`
  })

  if (!res?.ok) {
    showToast('Gagal', res?.pesan || 'Tidak dapat menerapkan harga.', 'error')
    return
  }

  selectedId.value = item.barang_id
  restoraStore.lastAddedPricingProductId = item.barang_id
  showToast('Saran AI Diterapkan', `Harga "${item.nama_barang}" diubah menjadi ${formatRp(item.harga_rekomendasi)}.`, 'success')
  await muatData(true)
}

onMounted(async () => {
  await muatData(false)
  if (route.query.mode === 'new') {
    pilihModeBaru(false)
  } else if (route.query.barang_id) {
    const target = daftarRekomendasi.value.find(
      (d) => String(d.barang_id) === String(route.query.barang_id)
    )
    if (target) pilihProdukKeForm(target, false)
  }
})
</script>

<template>
  <PaywallPro
    v-if="!bisaAksesPro()"
    judulFitur="Rekomendasi Harga AI"
    deskripsi="3x masa percobaan gratis Anda telah habis. Berlangganan ReStora Pro (Rp49.000/bulan) untuk melanjutkan penggunaan kalkulator dan rekomendasi harga AI."
  />

  <div v-else class="space-y-5">
    <!-- Header Bersih -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
      <h2 class="text-xl font-bold text-slate-900">Rekomendasi Harga AI</h2>

      <div
        v-if="!restoraStore.isPro"
        class="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-800 w-fit"
      >
        <span class="font-semibold">Percobaan Gratis: sisa {{ sisaTrialPro() }}/{{ PRO_TRIAL_LIMIT }}</span>
        <button
          type="button"
          @click="bukaModalPro"
          class="font-bold text-[#2563eb] hover:underline cursor-pointer"
        >
          Langganan Pro
        </button>
      </div>
    </div>

    <!-- Grid 2 Kolom: Kalkulator Kiri & Saran AI Kanan -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
      <!-- Kolom Kiri: Kalkulator Harga -->
      <div class="lg:col-span-5 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 space-y-4">
        <h3 class="text-sm font-bold text-slate-800 pb-3 border-b border-slate-100">
          Pengaturan Harga
        </h3>

        <!-- Pilih Barang -->
        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1.5">Pilih Barang</label>
          <select
            v-model="selectedId"
            @change="onDropdownProdukChange"
            class="w-full h-10 px-3 rounded-xl border border-slate-300 bg-white text-sm font-medium text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb] cursor-pointer"
          >
            <option value="NEW">Daftarkan Barang Baru</option>
            <option v-for="item in daftarRekomendasi" :key="item.barang_id" :value="item.barang_id">
              {{ item.nama_barang }} ({{ formatRp(item.harga_sekarang) }})
            </option>
          </select>
        </div>

        <!-- Form Barang Baru (Hanya muncul saat mode NEW) -->
        <div
          v-if="isModeBaru"
          class="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-3"
        >
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Nama Barang Baru *</label>
            <input
              ref="inputNamaBaruRef"
              v-model="namaBaru"
              type="text"
              placeholder="Contoh: Kopi Susu Aren"
              class="w-full h-10 px-3 rounded-xl border border-slate-300 bg-white text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
            />
          </div>
          <div class="grid grid-cols-2 gap-2.5">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Kategori</label>
              <select
                v-model="kategoriBaru"
                @change="onKategoriBaruChange"
                class="w-full h-10 px-3 rounded-xl border border-slate-300 bg-white text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
              >
                <option v-for="kat in KATEGORI_LIST" :key="kat" :value="kat">{{ kat }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Stok Awal</label>
              <input
                v-model.number="stokAwalBaru"
                type="number"
                min="0"
                class="w-full h-10 px-3 rounded-xl border border-slate-300 bg-white text-sm font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
              />
            </div>
          </div>
        </div>

        <!-- Harga Modal -->
        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1.5">Harga Modal *</label>
          <div class="relative">
            <span class="absolute left-3.5 top-1/2 -translate-y-1/2 text-xs font-bold text-slate-400">Rp</span>
            <input
              v-model.number="modalInput"
              type="number"
              min="0"
              class="w-full h-10 pl-10 pr-3.5 rounded-xl border border-slate-300 bg-white text-sm font-bold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
            />
          </div>
        </div>

        <!-- Strategi Harga AI (Segmented Bar Minimalis) -->
        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1.5">Strategi Harga</label>
          <div class="grid grid-cols-3 bg-slate-100 p-1 rounded-xl gap-1">
            <button
              v-for="st in [
                { id: 'seimbang', label: 'Seimbang' },
                { id: 'cepat_laku', label: 'Cepat Laku' },
                { id: 'maks_laba', label: 'Maks. Laba' }
              ]"
              :key="st.id"
              type="button"
              @click="pilihStrategi(st.id)"
              :class="
                strategi === st.id
                  ? 'bg-white text-slate-900 shadow-xs font-semibold'
                  : 'text-slate-600 hover:text-slate-900 font-medium'
              "
              class="py-1.5 px-2 rounded-lg text-xs transition-colors cursor-pointer"
            >
              {{ st.label }}
            </button>
          </div>
        </div>

        <!-- Slider Margin Keuntungan -->
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <label class="text-xs font-semibold text-slate-700">Margin Keuntungan (%)</label>
            <div class="flex items-center gap-1 bg-white border border-slate-300 rounded-lg px-2 py-1">
              <input
                v-model.number="marginSlider"
                type="number"
                min="5"
                max="70"
                class="w-10 text-right text-xs font-bold text-slate-900 focus:outline-none"
              />
              <span class="text-xs font-semibold text-slate-400">%</span>
            </div>
          </div>

          <input
            v-model.number="marginSlider"
            type="range"
            min="10"
            max="60"
            class="w-full accent-[#2563eb] cursor-pointer"
          />

          <div class="flex items-center justify-between text-[11px] text-slate-400">
            <span>10%</span>
            <span class="text-slate-600 font-medium">Saran AI: {{ benchmarkMarginAI }}%</span>
            <span>60%</span>
          </div>
        </div>

        <!-- Harga Jual Final (Tanpa tombol dobel 'Gunakan Saran AI') -->
        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1.5">Harga Jual Final *</label>
          <div class="relative">
            <span class="absolute left-3.5 top-1/2 -translate-y-1/2 text-xs font-bold text-slate-400">Rp</span>
            <input
              v-model.number="hargaFinalInput"
              type="number"
              min="1"
              :class="highlightFinal ? 'ring-4 ring-blue-300 border-[#2563eb]' : 'border-slate-300'"
              class="w-full h-10 pl-10 pr-3.5 rounded-xl border bg-white text-sm font-bold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb] transition-all"
            />
          </div>
        </div>

        <button
          type="button"
          @click="simpanHargaProduk()"
          class="w-full h-10 rounded-xl bg-[#2563eb] hover:bg-blue-700 text-white font-semibold text-sm flex items-center justify-center gap-2 shadow-sm cursor-pointer"
        >
          <span>{{ isModeBaru ? 'Simpan Barang & Harga' : 'Simpan Harga Produk' }}</span>
        </button>
      </div>

      <!-- Kolom Kanan: Saran Harga AI & Ringkasan -->
      <div class="lg:col-span-7 space-y-4">
        <div
          :class="highlightCard ? 'ring-4 ring-emerald-300' : ''"
          class="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 space-y-4 transition-all"
        >
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <p class="text-xs font-semibold text-slate-500">Saran Harga Jual AI</p>
              <div class="flex items-baseline gap-1.5 mt-1">
                <span class="text-3xl font-bold text-[#2563eb]">
                  {{ formatRp(simulasiHargaAI) }}
                </span>
                <span class="text-xs text-slate-400">/ unit</span>
              </div>
            </div>

            <button
              type="button"
              @click="terapkanSaranAILangsung"
              class="px-4 py-2.5 rounded-xl bg-[#2563eb] hover:bg-blue-700 text-white text-xs font-semibold shadow-sm cursor-pointer w-fit"
            >
              Terapkan Saran AI
            </button>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-4 border-t border-slate-100">
            <div>
              <p class="text-[11px] font-semibold text-slate-500">Harga Modal</p>
              <p class="text-base font-bold text-slate-900 mt-0.5">{{ formatRp(modalInput) }}</p>
            </div>
            <div>
              <p class="text-[11px] font-semibold text-slate-500">Estimasi Laba / Unit</p>
              <p class="text-base font-bold text-emerald-700 mt-0.5">
                +{{ marginSlider }}% (+{{ formatRp(simulasiLaba) }})
              </p>
            </div>
            <div>
              <p class="text-[11px] font-semibold text-slate-500">Harga Saat Ini</p>
              <p class="text-base font-bold text-slate-900 mt-0.5">
                {{ isModeBaru ? 'Barang Baru' : formatRp(produkAktif?.harga_sekarang || 0) }}
              </p>
            </div>
          </div>
        </div>

        <!-- 2 Kartu Ringkasan Polos (Tanpa Ikon Berwarna) -->
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
            <p class="text-xs font-semibold text-slate-500">Rata-rata Margin Toko</p>
            <p class="text-2xl font-bold text-slate-900 mt-1">{{ rataRataMargin }}%</p>
          </div>

          <div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs">
            <p class="text-xs font-semibold text-slate-500">Potensi Laba Kotor (Stok Aktif)</p>
            <p class="text-2xl font-bold text-slate-900 mt-1">+{{ formatRp(potensiLabaKotor) }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- Tabel Bawah: Daftar Harga Barang -->
    <div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
      <div class="p-4 sm:p-5 border-b border-slate-100 flex items-center justify-between gap-3">
        <div class="flex items-center gap-2.5">
          <h3 class="text-base font-bold text-slate-900">Daftar Harga Barang</h3>
          <span class="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-600">
            {{ daftarRekomendasi.length }} Produk
          </span>
        </div>
        <button
          type="button"
          @click="pilihModeBaru(true)"
          class="px-3.5 py-2 rounded-xl bg-[#2563eb] hover:bg-blue-700 text-white text-xs font-semibold flex items-center gap-1 shadow-xs cursor-pointer"
        >
          <span class="material-symbols-outlined text-[16px]">add</span>
          <span>Tambah Barang Baru</span>
        </button>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse text-sm">
          <thead>
            <tr class="bg-slate-50 border-b border-slate-100 text-[11px] font-bold uppercase tracking-wider text-slate-500">
              <th class="py-3.5 px-5">Nama Barang</th>
              <th class="py-3.5 px-4">Kategori</th>
              <th class="py-3.5 px-4 text-right">Harga Modal</th>
              <th class="py-3.5 px-4 text-center">Margin</th>
              <th class="py-3.5 px-4 text-right">Saran AI</th>
              <th class="py-3.5 px-4 text-right">Harga Jual</th>
              <th class="py-3.5 px-4 text-center">Status</th>
              <th class="py-3.5 px-5 text-right">Aksi</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="item in daftarRekomendasi" :key="item.barang_id" class="hover:bg-slate-50/70">
              <td class="py-3.5 px-5">
                <p class="font-semibold text-slate-900">{{ item.nama_barang }}</p>
                <p class="text-xs text-slate-400">Stok: {{ item.stok }} unit</p>
              </td>
              <td class="py-3.5 px-4 text-slate-600">{{ item.kategori }}</td>
              <td class="py-3.5 px-4 text-right text-slate-700 font-medium">
                {{ formatRp(item.harga_modal) }}
              </td>
              <td class="py-3.5 px-4 text-center font-medium text-slate-700">
                {{ item.margin_sekarang }}%
              </td>
              <td class="py-3.5 px-4 text-right">
                <button
                  type="button"
                  @click="terapkanSaranBarisTabel(item)"
                  :title="`Klik untuk menerapkan saran AI (${formatRp(item.harga_rekomendasi)})`"
                  class="inline-flex items-center px-2.5 py-1 rounded-lg bg-blue-50 text-[#2563eb] hover:bg-[#2563eb] hover:text-white font-bold text-sm transition-colors cursor-pointer"
                >
                  {{ formatRp(item.harga_rekomendasi) }}
                </button>
              </td>
              <td class="py-3.5 px-4 text-right font-bold text-slate-900">
                {{ formatRp(item.harga_sekarang) }}
              </td>
              <td class="py-3.5 px-4 text-center">
                <span
                  :class="
                    item.level_harga === 'hijau'
                      ? 'bg-emerald-50 text-emerald-700'
                      : item.level_harga === 'merah'
                        ? 'bg-rose-50 text-rose-700'
                        : 'bg-amber-50 text-amber-700'
                  "
                  class="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold whitespace-nowrap"
                >
                  {{ item.status_harga }}
                </span>
              </td>
              <td class="py-3.5 px-5 text-right">
                <button
                  type="button"
                  @click="pilihProdukKeForm(item, true)"
                  class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold cursor-pointer"
                >
                  Atur
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
