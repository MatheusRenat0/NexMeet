<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { notificacoesService } from '../services'

const props = defineProps({ aberto: { type: Boolean, default: false } })
defineEmits(['alternar'])

const INTERVALO_MS = 30000
const itens = ref([])
const naoLidas = ref(0)

async function carregar() {
  try {
    const caixa = await notificacoesService.listar()
    itens.value = caixa.itens
    naoLidas.value = caixa.nao_lidas
  } catch {
    // Falha passageira: mantém o que já está na tela e tenta no próximo ciclo.
  }
}

let timer
onMounted(() => {
  carregar()
  timer = setInterval(carregar, INTERVALO_MS)
})
onBeforeUnmount(() => clearInterval(timer))
watch(() => props.aberto, (v) => v && carregar())

async function ler(n) {
  if (n.lida) return
  await notificacoesService.ler(n.id).catch(() => {})
  await carregar()
}

async function lerTodas() {
  await notificacoesService.lerTodas().catch(() => {})
  await carregar()
}

const quando = (iso) => new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' })
</script>

<template>
  <div class="nm-dropdown">
    <button class="nav-icon-btn relative" title="Notificações" aria-label="Notificações" @click.stop="$emit('alternar')">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
        <path d="M13.73 21a2 2 0 0 1-3.46 0" />
      </svg>
      <span v-if="naoLidas" data-testid="contador" class="absolute top-0 right-0 min-w-4 h-4 px-1 rounded-full bg-alert text-white text-[10px] font-bold flex items-center justify-center">
        {{ naoLidas > 9 ? '9+' : naoLidas }}<span class="sr-only"> notificações não lidas</span>
      </span>
    </button>
    <div class="nm-dropdown-menu" :class="{ active: aberto }" data-testid="menu-notif" @click.stop>
      <div class="notif-header flex items-center justify-between">
        Notificações
        <button v-if="naoLidas" type="button" class="text-xs font-medium text-accent hover:opacity-80" data-testid="ler-todas" @click="lerTodas">Marcar todas como lidas</button>
      </div>
      <div v-if="!itens.length" class="notif-empty">Você não tem notificações.</div>
      <ul v-else class="max-h-96 overflow-y-auto">
        <li v-for="n in itens" :key="n.id">
          <button type="button" data-testid="notificacao" class="w-full text-left px-5 py-3 hover:bg-hover" @click="ler(n)">
            <span class="flex items-center gap-2 text-sm text-fg" :class="n.lida ? '' : 'font-semibold'">
              <span v-if="!n.lida" class="w-2 h-2 rounded-full bg-alert shrink-0" aria-hidden="true"></span>{{ n.titulo }}
            </span>
            <span class="block text-xs text-muted mt-0.5">{{ n.mensagem }}</span>
            <span class="block text-[11px] text-muted mt-1">{{ quando(n.criada_em) }}</span>
          </button>
        </li>
      </ul>
    </div>
  </div>
</template>
