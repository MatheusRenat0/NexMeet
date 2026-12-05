import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import axios from 'axios'
import { useAuthStore } from './auth'

vi.mock('axios')

describe('store de autenticação: perfil', () => {
  beforeEach(() => {
    localStorage.clear()
    sessionStorage.clear()
    setActivePinia(createPinia())
    vi.resetAllMocks()
  })

  it('login com conta demo define perfil sem chamar a API', async () => {
    const auth = useAuthStore()
    await auth.login('visitante.demo@nexmeet.com', 'Demo@1234')
    expect(auth.perfil).toBe('Visitante')
    expect(auth.nome).toBe('Visitante Demo')
    expect(axios.post).not.toHaveBeenCalled()
  })

  it('login pela API assume Administrador enquanto o backend não devolve perfil', async () => {
    axios.post.mockResolvedValue({ data: { access_token: 'tok' } })
    const auth = useAuthStore()
    await auth.login('admin@nexmeet.com', '123456')
    expect(auth.perfil).toBe('Administrador')
  })

  it('restaura e-mail e perfil ao recarregar', async () => {
    await useAuthStore().login('coordenador.demo@nexmeet.com', 'Demo@1234', true)
    setActivePinia(createPinia())
    const recarregada = useAuthStore()
    expect(recarregada.email).toBe('coordenador.demo@nexmeet.com')
    expect(recarregada.perfil).toBe('Coordenador')
  })

  it('logout limpa perfil e dados do usuário', async () => {
    const auth = useAuthStore()
    await auth.login('admin.demo@nexmeet.com', 'Demo@1234', true)
    auth.logout()
    expect(auth.perfil).toBeNull()
    expect(localStorage.getItem('nexmeet_user')).toBeNull()
  })
})
