<script setup>
import { formatRp } from '../stores/restora'

defineProps({
  isOpen: { type: Boolean, default: false },
  transaksi: { type: Object, default: null }
})

const emit = defineEmits(['close'])

const cetakStruk = () => {
  window.print()
}
</script>

<template>
  <div
    v-if="isOpen && transaksi"
    @click.self="emit('close')"
    class="fixed inset-0 z-50 bg-slate-900/55 backdrop-blur-xs flex items-center justify-center p-4"
  >
    <div class="w-full max-w-sm bg-white rounded-2xl shadow-2xl border border-slate-200 overflow-hidden">
      <div class="px-5 py-4 bg-slate-50 border-b border-slate-100 flex items-center justify-between no-print">
        <div class="flex items-center gap-2">
          <span class="material-symbols-outlined text-[#2563eb] text-[20px]">receipt_long</span>
          <h3 class="text-sm font-bold text-slate-800">Detail Transaksi</h3>
        </div>
        <button
          type="button"
          @click="emit('close')"
          class="w-7 h-7 rounded-lg text-slate-400 hover:bg-slate-200/70 flex items-center justify-center cursor-pointer"
        >
          <span class="material-symbols-outlined text-[18px]">close</span>
        </button>
      </div>

      <div class="p-5 space-y-4 text-xs">
        <div class="text-center border-b border-dashed border-slate-300 pb-3">
          <p class="font-bold text-base text-slate-900">ReStora</p>
          <p class="text-slate-500 mt-0.5">{{ transaksi.kode_transaksi }}</p>
          <p class="text-[11px] text-slate-400">
            {{ transaksi.tanggal_teks }} • Kasir: {{ transaksi.nama_kasir }}
          </p>
        </div>

        <div class="space-y-2 border-b border-dashed border-slate-300 pb-3">
          <div
            v-for="(item, idx) in transaksi.items"
            :key="idx"
            class="flex items-start justify-between gap-2"
          >
            <div>
              <p class="font-semibold text-slate-800">{{ item.nama_barang }}</p>
              <p class="text-[11px] text-slate-500">
                {{ item.jumlah }} x {{ formatRp(item.harga_satuan) }}
              </p>
            </div>
            <p class="font-semibold text-slate-800">{{ formatRp(item.subtotal) }}</p>
          </div>
        </div>

        <div class="space-y-1.5">
          <div class="flex justify-between font-bold text-sm text-slate-900">
            <span>Total</span>
            <span class="text-[#2563eb]">{{ formatRp(transaksi.total_harga) }}</span>
          </div>
          <div class="flex justify-between text-slate-600">
            <span>Bayar</span>
            <span>{{ formatRp(transaksi.uang_bayar) }}</span>
          </div>
          <div class="flex justify-between text-emerald-700 font-semibold">
            <span>Kembalian</span>
            <span>{{ formatRp(transaksi.kembalian) }}</span>
          </div>
        </div>

        <div class="pt-2 flex gap-2 no-print">
          <button
            type="button"
            @click="cetakStruk"
            class="flex-1 py-2.5 rounded-xl bg-[#2563eb] hover:bg-blue-700 text-white font-semibold flex items-center justify-center gap-1.5 cursor-pointer"
          >
            <span class="material-symbols-outlined text-[16px]">print</span>
            <span>Cetak Struk</span>
          </button>
          <button
            type="button"
            @click="emit('close')"
            class="px-4 py-2.5 rounded-xl border border-slate-300 text-slate-700 font-semibold hover:bg-slate-50 cursor-pointer"
          >
            Tutup
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
