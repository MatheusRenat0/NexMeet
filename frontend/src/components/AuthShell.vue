<script setup>
import logoColor from '../assets/branding/logo-color.svg'

defineProps({
  titulo: { type: String, required: true },
  subtitulo: { type: String, default: '' },
})
</script>

<template>
  <div class="min-h-screen flex items-center justify-center bg-body px-6 py-12">
    <div class="w-full max-w-md">
      <div class="flex justify-center -mb-6">
        <img :src="logoColor" alt="NexMeet" class="h-40 w-auto object-contain" />
      </div>
      <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg mb-1">{{ titulo }}</h1>
      <p v-if="subtitulo" class="text-sm text-muted mb-6">{{ subtitulo }}</p>
      <slot />
    </div>
  </div>
</template>
