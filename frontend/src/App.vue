<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { restoraStore } from './stores/restora'
import Sidebar from './components/Sidebar.vue'
import Navbar from './components/Navbar.vue'
import ToastNotif from './components/ToastNotif.vue'
import ModalLangganan from './components/ModalLangganan.vue'

const route = useRoute()
const isAuthPage = computed(() => route.meta.guestOnly === true)
</script>

<template>
  <div class="min-h-screen w-full bg-[#f7f9fb] text-slate-900">
    <!-- Halaman Autentikasi (Login / Register) -->
    <div v-if="isAuthPage" class="min-h-screen w-full flex items-center justify-center p-4 sm:p-6">
      <router-view />
    </div>

    <!-- Halaman Utama Aplikasi ReStora -->
    <div v-else class="min-h-screen w-full flex">
      <!-- Overlay sidebar untuk layar HP -->
      <div
        v-if="restoraStore.mobileSidebarOpen"
        @click="restoraStore.mobileSidebarOpen = false"
        class="fixed inset-0 bg-slate-900/40 z-40 md:hidden"
      />

      <Sidebar />

      <div
        :class="restoraStore.sidebarCollapsed ? 'md:pl-0' : 'md:pl-64'"
        class="flex-1 flex flex-col min-w-0 min-h-screen transition-all duration-200"
      >
        <Navbar />
        <main class="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <router-view />
        </main>
      </div>
    </div>

    <!-- Modal Langganan ReStora Pro & Notifikasi Toast Global -->
    <ModalLangganan />
    <ToastNotif />
  </div>
</template>
