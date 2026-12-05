<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import GraficoBarras from '../components/GraficoBarras.vue'
import SelectField from '../components/SelectField.vue'
import { dashboardService, reservasService } from '../services'
import { mensagemDeErro } from '../services/api'
import { formatarData } from '../services/mockData'
import { perfilPermitido, PODE_APROVAR } from '../services/permissoes'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
// Indicadores são do Administrador e do Coordenador; os demais veem a agenda.
const gestor = computed(() => perfilPermitido(auth.perfil, PODE_APROVAR))

const PERIODOS = [
  { value: 'mes', label: 'Este mês' },
  { value: '7', label: 'Últimos 7 dias' },
  { value: '30', label: 'Últimos 30 dias' },
  { value: '90', label: 'Últimos 90 dias' },
]
const periodo = ref('mes')
const kpis = ref(null)
const ranking = ref([])
const picos = ref({ horas: [], dias: [] })
const proximas = ref([])
const erro = ref('')

const diasDepois = (n) => {
  const d = new Date()
  d.setDate(d.getDate() + n)
  return formatarData(d)
}

function intervalo() {
  if (periodo.value !== 'mes') return { de: diasDepois(1 - Number(periodo.value)), ate: diasDepois(0) }
  const h = new Date()
  return {
    de: formatarData(new Date(h.getFullYear(), h.getMonth(), 1)),
    ate: formatarData(new Date(h.getFullYear(), h.getMonth() + 1, 0)),
  }
}

let pedido = 0
async function carregarIndicadores() {
  if (!gestor.value) return
  const atual = ++pedido
  const p = intervalo()
  try {
    const [k, r, pi] = await Promise.all([dashboardService.kpis(p), dashboardService.ranking(p), dashboardService.picos(p)])
    if (atual !== pedido) return // resposta de um filtro anterior
    ;[kpis.value, ranking.value, picos.value] = [k, r, pi]
    erro.value = ''
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível carregar os indicadores.')
  }
}

async function carregarAgenda() {
  try {
    const lista = await reservasService.listar({ de: diasDepois(0), ate: diasDepois(14) })
    const agora = new Date()
    proximas.value = lista
      .filter((r) => r.status !== 'cancelada' && new Date(`${r.data}T${r.fim}`) > agora)
      .slice(0, 6)
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível carregar as reservas.')
  }
}

onMounted(() => Promise.all([carregarIndicadores(), carregarAgenda()]))
watch(periodo, carregarIndicadores)

const numero = (n) => n.toLocaleString('pt-BR')
const cartoes = computed(() => {
  const k = kpis.value
  if (!k) return []
  return [
    { rotulo: 'Reservas', valor: numero(k.total_reservas) },
    { rotulo: 'Horas reservadas', valor: numero(k.horas_reservadas) },
    { rotulo: 'Taxa de ocupação', valor: `${numero(k.taxa_ocupacao)}%` },
    { rotulo: 'Duração média', valor: `${k.media_minutos} min` },
    { rotulo: 'Cancelamentos', valor: numero(k.cancelamentos) },
    { rotulo: 'Aguardando aprovação', valor: numero(k.pendentes), alerta: k.pendentes > 0 },
  ]
})

const barraSala = (s) => ({ rotulo: s.sala, total: s.reservas, dica: `${s.sala}: ${s.reservas} reserva(s), ${numero(s.horas)} h` })
const maisUsadas = computed(() => ranking.value.slice(0, 5).map(barraSala))
const menosUsadas = computed(() => [...ranking.value].reverse().slice(0, 5).map(barraSala))
const dia = (iso) => iso.split('-').reverse().slice(0, 2).join('/')
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center justify-between gap-3 mb-6">
      <div>
        <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg">Dashboard</h1>
        <p class="text-sm text-muted">Visão geral das reservas e do uso das salas.</p>
      </div>
      <div v-if="gestor" class="w-56">
        <SelectField id="periodo" v-model="periodo" :options="PERIODOS" />
      </div>
    </div>
    <p v-if="erro" class="text-sm text-alert mb-4" role="alert" data-testid="erro-api">{{ erro }}</p>

    <template v-if="gestor">
      <div class="grid grid-cols-2 md:grid-cols-3 2xl:grid-cols-6 gap-4 mb-6">
        <div v-for="c in cartoes" :key="c.rotulo" data-testid="kpi" class="bg-hover border border-line rounded-xl p-5">
          <p class="text-xs uppercase tracking-wide text-muted">{{ c.rotulo }}</p>
          <p class="text-3xl font-extrabold mt-2" :class="c.alerta ? 'text-alert' : 'text-fg'">{{ c.valor }}</p>
        </div>
      </div>
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <GraficoBarras titulo="Salas mais utilizadas" :itens="maisUsadas" vazio="Sem reservas no período." />
        <GraficoBarras titulo="Salas menos utilizadas" :itens="menosUsadas" vazio="Sem reservas no período." />
        <GraficoBarras titulo="Horários de pico" :itens="picos.horas" />
        <GraficoBarras titulo="Dias mais movimentados" :itens="picos.dias" />
      </div>
    </template>

    <div class="bg-hover border border-line rounded-xl p-6">
      <h2 class="font-semibold text-fg mb-4">Próximas reservas</h2>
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
