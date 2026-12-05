<script setup>
import { ref, onMounted, computed } from 'vue'
import { RouterLink } from 'vue-router'
import { salasService } from '../services'
import { mensagemDeErro } from '../services/api'
import { perfilPermitido, SOMENTE_ADMIN } from '../services/permissoes'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const podeGerir = computed(() => perfilPermitido(auth.perfil, SOMENTE_ADMIN))
const erro = ref('')
const carregando = ref(true)

const salas = ref([])
const busca = ref('')
const status = ref('todos')

const ROTULOS = { disponivel: 'Disponível', manutencao: 'Em manutenção', inativa: 'Inativa' }
const CORES = {
  disponivel: 'bg-accent-soft text-accent',
  manutencao: 'bg-alert/15 text-alert',
  inativa: 'bg-line text-fg',
}

onMounted(async () => {
  try {
    salas.value = await salasService.listar()
  } catch (e) {
    erro.value = mensagemDeErro(e, 'Não foi possível carregar as salas.')
  } finally {
    carregando.value = false
  }
})

const filtradas = computed(() => {
  const termo = busca.value.trim().toLowerCase()
  return salas.value.filter(
    (s) =>
      (status.value === 'todos' || s.status === status.value) &&
      (!termo || s.nome.toLowerCase().includes(termo)),
  )
})
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center justify-between gap-3 mb-1">
      <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg">Salas</h1>
      <RouterLink v-if="podeGerir" to="/salas/nova" data-testid="nova-sala" class="bg-primary hover:bg-primary/90 text-white text-sm font-semibold rounded-lg px-4 py-2">Nova sala</RouterLink>
    </div>
    <p class="text-sm text-muted mb-6">Encontre a sala certa para a sua reunião.</p>
    <p v-if="erro" class="text-sm text-alert mb-4" role="alert" data-testid="erro-api">{{ erro }}</p>

    <div class="flex flex-col sm:flex-row gap-3 mb-6">
      <input
        v-model="busca"
        type="search"
        placeholder="Buscar sala pelo nome"
        aria-label="Buscar sala pelo nome"
        class="flex-1 rounded-lg border border-line bg-panel px-4 py-2.5 text-sm text-fg focus:outline-none focus:border-secondary focus:ring-2 focus:ring-secondary/30"
      />
      <select
        v-model="status"
        aria-label="Filtrar por status"
        class="rounded-lg border border-line bg-panel px-4 py-2.5 text-sm text-fg focus:outline-none focus:border-secondary focus:ring-2 focus:ring-secondary/30"
      >
        <option value="todos">Todos os status</option>
        <option value="disponivel">Disponível</option>
        <option value="manutencao">Em manutenção</option>
        <option v-if="podeGerir" value="inativa">Inativa</option>
      </select>
    </div>

    <p v-if="carregando" class="text-sm text-muted">Carregando...</p>

    <div v-else-if="!filtradas.length" data-testid="vazio" class="bg-hover border border-line rounded-xl p-10 text-center">
      <p class="font-medium text-fg">Nenhuma sala encontrada</p>
      <p class="text-sm text-muted mt-1">Ajuste a busca ou o filtro de status.</p>
      <button
        class="mt-4 text-sm font-medium text-accent hover:opacity-80"
        @click="busca = ''; status = 'todos'"
      >
        Limpar filtros
      </button>
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
      <article
        v-for="s in filtradas"
        :key="s.id"
        data-testid="sala"
        class="bg-hover border border-line rounded-xl overflow-hidden flex flex-col"
      >
        <div class="h-28 relative bg-gradient-to-br from-primary to-secondary/70 flex items-end p-4">
          <img v-if="s.fotos.length" :src="s.fotos[0].src" :alt="`Foto da ${s.nome}`" class="absolute inset-0 w-full h-full object-cover" />
          <span class="relative text-white text-xs bg-black/40 rounded px-1.5 py-0.5">{{ s.localizacao }}</span>
        </div>
        <div class="p-5 flex-1 flex flex-col">
          <div class="flex items-start justify-between gap-2">
            <h2 class="font-semibold text-fg">{{ s.nome }}</h2>
            <span class="text-xs font-medium rounded-full px-2.5 py-1 whitespace-nowrap" :class="CORES[s.status]">
              {{ ROTULOS[s.status] }}
            </span>
          </div>
          <p class="text-sm text-muted mt-1">Capacidade: {{ s.capacidade }} pessoas</p>
          <ul class="flex flex-wrap gap-1.5 mt-3">
            <li
              v-for="r in s.recursos"
              :key="r.id"
              class="text-xs text-muted bg-panel border border-line rounded-md px-2 py-1"
            >
              {{ r.nome }}
            </li>
          </ul>
          <p v-if="s.executiva" class="text-xs text-muted mt-3">Sala executiva: reservas exigem aprovação.</p>
          <RouterLink v-if="podeGerir" :to="`/salas/${s.id}/editar`" :aria-label="`Editar ${s.nome}`" data-testid="editar" class="mt-4 self-end text-xs font-medium px-3 py-1.5 rounded-lg border border-line text-muted hover:text-fg hover:bg-panel">Editar</RouterLink>
        </div>
      </article>
    </div>
  </section>
</template>
