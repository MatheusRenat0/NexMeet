<script setup>
import { RouterLink } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()

const DESCRICAO = {
  Administrador: 'Acesso total: usuários, salas e configurações.',
  Coordenador: 'Aprova reservas de salas executivas e vê o dashboard.',
  Colaborador: 'Cria e gerencia as próprias reservas.',
  Visitante: 'Somente consulta a disponibilidade; não cria reservas.',
}
</script>

<template>
  <section>
    <h1 class="text-2xl font-bold font-[family-name:var(--font-heading)] text-fg mb-1">Meu perfil</h1>
    <p class="text-sm text-muted mb-8">Seus dados de acesso ao NexMeet.</p>

    <dl class="grid grid-cols-1 lg:grid-cols-12 gap-x-6 gap-y-5">
      <div class="lg:col-span-4">
        <dt class="text-xs font-medium text-muted uppercase tracking-wide mb-1.5">Nome</dt>
        <dd class="text-sm text-fg" data-testid="perfil-nome">{{ auth.nome || '—' }}</dd>
      </div>
      <div class="lg:col-span-4">
        <dt class="text-xs font-medium text-muted uppercase tracking-wide mb-1.5">E-mail</dt>
        <dd class="text-sm text-fg" data-testid="perfil-email">{{ auth.email || '—' }}</dd>
      </div>
      <div class="lg:col-span-4">
        <dt class="text-xs font-medium text-muted uppercase tracking-wide mb-1.5">Perfil</dt>
        <dd class="text-sm text-fg" data-testid="perfil-perfil">{{ auth.perfil || '—' }}</dd>
        <p class="text-xs text-muted mt-1">{{ DESCRICAO[auth.perfil] }}</p>
      </div>
    </dl>

    <div class="flex items-center justify-end gap-3 pt-5 mt-8 border-t border-line">
      <RouterLink to="/alterar-senha" class="bg-primary hover:bg-primary/90 text-white text-sm font-semibold rounded-lg px-5 py-2.5">Alterar senha</RouterLink>
    </div>
  </section>
</template>
