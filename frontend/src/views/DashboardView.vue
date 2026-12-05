<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import DateField from '../components/DateField.vue'
import GraficoBarras from '../components/GraficoBarras.vue'
import SelectField from '../components/SelectField.vue'
import { dashboardService, relatoriosService, reservasService } from '../services'
import { mensagemDeErro } from '../services/api'
import { formatarData } from '../services/mockData'
import { perfilPermitido, PODE_APROVAR, SOMENTE_ADMIN } from '../services/permissoes'
import { CATEGORIAS, FILTROS_VAZIOS, calcular, resumoDoPeriodo } from '../services/relatorio'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
// Indicadores são do Administrador e do Coordenador; os demais veem a agenda.
const gestor = computed(() => perfilPermitido(auth.perfil, PODE_APROVAR))

const hoje = new Date()
const MES = {
  de: formatarData(new Date(hoje.getFullYear(), hoje.getMonth(), 1)),
  ate: formatarData(new Date(hoje.getFullYear(), hoje.getMonth() + 1, 0)),
}
const periodo = reactive({ ...MES })
const filtros = reactive({ ...FILTROS_VAZIOS })
const base = ref(null)
const proximas = ref([])
const erro = ref('')
const modoLocal = ref('escritorio')
// US-11: a exportação é do Administrador.
const podeExportar = computed(() => perfilPermitido(auth.perfil, SOMENTE_ADMIN))
const exportando = ref('')

async function exportar(formato) {
  exportando.value = formato
  erro.value = ''
  try {
    await relatoriosService.baixar(formato, { ...periodo }, { ...filtros })
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível gerar o relatório.')
  } finally {
    exportando.value = ''
  }
}

let pedido = 0
async function carregarBase() {
  if (!gestor.value) return
  if (periodo.ate < periodo.de) {
    erro.value = 'A data final deve ser igual ou posterior à inicial.'
    return
  }
  const atual = ++pedido
  try {
    const dados = await dashboardService.base({ ...periodo })
    if (atual !== pedido) return // resposta de um período anterior
    base.value = dados
    erro.value = ''
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível carregar os indicadores.')
  }
}

async function carregarAgenda() {
  try {
    const fim = new Date()
    fim.setDate(fim.getDate() + 14)
    const lista = await reservasService.listar({ de: formatarData(new Date()), ate: formatarData(fim) })
    const agora = new Date()
    proximas.value = lista.filter((r) => r.status !== 'cancelada' && new Date(`${r.data}T${r.fim}`) > agora).slice(0, 6)
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível carregar as reservas.')
  }
}

onMounted(() => Promise.all([carregarBase(), carregarAgenda()]))
watch(periodo, carregarBase)

function limpar() {
  Object.assign(filtros, FILTROS_VAZIOS)
  Object.assign(periodo, MES)
}

const distintos = (valores) => [...new Set(valores.filter(Boolean))].sort((a, b) => a.localeCompare(b))
const opcoes = (todos, valores) => [{ value: '', label: todos }, ...valores.map((v) => ({ value: v, label: v }))]
const seletores = computed(() => {
  const r = base.value?.reservas ?? []
  const s = base.value?.salas ?? []
  return [
    { chave: 'categoria', rotulo: 'Categoria', opcoes: opcoes('Todas', CATEGORIAS) },
    { chave: 'escritorio', rotulo: 'Escritório', opcoes: opcoes('Todos', distintos([...s, ...r].map((x) => x.escritorio))) },
    { chave: 'andar', rotulo: 'Andar', opcoes: opcoes('Todos', distintos([...s, ...r].map((x) => x.andar))) },
    { chave: 'sala', rotulo: 'Sala', opcoes: opcoes('Todas', distintos([...s.map((x) => x.nome), ...r.map((x) => x.sala)])) },
    { chave: 'setor', rotulo: 'Setor', opcoes: opcoes('Todos', distintos(r.map((x) => x.setor))) },
    { chave: 'organizador', rotulo: 'Organizador', opcoes: opcoes('Todos', distintos(r.map((x) => x.organizador))) },
    { chave: 'motivo', rotulo: 'Motivo', opcoes: opcoes('Todos', distintos(r.map((x) => x.motivo))) },
  ]
})

const a = computed(() => (base.value ? calcular(base.value, filtros) : null))
const resumo = computed(() => (a.value ? resumoDoPeriodo(a.value) : ''))

