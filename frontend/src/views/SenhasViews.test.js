import { describe, it, expect, beforeEach, vi } from 'vitest'
import { api } from '../services/api'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import RecuperarSenhaView from './RecuperarSenhaView.vue'
import RedefinirSenhaView from './RedefinirSenhaView.vue'
import AlterarSenhaView from './AlterarSenhaView.vue'
import PerfilView from './PerfilView.vue'
import { useAuthStore } from '../stores/auth'

const vazio = { template: '<div />' }
const recusa = (detail) => ({ response: { status: 400, data: { detail } } })

beforeEach(() => {
  vi.restoreAllMocks()
  vi.spyOn(api, 'post').mockResolvedValue({})
  vi.spyOn(api, 'put').mockResolvedValue({})
})

async function montar(componente, caminho, { perfil = 'Colaborador', trocarSenha = false, email = 'fulano@empresa.com' } = {}) {
  localStorage.clear()
  sessionStorage.clear()
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.token = 'tok'
  auth.email = email
  auth.nome = 'Fulano'
  auth.perfil = perfil
  auth.trocarSenha = trocarSenha

  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'home', component: vazio },
      { path: '/login', component: vazio },
      { path: '/perfil', component: vazio },
      { path: '/alterar-senha', component: vazio },
      { path: '/recuperar-senha', component: vazio },
      { path: '/redefinir-senha/:token', component: componente },
      ...(caminho.startsWith('/redefinir-senha/') ? [] : [{ path: caminho.split('?')[0], component: componente }]),
    ],
  })
  router.push(caminho)
  await router.isReady()
  const wrapper = mount(componente, { global: { plugins: [pinia, router] } })
  return { wrapper, router, auth }
}

describe('RecuperarSenhaView', () => {
  it('mostra erro inline com e-mail inválido', async () => {
    const { wrapper } = await montar(RecuperarSenhaView, '/recuperar-senha')
    await wrapper.find('#email').setValue('abc')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="erro-email"]').exists()).toBe(true)
  })

  it('confirma o envio sem revelar se o e-mail existe', async () => {
    const { wrapper } = await montar(RecuperarSenhaView, '/recuperar-senha')
    await wrapper.find('#email').setValue('naoexiste@x.com')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="confirmacao"]').text()).toContain('30 minutos')
    expect(api.post).toHaveBeenCalledWith('/auth/forgot-password', { email: 'naoexiste@x.com' })
  })
})

async function preencherSenhas(wrapper, valores) {
  for (const [id, v] of Object.entries(valores)) await wrapper.find(`#${id}`).setValue(v)
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

describe('RedefinirSenhaView', () => {
  const novas = { nova: 'NovaSenha#1', confirmar: 'NovaSenha#1' }

  it('link recusado pela API oferece novo pedido', async () => {
    api.post.mockRejectedValue(recusa('Link inválido ou expirado. Peça um novo.'))
    const { wrapper } = await montar(RedefinirSenhaView, '/redefinir-senha/lixo')
    await preencherSenhas(wrapper, novas)
    expect(wrapper.find('[data-testid="link-invalido"]').text()).toContain('expirado')
  })

  it('valida e redefine com link válido', async () => {
    const { wrapper } = await montar(RedefinirSenhaView, '/redefinir-senha/abc')
    await wrapper.find('form').trigger('submit')
    expect(wrapper.find('[data-testid="erro-nova"]').exists()).toBe(true)
    await preencherSenhas(wrapper, novas)
    expect(api.post).toHaveBeenCalledWith('/auth/reset-password', { token: 'abc', nova: 'NovaSenha#1' })
    expect(wrapper.find('[data-testid="sucesso"]').exists()).toBe(true)
  })
})

describe('AlterarSenhaView', () => {
  const dados = { atual: 'Antiga#123', nova: 'NovaSenha#1', confirmar: 'NovaSenha#1' }

  it('não envia e mostra erros com o formulário vazio', async () => {
    const { wrapper } = await montar(AlterarSenhaView, '/alterar-senha')
    await wrapper.find('form').trigger('submit')
    expect(wrapper.find('[data-testid="erro-atual"]').exists()).toBe(true)
    expect(api.put).not.toHaveBeenCalled()
  })

  it('mostra a recusa da senha atual', async () => {
    api.put.mockRejectedValue(recusa('Senha atual incorreta.'))
    const { wrapper } = await montar(AlterarSenhaView, '/alterar-senha')
    await preencherSenhas(wrapper, dados)
    expect(wrapper.find('[data-testid="erro-atual"]').text()).toBe('Senha atual incorreta.')
  })

  it('altera a senha e mostra confirmação', async () => {
    const { wrapper } = await montar(AlterarSenhaView, '/alterar-senha')
    await preencherSenhas(wrapper, dados)
    expect(wrapper.find('[data-testid="sucesso"]').exists()).toBe(true)
  })

  it('no primeiro acesso mostra o aviso, libera o uso e vai para o início', async () => {
    const { wrapper, router, auth } = await montar(AlterarSenhaView, '/alterar-senha', { trocarSenha: true })
    expect(wrapper.find('[data-testid="aviso-obrigatoria"]').exists()).toBe(true)
    await preencherSenhas(wrapper, dados)
    expect(auth.trocarSenha).toBe(false)
    expect(router.currentRoute.value.name).toBe('home')
  })
})

describe('PerfilView', () => {
  it('mostra nome, e-mail e perfil do usuário logado', async () => {
    const { wrapper } = await montar(PerfilView, '/perfil', { perfil: 'Coordenador' })
    expect(wrapper.find('[data-testid="perfil-nome"]').text()).toBe('Fulano')
    expect(wrapper.find('[data-testid="perfil-email"]').text()).toBe('fulano@empresa.com')
    expect(wrapper.find('[data-testid="perfil-perfil"]').text()).toBe('Coordenador')
  })
})
