<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../services/api'
import { showToast } from '../stores/restora'

const router = useRouter()

const form = reactive({
  nama: '',
  username: '',
  email: '',
  password: '',
  role: 'pemilik'
})

const loading = ref(false)
const errorMessage = ref('')

const prosesDaftar = async () => {
  errorMessage.value = ''

  if (!form.nama.trim() || !form.email.trim() || !form.password) {
    errorMessage.value = 'Nama, email, dan kata sandi wajib diisi.'
    showToast('Pendaftaran Gagal', errorMessage.value, 'error')
    return
  }

  loading.value = true
  const res = await api.register({ ...form })
  loading.value = false

  if (!res || !res.ok) {
    errorMessage.value = res?.pesan || 'Pendaftaran gagal.'
    showToast('Pendaftaran Gagal', errorMessage.value, 'error')
    return
  }

  showToast('Pendaftaran Berhasil', res.pesan, 'success')
  router.push('/login')
}
</script>

<template>
  <div class="w-full max-w-md bg-white rounded-2xl shadow-[0_4px_25px_rgba(0,0,0,0.06)] border border-slate-200/80 p-8 sm:p-9">
    <!-- Logo ReStora Centered -->
    <div class="flex flex-col items-center justify-center mb-5 text-center">
      <div class="w-12 h-12 rounded-2xl bg-[#EFF6FF] flex items-center justify-center text-[#2563eb] shadow-2xs mb-2.5 border border-blue-100">
        <span class="material-symbols-outlined text-[28px]">storefront</span>
      </div>
      <span class="font-bold text-2xl text-[#172B4D] tracking-tight leading-none">ReStora</span>
    </div>

    <div class="space-y-4">
      <div class="text-center">
        <div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-blue-50 text-blue-700 text-[11px] font-semibold mb-2">
          <span>
            {{ form.role === 'pemilik' ? 'Otorisasi Pemilik Usaha' : 'Pendaftaran Karyawan Toko' }}
          </span>
        </div>
        <h2 class="text-xl font-bold text-slate-900 tracking-tight">Daftar Akun Baru</h2>
        <p class="text-slate-500 text-xs mt-1">Pilih peran akun dan lengkapi data pendaftaran</p>
      </div>

      <div
        v-if="errorMessage"
        class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium flex items-start gap-2"
      >
        <span class="material-symbols-outlined text-[18px] shrink-0 mt-0.5">error</span>
        <span>{{ errorMessage }}</span>
      </div>

      <form @submit.prevent="prosesDaftar" class="space-y-3.5">
        <div>
          <label class="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1.5 text-center">
            Daftar Sebagai
          </label>
          <div class="grid grid-cols-2 gap-2">
            <button
              type="button"
              @click="form.role = 'pemilik'"
              :class="
                form.role === 'pemilik'
                  ? 'border-2 border-[#2563eb] bg-[#EFF6FF] text-[#2563eb] font-semibold'
                  : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 font-medium'
              "
              class="py-2 px-3 rounded-xl text-xs transition-all cursor-pointer"
            >
              Pemilik Usaha
            </button>
            <button
              type="button"
              @click="form.role = 'karyawan'"
              :class="
                form.role === 'karyawan'
                  ? 'border-2 border-[#2563eb] bg-[#EFF6FF] text-[#2563eb] font-semibold'
                  : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 font-medium'
              "
              class="py-2 px-3 rounded-xl text-xs transition-all cursor-pointer"
            >
              Karyawan (Kasir)
            </button>
          </div>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1">Nama Lengkap</label>
          <input
            v-model="form.nama"
            type="text"
            placeholder="Masukkan nama lengkap"
            required
            class="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-[#2563eb]/20 focus:border-[#2563eb] text-sm text-slate-900"
          />
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1">Username</label>
          <input
            v-model="form.username"
            type="text"
            placeholder="Contoh: cindy"
            class="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-[#2563eb]/20 focus:border-[#2563eb] text-sm text-slate-900"
          />
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1">Email</label>
          <input
            v-model="form.email"
            type="email"
            placeholder="nama@email.com"
            required
            class="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-[#2563eb]/20 focus:border-[#2563eb] text-sm text-slate-900"
          />
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1">Kata Sandi</label>
          <input
            v-model="form.password"
            type="password"
            placeholder="Minimal 4 karakter"
            required
            class="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-[#2563eb]/20 focus:border-[#2563eb] text-sm text-slate-900"
          />
        </div>

        <button
          type="submit"
          :disabled="loading"
          class="w-full py-2.5 px-4 rounded-xl bg-[#2563eb] hover:bg-[#1d4ed8] disabled:opacity-60 text-white font-semibold text-xs shadow-sm transition-all cursor-pointer"
        >
          {{
            loading
              ? 'Menyimpan...'
              : form.role === 'pemilik'
                ? 'Daftar sebagai Pemilik Usaha'
                : 'Daftar sebagai Karyawan (Kasir)'
          }}
        </button>
      </form>

      <p class="text-center text-xs text-slate-500 pt-1">
        Sudah punya akun?
        <router-link to="/login" class="text-[#2563eb] font-semibold hover:underline">
          Masuk ke Akun
        </router-link>
      </p>
    </div>
  </div>
</template>
