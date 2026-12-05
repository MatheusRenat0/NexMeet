<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter, RouterLink } from 'vue-router'
import DateField from '../components/DateField.vue'
import { salasService } from '../services'
import { validarSala } from '../services/salasApi'
import { mensagemDeErro } from '../services/api'
import { formatarData } from '../services/mockData'

const MAX_FOTOS = 10
const MAX_BYTES = 5 * 1024 * 1024
const TIPOS = ['image/jpeg', 'image/png', 'image/webp']

// Traços dos ícones dos recursos cadastrados no sistema.
const ICONES = {
  'Ar-condicionado': ['M12 2v20', 'M4 7l16 10', 'M20 7L4 17'],
  HDMI: ['M3 8h18v5l-3 3H6l-3-3z', 'M7 11h10'],
  Microfone: ['M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0z', 'M5 11a7 7 0 0 0 14 0', 'M12 18v4'],
  Projetor: ['M3 8h18v9H3z', 'M13 12.5a3 3 0 1 0 6 0a3 3 0 1 0-6 0', 'M6 11h3', 'M6 17v2', 'M18 17v2'],
  Quadro: ['M3 4h18v12H3z', 'M7 20l3-4', 'M17 20l-3-4'],
  TV: ['M2 5h20v12H2z', 'M8 21h8', 'M12 17v4'],
  Webcam: ['M5 10a7 7 0 1 0 14 0a7 7 0 1 0-14 0', 'M9.5 10a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0-5 0', 'M8 21h8'],
}
const ICONE_PADRAO = ['M5 12h14', 'M12 5v14']

const route = useRoute()
const router = useRouter()
const id = route.params.id ? String(route.params.id) : null

const sala = ref(null)
const recursos = ref([])
const form = reactive({ nome: '', capacidade: '', localizacao: '', escritorio: '', executiva: false, recurso_ids: [] })
const erros = ref({})
const enviado = ref(false)
const ocupado = ref(false)
const falhaCarga = ref('')
const aviso = ref(route.query?.fotos === 'falhou' ? 'A sala foi cadastrada, mas alguma foto não foi enviada. Tente novamente abaixo.' : '')
const confirmando = ref(null) // 'excluir' | 'inativar'
const pendentes = ref([]) // fotos escolhidas no cadastro, enviadas depois de criar a sala
const erroFoto = ref('')
const arrastando = ref(false)
const manutencoes = ref([])
const periodo = reactive({ inicio: '', fim: '', motivo: '' })
const hoje = formatarData(new Date())
const porExtenso = (iso) => iso.split('-').reverse().join('/')

function agendar() {
  if (!periodo.inicio || !periodo.fim || periodo.fim < periodo.inicio) {
    erros.value = { geral: 'Informe o início e o fim do período de manutenção.' }
    return
  }
  executar(async () => {
    const nova = await salasService.agendarManutencao(id, { ...periodo })
    manutencoes.value = await salasService.manutencoes(id)
    Object.assign(periodo, { inicio: '', fim: '', motivo: '' })
    if (nova.reservas_afetadas) aviso.value = `${nova.reservas_afetadas} reserva(s) no período precisam ser remanejadas.`
  })
}

const desagendar = (manutencaoId) =>
  executar(async () => {
    await salasService.removerManutencao(id, manutencaoId)
    manutencoes.value = manutencoes.value.filter((m) => m.id !== manutencaoId)
  })

const pronto = computed(() => !falhaCarga.value && (!id || sala.value))
const nomesSelecionados = computed(() => recursos.value.filter((r) => form.recurso_ids.includes(r.id)).map((r) => r.nome))
const capa = computed(() => sala.value?.fotos[0]?.src || pendentes.value[0]?.previa || '')
const totalFotos = computed(() => (id ? sala.value?.fotos.length ?? 0 : pendentes.value.length))
const status = computed(() => ({
  disponivel: { texto: 'Disponível', cor: 'bg-accent-soft text-accent' },
  manutencao: { texto: 'Em manutenção', cor: 'bg-alert/15 text-alert' },
  inativa: { texto: 'Inativa', cor: 'bg-line text-fg' },
})[sala.value?.status || 'disponivel'])
const obrigatorios = computed(() => {
  const faltam = validarSala(form)
  return [
    { rotulo: 'Nome da sala', ok: !faltam.nome },
    { rotulo: 'Capacidade', ok: !faltam.capacidade },
    { rotulo: 'Localização', ok: !faltam.localizacao },
  ]
})

