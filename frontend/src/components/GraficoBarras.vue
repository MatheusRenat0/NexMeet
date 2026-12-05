<script setup>
import { computed } from 'vue'

// Barras horizontais de uma série só: um tom, valor sempre visível em texto.
const props = defineProps({
  titulo: { type: String, required: true },
  itens: { type: Array, required: true }, // [{ rotulo, total, dica? }]
  vazio: { type: String, default: 'Sem reservas no período.' },
})

const maximo = computed(() => Math.max(1, ...props.itens.map((i) => i.total)))
const semDados = computed(() => props.itens.every((i) => !i.total))
</script>

<template>
  <div class="bg-hover border border-line rounded-xl p-6">
    <h2 class="font-semibold text-fg mb-4">{{ titulo }}</h2>
    <p v-if="!itens.length || semDados" class="text-sm text-muted">{{ vazio }}</p>
    <ul v-else class="space-y-2" :aria-label="titulo">
      <li v-for="i in itens" :key="i.rotulo" data-testid="barra" class="grid grid-cols-[minmax(3rem,9rem)_1fr_2.5rem] items-center gap-3 text-sm rounded px-1 py-0.5 hover:bg-panel" :title="i.dica || `${i.rotulo}: ${i.total} reserva(s)`">
        <span class="text-fg truncate">{{ i.rotulo }}</span>
        <span class="h-3" aria-hidden="true">
          <span class="block h-full rounded-r bg-accent" :style="{ width: `${(i.total / maximo) * 100}%` }"></span>
        </span>
        <span class="text-muted text-right tabular-nums">{{ i.total }}</span>
      </li>
    </ul>
  </div>
</template>
