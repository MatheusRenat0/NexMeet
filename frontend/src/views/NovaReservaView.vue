<script setup>
import { ref, reactive, onMounted, computed, watch } from 'vue'
import { useRouter, useRoute, RouterLink } from 'vue-router'
import DateField from '../components/DateField.vue'
import TimeField from '../components/TimeField.vue'
import SelectField from '../components/SelectField.vue'
import { reservasService, salasService, configuracoesService } from '../services'
import { validarReserva, HORARIO_COMERCIAL } from '../services/reservas'
import { mensagemDeErro } from '../services/api'
import { formatarData } from '../services/mockData'

const router = useRouter()
const route = useRoute()
const id = route.params?.id ? String(route.params.id) : null

const salas = ref([])
const horario = ref({ ...HORARIO_COMERCIAL })
const feriados = ref([])
const ocupacao = ref([])
const enviado = ref(false)
const salvando = ref(false)
const falhaCarga = ref('')
const erros = ref({})
const convidado = reactive({ nome: '', email: '' })
const erroConvidado = ref('')

const hoje = formatarData(new Date())
const form = reactive({
  titulo: '',
  salaId: '',
  data: typeof route.query.data === 'string' ? route.query.data : hoje,
  inicio: HORARIO_COMERCIAL.inicio,
  fim: '09:00',
  participantes: '',
  convidados: [],
  recorrencia: '',
  repetirAte: '',
})

