<script setup>
import { computed } from 'vue'
import { restoraStore, bukaModalPro, sisaTrialPro, PRO_TRIAL_LIMIT } from '../stores/restora'

const user = computed(() => restoraStore.user)
const isPemilik = computed(() => user.value?.role === 'pemilik')
const firstName = computed(() => (user.value?.nama || 'User').split(' ')[0])

const toggleSidebar = () => {
  if (window.innerWidth < 768) {
    restoraStore.mobileSidebarOpen = !restoraStore.mobileSidebarOpen
  } else {
    restoraStore.sidebarCollapsed = !restoraStore.sidebarCollapsed
  }
}
</script>

<template>
  <header class="h-16 bg-white/95 backdrop-blur border-b border-slate-200/80 px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30 no-print">
    <div class="flex items-center gap-3 min-w-0">
      <!-- Tombol Toggle Sidebar (Desktop & Mobile) -->
      <button
        type="button"
        @click="toggleSidebar"
        class="w-10 h-10 rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 text-slate-700 flex items-center justify-center transition-colors cursor-pointer shrink-0"
        title="Buka / sembunyikan menu samping"
      >
        <span class="material-symbols-outlined text-[21px]">menu</span>
      </button>

      <div class="min-w-0">
        <h1 class="text-sm sm:text-base font-bold text-slate-900 leading-tight truncate">
          ReStora
        </h1>
      </div>
    </div>

    <div class="flex items-center gap-2.5">
      <button
        v-if="isPemilik"
        type="button"
        @click="bukaModalPro"
        :class="
          restoraStore.isPro
            ? 'bg-blue-50 text-[#2563eb] border-blue-200/80 hover:bg-blue-100'
            : sisaTrialPro() > 0
              ? 'bg-amber-50 text-amber-800 border-amber-200 hover:bg-amber-100'
              : 'bg-[#2563eb] text-white border-[#2563eb] hover:bg-blue-700'
        "
        class="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-1 rounded-full border shrink-0 cursor-pointer transition-colors"
      >
        <span class="material-symbols-outlined text-[14px]">
          {{ restoraStore.isPro ? 'verified' : sisaTrialPro() > 0 ? 'hourglass_top' : 'lock' }}
        </span>
        <span>
          {{
            restoraStore.isPro
              ? 'Paket Pro Aktif'
              : sisaTrialPro() > 0
                ? `Trial Pro (${sisaTrialPro()}/${PRO_TRIAL_LIMIT})`
                : 'Upgrade Pro'
          }}
        </span>
      </button>

      <span
        :class="
          isPemilik
            ? 'bg-blue-50 text-[#2563eb] border-blue-200/80'
            : 'bg-emerald-50 text-emerald-700 border-emerald-200/80'
        "
        class="hidden sm:inline-flex items-center text-[11px] font-semibold px-2.5 py-1 rounded-full border shrink-0"
      >
        {{ isPemilik ? 'Pemilik Usaha' : 'Karyawan' }}
      </span>

      <div class="flex items-center gap-2 bg-slate-100/80 pl-1.5 pr-3 py-1 rounded-full border border-slate-200/70">
        <div class="w-7 h-7 rounded-full bg-[#172B4D] text-white flex items-center justify-center text-xs font-bold">
          {{ firstName.charAt(0).toUpperCase() }}
        </div>
        <span class="text-xs font-semibold text-slate-700">{{ firstName }}</span>
      </div>
    </div>
  </header>
</template>
