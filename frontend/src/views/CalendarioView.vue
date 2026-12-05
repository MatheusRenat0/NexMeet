<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import FullCalendar from '@fullcalendar/vue3'
import dayGridPlugin from '@fullcalendar/daygrid'
import timeGridPlugin from '@fullcalendar/timegrid'
import interactionPlugin from '@fullcalendar/interaction'
import ptBr from '@fullcalendar/core/locales/pt-br'
import SelectField from '../components/SelectField.vue'
import { reservasService, salasService, configuracoesService } from '../services'
import { mensagemDeErro } from '../services/api'
import { formatarData } from '../services/mockData'
import { HORARIO_COMERCIAL } from '../services/reservas'
import { corDaSala, paraEvento, novoPeriodo } from '../services/calendario'
import { perfilPermitido, PODE_RESERVAR } from '../services/permissoes'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const route = useRoute()
const podeReservar = computed(() => perfilPermitido(auth.perfil, PODE_RESERVAR))

const inicial = typeof route?.query?.data === 'string' ? route.query.data : formatarData(new Date())
const selecionado = ref(inicial)
const reservas = ref([])
const salas = ref([])
const feriados = ref([])
const horario = reactive({ ...HORARIO_COMERCIAL })
const salaId = ref('')
const setor = ref('')
const setores = ref([])
const erro = ref('')
const alvo = ref(null) // { reserva, acao, periodo?, desfazer? }
const aplicarSerie = ref(false)
const calendario = ref(null)
let intervalo = null
let pedido = 0

async function carregar() {
  if (!intervalo) return
  const atual = ++pedido
  try {
    const lista = await reservasService.listar({ ...intervalo, ...(salaId.value && { sala_id: salaId.value }), ...(setor.value && { setor: setor.value }) })
    // Ignora a resposta se o período ou o filtro já mudaram.
    if (atual === pedido) reservas.value = lista.filter((r) => r.status !== 'cancelada')
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível carregar as reservas.')
  }
}

onMounted(async () => {
  try {
    const [lista, h, f] = await Promise.all([salasService.listar(), configuracoesService.horario(), configuracoesService.feriados()])
    salas.value = lista
    Object.assign(horario, h)
    feriados.value = f
    setores.value = await reservasService.setores().catch(() => [])
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível carregar as salas.')
  }
})

const opcoesSala = computed(() => [{ value: '', label: 'Todas as salas' }, ...salas.value.map((s) => ({ value: s.id, label: s.nome }))])
const opcoesSetor = computed(() => [{ value: '', label: 'Todos os setores' }, ...setores.value.map((s) => ({ value: s, label: s }))])
const cores = computed(() => Object.fromEntries(salas.value.map((s, i) => [s.id, corDaSala(i)])))
const legenda = computed(() => salas.value.filter((s) => !salaId.value || s.id === salaId.value))

const eventos = computed(() => [
  ...reservas.value.map((r) => paraEvento(r, cores.value[r.sala_id])),
  ...feriados.value.map((f) => ({ id: `feriado-${f.id}`, title: f.descricao, start: f.data, allDay: true, display: 'background', classNames: ['nm-feriado'] })),
])

const opcoes = computed(() => ({
  plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin],
  locale: ptBr,
  // No celular a visão padrão é a do dia.
  initialView: window.innerWidth < 768 ? 'timeGridDay' : 'dayGridMonth',
  initialDate: inicial,
  headerToolbar: { left: 'prev,next today', center: 'title', right: 'dayGridMonth,timeGridWeek,timeGridDay' },
  height: 'auto',
  nowIndicator: true,
  dayMaxEvents: 3,
  allDaySlot: false,
  slotMinTime: `${horario.inicio}:00`,
  slotMaxTime: `${horario.fim}:00`,
  slotDuration: '00:30:00',
  businessHours: { daysOfWeek: [0, 1, 2, 3, 4, 5, 6], startTime: horario.inicio, endTime: horario.fim },
  eventTimeFormat: { hour: '2-digit', minute: '2-digit' },
  events: eventos.value,
  datesSet: aoMudarPeriodo,
  dateClick: (i) => (selecionado.value = i.dateStr.slice(0, 10)),
  eventClick: (i) => (selecionado.value = formatarData(i.event.start)),
  eventDrop: aoArrastar,
  eventResize: aoArrastar,
}))

function aoMudarPeriodo({ start, end, view }) {
  const ultimo = new Date(end)
  ultimo.setDate(ultimo.getDate() - 1)
  intervalo = { de: formatarData(start), ate: formatarData(ultimo) }
  if (view?.type === 'timeGridDay') selecionado.value = intervalo.de
  erro.value = ''
  carregar()
}

