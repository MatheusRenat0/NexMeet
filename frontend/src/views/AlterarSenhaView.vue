<script setup>
import { reactive, ref } from 'vue'
import { useRouter, RouterLink } from 'vue-router'
import SenhaField from '../components/SenhaField.vue'
import { useAuthStore } from '../stores/auth'
import { alterarSenha } from '../services/auth'
import { validarNovaSenha } from '../services/senhas'
import { SENHA_MINIMA } from '../services/usuarios'

const auth = useAuthStore()
const router = useRouter()

const form = reactive({ atual: '', nova: '', confirmar: '' })
const erros = ref({})
const enviado = ref(false)
const salvando = ref(false)
const sucesso = ref(false)

async function enviar() {
  enviado.value = true
  erros.value = validarNovaSenha(form, { exigirAtual: true })
  if (Object.keys(erros.value).length) return

  salvando.value = true
  try {
    await alterarSenha({ email: auth.email, ...form })
    const eraObrigatoria = auth.trocarSenha
    auth.senhaAlterada()
    if (eraObrigatoria) {
      router.push('/')
    } else {
      sucesso.value = true
      form.atual = form.nova = form.confirmar = ''
      enviado.value = false
    }
  } catch (e) {
    erros.value = e.erros ?? { geral: 'Não foi possível alterar a senha.' }
  } finally {
    salvando.value = false
  }
}
</script>

<template>
  <section>
    <div class="flex items-center gap-3 mb-1">
      <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg">Alterar senha</h1>
      <span class="text-[11px] font-medium rounded-full px-2 py-0.5 bg-accent-soft text-accent" title="A alteração é simulada e some ao recarregar a página">Demonstração</span>
    </div>
    <p class="text-sm text-muted mb-8">Use uma senha que você não utiliza em outros serviços.</p>

    <p
      v-if="auth.trocarSenha"
      class="mb-6 rounded-lg border border-secondary/40 bg-accent-soft px-4 py-3 text-sm text-fg"
      role="status"
      data-testid="aviso-obrigatoria"
    >
      Este é o seu primeiro acesso. Defina uma nova senha para continuar.
    </p>
    <p v-if="sucesso" class="mb-6 text-sm text-fg" role="status" data-testid="sucesso">Senha alterada com sucesso.</p>

    <form class="grid grid-cols-1 lg:grid-cols-12 gap-x-6 gap-y-5" novalidate @submit.prevent="enviar">
      <p v-if="erros.geral" class="lg:col-span-12 text-sm text-alert" role="alert">{{ erros.geral }}</p>
      <div class="lg:col-span-4">
        <SenhaField id="atual" v-model="form.atual" label="Senha atual" :erro="erros.atual" autocomplete="current-password" />
      </div>
      <div class="lg:col-span-4">
        <SenhaField id="nova" v-model="form.nova" label="Nova senha" :erro="erros.nova" :placeholder="`Mínimo de ${SENHA_MINIMA} caracteres`" />
      </div>
      <div class="lg:col-span-4">
        <SenhaField id="confirmar" v-model="form.confirmar" label="Confirmar nova senha" :erro="erros.confirmar" placeholder="Repita a senha" />
      </div>

      <div class="lg:col-span-12 flex items-center justify-end gap-3 pt-5 border-t border-line">
        <RouterLink v-if="!auth.trocarSenha" to="/perfil" class="text-sm font-medium text-muted hover:text-fg px-4 py-2.5">Cancelar</RouterLink>
        <button type="submit" :disabled="salvando" class="bg-primary hover:bg-primary/90 disabled:opacity-70 text-white text-sm font-semibold rounded-lg px-5 py-2.5">
          {{ salvando ? 'Salvando...' : 'Alterar senha' }}
        </button>
      </div>
    </form>
  </section>
</template>
