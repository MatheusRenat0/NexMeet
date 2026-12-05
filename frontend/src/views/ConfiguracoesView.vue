<script setup>
import { onMounted, reactive, ref } from 'vue'
import DateField from '../components/DateField.vue'
import TimeField from '../components/TimeField.vue'
import { configuracoesService } from '../services'
import { mensagemDeErro } from '../services/api'

const horario = reactive({ inicio: '', fim: '' })
const feriados = ref([])
const novo = reactive({ data: '', descricao: '' })
const erro = ref('')
const sucesso = ref('')

async function executar(acao) {
  erro.value = ''
  sucesso.value = ''
  try {
    await acao()
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível concluir a ação.')
  }
}

onMounted(() =>
  executar(async () => {
    Object.assign(horario, await configuracoesService.horario())
    feriados.value = await configuracoesService.feriados()
  }),
)

function salvarHorario() {
  if (horario.fim <= horario.inicio) {
    erro.value = 'O fechamento deve ser depois da abertura.'
    return
  }
  executar(async () => {
    await configuracoesService.salvarHorario({ ...horario })
    sucesso.value = 'Horário comercial salvo.'
  })
}

function adicionar() {
  if (!novo.data || !novo.descricao.trim()) {
    erro.value = 'Informe a data e a descrição do feriado.'
    return
  }
  executar(async () => {
    await configuracoesService.criarFeriado({ data: novo.data, descricao: novo.descricao.trim() })
    Object.assign(novo, { data: '', descricao: '' })
    feriados.value = await configuracoesService.feriados()
  })
}

const remover = (id) =>
  executar(async () => {
    await configuracoesService.excluirFeriado(id)
    feriados.value = feriados.value.filter((f) => f.id !== id)
  })

const porExtenso = (iso) => iso.split('-').reverse().join('/')
const cartao = 'bg-hover border border-line rounded-xl p-5 sm:p-6'
const rotulo = 'block text-xs font-medium text-muted mb-1.5 uppercase tracking-wide'
const primario = 'bg-primary hover:bg-primary/90 text-white text-sm font-semibold rounded-lg px-5 py-2.5'
</script>

<template>
  <section>
    <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg mb-1">Configurações</h1>
    <p class="text-sm text-muted mb-8">Horário de funcionamento e feriados que valem para as reservas.</p>
    <p v-if="erro" class="text-sm text-alert mb-4" role="alert" data-testid="erro-api">{{ erro }}</p>
    <p v-if="sucesso" class="text-sm text-fg mb-4" role="status" data-testid="sucesso">{{ sucesso }}</p>

    <div class="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
      <form class="xl:col-span-5" :class="cartao" data-testid="form-horario" novalidate @submit.prevent="salvarHorario">
        <h2 class="text-sm font-semibold text-fg mb-4">Horário comercial</h2>
        <div class="grid grid-cols-2 gap-4">
          <div>
            <label for="abertura" :class="rotulo">Abertura</label>
            <TimeField id="abertura" v-model="horario.inicio" />
          </div>
          <div>
            <label for="fechamento" :class="rotulo">Fechamento</label>
            <TimeField id="fechamento" v-model="horario.fim" />
          </div>
        </div>
        <div class="flex justify-end mt-5"><button type="submit" :class="primario">Salvar horário</button></div>
      </form>

      <div class="xl:col-span-7" :class="cartao">
        <h2 class="text-sm font-semibold text-fg mb-4">Feriados</h2>
        <form class="grid grid-cols-1 md:grid-cols-12 gap-4 items-end" data-testid="form-feriado" novalidate @submit.prevent="adicionar">
          <div class="md:col-span-4">
            <label for="feriado-data" :class="rotulo">Data</label>
            <DateField id="feriado-data" v-model="novo.data" />
          </div>
          <div class="md:col-span-5">
            <label for="feriado-descricao" :class="rotulo">Descrição</label>
            <input id="feriado-descricao" v-model="novo.descricao" type="text" maxlength="120" class="w-full rounded-lg border border-line bg-body px-4 py-2.5 text-sm text-fg focus:outline-none focus:border-secondary focus:ring-2 focus:ring-secondary/30" />
          </div>
          <div class="md:col-span-3"><button type="submit" class="w-full" :class="primario">Adicionar</button></div>
        </form>
        <p v-if="!feriados.length" class="text-sm text-muted mt-5">Nenhum feriado cadastrado.</p>
        <ul v-else class="divide-y divide-line mt-5">
          <li v-for="f in feriados" :key="f.id" data-testid="feriado" class="flex items-center justify-between gap-3 py-2.5 text-sm">
            <span class="text-fg">{{ porExtenso(f.data) }} · {{ f.descricao }}</span>
            <button type="button" class="text-xs font-medium text-muted hover:text-alert" :aria-label="`Remover ${f.descricao}`" data-testid="remover" @click="remover(f.id)">Remover</button>
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>