function filtrarSetor(valor) {
  setor.value = valor
  reservas.value = []
  carregar()
}

function filtrar(valor) {
  salaId.value = valor
  reservas.value = []
  carregar()
}

/** Arrastar ou redimensionar: só grava depois de confirmar. */
function aoArrastar({ event, revert }) {
  const reserva = reservas.value.find((r) => r.id === event.id)
  const periodo = reserva && novoPeriodo(event)
  if (!periodo) return revert()
  alvo.value = { reserva, acao: 'mover', periodo, desfazer: revert }
}

const ACOES = {
  mover: { titulo: 'Reagendar reserva?', botao: 'Reagendar' },
  cancelar: { titulo: 'Cancelar reserva?', botao: 'Cancelar reserva' },
  aprovar: { titulo: 'Aprovar reserva?', botao: 'Aprovar' },
  reprovar: { titulo: 'Recusar reserva?', botao: 'Recusar' },
}

function pedir(reserva, acao) {
  aplicarSerie.value = false
  alvo.value = { reserva, acao }
}

function fechar() {
  alvo.value?.desfazer?.()
  alvo.value = null
}

async function confirmar() {
  const { reserva, acao, periodo, desfazer } = alvo.value
  alvo.value = null
  erro.value = ''
  try {
    if (acao === 'mover') {
      await reservasService.editar(reserva.id, {
        sala_id: reserva.sala_id,
        motivo: reserva.motivo,
        qtd_participantes: reserva.qtd_participantes,
        participantes: reserva.participantes.map(({ nome, email }) => ({ nome, email })),
        ...periodo,
      })
      selecionado.value = periodo.data
    } else {
      await reservasService[acao](reserva.id, aplicarSerie.value)
    }
  } catch (e) {
    desfazer?.()
    erro.value = mensagemDeErro(e, 'Não foi possível concluir a ação.')
  }
  await carregar()
}