onMounted(async () => {
  try {
    recursos.value = await salasService.recursos()
    if (!id) return
    sala.value = await salasService.obter(id)
    manutencoes.value = await salasService.manutencoes(id).catch(() => [])
    const { nome, capacidade, localizacao, escritorio, executiva } = sala.value
    Object.assign(form, { nome, capacidade, localizacao, escritorio, executiva, recurso_ids: sala.value.recursos.map((r) => r.id) })
  } catch (e) {
    falhaCarga.value = mensagemDeErro(e, 'Não foi possível carregar a sala.')
  }
})

const liberarPrevia = (foto) => foto.previa && URL.revokeObjectURL?.(foto.previa)
onBeforeUnmount(() => pendentes.value.forEach(liberarPrevia))

watch(form, () => enviado.value && (erros.value = validarSala(form)))

/** Executa uma ação na API mostrando o motivo se ela for recusada. */
async function executar(acao) {
  ocupado.value = true
  erros.value = {}
  aviso.value = ''
  confirmando.value = null
  try {
    await acao()
  } catch (e) {
    erros.value = { geral: mensagemDeErro(e, 'Não foi possível concluir a ação.') }
  } finally {
    ocupado.value = false
  }
}

function salvar() {
  enviado.value = true
  const encontrados = validarSala(form)
  if (Object.keys(encontrados).length) {
    erros.value = encontrados
    return
  }
  executar(async () => {
    const dados = { ...form, capacidade: Number(form.capacidade), recurso_ids: [...form.recurso_ids] }
    if (id) {
      await salasService.editar(id, dados)
      router.push('/salas')
      return
    }
    const criada = await salasService.criar(dados)
    let falhou = false
    for (const foto of pendentes.value) {
      await salasService.adicionarFoto(criada.id, foto.arquivo).catch(() => (falhou = true))
    }
    if (falhou) router.push({ path: `/salas/${criada.id}/editar`, query: { fotos: 'falhou' } })
    else router.push(`/salas/${criada.id}/editar`)
  })
}

function receberFotos(lista) {
  erroFoto.value = ''
  const validas = []
  for (const arquivo of Array.from(lista || [])) {
    if (!TIPOS.includes(arquivo.type)) erroFoto.value = 'Envie imagens JPG, PNG ou WebP.'
    else if (arquivo.size > MAX_BYTES) erroFoto.value = 'Cada foto deve ter no máximo 5 MB.'
    else validas.push(arquivo)
  }
  const vagas = MAX_FOTOS - totalFotos.value
  if (validas.length > vagas) erroFoto.value = `Limite de ${MAX_FOTOS} fotos por sala.`
  const aceitas = validas.slice(0, Math.max(0, vagas))
  if (!aceitas.length) return

  if (!id) {
    pendentes.value.push(...aceitas.map((arquivo) => ({ arquivo, previa: URL.createObjectURL?.(arquivo) || '' })))
    return
  }
  executar(async () => {
    for (const arquivo of aceitas) sala.value = await salasService.adicionarFoto(id, arquivo)
  })
}

function escolherFotos(evento) {
  receberFotos(evento.target.files)
  evento.target.value = ''
}

function soltarFotos(evento) {
  arrastando.value = false
  if (!ocupado.value) receberFotos(evento.dataTransfer?.files)
}

function tirarPendente(indice) {
  liberarPrevia(pendentes.value.splice(indice, 1)[0])
}

const removerFoto = (fotoId) => executar(async () => (sala.value = await salasService.removerFoto(id, fotoId)))

