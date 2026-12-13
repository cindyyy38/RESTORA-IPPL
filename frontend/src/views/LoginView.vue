<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../services/api'
import { setActiveUser, showToast } from '../stores/restora'

const router = useRouter()

const identifier = ref('')
const password = ref('')
const showPassword = ref(false)
const loading = ref(false)
const errorMessage = ref('')

// RF-01 / UC-1: Validasi login ketat dengan 2 tombol peran seperti tampilan awal ReStora
const masukDenganPeran = async (targetRole = '') => {
  errorMessage.value = ''

  if (!identifier.value.trim() || !password.value) {
    errorMessage.value = 'Silakan masukkan email dan kata sandi terlebih dahulu.'
    showToast('Login Gagal', errorMessage.value, 'error')
    return
  }

  loading.value = true
  const res = await api.login(identifier.value, password.value, targetRole)
  loading.value = false

  if (!res || !res.ok) {
    errorMessage.value = res?.pesan || 'Email atau kata sandi yang Anda masukkan salah.'
    if (errorMessage.value.toLowerCase().includes('sandi')) {
      password.value = ''
    }
    showToast('Login Gagal', errorMessage.value, 'error')
    return
  }

  setActiveUser(res.user)
  showToast('Berhasil Masuk', `Selamat datang, ${res.user.nama}!`, 'success')
  router.push('/dashboard')
}
</script>

<template>
  <div class="w-full max-w-md bg-white rounded-2xl shadow-[0_4px_25px_rgba(0,0,0,0.06)] border border-slate-200/80 p-8 sm:p-9">
    <!-- Logo ReStora Centered (Tampilan Awal) -->
    <div class="flex flex-col items-center justify-center mb-6 text-center">
      <div class="w-12 h-12 rounded-2xl bg-[#EFF6FF] flex items-center justify-center text-[#2563eb] shadow-2xs mb-2.5 border border-blue-100">
        <span class="material-symbols-outlined text-[28px]">storefront</span>
      </div>
      <span class="font-bold text-2xl text-[#172B4D] tracking-tight leading-none">ReStora</span>
    </div>

    <div class="space-y-4">
      <div class="text-center">
        <h2 class="text-xl font-bold text-slate-900 tracking-tight">Masuk ke Akun</h2>
        <p class="text-slate-500 text-xs mt-1">Masukkan email dan kata sandi akun Anda</p>
      </div>

      <!-- Pesan Error Gagal Masuk (NFR-09) -->
      <div
        v-if="errorMessage"
        class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium flex items-start gap-2"
      >
        <span class="material-symbols-outlined text-[18px] shrink-0 mt-0.5">error</span>
        <span>{{ errorMessage }}</span>
      </div>

      <form @submit.prevent="masukDenganPeran('')" class="space-y-3.5 pt-1">
        <!-- 1. Email / Username Input -->
        <div>
          <label for="login-email" class="block text-xs font-semibold text-slate-700 mb-1">
            Email atau Username
          </label>
          <input
            id="login-email"
            v-model="identifier"
            type="text"
            placeholder="nama@email.com"
            autocomplete="username"
            required
            @keydown.enter.prevent="masukDenganPeran('')"
            class="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-[#2563eb]/20 focus:border-[#2563eb] text-sm text-slate-900 transition-colors"
          />
        </div>

        <!-- 2. Password Input -->
        <div>
          <label for="login-password" class="block text-xs font-semibold text-slate-700 mb-1">
            Kata Sandi
          </label>
          <div class="relative">
            <input
              id="login-password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              placeholder="Masukkan kata sandi"
              autocomplete="current-password"
              required
              @keydown.enter.prevent="masukDenganPeran('')"
              class="w-full pl-3.5 pr-10 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-[#2563eb]/20 focus:border-[#2563eb] text-sm text-slate-900 transition-colors"
            />
            <button
              type="button"
              @click="showPassword = !showPassword"
              class="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 p-1 cursor-pointer"
              title="Tampilkan / sembunyikan kata sandi"
            >
              <span class="material-symbols-outlined text-[18px]">
                {{ showPassword ? 'visibility_off' : 'visibility' }}
              </span>
            </button>
          </div>
        </div>

        <!-- 3. Tombol Masuk Berdasarkan Peran (Tampilan Awal 2 Kolom) -->
        <div class="pt-1.5">
          <div class="grid grid-cols-2 gap-2.5">
            <button
              type="button"
              :disabled="loading"
              @click="masukDenganPeran('pemilik')"
              class="py-2.5 px-3 rounded-xl bg-[#2563eb] hover:bg-[#1d4ed8] disabled:opacity-60 text-white font-semibold text-xs flex items-center justify-center gap-1.5 shadow-sm transition-all cursor-pointer"
            >
              <span>Pemilik Usaha</span>
              <span class="material-symbols-outlined text-[16px]">arrow_forward</span>
            </button>
            <button
              type="button"
              :disabled="loading"
              @click="masukDenganPeran('karyawan')"
              class="py-2.5 px-3 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-60 text-slate-700 font-semibold text-xs flex items-center justify-center gap-1.5 shadow-2xs transition-all cursor-pointer"
            >
              <span>Karyawan (Kasir)</span>
              <span class="material-symbols-outlined text-[16px] text-slate-600">arrow_forward</span>
            </button>
          </div>
        </div>
      </form>

      <!-- Switch to Register -->
      <p class="text-center text-xs text-slate-500 pt-1">
        Belum punya akun?
        <router-link to="/register" class="text-[#2563eb] font-semibold hover:underline">
          Daftar Akun Baru
        </router-link>
      </p>
    </div>
  </div>
</template>
