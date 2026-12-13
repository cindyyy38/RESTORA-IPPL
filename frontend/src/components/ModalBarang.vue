<script setup>
import { reactive, computed, watch } from 'vue'
import { restoraStore } from '../stores/restora'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  barangEdit: { type: Object, default: null },
  daftarBarang: { type: Array, default: () => [] }
})

const emit = defineEmits(['close', 'save', 'keRekomendasi'])

const form = reactive({
  selected_id: '',
  stok_masuk: '',
  stok: 0,
  stok_minimum: 5
})

const errorMsg = reactive({ text: '' })

const isPemilik = computed(() => restoraStore.user?.role === 'pemilik')

const barangAktif = computed(() => {
  if (props.barangEdit) return props.barangEdit
  return props.daftarBarang.find((b) => String(b.id) === String(form.selected_id)) || null
})

watch(
  () => [props.isOpen, props.barangEdit, props.daftarBarang],
  () => {
    if (!props.isOpen) return
    errorMsg.text = ''

    if (props.barangEdit) {
      form.selected_id = props.barangEdit.id
      form.stok = Number(props.barangEdit.stok || 0)
      form.stok_minimum = Number(props.barangEdit.stok_minimum || 5)
    } else {
      const lastId = restoraStore.lastAddedPricingProductId
      const adaTerakhir = lastId && props.daftarBarang.find((b) => String(b.id) === String(lastId))
      const awal = adaTerakhir || props.daftarBarang[0] || null

      form.selected_id = awal ? awal.id : ''
      form.stok_masuk = ''
    }
  },
  { immediate: true }
)

const simpanForm = () => {
  errorMsg.text = ''

  if (props.barangEdit) {
    if (Number(form.stok) < 0 || Number(form.stok_minimum) < 0) {
      errorMsg.text = 'Stok dan batas minimum tidak boleh negatif.'
      return
    }
    emit('save', {
      mode: 'edit',
      barang_id: props.barangEdit.id,
      stok: Number(form.stok),
      stok_minimum: Number(form.stok_minimum)
    })
    return
  }

  if (!barangAktif.value) {
    errorMsg.text = 'Pilih barang terlebih dahulu.'
    return
  }
  const qty = Number(form.stok_masuk)
  if (!qty || qty <= 0) {
    errorMsg.text = 'Masukkan jumlah stok masuk minimal 1 unit.'
    return
  }

  emit('save', {
    mode: 'tambah_stok',
    barang_id: barangAktif.value.id,
    jumlah_tambah: qty
  })
}
</script>

<template>
  <div
    v-if="isOpen"
    @click.self="emit('close')"
    class="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4"
  >
    <div class="w-full max-w-md bg-white rounded-2xl shadow-xl border border-slate-200 overflow-hidden">
      <div class="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
        <h3 class="text-base font-bold text-slate-800">
          {{ barangEdit ? 'Ubah Stok Barang' : 'Tambah Stok Barang' }}
        </h3>
        <button
          type="button"
          @click="emit('close')"
          class="w-8 h-8 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700 flex items-center justify-center cursor-pointer"
        >
          <span class="material-symbols-outlined text-[20px]">close</span>
        </button>
      </div>

      <form @submit.prevent="simpanForm" class="p-5 space-y-4">
        <div
          v-if="errorMsg.text"
          class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium"
        >
          {{ errorMsg.text }}
        </div>

        <!-- Mode Tambah: Ringkas, cukup pilih barang & jumlah stok masuk -->
        <template v-if="!barangEdit">
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1.5">Barang</label>
            <select
              v-if="daftarBarang.length > 0"
              v-model="form.selected_id"
              required
              class="w-full h-10 px-3 rounded-xl border border-slate-300 text-sm font-medium text-slate-800 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb] cursor-pointer"
            >
              <option v-for="b in daftarBarang" :key="b.id" :value="b.id">
                {{ b.nama_barang }} (Stok: {{ b.stok }})
              </option>
            </select>
            <p v-else class="text-xs text-slate-500">Belum ada barang terdaftar.</p>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1.5">Jumlah Stok Masuk</label>
            <input
              v-model="form.stok_masuk"
              type="number"
              min="1"
              required
              placeholder="Masukkan jumlah stok"
              class="w-full h-10 px-3.5 rounded-xl border border-slate-300 text-sm font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
            />
          </div>

          <div v-if="isPemilik" class="flex items-center justify-between text-xs text-slate-500 pt-0.5">
            <span>Barang baru belum ada?</span>
            <button
              type="button"
              @click="emit('keRekomendasi', { mode: 'new' })"
              class="font-semibold text-[#2563eb] hover:underline cursor-pointer"
            >
              Daftarkan di Rekomendasi Harga →
            </button>
          </div>
        </template>

        <!-- Mode Edit: Nama Barang, Stok Saat Ini, Batas Minimum -->
        <template v-else>
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1.5">Nama Barang</label>
            <input
              :value="barangEdit.nama_barang"
              type="text"
              readonly
              class="w-full h-10 px-3.5 rounded-xl border border-slate-200 bg-slate-50 text-sm font-semibold text-slate-700 cursor-not-allowed"
            />
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1.5">Stok Saat Ini</label>
              <input
                v-model.number="form.stok"
                type="number"
                min="0"
                required
                class="w-full h-10 px-3.5 rounded-xl border border-slate-300 text-sm font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
              />
            </div>

            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1.5">Batas Minimum</label>
              <input
                v-model.number="form.stok_minimum"
                type="number"
                min="0"
                required
                class="w-full h-10 px-3.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-[#2563eb]"
              />
            </div>
          </div>
        </template>

        <div class="pt-3 border-t border-slate-100 flex justify-end gap-2.5">
          <button
            type="button"
            @click="emit('close')"
            class="px-4 py-2 rounded-xl border border-slate-300 text-slate-600 text-xs font-semibold hover:bg-slate-50 cursor-pointer"
          >
            Batal
          </button>
          <button
            type="submit"
            :disabled="!barangEdit && !barangAktif"
            class="px-5 py-2 rounded-xl bg-[#2563eb] hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-semibold shadow-sm cursor-pointer"
          >
            Simpan
          </button>
        </div>
      </form>
    </div>
  </div>
</template>
