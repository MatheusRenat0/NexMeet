import { describe, it, expect, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'

async function como(estado) {
  localStorage.clear()
  sessionStorage.clear()
  setActivePinia(createPinia())
  const { useAuthStore } = await import('../stores/auth')
  const auth = useAuthStore()
  Object.assign(auth, { token: 'tok', perfil: 'Colaborador', ...estado })
  const { default: router } = await import('./index.js')
  return router
}

describe('rotas de senha e primeiro acesso', () => {
  beforeEach(() => localStorage.clear())

  it('recuperar e redefinir senha são públicos', async () => {
    const router = await como({ token: null })
    await router.push('/recuperar-senha')
    expect(router.currentRoute.value.name).toBe('recuperar-senha')
    await router.push('/redefinir-senha/abc')
    expect(router.currentRoute.value.name).toBe('redefinir-senha')
  })

  it('alterar senha e perfil exigem login', async () => {
    const router = await como({ token: null })
    await router.push('/perfil')
    expect(router.currentRoute.value.name).toBe('login')
  })

  it('no primeiro acesso, qualquer tela leva à troca de senha', async () => {
    const router = await como({ trocarSenha: true })
    await router.push('/calendario')
    expect(router.currentRoute.value.name).toBe('alterar-senha')
    await router.push('/perfil')
    expect(router.currentRoute.value.name).toBe('alterar-senha')
  })

  it('depois de trocar a senha o acesso é liberado', async () => {
    const router = await como({ trocarSenha: false })
    await router.push('/calendario')
    expect(router.currentRoute.value.name).toBe('calendario')
  })
})