function mudarStatus(chamada) {
  executar(async () => {
    const atualizada = await chamada()
    sala.value = atualizada
    const n = atualizada.reservas_afetadas
    if (n) aviso.value = `${n} reserva(s) futura(s) precisam ser remanejadas.`
  })
}

const excluir = () =>
  executar(async () => {
    await salasService.excluir(id)
    router.push('/salas')
  })

const cartao = 'bg-hover border border-line rounded-xl p-5 sm:p-6'
const titulo = 'text-sm font-semibold text-fg'
const ajuda = 'text-xs text-muted mt-1 mb-5'
const campo = 'w-full rounded-lg border bg-body px-4 py-2.5 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-secondary/30'
const borda = (k) => (erros.value[k] ? 'border-alert' : 'border-line focus:border-secondary')
const rotulo = 'block text-xs font-medium text-muted mb-1.5 uppercase tracking-wide'
const secundario = 'text-sm font-medium px-4 py-2 rounded-lg border border-line text-muted hover:text-fg hover:bg-panel disabled:opacity-50'
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center gap-3 mb-1">
      <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg">{{ id ? 'Editar sala' : 'Nova sala' }}</h1>
      <span v-if="sala" class="text-xs font-medium rounded-full px-2.5 py-1" :class="status.cor">{{ status.texto }}</span>
    </div>
    <p class="text-sm text-muted mb-8">{{ id ? 'Atualize os dados, os recursos, as fotos e a disponibilidade.' : 'Cadastre uma sala com seus recursos e fotos para liberar as reservas.' }}</p>

    <div v-if="falhaCarga" data-testid="falha-carga">
      <p class="text-sm text-alert" role="alert">{{ falhaCarga }}</p>
      <RouterLink to="/salas" class="text-sm font-medium text-accent hover:underline">Voltar para salas</RouterLink>
    </div>

    <template v-else-if="pronto">
      <p v-if="erros.geral" class="text-sm text-alert mb-4" role="alert" data-testid="erro-geral">{{ erros.geral }}</p>
      <p v-if="aviso" class="text-sm text-fg mb-4 rounded-lg border border-secondary/40 bg-accent-soft px-4 py-3" role="status" data-testid="aviso">{{ aviso }}</p>

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        <div class="xl:col-span-8 space-y-6">
          <form id="form-sala" class="space-y-6" novalidate @submit.prevent="salvar">
            <div :class="cartao">
              <h2 :class="titulo">Informações básicas</h2>
              <p :class="ajuda">Como a sala será identificada na busca e nas reservas.</p>
              <div class="grid grid-cols-1 md:grid-cols-12 gap-x-5 gap-y-5">
                <div class="md:col-span-12">
                  <label for="nome" :class="rotulo">Nome da sala</label>
                  <input id="nome" v-model="form.nome" type="text" maxlength="120" placeholder="Ex.: Sala Aurora" :class="[campo, borda('nome')]" />
                  <p v-if="erros.nome" data-testid="erro-nome" class="text-xs text-alert mt-1">{{ erros.nome }}</p>
                </div>
                <div class="md:col-span-4">
                  <label for="escritorio" :class="rotulo">Escritório</label>
                  <input id="escritorio" v-model="form.escritorio" type="text" maxlength="120" placeholder="Ex.: Matriz" :class="[campo, 'border-line focus:border-secondary']" />
                </div>
                <div class="md:col-span-4">
                  <label for="localizacao" :class="rotulo">Andar / localização</label>
                  <input id="localizacao" v-model="form.localizacao" type="text" maxlength="120" placeholder="Ex.: 2º andar, bloco B" :class="[campo, borda('localizacao')]" />
                  <p v-if="erros.localizacao" data-testid="erro-localizacao" class="text-xs text-alert mt-1">{{ erros.localizacao }}</p>
                </div>
                <div class="md:col-span-4">
                  <label for="capacidade" :class="rotulo">Capacidade (pessoas)</label>
                  <input id="capacidade" v-model="form.capacidade" type="number" min="1" placeholder="Ex.: 8" :class="[campo, borda('capacidade')]" />
                  <p v-if="erros.capacidade" data-testid="erro-capacidade" class="text-xs text-alert mt-1">{{ erros.capacidade }}</p>
                </div>
              </div>
            </div>

            <fieldset :class="cartao">
              <legend class="sr-only">Recursos</legend>
              <h2 :class="titulo">Recursos disponíveis</h2>
              <p :class="ajuda">Marque o que a sala oferece.</p>
              <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
                <label
                  v-for="r in recursos"
                  :key="r.id"
                  class="flex items-center gap-3 rounded-lg border px-3 py-3 text-sm cursor-pointer transition-colors focus-within:ring-2 focus-within:ring-secondary/40"
                  :class="form.recurso_ids.includes(r.id) ? 'border-secondary bg-accent-soft text-fg' : 'border-line bg-panel text-muted hover:text-fg'"
                >
                  <input v-model="form.recurso_ids" type="checkbox" :value="r.id" class="sr-only" />
                  <svg class="w-5 h-5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path v-for="d in ICONES[r.nome] || ICONE_PADRAO" :key="d" :d="d" />
                  </svg>
                  <span class="truncate">{{ r.nome }}</span>
                </label>
              </div>
            </fieldset>

            <div :class="cartao">
              <label class="flex items-start justify-between gap-4 cursor-pointer">
                <span>
                  <span class="block" :class="titulo">Sala executiva</span>
                  <span class="block text-xs text-muted mt-1">As reservas ficam pendentes até a aprovação de um Coordenador.</span>
                </span>
                <span class="switch shrink-0 rounded-full focus-within:ring-2 focus-within:ring-secondary/40" :class="{ on: form.executiva }">
                  <input id="executiva" v-model="form.executiva" type="checkbox" role="switch" class="sr-only" />
                  <span class="slider" aria-hidden="true"></span>
                </span>
              </label>
            </div>
          </form>

          <div :class="cartao">
            <h2 :class="titulo">Fotos</h2>
            <p :class="ajuda">JPG, PNG ou WebP, até 5 MB cada, no máximo {{ MAX_FOTOS }}. A primeira aparece como capa.</p>
            <label
              for="foto"
              class="flex flex-col items-center justify-center gap-1 rounded-lg border-2 border-dashed px-4 py-8 text-center cursor-pointer transition-colors focus-within:ring-2 focus-within:ring-secondary/40"
              :class="arrastando ? 'border-secondary bg-accent-soft' : 'border-line bg-panel hover:border-secondary'"
              @dragover.prevent="arrastando = true"
              @dragleave.prevent="arrastando = false"
              @drop.prevent="soltarFotos"
            >
              <span class="text-sm font-medium text-fg">Arraste as fotos ou clique para escolher</span>
              <span class="text-xs text-muted">{{ totalFotos }} de {{ MAX_FOTOS }}</span>
              <input id="foto" type="file" multiple accept="image/jpeg,image/png,image/webp" :disabled="ocupado" class="sr-only" @change="escolherFotos" />
            </label>
            <p v-if="erroFoto" class="text-xs text-alert mt-2" role="alert" data-testid="erro-foto">{{ erroFoto }}</p>

            <ul v-if="totalFotos" class="grid grid-cols-2 md:grid-cols-4 gap-3 mt-4">
              <template v-if="id">
                <li v-for="f in sala.fotos" :key="f.id" class="relative" data-testid="foto">
                  <img :src="f.src" :alt="`Foto da ${sala.nome}`" class="w-full h-28 object-cover rounded-lg border border-line" />
                  <button type="button" :disabled="ocupado" class="absolute top-1 right-1 text-xs bg-black/60 text-white rounded px-2 py-1" data-testid="remover-foto" @click="removerFoto(f.id)">Remover</button>
                </li>
              </template>
              <template v-else>
                <li v-for="(f, i) in pendentes" :key="f.previa || i" class="relative" data-testid="foto-pendente">
                  <img :src="f.previa" :alt="f.arquivo.name" class="w-full h-28 object-cover rounded-lg border border-line" />
                  <button type="button" :disabled="ocupado" class="absolute top-1 right-1 text-xs bg-black/60 text-white rounded px-2 py-1" @click="tirarPendente(i)">Remover</button>
                </li>
              </template>
            </ul>
          </div>

          <div v-if="id" :class="cartao">
            <h2 :class="titulo">Manutenção programada</h2>
            <p :class="ajuda">A sala não aceita reservas nos dias do período.</p>
            <form class="grid grid-cols-1 md:grid-cols-12 gap-4 items-end" data-testid="form-manutencao" novalidate @submit.prevent="agendar">
              <div class="md:col-span-3">
                <label for="man-inicio" :class="rotulo">Início</label>
                <DateField id="man-inicio" v-model="periodo.inicio" :min="hoje" />
              </div>
              <div class="md:col-span-3">
                <label for="man-fim" :class="rotulo">Fim</label>
                <DateField id="man-fim" v-model="periodo.fim" :min="periodo.inicio || hoje" />
              </div>
              <div class="md:col-span-4">
                <label for="man-motivo" :class="rotulo">Motivo</label>
                <input id="man-motivo" v-model="periodo.motivo" type="text" maxlength="255" placeholder="Opcional" :class="[campo, 'border-line']" />
              </div>
              <div class="md:col-span-2"><button type="submit" :disabled="ocupado" class="w-full" :class="secundario">Agendar</button></div>
            </form>
            <ul v-if="manutencoes.length" class="divide-y divide-line mt-4">
              <li v-for="m in manutencoes" :key="m.id" data-testid="periodo-manutencao" class="flex flex-wrap items-center justify-between gap-3 py-2.5 text-sm">
                <span class="text-fg">{{ porExtenso(m.inicio) }} a {{ porExtenso(m.fim) }}<template v-if="m.motivo"> · {{ m.motivo }}</template><span v-if="m.reservas_afetadas" class="text-alert"> · {{ m.reservas_afetadas }} reserva(s) a remanejar</span></span>
                <button type="button" :disabled="ocupado" class="text-xs font-medium text-muted hover:text-alert" data-testid="remover-manutencao" @click="desagendar(m.id)">Remover</button>
              </li>
            </ul>
          </div>

          <div v-if="id" :class="cartao">
            <h2 :class="titulo">Disponibilidade</h2>
            <p :class="ajuda">Manutenção bloqueia a sala; inativar a esconde dos demais perfis.</p>
            <div class="flex flex-wrap gap-3">
              <button v-if="sala.status !== 'inativa'" type="button" :disabled="ocupado" :class="secundario" data-testid="manutencao" @click="mudarStatus(() => salasService.manutencao(id, sala.status !== 'manutencao'))">
                {{ sala.status === 'manutencao' ? 'Encerrar manutenção' : 'Marcar em manutenção' }}
              </button>
              <button v-if="sala.status === 'inativa'" type="button" :disabled="ocupado" :class="secundario" data-testid="reativar" @click="mudarStatus(() => salasService.ativar(id, true))">Reativar sala</button>
              <button v-else type="button" :disabled="ocupado" :class="secundario" data-testid="inativar" @click="confirmando = 'inativar'">Inativar sala</button>
              <button type="button" :disabled="ocupado" class="text-sm font-medium px-4 py-2 rounded-lg border border-alert text-alert disabled:opacity-50" data-testid="excluir" @click="confirmando = 'excluir'">Excluir sala</button>
            </div>
          </div>
        </div>

        <!-- Resumo ao vivo: como a sala aparecerá na lista -->
        <aside class="xl:col-span-4 xl:sticky xl:top-0 space-y-4">
          <p :class="rotulo">Pré-visualização</p>
          <article class="bg-hover border border-line rounded-xl overflow-hidden" data-testid="previa">
            <div class="h-40 relative bg-gradient-to-br from-primary to-secondary/70 flex items-end p-4">
              <img v-if="capa" :src="capa" alt="" class="absolute inset-0 w-full h-full object-cover" />
              <span class="relative text-white text-xs bg-black/40 rounded px-1.5 py-0.5">{{ form.localizacao || 'Localização' }}</span>
            </div>
            <div class="p-5">
              <div class="flex items-start justify-between gap-2">
                <h3 class="font-semibold text-fg break-words min-w-0">{{ form.nome || 'Nome da sala' }}</h3>
                <span class="text-xs font-medium rounded-full px-2.5 py-1 whitespace-nowrap" :class="status.cor">{{ status.texto }}</span>
              </div>
              <p class="text-sm text-muted mt-1">Capacidade: {{ form.capacidade || '—' }} pessoas</p>
              <ul v-if="nomesSelecionados.length" class="flex flex-wrap gap-1.5 mt-3">
                <li v-for="n in nomesSelecionados" :key="n" class="text-xs text-muted bg-panel border border-line rounded-md px-2 py-1">{{ n }}</li>
              </ul>
              <p v-else class="text-xs text-muted mt-3">Nenhum recurso selecionado.</p>
              <p v-if="form.executiva" class="text-xs text-muted mt-3">Sala executiva: reservas exigem aprovação.</p>
            </div>
          </article>

          <div :class="cartao">
            <h2 class="mb-3" :class="titulo">Campos obrigatórios</h2>
            <ul class="space-y-2">
              <li v-for="o in obrigatorios" :key="o.rotulo" class="flex items-center gap-2 text-sm" :class="o.ok ? 'text-fg' : 'text-muted'">
                <span class="w-4 h-4 rounded-full border flex items-center justify-center text-[10px]" :class="o.ok ? 'border-secondary bg-accent-soft text-accent' : 'border-line'" aria-hidden="true">{{ o.ok ? '✓' : '' }}</span>
                {{ o.rotulo }}<span class="sr-only">{{ o.ok ? ' preenchido' : ' pendente' }}</span>
              </li>
            </ul>
          </div>
        </aside>
      </div>

      <div class="flex items-center justify-end gap-3 pt-5 mt-6 border-t border-line">
        <RouterLink to="/salas" class="text-sm font-medium text-muted hover:text-fg px-4 py-2.5">Cancelar</RouterLink>
        <button type="submit" form="form-sala" :disabled="ocupado" class="bg-primary hover:bg-primary/90 disabled:opacity-70 text-white text-sm font-semibold rounded-lg px-5 py-2.5">
          {{ ocupado ? 'Salvando...' : id ? 'Salvar alterações' : 'Cadastrar sala' }}
        </button>
      </div>

      <!-- Ações destrutivas sempre com confirmação -->
      <div v-if="confirmando" class="fixed inset-0 z-[2000] flex items-center justify-center p-4 bg-black/60" data-testid="modal" @click.self="confirmando = null">
        <div class="w-full max-w-sm bg-panel border border-line rounded-2xl p-6" role="dialog" aria-modal="true" aria-labelledby="modal-titulo">
          <h2 id="modal-titulo" class="font-semibold text-fg text-lg">{{ confirmando === 'excluir' ? 'Excluir sala?' : 'Inativar sala?' }}</h2>
          <p class="text-sm text-muted mt-2">{{ confirmando === 'excluir' ? 'A sala e as fotos serão apagadas. Não é possível desfazer.' : 'A sala deixa de aparecer para os demais perfis.' }}</p>
          <div class="flex justify-end gap-3 mt-6">
            <button type="button" class="text-sm font-medium text-muted hover:text-fg px-4 py-2" @click="confirmando = null">Cancelar</button>
            <button type="button" class="text-sm font-semibold text-white rounded-lg px-4 py-2 bg-alert" data-testid="confirmar" @click="confirmando === 'excluir' ? excluir() : mudarStatus(() => salasService.ativar(id, false))">Confirmar</button>
          </div>
        </div>
      </div>
    </template>

    <p v-else class="text-sm text-muted">Carregando...</p>
  </section>
</template>
