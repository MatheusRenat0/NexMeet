import { describe, it, expect, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'

async function como(perfil) {
  localStorage.clear()
  sessionStorage.clear()
  setActivePinia(createPinia())
  const { useAuthStore } = await import('../stores/auth')
  const auth = useAuthStore()
  auth.token = 'tok'
  auth.perfil = perfil
  const { default: router } = await import('./index.js')
  return router
}

describe('rotas por perfil', () => {
  beforeEach(() => localStorage.clear())

  it('visitante é enviado à página 403 ao abrir nova reserva', async () => {
    const router = await como('Visitante')
    await router.push('/reservas/nova')
    expect(router.currentRoute.value.name).toBe('sem-acesso')
  })

  it('colaborador reserva, mas não acessa usuários', async () => {
    const router = await como('Colaborador')
    await router.push('/reservas/nova')
    expect(router.currentRoute.value.name).toBe('nova-reserva')
    await router.push('/usuarios')
    expect(router.currentRoute.value.name).toBe('sem-acesso')
  })

  it('coordenador não acessa o cadastro de usuário', async () => {
    const router = await como('Coordenador')
    await router.push('/usuarios/novo')
    expect(router.currentRoute.value.name).toBe('sem-acesso')
  })

  it('administrador acessa usuários', async () => {
    const router = await como('Administrador')
    await router.push('/usuarios')
    expect(router.currentRoute.value.name).toBe('usuarios')
  })
})
