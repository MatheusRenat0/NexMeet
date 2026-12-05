<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter, RouterLink } from 'vue-router'
import SelectField from '../components/SelectField.vue'
import { usuariosService } from '../services'
import { validarUsuario } from '../services/usuarios'
import { TODOS as PERFIS } from '../services/permissoes'

const route = useRoute()
const router = useRouter()

const id = String(route.params.id)
const usuarios = ref([])
const usuario = ref(null)
const naoEncontrado = ref(false)
const historico = ref([])
const form = reactive({ nome: '', email: '', perfil: '', setor: '' })
const erros = ref({})
const enviado = ref(false)
const salvando = ref(false)

const DESCRICAO = {
  Administrador: 'Acesso total: usuários, salas e configurações.',
  Coordenador: 'Aprova reservas de salas executivas e vê o dashboard.',
  Colaborador: 'Cria e gerencia as próprias reservas.',
  Visitante: 'Somente consulta a disponibilidade; não cria reservas.',
}
const opcoesPerfil = PERFIS.map((p) => ({ value: p, label: p, descricao: DESCRICAO[p] }))

onMounted(async () => {
  try {
    usuario.value = await usuariosService.obter(id)
  } catch {
    naoEncontrado.value = true
    return
  }
  usuarios.value = await usuariosService.listar()
  Object.assign(form, { nome: usuario.value.nome, email: usuario.value.email, perfil: usuario.value.perfil, setor: usuario.value.setor || '' })
  historico.value = await usuariosService.historico(id)
})

const setores = computed(() => [...new Set(usuarios.value.map((u) => u.setor).filter(Boolean))].sort())

function validar() {
  erros.value = validarUsuario(form, { usuarios: usuarios.value, idAtual: id, exigirSenha: false })
}
watch(form, () => enviado.value && validar())

async function enviar() {
  enviado.value = true
  validar()
  if (Object.keys(erros.value).length) return

  salvando.value = true
  try {
    await usuariosService.editar(id, { ...form })
    router.push('/usuarios')
  } catch (e) {
    erros.value = e.erros ?? { geral: 'Não foi possível salvar as alterações.' }
  } finally {
    salvando.value = false
  }
}

const formatarData = (iso) =>
  new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' })

const campo =
  'w-full rounded-lg border bg-body px-4 py-2.5 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-secondary/30'
const borda = (k) => (erros.value[k] ? 'border-alert' : 'border-line focus:border-secondary')
const rotulo = 'block text-xs font-medium text-muted mb-1.5 uppercase tracking-wide'
</script>

<template>
  <section>
    <div v-if="naoEncontrado" data-testid="nao-encontrado" class="bg-hover border border-line rounded-xl p-10 text-center">
      <p class="font-medium text-fg">Usuário não encontrado</p>
      <RouterLink to="/usuarios" class="inline-block mt-4 text-sm font-medium text-accent hover:opacity-80">Voltar para usuários</RouterLink>
    </div>

    <template v-else-if="usuario">
      <div class="flex items-center gap-3 mb-1">
        <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg">Editar usuário</h1>
        <span
          class="text-xs font-medium rounded-full px-2.5 py-1"
          :class="usuario.ativo ? 'bg-accent-soft text-accent' : 'bg-alert/15 text-alert'"
          data-testid="status"
        >{{ usuario.ativo ? 'Ativo' : 'Inativo' }}</span>
      </div>
      <p class="text-sm text-muted mb-8">Altere os dados e o perfil de acesso. Para ativar ou inativar, use a lista de usuários.</p>

      <form class="grid grid-cols-1 lg:grid-cols-12 gap-x-6 gap-y-5" novalidate autocomplete="off" @submit.prevent="enviar">
        <p v-if="erros.geral" class="lg:col-span-12 text-sm text-alert" role="alert">{{ erros.geral }}</p>

        <div class="lg:col-span-5">
          <label for="nome" :class="rotulo">Nome completo</label>
          <input id="nome" v-model="form.nome" type="text" autocomplete="off" :class="[campo, borda('nome')]" />
          <p v-if="erros.nome" data-testid="erro-nome" class="text-xs text-alert mt-1">{{ erros.nome }}</p>
        </div>

        <div class="lg:col-span-4">
          <label for="email" :class="rotulo">E-mail</label>
          <input id="email" v-model="form.email" type="email" autocomplete="off" :class="[campo, borda('email')]" />
          <p v-if="erros.email" data-testid="erro-email" class="text-xs text-alert mt-1">{{ erros.email }}</p>
        </div>

        <div class="lg:col-span-3">
          <label for="perfil" :class="rotulo">Perfil</label>
          <SelectField id="perfil" v-model="form.perfil" :options="opcoesPerfil" placeholder="Selecione um perfil" :invalid="!!erros.perfil" />
          <p v-if="erros.perfil" data-testid="erro-perfil" class="text-xs text-alert mt-1">{{ erros.perfil }}</p>
        </div>

        <div class="lg:col-span-5">
          <label for="setor" :class="rotulo">Setor</label>
          <input id="setor" v-model="form.setor" type="text" maxlength="80" list="setores" autocomplete="off" placeholder="Ex.: Comercial" :class="[campo, 'border-line focus:border-secondary']" />
          <datalist id="setores"><option v-for="s in setores" :key="s" :value="s" /></datalist>
        </div>

        <div class="lg:col-span-12 flex items-center justify-end gap-3 pt-5 border-t border-line">
          <RouterLink to="/usuarios" class="text-sm font-medium text-muted hover:text-fg px-4 py-2.5">Cancelar</RouterLink>
          <button type="submit" :disabled="salvando" class="bg-primary hover:bg-primary/90 disabled:opacity-70 text-white text-sm font-semibold rounded-lg px-5 py-2.5 transition-all">
            {{ salvando ? 'Salvando...' : 'Salvar alterações' }}
          </button>
        </div>
      </form>

      <!-- RF-08: histórico de alterações -->
      <h2 class="text-sm font-semibold text-fg mt-10 mb-3">Histórico de alterações</h2>
      <p v-if="!historico.length" data-testid="historico-vazio" class="text-sm text-muted">Nenhuma alteração registrada.</p>
      <ul v-else class="divide-y divide-line border border-line rounded-xl bg-hover" data-testid="historico">
        <li v-for="(h, i) in historico" :key="i" class="px-5 py-3 text-sm flex flex-wrap items-baseline justify-between gap-2">
          <span class="text-fg">{{ h.descricao }}</span>
          <span class="text-xs text-muted">{{ h.autor }} · {{ formatarData(h.data) }}</span>
        </li>
      </ul>
    </template>
  </section>
</template>
