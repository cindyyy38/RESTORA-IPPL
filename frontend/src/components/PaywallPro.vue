<script setup>
import { bukaModalPro } from '../stores/restora'

defineProps({
  judulFitur: {
    type: String,
    default: 'Fitur Khusus Pelanggan ReStora Pro'
  },
  deskripsi: {
    type: String,
    default:
      'Tingkatkan paket ke ReStora Pro untuk membuka asisten AI penentu harga jual, prediksi kebutuhan stok, dan keamanan laporan laba toko.'
  }
})
</script>

<template>
  <div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6 sm:p-8 max-w-2xl mx-auto my-4">
    <div class="flex flex-col items-center text-center">
      <div class="w-11 h-11 rounded-2xl bg-slate-100 text-slate-700 flex items-center justify-center mb-3">
        <span class="material-symbols-outlined text-[22px]">lock</span>
      </div>

      <span class="text-[11px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200 mb-2">
        Masa Percobaan Gratis (3x) Telah Habis
      </span>

      <h3 class="text-lg font-bold text-slate-900">{{ judulFitur }}</h3>
      <p class="text-xs text-slate-500 mt-1 max-w-md leading-relaxed">
        {{ deskripsi }}
      </p>

      <!-- Daftar Keuntungan Paket Pro -->
      <div class="w-full mt-5 p-4 rounded-xl bg-slate-50 border border-slate-200/70 text-left grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs text-slate-700">
        <div class="flex items-start gap-2">
          <span class="material-symbols-outlined text-[16px] text-[#2563eb] shrink-0 mt-0.5">check_circle</span>
          <span><strong>Rekomendasi Harga AI:</strong> Hitung margin &amp; saran harga jual tanpa batas.</span>
        </div>
        <div class="flex items-start gap-2">
          <span class="material-symbols-outlined text-[16px] text-[#2563eb] shrink-0 mt-0.5">check_circle</span>
          <span><strong>Unduh Laporan CSV:</strong> Ekspor data penjualan &amp; laba kotor kapan saja.</span>
        </div>
      </div>

      <div class="mt-5 flex flex-col sm:flex-row items-center gap-3">
        <button
          type="button"
          @click="bukaModalPro"
          class="px-5 py-2.5 rounded-xl bg-[#2563eb] hover:bg-blue-700 text-white text-xs font-semibold shadow-sm cursor-pointer"
        >
          Berlangganan ReStora Pro — Rp49.000/bln
        </button>
      </div>
    </div>
  </div>
</template>
