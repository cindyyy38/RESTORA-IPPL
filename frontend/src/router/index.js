import { createRouter, createWebHashHistory, createWebHistory } from 'vue-router'
import { ensureSession, showToast } from '../stores/restora'

import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import DashboardView from '../views/DashboardView.vue'
import BarangView from '../views/BarangView.vue'
import StokView from '../views/StokView.vue'
import KasirView from '../views/KasirView.vue'
import RiwayatView from '../views/RiwayatView.vue'
import PrediksiView from '../views/PrediksiView.vue'
import HargaView from '../views/HargaView.vue'
import LaporanView from '../views/LaporanView.vue'

const routes = [
  {
    path: '/',
    redirect: '/dashboard'
  },
  {
    path: '/login',
    name: 'login',
    component: LoginView,
    meta: { guestOnly: true, title: 'Masuk Akun' }
  },
  {
    path: '/register',
    name: 'register',
    component: RegisterView,
    meta: { guestOnly: true, title: 'Daftar Akun Baru' }
  },
  {
    path: '/dashboard',
    name: 'dashboard',
    component: DashboardView,
    meta: { requiresAuth: true, title: 'Dashboard' }
  },
  {
    path: '/barang',
    name: 'barang',
    component: BarangView,
    meta: { requiresAuth: true, title: 'Data Barang' }
  },
  {
    path: '/stok',
    name: 'stok',
    component: StokView,
    meta: { requiresAuth: true, title: 'Pantau Stok' }
  },
  {
    path: '/kasir',
    name: 'kasir',
    component: KasirView,
    meta: { requiresAuth: true, title: 'Transaksi Penjualan' }
  },
  {
    path: '/riwayat',
    name: 'riwayat',
    component: RiwayatView,
    meta: { requiresAuth: true, title: 'Riwayat Transaksi' }
  },
  {
    path: '/prediksi',
    name: 'prediksi',
    component: PrediksiView,
    meta: { requiresAuth: true, ownerOnly: true, title: 'Prediksi Kebutuhan Stok' }
  },
  {
    path: '/harga',
    name: 'harga',
    component: HargaView,
    meta: { requiresAuth: true, ownerOnly: true, title: 'Rekomendasi Harga AI' }
  },
  {
    path: '/laporan',
    name: 'laporan',
    component: LaporanView,
    meta: { requiresAuth: true, ownerOnly: true, title: 'Laporan Penjualan' }
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/dashboard'
  }
]

// Gunakan hash history saat dibuka langsung lewat file:///index.html atau GitHub Pages
const useHashHistory =
  typeof window !== 'undefined' &&
  (window.location.protocol === 'file:' || window.location.hostname.endsWith('github.io'))

const router = createRouter({
  history: useHashHistory ? createWebHashHistory() : createWebHistory(import.meta.env.BASE_URL),
  routes
})

// Penjaga rute (Navigation Guard) — NFR-03 (Security) & NFR-04 (Access Control)
router.beforeEach(async (to) => {
  const user = await ensureSession()

  // Wajib login untuk halaman sistem (tidak bisa asal masuk!)
  if (to.meta.requiresAuth && !user) {
    return { path: '/login' }
  }

  // Jika sudah login lalu membuka /login atau /register, arahkan ke dashboard
  if (to.meta.guestOnly && user) {
    return { path: '/dashboard' }
  }

  // Fitur khusus Pemilik Usaha tidak bisa dibuka oleh Karyawan
  if (to.meta.ownerOnly && user?.role !== 'pemilik') {
    showToast('Akses Dibatasi', 'Fitur tersebut khusus untuk Pemilik Usaha.', 'warning')
    return { path: '/dashboard' }
  }
})

export default router