const n = (v) => v.toLocaleString('pt-BR')
const categoriasDestaque = computed(() =>
  [
    { rotulo: 'Reuniões internas', dados: a.value.interna },
    { rotulo: 'Reuniões com clientes', dados: a.value.cliente },
    { rotulo: 'Reuniões com fornecedores', dados: a.value.fornecedor },
  ],
)
const gerais = computed(() => [
  { rotulo: 'Total de reservas', valor: n(a.value.total), sub: 'sem contar canceladas' },
  { rotulo: 'Horas utilizadas', valor: `${n(a.value.horas)}h`, sub: 'horas de uso das salas' },
  { rotulo: 'Duração média', valor: `${a.value.media} min`, sub: 'por reserva' },
  { rotulo: 'Salas utilizadas', valor: n(a.value.salasUtilizadas), sub: 'salas distintas com uso' },
  { rotulo: 'Taxa de ocupação', valor: `${n(a.value.ocupacao)}%`, sub: 'horas confirmadas no horário comercial' },
  { rotulo: 'Cancelamentos', valor: n(a.value.cancelamentos), sub: 'no período' },
  { rotulo: 'Aguardando aprovação', valor: n(a.value.pendentes), sub: 'salas executivas', alerta: a.value.pendentes > 0 },
])

const barrasDias = computed(() => a.value.dias.map((d) => ({ ...d, destaque: d.total > 0 && d.rotulo === a.value.diaPico.rotulo })))
const barrasSalas = computed(() => a.value.topSalas.map((s) => ({ ...s, texto: `${s.total} · ${n(s.horas)}h` })))
const barrasLocal = computed(() => (modoLocal.value === 'escritorio' ? a.value.porEscritorio : a.value.porAndar))
const barrasCategorias = computed(() => a.value.categorias.map((c) => ({ ...c, texto: `${c.total} · ${n(c.pct)}%` })))
const maximoHora = computed(() => Math.max(1, ...a.value.horasDoDia.map((h) => h.total)))
const hh = (h) => `${String(h).padStart(2, '0')}h`

