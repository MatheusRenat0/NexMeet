<script setup>
import { reactive, ref } from 'vue'
import { useRoute, RouterLink } from 'vue-router'
import AuthShell from '../components/AuthShell.vue'
import SenhaField from '../components/SenhaField.vue'
import { redefinirSenha, verificarTokenRecuperacao } from '../services/auth'
import { validarNovaSenha } from '../services/senhas'
import { SENHA_MINIMA } from '../services/usuarios'

const route = useRoute()
const token = String(route.params.token || '')
const situacao = ref(verificarTokenRecuperacao(token))

const form = reactive({ nova: '', confirmar: '' })
const erros = ref({})
const salvando = ref(false)
const concluido = ref(false)

async function enviar() {
  erros.value = validarNovaSenha(form)
  if (Object.keys(erros.value).length) return
  salvando.value = true
  try {
    await redefinirSenha({ token, ...form })
    concluido.value = true
  } catch (e) {
    erros.value = e.erros ?? { geral: 'Não foi possível redefinir a senha.' }
  } finally {
    salvando.value = false
  }
}
</script>

<template>
  <AuthShell titulo="Redefinir senha" subtitulo="Escolha uma nova senha de acesso.">
    <div v-if="concluido" class="space-y-4" data-testid="sucesso">
      <p class="text-sm text-fg">Senha redefinida com sucesso. Entre com a nova senha.</p>
      <RouterLink to="/login" class="block text-center bg-primary text-white text-sm font-semibold rounded-lg py-2.5">Ir para o login</RouterLink>
    </div>

    <div v-else-if="situacao !== 'ok'" class="space-y-4" data-testid="link-invalido">
      <p class="text-sm text-alert" role="alert">
        {{ situacao === 'expirado' ? 'Este link expirou.' : 'Este link é inválido ou já foi usado.' }}
      </p>
      <RouterLink to="/recuperar-senha" class="font-medium text-accent hover:underline text-sm">Pedir um novo link</RouterLink>
    </div>

    <form v-else class="space-y-5" novalidate @submit.prevent="enviar">
      <p v-if="erros.geral" class="text-sm text-alert" role="alert">{{ erros.geral }}</p>
      <SenhaField id="nova" v-model="form.nova" label="Nova senha" :erro="erros.nova" :placeholder="`Mínimo de ${SENHA_MINIMA} caracteres`" />
      <SenhaField id="confirmar" v-model="form.confirmar" label="Confirmar nova senha" :erro="erros.confirmar" placeholder="Repita a senha" />
      <button type="submit" :disabled="salvando" class="w-full bg-primary hover:bg-primary/90 disabled:opacity-70 text-white text-sm font-semibold rounded-lg py-2.5">
        {{ salvando ? 'Salvando...' : 'Redefinir senha' }}
      </button>
    </form>
  </AuthShell>
</template>
