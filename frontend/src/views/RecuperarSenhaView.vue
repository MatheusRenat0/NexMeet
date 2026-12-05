<script setup>
import { ref } from 'vue'
import { RouterLink } from 'vue-router'
import AuthShell from '../components/AuthShell.vue'
import { solicitarRecuperacao, VALIDADE_RECUPERACAO_MIN } from '../services/auth'

const email = ref('')
const erro = ref('')
const enviando = ref(false)
const resultado = ref(false)

async function enviar() {
  erro.value = ''
  enviando.value = true
  try {
    await solicitarRecuperacao(email.value)
    resultado.value = true
  } catch (e) {
    erro.value = e.erros?.email ?? 'Não foi possível solicitar a recuperação.'
  } finally {
    enviando.value = false
  }
}
</script>

<template>
  <AuthShell titulo="Recuperar senha" subtitulo="Informe seu e-mail para receber o link de redefinição.">
    <div v-if="resultado" data-testid="confirmacao" class="space-y-4">
      <p class="text-sm text-fg">
        Se o e-mail estiver cadastrado, enviaremos um link para redefinir a senha.
        O link vale por {{ VALIDADE_RECUPERACAO_MIN }} minutos.
      </p>
    </div>

    <form v-else class="space-y-5" novalidate @submit.prevent="enviar">
      <div>
        <label for="email" class="block text-xs font-medium text-muted mb-1.5 uppercase tracking-wide">E-mail</label>
        <input
          id="email"
          v-model="email"
          type="email"
          autocomplete="email"
          placeholder="voce@empresa.com"
          class="w-full rounded-lg border bg-body px-4 py-2.5 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-secondary/30"
          :class="erro ? 'border-alert' : 'border-line focus:border-secondary'"
        />
        <p v-if="erro" data-testid="erro-email" class="text-xs text-alert mt-1">{{ erro }}</p>
      </div>
      <button type="submit" :disabled="enviando" class="w-full bg-primary hover:bg-primary/90 disabled:opacity-70 text-white text-sm font-semibold rounded-lg py-2.5">
        {{ enviando ? 'Enviando...' : 'Enviar link' }}
      </button>
    </form>

    <p class="text-center text-sm text-muted mt-6">
      <RouterLink to="/login" class="font-medium text-accent hover:underline">Voltar ao login</RouterLink>
    </p>
  </AuthShell>
</template>
