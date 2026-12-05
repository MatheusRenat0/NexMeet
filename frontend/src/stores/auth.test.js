import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { api } from '../services/api'
import { useAuthStore } from './auth'

const resposta = (usuario = {}) => ({
  data: {
    access_token: 'tok',
    refresh_token: 'ref',
    usuario: { nome: 'Ana', email: 'a@b.com', perfil: 'coordenador', trocar_senha: false, ...usuario },
  },
})

describe('store de autenticação', () => {
  beforeEach(() => {
    localStorage.clear()
    sessionStorage.clear()
    setActivePinia(createPinia())
    vi.restoreAllMocks()
    vi.spyOn(api, 'post').mockResolvedValue(resposta())
  })

  it('começa não autenticado sem token salvo', () => {
    expect(useAuthStore().isAuthenticated).toBe(false)
  })

  it('sem "lembrar de mim" usa sessionStorage e traz o perfil da API', async () => {
    const auth = useAuthStore()
    await auth.login('a@b.com', '123', false)
    expect(auth.perfil).toBe('Coordenador')
    expect(sessionStorage.getItem('nexmeet_token')).toBe('tok')
    expect(localStorage.getItem('nexmeet_token')).toBeNull()
  })

  it('com "lembrar de mim" usa localStorage e restaura ao recarregar', async () => {
    await useAuthStore().login('a@b.com', '123', true)
    setActivePinia(createPinia())
    const recarregada = useAuthStore()
    expect(recarregada.token).toBe('tok')
    expect(recarregada.perfil).toBe('Coordenador')
  })

  it('marca a troca de senha obrigatória', async () => {
    api.post.mockResolvedValue(resposta({ trocar_senha: true }))
    const auth = useAuthStore()
    await auth.login('a@b.com', '123')
    expect(auth.trocarSenha).toBe(true)
  })

  it('login com erro propaga a exceção e não autentica', async () => {
    api.post.mockRejectedValue(new Error('401'))
    const auth = useAuthStore()
    await expect(auth.login('a@b.com', 'x')).rejects.toThrow()
    expect(auth.isAuthenticated).toBe(false)
  })

  it('logout revoga no servidor e limpa o armazenamento', async () => {
    const auth = useAuthStore()
    await auth.login('a@b.com', '123', true)
    auth.logout()
    expect(api.post).toHaveBeenLastCalledWith('/auth/logout', null, { headers: { Authorization: 'Bearer tok' } })
    expect(auth.perfil).toBeNull()
    for (const k of ['nexmeet_token', 'nexmeet_refresh', 'nexmeet_user']) expect(localStorage.getItem(k)).toBeNull()
  })
})
