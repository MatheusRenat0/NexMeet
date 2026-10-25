<script setup>
import { RouterLink } from 'vue-router'
</script>

<template>
  <section class="flex flex-col items-center justify-center py-24 text-center" data-testid="sem-acesso">
    <p class="text-6xl font-bold text-accent">403</p>
    <h1 class="mt-3 text-xl font-semibold text-fg">Você não tem acesso a esta página</h1>
    <p class="mt-2 max-w-md text-sm text-muted">
      Seu perfil não permite acessar este recurso. Se precisar dele, fale com um administrador.
    </p>
    <RouterLink to="/" class="mt-6 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-white">
      Voltar ao início
    </RouterLink>
  </section>
</template>
