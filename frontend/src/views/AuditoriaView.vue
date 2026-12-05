<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import DateField from '../components/DateField.vue'
import SelectField from '../components/SelectField.vue'
import { auditoriaService, usuariosService } from '../services'
import { mensagemDeErro } from '../services/api'

const TAMANHO = 20
const ENTIDADES = { usuario: 'Usuário', sala: 'Sala', reserva: 'Reserva', feriado: 'Feriado', configuracao: 'Configuração' }
const ACOES = { criacao: 'Criação', edicao: 'Edição', cancelamento: 'Cancelamento', exclusao: 'Exclusão', login: 'Login' }
const opcoes = (todas, mapa) => [{ value: '', label: todas }, ...Object.entries(mapa).map(([value, label]) => ({ value, label }))]

const VAZIO = { de: '', ate: '', entidade: '', acao: '', usuario_id: '' }
const filtros = reactive({ ...VAZIO })
const pagina = ref(1)
const itens = ref([])
const total = ref(0)
const usuarios = ref([])
const erro = ref('')
const carregando = ref(true)

let pedido = 0
async function carregar() {
  const atual = ++pedido
  carregando.value = true
  const usados = Object.fromEntries(Object.entries(filtros).filter(([, v]) => v))
  try {
    const r = await auditoriaService.listar({ ...usados, page: pagina.value, page_size: TAMANHO })
    if (atual !== pedido) return
    itens.value = r.itens
    total.value = r.total
    erro.value = ''
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível carregar os registros.')
  } finally {
    if (atual === pedido) carregando.value = false
  }
}

onMounted(async () => {
  carregar()
  usuarios.value = await usuariosService.listar().catch(() => [])
})
// Mudou o filtro: volta à primeira página.
watch(filtros, () => {
  if (pagina.value === 1) carregar()
  else pagina.value = 1
})
watch(pagina, carregar)

const paginas = computed(() => Math.max(1, Math.ceil(total.value / TAMANHO)))
const opcoesUsuario = computed(() => [{ value: '', label: 'Todos' }, ...usuarios.value.map((u) => ({ value: u.id, label: u.nome }))])
const quando = (iso) => new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' })
const rotulo = 'block text-xs font-medium text-muted mb-1.5 uppercase tracking-wide'
const th = 'px-4 py-3 font-medium'
</script>

<template>
  <section>
    <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg">Auditoria</h1>
    <p class="text-sm text-muted mb-6">Quem fez o quê e quando. Os registros não podem ser alterados.</p>
    <p v-if="erro" class="text-sm text-alert mb-4" role="alert" data-testid="erro-api">{{ erro }}</p>

    <div class="bg-hover border border-line rounded-xl p-5 mb-5">
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div><label for="a-de" :class="rotulo">Data de</label><DateField id="a-de" v-model="filtros.de" /></div>
        <div><label for="a-ate" :class="rotulo">Data até</label><DateField id="a-ate" v-model="filtros.ate" :min="filtros.de" /></div>
        <div><label for="a-entidade" :class="rotulo">Registro</label><SelectField id="a-entidade" v-model="filtros.entidade" :options="opcoes('Todos', ENTIDADES)" placeholder="Todos" /></div>
        <div><label for="a-acao" :class="rotulo">Ação</label><SelectField id="a-acao" v-model="filtros.acao" :options="opcoes('Todas', ACOES)" placeholder="Todas" /></div>
        <div><label for="a-usuario" :class="rotulo">Usuário</label><SelectField id="a-usuario" v-model="filtros.usuario_id" :options="opcoesUsuario" placeholder="Todos" /></div>
      </div>
      <div class="flex justify-end mt-3">
        <button type="button" class="text-sm font-medium text-accent hover:opacity-80" data-testid="limpar" @click="Object.assign(filtros, VAZIO)">Limpar filtros</button>
      </div>
    </div>

    <div class="bg-hover border border-line rounded-xl overflow-x-auto">
      <table class="w-full text-sm">
        <thead><tr class="text-left text-xs uppercase tracking-wide text-muted border-b border-line">
          <th :class="th">Quando</th><th :class="th">Usuário</th><th :class="th">Registro</th><th :class="th">Ação</th><th :class="th">Descrição</th>
        </tr></thead>
        <tbody class="divide-y divide-line">
          <tr v-if="!itens.length"><td colspan="5" class="px-4 py-8 text-center text-muted">{{ carregando ? 'Carregando...' : 'Nenhum registro encontrado.' }}</td></tr>
          <tr v-for="r in itens" :key="r.id" data-testid="registro" class="hover:bg-panel">
            <td class="px-4 py-3 text-muted whitespace-nowrap tabular-nums">{{ quando(r.data) }}</td>
            <td class="px-4 py-3 text-fg">{{ r.usuario }}</td>
            <td class="px-4 py-3 text-muted">{{ ENTIDADES[r.entidade] || r.entidade }}</td>
            <td class="px-4 py-3"><span class="text-xs font-semibold rounded-full px-2.5 py-1" :class="['cancelamento', 'exclusao'].includes(r.acao) ? 'bg-alert/15 text-alert' : 'bg-accent-soft text-accent'">{{ ACOES[r.acao] }}</span></td>
            <td class="px-4 py-3 text-fg">{{ r.descricao }}</td>
          </tr>
        </tbody>
      </table>
      <div class="flex items-center justify-between px-4 py-3 border-t border-line text-xs text-muted">
        <span data-testid="resumo">{{ total }} registro(s) · página {{ pagina }} de {{ paginas }}</span>
        <div class="flex gap-2">
          <button type="button" class="px-3 py-1.5 rounded-lg border border-line disabled:opacity-40 hover:bg-panel" :disabled="pagina === 1" data-testid="anterior" @click="pagina--">Anterior</button>
          <button type="button" class="px-3 py-1.5 rounded-lg border border-line disabled:opacity-40 hover:bg-panel" :disabled="pagina >= paginas" data-testid="proxima" @click="pagina++">Próxima</button>
        </div>
      </div>
    </div>
  </section>
</template>
