<script setup>
import { computed } from 'vue'

// Barras horizontais de uma série só: um tom, valor sempre visível em texto.
const props = defineProps({
  titulo: { type: String, required: true },
  subtitulo: { type: String, default: '' },
  itens: { type: Array, required: true }, // [{ rotulo, total, texto?, destaque? }]
  vazio: { type: String, default: 'Sem reservas no período.' },
})

const maximo = computed(() => Math.max(1, ...props.itens.map((i) => i.total)))
const semDados = computed(() => props.itens.every((i) => !i.total))
</script>

<template>
  <div class="bg-hover border border-line rounded-xl p-6">
    <div class="flex items-start justify-between gap-3 mb-4">
      <div>
        <h3 class="font-semibold text-fg">{{ titulo }}</h3>
        <p v-if="subtitulo" class="text-xs text-muted">{{ subtitulo }}</p>
      </div>
      <slot name="acao" />
    </div>
    <p v-if="!itens.length || semDados" class="text-sm text-muted">{{ vazio }}</p>
    <ul v-else class="space-y-2" :aria-label="titulo">
      <li v-for="i in itens" :key="i.rotulo" data-testid="barra" class="grid grid-cols-[minmax(4rem,11rem)_1fr_minmax(2.5rem,auto)] items-center gap-3 text-sm rounded px-1 py-0.5 hover:bg-panel" :title="`${i.rotulo}: ${i.texto ?? i.total}`">
        <span class="truncate text-fg" :class="i.destaque ? 'font-bold' : ''">{{ i.rotulo }}</span>
        <span class="h-3" aria-hidden="true">
          <span class="block h-full rounded-r bg-accent" :class="i.destaque === false ? 'opacity-40' : ''" :style="{ width: `${(i.total / maximo) * 100}%` }"></span>
        </span>
        <span class="text-muted text-right tabular-nums whitespace-nowrap">{{ i.texto ?? i.total }}</span>
      </li>
    </ul>
  </div>
</template>
