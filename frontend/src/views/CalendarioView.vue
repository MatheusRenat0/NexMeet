<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { reservasService } from '../services'
import { mensagemDeErro } from '../services/api'
import { perfilPermitido, PODE_RESERVAR } from '../services/permissoes'
import { useAuthStore } from '../stores/auth'
import { formatarData } from '../services/mockData'

const auth = useAuthStore()
const route = useRoute()
const podeReservar = computed(() => perfilPermitido(auth.perfil, PODE_RESERVAR))

const hoje = new Date()
const inicial = typeof route?.query?.data === 'string' ? route.query.data : formatarData(hoje)
const [anoInicial, mesInicial] = inicial.split('-').map(Number)
const mes = ref(new Date(anoInicial, mesInicial - 1, 1))
const selecionado = ref(inicial)
const reservas = ref([])
const erro = ref('')
const alvo = ref(null) // { reserva, acao }
const aplicarSerie = ref(false)

async function carregar() {
  const pedido = mes.value
  const ano = pedido.getFullYear()
  const m = pedido.getMonth()
  try {
    const lista = await reservasService.listar({
      de: formatarData(new Date(ano, m, 1)),
      ate: formatarData(new Date(ano, m + 1, 0)),
    })
    // Ignora a resposta se o mês já mudou.
    if (pedido === mes.value) reservas.value = lista.filter((r) => r.status !== 'cancelada')
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível carregar as reservas.')
  }
}
onMounted(carregar)
watch(mes, () => {
  reservas.value = []
  erro.value = ''
  carregar()
})

const ACOES = {
  cancelar: { titulo: 'Cancelar reserva?', botao: 'Cancelar reserva', chamar: reservasService.cancelar },
  aprovar: { titulo: 'Aprovar reserva?', botao: 'Aprovar', chamar: reservasService.aprovar },
  reprovar: { titulo: 'Recusar reserva?', botao: 'Recusar', chamar: reservasService.reprovar },
}

function pedir(reserva, acao) {
  aplicarSerie.value = false
  alvo.value = { reserva, acao }
}

async function confirmar() {
  const { reserva, acao } = alvo.value
  alvo.value = null
  erro.value = ''
  try {
    await ACOES[acao].chamar(reserva.id, aplicarSerie.value)
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível concluir a ação.')
  }
  await carregar()
}

const DIAS_SEMANA = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb']

const titulo = computed(() => {
  const t = mes.value.toLocaleDateString('pt-BR', { month: 'long', year: 'numeric' })
  return t.charAt(0).toUpperCase() + t.slice(1)
})

const dias = computed(() => {
  const ano = mes.value.getFullYear()
  const m = mes.value.getMonth()
  const vazios = new Date(ano, m, 1).getDay()
  const total = new Date(ano, m + 1, 0).getDate()
  const lista = Array.from({ length: vazios }, () => null)
  for (let d = 1; d <= total; d++) {
    const data = formatarData(new Date(ano, m, d))
    const doDiaAtual = reservas.value.filter((r) => r.data === data)
    lista.push({ dia: d, data, qtd: doDiaAtual.length, pendente: doDiaAtual.some((r) => r.status === 'pendente') })
  }
  return lista
})

const doDia = computed(() =>
  reservas.value.filter((r) => r.data === selecionado.value).sort((a, b) => a.inicio.localeCompare(b.inicio)),
)

const tituloDia = computed(() => {
  const [a, m, d] = selecionado.value.split('-').map(Number)
  return new Date(a, m - 1, d).toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' })
})

const botao = 'text-xs font-medium px-3 py-1.5 rounded-lg border border-line text-muted hover:text-fg hover:bg-hover'