const doDia = computed(() => reservas.value.filter((r) => r.data === selecionado.value).sort((a, b) => a.inicio.localeCompare(b.inicio)))
const feriadoDoDia = computed(() => feriados.value.find((f) => f.data === selecionado.value))
const tituloDia = computed(() => {
  const [a, m, d] = selecionado.value.split('-').map(Number)
  return new Date(a, m - 1, d).toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' })
})
const diaMesAno = (iso) => iso.split('-').reverse().join('/')
const botao = 'text-xs font-medium px-3 py-1.5 rounded-lg border border-line text-muted hover:text-fg hover:bg-hover'
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center justify-between gap-3 mb-5">
      <div>
        <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg">Calendário</h1>
        <p class="text-sm text-muted">Arraste uma reserva sua para reagendar.</p>
      </div>
      <div class="flex flex-wrap items-center gap-3">
        <div class="w-56">
          <SelectField id="filtro-sala" :model-value="salaId" :options="opcoesSala" placeholder="Todas as salas" @update:model-value="filtrar" />
        </div>
        <div class="w-56">
          <SelectField id="filtro-setor" :model-value="setor" :options="opcoesSetor" placeholder="Todos os setores" @update:model-value="filtrarSetor" />
        </div>
        <RouterLink v-if="podeReservar" :to="{ path: '/reservas/nova', query: { data: selecionado } }" data-testid="nova-reserva" class="bg-primary hover:bg-primary/90 text-white text-sm font-semibold rounded-lg px-4 py-2">
          Nova reserva
        </RouterLink>
      </div>
    </div>
    <p v-if="erro" class="text-sm text-alert mb-4" role="alert" data-testid="erro-api">{{ erro }}</p>

    <div class="grid grid-cols-1 2xl:grid-cols-4 gap-6 items-start">
      <div class="2xl:col-span-3 bg-hover border border-line rounded-xl p-4 nm-calendario">
        <FullCalendar ref="calendario" :options="opcoes" />
        <ul class="flex flex-wrap gap-x-4 gap-y-1 mt-4" aria-label="Legenda das salas">
          <li v-for="s in legenda" :key="s.id" class="flex items-center gap-1.5 text-xs text-muted">
            <span class="w-2.5 h-2.5 rounded-sm" :style="{ background: cores[s.id] }" aria-hidden="true"></span>{{ s.nome }}
          </li>
          <li class="flex items-center gap-1.5 text-xs text-muted"><span class="w-2.5 h-2.5 rounded-sm border border-dashed border-fg" aria-hidden="true"></span>Pendente</li>
        </ul>
      </div>

      <div class="bg-hover border border-line rounded-xl p-5">
        <h2 class="font-semibold text-fg first-letter:uppercase mb-1" data-testid="dia-titulo">{{ tituloDia }}</h2>
        <p v-if="feriadoDoDia" class="text-xs text-alert mb-3" data-testid="feriado-dia">Feriado: {{ feriadoDoDia.descricao }}</p>
        <div v-if="!doDia.length" data-testid="dia-vazio" class="text-center py-8">
          <p class="font-medium text-fg">Nenhuma reserva neste dia</p>
          <p class="text-sm text-muted mt-1">Escolha outro dia no calendário.</p>
        </div>
        <ul v-else class="space-y-3 mt-3 max-h-[40rem] overflow-y-auto">
          <li v-for="r in doDia" :key="r.id" data-testid="reserva-dia" class="bg-panel border border-line rounded-lg p-3 border-l-4" :style="{ borderLeftColor: cores[r.sala_id] }">
            <div class="flex items-start justify-between gap-2">
              <p class="text-sm font-medium text-fg">{{ r.motivo }}</p>
              <span class="text-[11px] font-medium rounded-full px-2 py-0.5 whitespace-nowrap" :class="r.status === 'pendente' ? 'bg-alert/15 text-alert' : 'bg-accent-soft text-accent'">
                {{ r.status === 'pendente' ? 'Pendente' : 'Confirmada' }}
              </span>
            </div>
            <p class="text-xs text-muted mt-1">{{ r.inicio }} – {{ r.fim }} · {{ r.sala_nome }}<template v-if="r.em_serie"> · recorrente</template></p>
            <p class="text-xs text-muted">{{ r.responsavel }} · {{ r.qtd_participantes }} pessoa(s)</p>
            <div v-if="r.pode_aprovar || r.pode_alterar" class="flex flex-wrap gap-2 mt-3">
              <template v-if="r.pode_aprovar">
                <button type="button" :class="botao" data-testid="aprovar" @click="pedir(r, 'aprovar')">Aprovar</button>
                <button type="button" :class="botao" data-testid="reprovar" @click="pedir(r, 'reprovar')">Recusar</button>
              </template>
              <template v-if="r.pode_alterar">
                <RouterLink :to="`/reservas/${r.id}/editar`" :class="botao" data-testid="editar">Editar</RouterLink>
                <button type="button" :class="botao" data-testid="cancelar-reserva" @click="pedir(r, 'cancelar')">Cancelar</button>
              </template>
            </div>
          </li>
        </ul>
      </div>
    </div>

    <div v-if="alvo" class="fixed inset-0 z-[2000] flex items-center justify-center p-4 bg-black/60" data-testid="modal" @click.self="fechar">
      <div class="w-full max-w-sm bg-panel border border-line rounded-2xl p-6" role="dialog" aria-modal="true" aria-labelledby="modal-titulo">
        <h2 id="modal-titulo" class="font-semibold text-fg text-lg">{{ ACOES[alvo.acao].titulo }}</h2>
        <p class="text-sm text-muted mt-2">{{ alvo.reserva.motivo }} · {{ alvo.reserva.inicio }} – {{ alvo.reserva.fim }}</p>
        <template v-if="alvo.acao === 'mover'">
          <p class="text-sm text-fg mt-2">Novo horário: {{ diaMesAno(alvo.periodo.data) }}, {{ alvo.periodo.inicio }} – {{ alvo.periodo.fim }}</p>
          <p v-if="alvo.reserva.em_serie" class="text-xs text-muted mt-2">Só esta ocorrência será alterada.</p>
          <p class="text-xs text-muted mt-2">Em sala executiva, a reserva volta a aguardar aprovação.</p>
        </template>
        <label v-else-if="alvo.reserva.em_serie" class="flex items-center gap-2 text-sm text-fg mt-4">
          <input v-model="aplicarSerie" type="checkbox" data-testid="serie" class="accent-secondary" /> Aplicar a toda a série
        </label>
        <div class="flex justify-end gap-3 mt-6">
          <button type="button" class="text-sm font-medium text-muted hover:text-fg px-4 py-2" data-testid="voltar" @click="fechar">Voltar</button>
          <button type="button" class="text-sm font-semibold text-white rounded-lg px-4 py-2" :class="['aprovar', 'mover'].includes(alvo.acao) ? 'bg-primary' : 'bg-alert'" data-testid="confirmar" @click="confirmar">{{ ACOES[alvo.acao].botao }}</button>
        </div>
      </div>
    </div>
  </section>
</template>