const SITUACAO = { Crítica: 'bg-alert/15 text-alert', Baixa: 'bg-line text-fg', Adequada: 'bg-accent-soft text-accent' }
const dia = (iso) => iso.split('-').reverse().slice(0, 2).join('/')
const cartao = 'bg-hover border border-line rounded-xl p-5'
const rotulo = 'block text-xs font-medium text-muted mb-1.5 uppercase tracking-wide'
const secao = 'text-sm font-semibold text-fg mt-8 mb-3'
const th = 'px-4 py-3 font-medium'
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center justify-between gap-3 mb-6">
      <div>
        <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg">Dashboard</h1>
        <p class="text-sm text-muted">Utilização das salas de reunião.</p>
      </div>
      <div v-if="podeExportar" class="flex gap-3">
        <button type="button" :disabled="!!exportando" class="text-sm font-semibold px-4 py-2 rounded-lg border border-line text-fg hover:bg-hover disabled:opacity-60" data-testid="exportar-xlsx" @click="exportar('xlsx')">
          {{ exportando === 'xlsx' ? 'Gerando...' : 'Exportar Excel' }}
        </button>
        <button type="button" :disabled="!!exportando" class="bg-primary hover:bg-primary/90 disabled:opacity-60 text-white text-sm font-semibold rounded-lg px-4 py-2" data-testid="exportar-pdf" @click="exportar('pdf')">
          {{ exportando === 'pdf' ? 'Gerando...' : 'Exportar PDF' }}
        </button>
      </div>
    </div>
    <p v-if="erro" class="text-sm text-alert mb-4" role="alert" data-testid="erro-api">{{ erro }}</p>

    <template v-if="gestor">
      <div :class="cartao" data-testid="filtros">
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 2xl:grid-cols-7 gap-4">
          <div v-for="s in seletores" :key="s.chave" :data-testid="`filtro-${s.chave}`">
            <label :for="`f-${s.chave}`" :class="rotulo">{{ s.rotulo }}</label>
            <SelectField :id="`f-${s.chave}`" v-model="filtros[s.chave]" :options="s.opcoes" :placeholder="s.opcoes[0].label" />
          </div>
          <div>
            <label for="f-de" :class="rotulo">Data de</label>
            <DateField id="f-de" v-model="periodo.de" />
          </div>
          <div>
            <label for="f-ate" :class="rotulo">Data até</label>
            <DateField id="f-ate" v-model="periodo.ate" :min="periodo.de" />
          </div>
          <div class="sm:col-span-2">
            <label for="f-busca" :class="rotulo">Busca livre</label>
            <input id="f-busca" v-model="filtros.busca" type="search" placeholder="Sala, organizador, motivo..." class="w-full rounded-lg border border-line bg-body px-4 py-2.5 text-sm text-fg focus:outline-none focus:border-secondary focus:ring-2 focus:ring-secondary/30" />
          </div>
          <div class="sm:col-span-2 flex items-end justify-end">
            <button type="button" class="text-sm font-medium text-accent hover:opacity-80 px-2 py-2.5" data-testid="limpar" @click="limpar">Limpar filtros</button>
          </div>
        </div>
      </div>

      <template v-if="a">
        <h2 :class="secao">Resumo</h2>
        <p :class="cartao" class="text-sm leading-relaxed text-fg border-l-4 !border-l-secondary" data-testid="resumo">{{ resumo }}</p>

        <h2 :class="secao">Indicadores gerais</h2>
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div v-for="c in gerais" :key="c.rotulo" data-testid="kpi" :class="cartao">
            <p class="text-xs uppercase tracking-wide text-muted">{{ c.rotulo }}</p>
            <p class="text-3xl font-extrabold mt-2" :class="c.alerta ? 'text-alert' : 'text-fg'">{{ c.valor }}</p>
            <p class="text-xs text-muted mt-1">{{ c.sub }}</p>
          </div>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
          <div v-for="c in categoriasDestaque" :key="c.rotulo" data-testid="kpi-categoria" :class="cartao">
            <div class="flex items-start justify-between gap-2">
              <p class="text-xs uppercase tracking-wide text-muted">{{ c.rotulo }}</p>
              <span class="text-xs font-semibold text-accent bg-accent-soft rounded-full px-2.5 py-0.5">{{ n(c.dados.pct) }}%</span>
            </div>
            <p class="text-3xl font-extrabold mt-2 text-fg">{{ n(c.dados.total) }}</p>
            <div class="h-1 rounded-full bg-line mt-3 overflow-hidden" aria-hidden="true"><div class="h-full bg-accent" :style="{ width: `${c.dados.pct}%` }"></div></div>
          </div>
        </div>

        <h2 :class="secao">Padrões de utilização</h2>
        <div class="grid grid-cols-1 xl:grid-cols-2 gap-4">
          <GraficoBarras titulo="Dias da semana" subtitulo="Volume de reservas por dia" :itens="barrasDias">
            <template #acao>
              <span v-if="a.total" class="text-xs font-semibold text-fg bg-panel border border-line rounded-full px-2.5 py-1 whitespace-nowrap">Pico: {{ a.diaPico.rotulo }} ({{ n(a.diaPico.pct) }}%)</span>
            </template>
          </GraficoBarras>
          <div :class="cartao" class="!p-6">
            <div class="flex items-start justify-between gap-3 mb-4">
              <div>
                <h3 class="font-semibold text-fg">Horários de pico</h3>
                <p class="text-xs text-muted">Reservas por horário de início</p>
              </div>
              <span v-if="a.total" class="text-xs font-semibold text-fg bg-panel border border-line rounded-full px-2.5 py-1 whitespace-nowrap">Pico: {{ hh(a.horaPico.hora) }}</span>
            </div>
            <ul class="flex gap-1.5" aria-label="Reservas por horário de início">
              <li v-for="h in a.horasDoDia" :key="h.hora" data-testid="hora" class="flex-1 min-w-0 text-center" :title="`${hh(h.hora)}: ${h.total} reserva(s)`">
                <div class="relative h-40 rounded-lg border overflow-hidden" :class="a.total && h.hora === a.horaPico.hora ? 'border-fg' : 'border-line'">
                  <div class="absolute inset-0 bg-accent" :style="{ opacity: 0.06 + (h.total / maximoHora) * 0.9 }"></div>
                </div>
                <p class="text-[11px] text-muted mt-1.5">{{ hh(h.hora) }}</p>
                <p class="text-xs font-semibold text-fg tabular-nums">{{ h.total }}</p>
              </li>
            </ul>
          </div>
        </div>

        <h2 :class="secao">Distribuição e ranking de salas</h2>
        <div class="grid grid-cols-1 xl:grid-cols-2 gap-4">
          <GraficoBarras titulo="Top 10 salas mais utilizadas" subtitulo="Reservas e horas no período" :itens="barrasSalas" />
          <GraficoBarras :titulo="modoLocal === 'escritorio' ? 'Utilização por escritório' : 'Utilização por andar'" subtitulo="Volume total de reservas" :itens="barrasLocal">
            <template #acao>
              <div class="flex gap-1 bg-panel border border-line rounded-lg p-1">
                <button v-for="m in [['escritorio', 'Escritório'], ['andar', 'Andar']]" :key="m[0]" type="button" class="text-xs font-semibold px-3 py-1 rounded-md" :class="modoLocal === m[0] ? 'bg-primary text-white' : 'text-muted hover:text-fg'" :aria-pressed="modoLocal === m[0]" :data-testid="`modo-${m[0]}`" @click="modoLocal = m[0]">{{ m[1] }}</button>
              </div>
            </template>
          </GraficoBarras>
        </div>

        <h2 :class="secao">Reservas por setor</h2>
        <GraficoBarras titulo="Reservas por setor" subtitulo="Setor de quem organizou" :itens="a.porSetor" />

        <h2 :class="secao">Motivos das reservas</h2>
        <GraficoBarras titulo="Distribuição por motivo" subtitulo="Classificação automática pelo texto do motivo" :itens="barrasCategorias" />

        <h2 :class="secao">Top organizadores</h2>
        <div class="bg-hover border border-line rounded-xl overflow-x-auto">
          <table class="w-full text-sm">
            <thead><tr class="text-left text-xs uppercase tracking-wide text-muted border-b border-line">
              <th :class="th">#</th><th :class="th">Organizador</th><th :class="th">Reservas</th><th :class="th">Horas</th><th :class="th">Participação</th>
            </tr></thead>
            <tbody class="divide-y divide-line">
              <tr v-if="!a.organizadores.length"><td colspan="5" class="px-4 py-6 text-center text-muted">Nenhum organizador encontrado.</td></tr>
              <tr v-for="(o, i) in a.organizadores" :key="o.rotulo" data-testid="organizador" class="hover:bg-panel">
                <td class="px-4 py-3 text-muted font-semibold">{{ i + 1 }}</td><td class="px-4 py-3 text-fg">{{ o.rotulo }}</td>
                <td class="px-4 py-3 tabular-nums">{{ o.total }}</td><td class="px-4 py-3 tabular-nums">{{ n(o.horas) }}h</td><td class="px-4 py-3 tabular-nums">{{ n(o.pct) }}%</td>
              </tr>
            </tbody>
          </table>
        </div>

        <h2 :class="secao">Salas subutilizadas</h2>
        <div class="bg-hover border border-line rounded-xl overflow-x-auto">
          <table class="w-full text-sm">
            <thead><tr class="text-left text-xs uppercase tracking-wide text-muted border-b border-line">
              <th :class="th">Sala</th><th :class="th">Escritório</th><th :class="th">Andar</th><th :class="th">Reservas</th><th :class="th">Horas</th><th :class="th">Situação</th>
            </tr></thead>
            <tbody class="divide-y divide-line">
              <tr v-if="!a.subutilizadas.length"><td colspan="6" class="px-4 py-6 text-center text-muted">Nenhuma sala encontrada.</td></tr>
              <tr v-for="s in a.subutilizadas" :key="s.id" data-testid="subutilizada" class="hover:bg-panel">
                <td class="px-4 py-3 text-fg">{{ s.nome }}</td><td class="px-4 py-3 text-muted">{{ s.escritorio || '—' }}</td><td class="px-4 py-3 text-muted">{{ s.andar }}</td>
                <td class="px-4 py-3 tabular-nums">{{ s.total }}</td><td class="px-4 py-3 tabular-nums">{{ n(s.horas) }}h</td>
                <td class="px-4 py-3"><span class="text-xs font-semibold rounded-full px-2.5 py-1" :class="SITUACAO[s.situacao]">{{ s.situacao }}</span></td>
              </tr>
            </tbody>
          </table>
        </div>
        <h2 :class="secao">Agenda</h2>
      </template>
    </template>

    <div class="bg-hover border border-line rounded-xl p-6">
      <h3 class="font-semibold text-fg mb-4">Próximas reservas</h3>
      <p v-if="!proximas.length" class="text-sm text-muted">Nenhuma reserva nos próximos 14 dias.</p>
      <ul v-else class="divide-y divide-line">
        <li v-for="r in proximas" :key="r.id" data-testid="reserva" class="py-3 flex items-start justify-between gap-4">
          <div>
            <p class="text-sm font-medium text-fg">{{ r.motivo }}</p>
            <p class="text-xs text-muted">{{ r.sala_nome }} · {{ r.responsavel }}<span v-if="r.status === 'pendente'" class="text-alert"> · pendente</span></p>
          </div>
          <span class="text-xs font-medium text-accent bg-accent-soft rounded-full px-2.5 py-1 whitespace-nowrap">{{ dia(r.data) }} · {{ r.inicio }} – {{ r.fim }}</span>
        </li>
      </ul>
    </div>
  </section>
</template>