function mudarMes(delta) {
  mes.value = new Date(mes.value.getFullYear(), mes.value.getMonth() + delta, 1)
}
function irParaHoje() {
  mes.value = new Date(hoje.getFullYear(), hoje.getMonth(), 1)
  selecionado.value = formatarData(hoje)
}
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center justify-between gap-3 mb-1">
      <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg">Calendário</h1>
      <RouterLink
        v-if="podeReservar"
        :to="{ path: '/reservas/nova', query: { data: selecionado } }"
        data-testid="nova-reserva"
        class="bg-primary hover:bg-primary/90 text-white text-sm font-semibold rounded-lg px-4 py-2 transition-all"
      >
        Nova reserva
      </RouterLink>
    </div>
    <p class="text-sm text-muted mb-2">Reservas de salas por dia.</p>
    <p v-if="erro" class="text-sm text-alert mb-4" role="alert" data-testid="erro-api">{{ erro }}</p>

    <div class="grid grid-cols-1 xl:grid-cols-3 gap-6">
      <div class="xl:col-span-2 bg-hover border border-line rounded-xl p-5">
        <div class="flex items-center justify-between mb-4">
          <h2 class="font-semibold text-fg" data-testid="mes-titulo">{{ titulo }}</h2>
          <div class="flex items-center gap-1">
            <button class="nav-icon-btn" aria-label="Mês anterior" @click="mudarMes(-1)">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
            </button>
            <button class="text-xs font-medium text-accent px-2 py-1 rounded hover:opacity-80" @click="irParaHoje">Hoje</button>
            <button class="nav-icon-btn" aria-label="Próximo mês" @click="mudarMes(1)">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
            </button>
          </div>
        </div>

        <div class="grid grid-cols-7 gap-1 text-center text-xs text-muted mb-1">
          <span v-for="d in DIAS_SEMANA" :key="d">{{ d }}</span>
        </div>
        <div class="grid grid-cols-7 gap-1">
          <template v-for="(d, i) in dias" :key="i">
            <span v-if="!d"></span>
            <button
              v-else
              data-testid="dia"
              class="aspect-square rounded-lg border text-sm flex flex-col items-center justify-center gap-1 transition-colors"
              :class="[
                d.data === selecionado ? 'border-accent bg-accent-soft text-fg font-semibold' : 'border-transparent hover:bg-panel text-fg',
                d.data === formatarData(hoje) ? 'ring-1 ring-accent' : '',
              ]"
              :aria-label="`Dia ${d.dia}, ${d.qtd} reservas`"
              @click="selecionado = d.data"
            >
              {{ d.dia }}
              <span v-if="d.qtd" class="w-1.5 h-1.5 rounded-full" :class="d.pendente ? 'bg-alert' : 'bg-accent'"></span>
              <span v-else class="w-1.5 h-1.5"></span>
            </button>
          </template>
        </div>
      </div>

      <div class="bg-hover border border-line rounded-xl p-5">
        <h2 class="font-semibold text-fg capitalize mb-4" data-testid="dia-titulo">{{ tituloDia }}</h2>
        <div v-if="!doDia.length" data-testid="dia-vazio" class="text-center py-8">
          <p class="font-medium text-fg">Nenhuma reserva neste dia</p>
          <p class="text-sm text-muted mt-1">Escolha outro dia no calendário.</p>
        </div>
        <ul v-else class="space-y-3">
          <li v-for="r in doDia" :key="r.id" data-testid="reserva-dia" class="bg-panel border border-line rounded-lg p-3">
            <div class="flex items-start justify-between gap-2">
              <p class="text-sm font-medium text-fg">{{ r.motivo }}</p>
              <span
                class="text-[11px] font-medium rounded-full px-2 py-0.5 whitespace-nowrap"
                :class="r.status === 'pendente' ? 'bg-alert/15 text-alert' : 'bg-accent-soft text-accent'"
              >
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

    <div v-if="alvo" class="fixed inset-0 z-[2000] flex items-center justify-center p-4 bg-black/60" data-testid="modal" @click.self="alvo = null">
      <div class="w-full max-w-sm bg-panel border border-line rounded-2xl p-6" role="dialog" aria-modal="true" aria-labelledby="modal-titulo">
        <h2 id="modal-titulo" class="font-semibold text-fg text-lg">{{ ACOES[alvo.acao].titulo }}</h2>
        <p class="text-sm text-muted mt-2">{{ alvo.reserva.motivo }} · {{ alvo.reserva.inicio }} – {{ alvo.reserva.fim }}</p>
        <label v-if="alvo.reserva.em_serie" class="flex items-center gap-2 text-sm text-fg mt-4">
          <input v-model="aplicarSerie" type="checkbox" data-testid="serie" class="accent-secondary" /> Aplicar a toda a série
        </label>
        <div class="flex justify-end gap-3 mt-6">
          <button type="button" class="text-sm font-medium text-muted hover:text-fg px-4 py-2" @click="alvo = null">Voltar</button>
          <button type="button" class="text-sm font-semibold text-white rounded-lg px-4 py-2" :class="alvo.acao === 'aprovar' ? 'bg-primary' : 'bg-alert'" data-testid="confirmar" @click="confirmar">{{ ACOES[alvo.acao].botao }}</button>
        </div>
      </div>
    </div>
  </section>
</template>
