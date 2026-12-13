<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { restoraStore, logoutSession, showToast, bukaModalPro, sisaTrialPro, PRO_TRIAL_LIMIT } from '../stores/restora'
import IconLogo from './icons/IconLogo.vue'

const route = useRoute()
const router = useRouter()

const user = computed(() => restoraStore.user)
const isPemilik = computed(() => user.value?.role === 'pemilik')

const menuUtama = [
  { label: 'Dashboard', path: '/dashboard', icon: 'home' },
  { label: 'Data Barang', path: '/barang', icon: 'inventory_2' },
  { label: 'Pantau Stok', path: '/stok', icon: 'monitoring' },
  { label: 'Transaksi Penjualan', path: '/kasir', icon: 'point_of_sale' },
  { label: 'Riwayat Transaksi', path: '/riwayat', icon: 'receipt_long' }
]

const menuPemilik = [
  { label: 'Prediksi Kebutuhan Stok', path: '/prediksi', icon: 'trending_up' },
  { label: 'Rekomendasi Harga', path: '/harga', icon: 'auto_awesome', badge: 'PRO' },
  { label: 'Laporan Penjualan', path: '/laporan', icon: 'description' }
]

const sidebarClass = computed(() => {
  const mobile = restoraStore.mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full'
  const desktop = restoraStore.sidebarCollapsed ? 'md:-translate-x-full' : 'md:translate-x-0'
  return `${mobile} ${desktop}`
})

const tutupMobile = () => {
  restoraStore.mobileSidebarOpen = false
}

// RF-12 / UC-12: Konfirmasi Logout sebelum mengakhiri sesi
const prosesLogout = async () => {
  if (!window.confirm('Yakin ingin keluar dari akun ReStora?')) return
  await logoutSession()
  tutupMobile()
  showToast('Berhasil Keluar', 'Sesi login telah berakhir.', 'info')
  router.push('/login')
}
</script>

<template>
  <aside
    :class="sidebarClass"
    class="fixed left-0 top-0 h-full w-64 bg-white border-r border-slate-200/90 z-50 flex flex-col justify-between transition-transform duration-200 no-print"
  >
    <div class="flex flex-col overflow-hidden">
      <!-- Brand ReStora -->
      <div class="h-16 px-5 flex items-center gap-3 border-b border-slate-100 shrink-0">
        <IconLogo />
        <div class="min-w-0">
          <p class="font-bold text-base text-[#172B4D] leading-tight truncate">ReStora</p>
          <p class="text-[11px] text-slate-400 font-medium leading-tight">
            {{ isPemilik ? 'Pemilik Usaha' : 'Karyawan' }}
          </p>
        </div>
      </div>

      <!-- Daftar Menu Navigasi -->
      <nav class="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        <div>
          <p class="px-3 mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Menu Utama
          </p>
          <div class="space-y-1">
            <router-link
              v-for="item in menuUtama"
              :key="item.path"
              :to="item.path"
              @click="tutupMobile"
              :class="
                route.path === item.path
                  ? 'bg-blue-50 text-[#2563eb] font-semibold'
                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900 font-medium'
              "
              class="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition-colors"
            >
              <span
                :class="route.path === item.path ? 'text-[#2563eb]' : 'text-slate-400'"
                class="material-symbols-outlined text-[20px]"
              >
                {{ item.icon }}
              </span>
              <span class="truncate">{{ item.label }}</span>
            </router-link>
          </div>
        </div>

        <!-- Menu Khusus Pemilik Usaha (NFR-04 Access Control) -->
        <div v-if="isPemilik">
          <p class="px-3 mb-2 text-[11px] font-bold uppercase tracking-wider text-amber-700 flex items-center gap-1.5">
            <span class="material-symbols-outlined text-[14px]">lock</span>
            <span>Khusus Pemilik</span>
          </p>
          <div class="space-y-1">
            <router-link
              v-for="item in menuPemilik"
              :key="item.path"
              :to="item.path"
              @click="tutupMobile"
              :class="
                route.path === item.path
                  ? 'bg-blue-50 text-[#2563eb] font-semibold'
                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900 font-medium'
              "
              class="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition-colors"
            >
              <span
                :class="route.path === item.path || item.badge ? 'text-[#2563eb]' : 'text-slate-400'"
                class="material-symbols-outlined text-[20px]"
              >
                {{ item.icon }}
              </span>
              <span class="truncate flex-1">{{ item.label }}</span>
              <span
                v-if="item.badge"
                class="text-[10px] font-bold px-1.5 py-0.5 rounded-full bg-blue-100 text-[#2563eb]"
              >
                {{ item.badge }}
              </span>
            </router-link>
          </div>
        </div>
      </nav>
    </div>

    <!-- Bagian Langganan Pro, Akun & Keluar -->
    <div class="p-3.5 border-t border-slate-100 space-y-2.5">
      <!-- Kartu Status Paket (Basic / ReStora Pro) -->
      <div
        v-if="isPemilik"
        class="p-2.5 rounded-xl border border-slate-200 bg-slate-50/80 space-y-1.5"
      >
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-bold text-slate-700">
            {{ restoraStore.isPro ? 'ReStora Pro' : 'Paket Basic' }}
          </span>
          <span
            :class="
              restoraStore.isPro
                ? 'bg-blue-50 text-[#2563eb] border-blue-200'
                : sisaTrialPro() > 0
                  ? 'bg-amber-50 text-amber-800 border-amber-200'
                  : 'bg-rose-50 text-rose-700 border-rose-200'
            "
            class="text-[10px] font-bold px-1.5 py-0.5 rounded border"
          >
            {{
              restoraStore.isPro
                ? 'AKTIF'
                : sisaTrialPro() > 0
                  ? `TRIAL ${sisaTrialPro()}/${PRO_TRIAL_LIMIT}`
                  : 'TRIAL HABIS'
            }}
          </span>
        </div>
        <p class="text-[11px] text-slate-500 leading-tight">
          {{
            restoraStore.isPro
              ? `Berlaku s/d ${restoraStore.proPlan?.aktifSampai || '-'}`
              : sisaTrialPro() > 0
                ? `Sisa ${sisaTrialPro()}x percobaan fitur Pro`
                : 'Percobaan habis, silakan langganan'
          }}
        </p>
        <button
          type="button"
          @click="bukaModalPro"
          :class="
            restoraStore.isPro
              ? 'bg-white border border-slate-300 text-slate-700 hover:bg-slate-100'
              : 'bg-[#2563eb] hover:bg-blue-700 text-white'
          "
          class="w-full py-1.5 px-2.5 rounded-lg text-[11px] font-semibold transition-colors cursor-pointer"
        >
          {{ restoraStore.isPro ? 'Detail Langganan Pro' : 'Upgrade Pro • Rp49rb' }}
        </button>
      </div>

      <p class="px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">Akun</p>
      <div class="px-2.5 py-1.5 rounded-xl bg-slate-50">
        <p class="text-xs font-semibold text-slate-800 truncate">{{ user?.nama || 'Pengguna' }}</p>
        <p class="text-[11px] text-slate-400 truncate">{{ user?.username || '' }}</p>
      </div>

      <button
        type="button"
        @click="prosesLogout"
        class="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-semibold text-slate-600 hover:text-rose-600 hover:bg-rose-50 transition-colors cursor-pointer"
      >
        <span class="material-symbols-outlined text-[19px]">logout</span>
        <span>Keluar</span>
      </button>
    </div>
  </aside>
</template>
