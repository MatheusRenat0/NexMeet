import { describe, it, expect, beforeEach, vi } from 'vitest'
import { api } from '../services/api'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import AppLayout from './AppLayout.vue'
import { useAuthStore } from '../stores/auth'

async function menuDe(perfil) {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.token = 'tok'
  auth.email = 'x@x.com'
  auth.nome = 'Fulano de Tal'
  auth.perfil = perfil
  const vazio = { template: '<div />' }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: ['/', '/salas', '/calendario', '/reservas/nova', '/usuarios', '/login'].map((path) => ({ path, component: vazio })),
  })
  router.push('/')
  await router.isReady()
  const wrapper = mount(AppLayout, { global: { plugins: [pinia, router] } })
  return wrapper
}

describe('AppLayout por perfil', () => {
  beforeEach(() => {
    vi.spyOn(api, 'get').mockResolvedValue({ data: { itens: [], nao_lidas: 0 } })
    localStorage.clear()
    sessionStorage.clear()
  })

  it('administrador vê Nova reserva e Usuários', async () => {
    const nav = (await menuDe('Administrador')).find('nav').text()
    expect(nav).toContain('Nova reserva')
    expect(nav).toContain('Usuários')
  })

  it('colaborador vê Nova reserva, mas não Usuários nem a seção Administração', async () => {
    const nav = (await menuDe('Colaborador')).find('nav').text()
    expect(nav).toContain('Nova reserva')
    expect(nav).not.toContain('Usuários')
    expect(nav).not.toContain('Administração')
  })

  it('visitante só consulta: sem Nova reserva e sem Usuários', async () => {
    const nav = (await menuDe('Visitante')).find('nav').text()
    expect(nav).toContain('Calendário')
    expect(nav).toContain('Salas')
    expect(nav).not.toContain('Nova reserva')
    expect(nav).not.toContain('Usuários')
  })

  it('mostra o nome do usuário quando existe', async () => {
    const w = await menuDe('Coordenador')
    expect(w.find('[data-testid="usuario-logado"]').text()).toBe('Fulano de Tal')
  })
})
