import { reactive } from 'vue'
import { api } from '../services/api'

const PRO_STORAGE_KEY = 'restora_v2_pro_subscription'
const PRO_TRIAL_KEY = 'restora_v2_pro_trial'
export const PRO_TRIAL_LIMIT = 3

function bacaLanggananLokal() {
  try {
    const raw = localStorage.getItem(PRO_STORAGE_KEY)
    if (!raw) return { isPro: false, plan: null }
    const parsed = JSON.parse(raw)
    return {
      isPro: Boolean(parsed?.isPro),
      plan: parsed?.plan || null
    }
  } catch {
    return { isPro: false, plan: null }
  }
}

function bacaTrialLokal() {
  try {
    const raw = Number(localStorage.getItem(PRO_TRIAL_KEY) || 0)
    if (Number.isNaN(raw) || raw < 0) return 0
    return Math.min(PRO_TRIAL_LIMIT, raw)
  } catch {
    return 0
  }
}

const awalPro = bacaLanggananLokal()
const awalTrial = bacaTrialLokal()

// State global sederhana untuk ReStora
export const restoraStore = reactive({
  user: null,
  sessionChecked: false,
  mobileSidebarOpen: false,
  sidebarCollapsed: false,
  lastAddedPricingProductId: null,
  isPro: awalPro.isPro,
  proPlan: awalPro.plan,
  proTrialUsed: awalTrial,
  modalProOpen: false,
  toast: {
    show: false,
    title: '',
    message: '',
    type: 'success' // 'success' | 'error' | 'warning' | 'info'
  }
})

let toastTimer = null

export function showToast(title, message, type = 'success') {
  restoraStore.toast.title = title
  restoraStore.toast.message = message
  restoraStore.toast.type = type
  restoraStore.toast.show = true

  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    restoraStore.toast.show = false
  }, 3600)
}

export function formatRp(angka) {
  return 'Rp' + Number(angka || 0).toLocaleString('id-ID')
}

export function sisaTrialPro() {
  if (restoraStore.isPro) return PRO_TRIAL_LIMIT
  return Math.max(0, PRO_TRIAL_LIMIT - Number(restoraStore.proTrialUsed || 0))
}

export function bisaAksesPro() {
  return restoraStore.isPro || sisaTrialPro() > 0
}

/**
 * Mencatat 1x pemakaian masa percobaan gratis fitur Pro (maksimal 3x).
 * Mengembalikan true jika diizinkan lanjut, false jika 3x percobaan sudah habis.
 */
export function pakaiTrialPro() {
  if (restoraStore.isPro) return true
  if (restoraStore.proTrialUsed >= PRO_TRIAL_LIMIT) {
    showToast(
      'Masa Percobaan Habis',
      '3x masa percobaan gratis sudah selesai. Silakan berlangganan ReStora Pro untuk melanjutkan.',
      'warning'
    )
    bukaModalPro()
    return false
  }

  restoraStore.proTrialUsed = Math.min(PRO_TRIAL_LIMIT, Number(restoraStore.proTrialUsed || 0) + 1)
  try {
    localStorage.setItem(PRO_TRIAL_KEY, String(restoraStore.proTrialUsed))
  } catch {
    // Abaikan jika storage penuh
  }

  const sisa = sisaTrialPro()
  if (sisa === 0) {
    showToast(
      'Percobaan Terakhir Digunakan (3/3)',
      'Masa percobaan gratis telah habis. Untuk pemakaian berikutnya, silakan berlangganan ReStora Pro.',
      'warning'
    )
  }
  return true
}

export function bukaModalPro() {
  restoraStore.modalProOpen = true
}

export function tutupModalPro() {
  restoraStore.modalProOpen = false
}

export function aktifkanLanggananPro({
  paket = 'ReStora Pro Bulanan',
  harga = 49000,
  metode = 'QRIS',
  durasiHari = 30,
  kodeInvoice = '',
  aktifSampai = '',
  environment = 'Midtrans Sandbox'
} = {}) {
  let tglAktif = aktifSampai
  if (!tglAktif) {
    const berlaku = new Date()
    berlaku.setDate(berlaku.getDate() + durasiHari)
    const bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
    tglAktif = `${String(berlaku.getDate()).padStart(2, '0')} ${bulan[berlaku.getMonth()]} ${berlaku.getFullYear()}`
  }

  const plan = {
    paket,
    harga,
    metode,
    aktifSampai: tglAktif,
    kodeInvoice: kodeInvoice || 'RESTORA-SB-' + String(Date.now()).slice(-6),
    environment
  }

  restoraStore.isPro = true
  restoraStore.proPlan = plan
  try {
    localStorage.setItem(PRO_STORAGE_KEY, JSON.stringify({ isPro: true, plan }))
  } catch {
    // Abaikan jika storage penuh
  }
}

export function resetLanggananBasic() {
  restoraStore.isPro = false
  restoraStore.proPlan = null
  restoraStore.proTrialUsed = 0
  try {
    localStorage.removeItem(PRO_STORAGE_KEY)
    localStorage.removeItem(PRO_TRIAL_KEY)
  } catch {
    // Abaikan
  }
}

export async function ensureSession() {
  if (!restoraStore.sessionChecked) {
    restoraStore.user = await api.cekSesi()
    restoraStore.sessionChecked = true
  }
  return restoraStore.user
}

export function setActiveUser(user) {
  restoraStore.user = user
  restoraStore.sessionChecked = true
}

export async function logoutSession() {
  await api.logout()
  restoraStore.user = null
  restoraStore.sessionChecked = true
}