const mudar = (hhmm, delta) => {
  const [h, m] = hhmm.split(':').map(Number)
  const t = h * 60 + m + delta
  return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`
}
// O início vai até 30 min antes do fim do expediente; o término começa 30 min após a abertura.
const inicioAte = computed(() => mudar(horario.value.fim, -30))
const fimDe = computed(() => mudar(horario.value.inicio, 30))

const REPETICOES = [
  { value: '', label: 'Não se repete' },
  { value: 'diaria', label: 'Diariamente' },
  { value: 'semanal', label: 'Semanalmente' },
  { value: 'mensal', label: 'Mensalmente' },
]

onMounted(async () => {
  try {
    ;[salas.value, horario.value, feriados.value] = await Promise.all([
      salasService.listar(),
      configuracoesService.horario(),
      configuracoesService.feriados(),
    ])
    if (!id) {
      if (form.inicio < horario.value.inicio) Object.assign(form, { inicio: horario.value.inicio, fim: mudar(horario.value.inicio, 60) })
      return
    }
    const r = await reservasService.obter(id)
    Object.assign(form, {
      titulo: r.motivo,
      salaId: r.sala_id,
      data: r.data,
      inicio: r.inicio,
      fim: r.fim,
      participantes: r.qtd_participantes,
      convidados: r.participantes.map(({ nome, email }) => ({ nome, email })),
    })
  } catch (e) {
    falhaCarga.value = mensagemDeErro(e, 'Não foi possível carregar os dados da reserva.')
  }
})

const reservaveis = computed(() => salas.value.filter((s) => s.status !== 'inativa'))
const opcoesSala = computed(() =>
  reservaveis.value.map((s) => ({
    value: s.id,
    label: s.nome,
    descricao: s.status === 'manutencao' ? 'Em manutenção' : `${s.localizacao} · até ${s.capacidade} pessoas${s.executiva ? ' · executiva' : ''}`,
    disabled: s.status === 'manutencao',
  })),
)
const salaSelecionada = computed(() => salas.value.find((s) => s.id === form.salaId))
const feriado = computed(() => feriados.value.find((f) => f.data === form.data))

watch(
  () => [form.salaId, form.data],
  async ([salaId, data]) => {
    ocupacao.value = []
    if (!salaId || !data) return
    const lista = await reservasService.disponibilidade(salaId, data).catch(() => [])
    // Ignora respostas atrasadas de uma seleção anterior.
    if (salaId === form.salaId && data === form.data) ocupacao.value = lista
  },
)

function validar() {
  const e = validarReserva(form, { salas: reservaveis.value, horario: horario.value })
  if (!e.data && feriado.value) e.data = `Feriado: ${feriado.value.descricao}.`
  if (form.recorrencia && (!form.repetirAte || form.repetirAte < form.data)) e.repetirAte = 'Informe até quando repetir.'
  erros.value = e
}

// Validação inline: depois da primeira tentativa de envio, revalida a cada alteração.
watch(form, () => enviado.value && validar(), { deep: true })

function adicionarConvidado() {
  const nome = convidado.nome.trim()
  const email = convidado.email.trim().toLowerCase()
  if (!nome || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    erroConvidado.value = 'Informe o nome e um e-mail válido.'
    return
  }
  if (form.convidados.some((c) => c.email === email)) {
    erroConvidado.value = 'Este e-mail já está na lista.'
    return
  }
  form.convidados.push({ nome, email })
  Object.assign(convidado, { nome: '', email: '' })
  erroConvidado.value = ''
}

async function enviar() {
  enviado.value = true
  validar()
  if (Object.keys(erros.value).length) return

  const corpo = {
    sala_id: form.salaId,
    motivo: form.titulo.trim(),
    data: form.data,
    inicio: form.inicio,
    fim: form.fim,
    qtd_participantes: Number(form.participantes),
    participantes: form.convidados.map((c) => ({ ...c })),
  }
  salvando.value = true
  try {
    if (id) await reservasService.editar(id, corpo)
    else await reservasService.criar({ ...corpo, recorrencia: form.recorrencia || null, repetir_ate: form.recorrencia ? form.repetirAte : null })
    router.push({ path: '/calendario', query: { data: form.data } })
  } catch (e) {
    erros.value = { geral: mensagemDeErro(e, 'Não foi possível salvar a reserva.') }
  } finally {
    salvando.value = false
  }
}

const cartao = 'bg-hover border border-line rounded-xl p-5 sm:p-6'
const subtitulo = 'text-sm font-semibold text-fg mb-4'
const campo = 'w-full rounded-lg border bg-body px-4 py-2.5 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-secondary/30'
const borda = (k) => (erros.value[k] ? 'border-alert' : 'border-line focus:border-secondary')
const rotulo = 'block text-xs font-medium text-muted mb-1.5 uppercase tracking-wide'
</script>

<template>
  <section>
    <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg mb-1">{{ id ? 'Editar reserva' : 'Nova reserva' }}</h1>
    <p class="text-sm text-muted mb-8">Reserve uma sala para a sua reunião.</p>

    <p v-if="falhaCarga" class="text-sm text-alert" role="alert" data-testid="falha-carga">{{ falhaCarga }}</p>

    <form v-else novalidate @submit.prevent="enviar">
      <p v-if="erros.geral" class="text-sm text-alert mb-4" role="alert" data-testid="erro-geral">{{ erros.geral }}</p>

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        <div class="xl:col-span-8 space-y-6">
          <div :class="cartao">
            <h2 :class="subtitulo">Reunião</h2>
            <div class="grid grid-cols-1 md:grid-cols-12 gap-x-5 gap-y-5">
              <div class="md:col-span-7">
                <label for="titulo" :class="rotulo">Motivo da reunião</label>
                <input id="titulo" v-model="form.titulo" type="text" maxlength="255" :class="[campo, borda('titulo')]" placeholder="Ex.: Planejamento semanal" />
                <p v-if="erros.titulo" data-testid="erro-titulo" class="text-xs text-alert mt-1">{{ erros.titulo }}</p>
              </div>
              <div class="md:col-span-5">
                <label for="sala" :class="rotulo">Sala</label>
                <SelectField id="sala" v-model="form.salaId" :options="opcoesSala" placeholder="Selecione uma sala" :invalid="!!erros.salaId" />
                <p v-if="erros.salaId" data-testid="erro-salaId" class="text-xs text-alert mt-1">{{ erros.salaId }}</p>
                <p v-else-if="salaSelecionada?.executiva" class="text-xs text-muted mt-1">Sala executiva: a reserva ficará pendente até a aprovação de um Coordenador.</p>
              </div>
              <div class="md:col-span-4">
                <label for="data" :class="rotulo">Data</label>
                <DateField id="data" v-model="form.data" :min="hoje" :invalid="!!erros.data" />
                <p v-if="erros.data" data-testid="erro-data" class="text-xs text-alert mt-1">{{ erros.data }}</p>
              </div>
              <div class="md:col-span-4">
                <label for="inicio" :class="rotulo">Início</label>
                <TimeField id="inicio" v-model="form.inicio" :de="horario.inicio" :ate="inicioAte" :invalid="!!erros.inicio" />
                <p v-if="erros.inicio" data-testid="erro-inicio" class="text-xs text-alert mt-1">{{ erros.inicio }}</p>
              </div>
              <div class="md:col-span-4">
                <label for="fim" :class="rotulo">Término</label>
                <TimeField id="fim" v-model="form.fim" :de="fimDe" :ate="horario.fim" :invalid="!!erros.fim" />
                <p v-if="erros.fim" data-testid="erro-fim" class="text-xs text-alert mt-1">{{ erros.fim }}</p>
              </div>
              <template v-if="!id">
                <div class="md:col-span-6">
                  <label for="recorrencia" :class="rotulo">Repetição</label>
                  <SelectField id="recorrencia" v-model="form.recorrencia" :options="REPETICOES" placeholder="Não se repete" />
                </div>
                <div v-if="form.recorrencia" class="md:col-span-6">
                  <label for="repetirAte" :class="rotulo">Repetir até</label>
                  <DateField id="repetirAte" v-model="form.repetirAte" :min="form.data" :invalid="!!erros.repetirAte" />
                  <p v-if="erros.repetirAte" data-testid="erro-repetirAte" class="text-xs text-alert mt-1">{{ erros.repetirAte }}</p>
                </div>
              </template>
            </div>
          </div>

          <div :class="cartao">
            <h2 :class="subtitulo">Participantes</h2>
            <div class="grid grid-cols-1 md:grid-cols-12 gap-x-5 gap-y-4">
              <div class="md:col-span-3">
                <label for="participantes" :class="rotulo">Quantidade</label>
                <input id="participantes" v-model="form.participantes" type="number" min="1" :class="[campo, borda('participantes')]" placeholder="Pessoas" />
                <p v-if="erros.participantes" data-testid="erro-participantes" class="text-xs text-alert mt-1">{{ erros.participantes }}</p>
              </div>
              <div class="md:col-span-3">
                <label for="convidado-nome" :class="rotulo">Nome do convidado</label>
                <input id="convidado-nome" v-model="convidado.nome" type="text" :class="[campo, 'border-line']" placeholder="Opcional" @keydown.enter.prevent="adicionarConvidado" />
              </div>
              <div class="md:col-span-4">
                <label for="convidado-email" :class="rotulo">E-mail</label>
                <input id="convidado-email" v-model="convidado.email" type="email" :class="[campo, 'border-line']" placeholder="pessoa@empresa.com" @keydown.enter.prevent="adicionarConvidado" />
              </div>
              <div class="md:col-span-2 flex items-end">
                <button type="button" class="w-full text-sm font-medium px-4 py-2.5 rounded-lg border border-line text-muted hover:text-fg hover:bg-panel" data-testid="adicionar-convidado" @click="adicionarConvidado">Adicionar</button>
              </div>
            </div>
            <p v-if="erroConvidado" class="text-xs text-alert mt-2" role="alert">{{ erroConvidado }}</p>
            <ul v-if="form.convidados.length" class="flex flex-wrap gap-2 mt-4">
              <li v-for="(c, i) in form.convidados" :key="c.email" data-testid="convidado" class="flex items-center gap-2 text-xs bg-panel border border-line rounded-full pl-3 pr-1 py-1 text-fg">
                {{ c.nome }} · {{ c.email }}
                <button type="button" class="px-2 text-muted hover:text-alert" :aria-label="`Remover ${c.nome}`" @click="form.convidados.splice(i, 1)">✕</button>
              </li>
            </ul>
          </div>
        </div>

        <aside class="xl:col-span-4 space-y-4 xl:sticky xl:top-0">
          <div :class="cartao" data-testid="resumo-sala">
            <h2 :class="subtitulo">Sala escolhida</h2>
            <p v-if="!salaSelecionada" class="text-sm text-muted">Selecione uma sala para ver os detalhes.</p>
            <template v-else>
              <img v-if="salaSelecionada.fotos.length" :src="salaSelecionada.fotos[0].src" alt="" class="w-full h-36 object-cover rounded-lg mb-3" />
              <p class="font-semibold text-fg">{{ salaSelecionada.nome }}</p>
              <p class="text-sm text-muted">{{ salaSelecionada.localizacao }} · até {{ salaSelecionada.capacidade }} pessoas</p>
              <ul class="flex flex-wrap gap-1.5 mt-3">
                <li v-for="r in salaSelecionada.recursos" :key="r.id" class="text-xs text-muted bg-panel border border-line rounded-md px-2 py-1">{{ r.nome }}</li>
              </ul>
            </template>
          </div>
          <div :class="cartao">
            <h2 :class="subtitulo">Ocupação no dia</h2>
            <p class="text-xs text-muted mb-3">Horário comercial: {{ horario.inicio }} às {{ horario.fim }}</p>
            <p v-if="!salaSelecionada" class="text-sm text-muted">—</p>
            <p v-else-if="!ocupacao.length" class="text-sm text-muted">Nenhum horário ocupado.</p>
            <ul v-else class="space-y-2">
              <li v-for="o in ocupacao" :key="o.inicio" data-testid="ocupado" class="text-sm text-fg bg-panel border border-line rounded-lg px-3 py-2">
                {{ o.inicio }} – {{ o.fim }}<span v-if="o.status === 'pendente'" class="text-xs text-alert"> · pendente</span>
              </li>
            </ul>
          </div>
        </aside>
      </div>

      <div class="flex items-center justify-end gap-3 pt-5 mt-6 border-t border-line">
        <RouterLink to="/calendario" class="text-sm font-medium text-muted hover:text-fg px-4 py-2.5">Cancelar</RouterLink>
        <button type="submit" :disabled="salvando" class="bg-primary hover:bg-primary/90 disabled:opacity-70 text-white text-sm font-semibold rounded-lg px-5 py-2.5">
          {{ salvando ? 'Salvando...' : id ? 'Salvar alterações' : 'Reservar sala' }}
        </button>
      </div>
    </form>
  </section>
</template>
