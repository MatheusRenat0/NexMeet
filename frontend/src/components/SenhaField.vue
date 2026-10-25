<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  id: { type: String, required: true },
  label: { type: String, required: true },
  erro: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  autocomplete: { type: String, default: 'new-password' },
})
defineEmits(['update:modelValue'])

const mostrar = ref(false)
const tipo = computed(() => (mostrar.value ? 'text' : 'password'))
const borda = computed(() => (props.erro ? 'border-alert' : 'border-line focus:border-secondary'))
</script>

<template>
  <div>
    <label :for="id" class="block text-xs font-medium text-muted mb-1.5 uppercase tracking-wide">{{ label }}</label>
    <div class="relative">
      <input
        :id="id"
        :value="modelValue"
        :type="tipo"
        :autocomplete="autocomplete"
        :placeholder="placeholder"
        :aria-invalid="!!erro"
        class="w-full rounded-lg border bg-body pl-4 pr-11 py-2.5 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-secondary/30"
        :class="borda"
        @input="$emit('update:modelValue', $event.target.value)"
      />
      <button
        type="button"
        class="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-fg transition-colors"
        :aria-label="mostrar ? 'Ocultar senha' : 'Mostrar senha'"
        :data-testid="`alternar-${id}`"
        @click="mostrar = !mostrar"
      >
        <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z" />
          <circle v-if="mostrar" cx="12" cy="12" r="3" />
          <path v-else d="m4 4 16 16" />
        </svg>
      </button>
    </div>
    <p v-if="erro" :data-testid="`erro-${id}`" class="text-xs text-alert mt-1">{{ erro }}</p>
  </div>
</template>
