<script setup>
import { computed } from 'vue'
import { restoraStore } from '../stores/restora'

const toast = computed(() => restoraStore.toast)

const iconByType = computed(() => {
  if (toast.value.type === 'error') return 'error'
  if (toast.value.type === 'warning') return 'warning'
  if (toast.value.type === 'info') return 'info'
  return 'check_circle'
})

const colorClass = computed(() => {
  if (toast.value.type === 'error') return 'bg-rose-600 text-white border-rose-700'
  if (toast.value.type === 'warning') return 'bg-amber-600 text-white border-amber-700'
  if (toast.value.type === 'info') return 'bg-slate-800 text-white border-slate-900'
  return 'bg-emerald-600 text-white border-emerald-700'
})
</script>

<template>
  <transition
    enter-active-class="transition duration-200 ease-out"
    enter-from-class="translate-y-4 opacity-0"
    enter-to-class="translate-y-0 opacity-100"
    leave-active-class="transition duration-150 ease-in"
    leave-from-class="translate-y-0 opacity-100"
    leave-to-class="translate-y-4 opacity-0"
  >
    <div
      v-if="toast.show"
      :class="colorClass"
      class="fixed bottom-5 right-5 z-[999] max-w-sm rounded-2xl shadow-xl border px-4 py-3 flex items-start gap-3 no-print"
    >
      <span class="material-symbols-outlined text-[20px] shrink-0 mt-0.5">{{ iconByType }}</span>
      <div class="min-w-0 flex-1">
        <p class="text-xs font-bold leading-snug">{{ toast.title }}</p>
        <p class="text-xs opacity-95 mt-0.5 leading-snug">{{ toast.message }}</p>
      </div>
      <button
        type="button"
        @click="restoraStore.toast.show = false"
        class="opacity-75 hover:opacity-100 cursor-pointer"
      >
        <span class="material-symbols-outlined text-[16px]">close</span>
      </button>
    </div>
  </transition>
</template>
