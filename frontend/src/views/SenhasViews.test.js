import { describe, it, expect, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import RecuperarSenhaView from './RecuperarSenhaView.vue'
import RedefinirSenhaView from './RedefinirSenhaView.vue'
import AlterarSenhaView from './AlterarSenhaView.vue'
import PerfilView from './PerfilView.vue'
import { useAuthStore } from '../stores/auth'
import { solicitarRecuperacao } from '../services/auth'

const vazio = { template: '<div />' }

async function montar(componente, caminho, { perfil = 'Colaborador', trocarSenha = false, email = 'colaborador.demo@nexmeet.com' } = {}) {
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
    expect(wrapper.find('[data-testid="link-demo"]').exists()).toBe(false)
  })

  it('para conta demo mostra o link de demonstração', async () => {
    const { wrapper } = await montar(RecuperarSenhaView, '/recuperar-senha')
    await wrapper.find('#email').setValue('admin.demo@nexmeet.com')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="link-demo"]').exists()).toBe(true)
  })
})

describe('RedefinirSenhaView', () => {
  it('link inválido mostra aviso e oferece novo pedido', async () => {
    const { wrapper } = await montar(RedefinirSenhaView, '/redefinir-senha/lixo')
    expect(wrapper.find('[data-testid="link-invalido"]').exists()).toBe(true)
    expect(wrapper.find('form').exists()).toBe(false)
  })

  it('valida e redefine com link válido', async () => {
    const { token } = await solicitarRecuperacao('visitante.demo@nexmeet.com')
    const { wrapper } = await montar(RedefinirSenhaView, `/redefinir-senha/${token}`)
    await wrapper.find('form').trigger('submit')
    expect(wrapper.find('[data-testid="erro-nova"]').exists()).toBe(true)

    await wrapper.find('#nova').setValue('Demo@1234')
    await wrapper.find('#confirmar').setValue('Demo@1234')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="sucesso"]').exists()).toBe(true)
  })
})

describe('AlterarSenhaView', () => {
  beforeEach(() => localStorage.clear())

  it('não envia e mostra erros com o formulário vazio', async () => {
    const { wrapper } = await montar(AlterarSenhaView, '/alterar-senha')
    await wrapper.find('form').trigger('submit')
    expect(wrapper.find('[data-testid="erro-atual"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="erro-nova"]').exists()).toBe(true)
  })

  it('recusa senha atual incorreta', async () => {
    const { wrapper } = await montar(AlterarSenhaView, '/alterar-senha')
    await wrapper.find('#atual').setValue('errada123')
    await wrapper.find('#nova').setValue('NovaSenha#1')
    await wrapper.find('#confirmar').setValue('NovaSenha#1')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="erro-atual"]').text()).toBe('Senha atual incorreta.')
  })

  it('altera a senha e mostra confirmação', async () => {
    const { wrapper } = await montar(AlterarSenhaView, '/alterar-senha')
    await wrapper.find('#atual').setValue('Demo@1234')
    await wrapper.find('#nova').setValue('Demo@1234x')
    await wrapper.find('#confirmar').setValue('Demo@1234x')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="sucesso"]').exists()).toBe(true)
    // restaura a senha demo
    const { alterarSenha } = await import('../services/auth')
    await alterarSenha({ email: 'colaborador.demo@nexmeet.com', atual: 'Demo@1234x', nova: 'Demo@1234', confirmar: 'Demo@1234' })
  })

  it('no primeiro acesso mostra o aviso, libera o uso e vai para o início', async () => {
    const { wrapper, router, auth } = await montar(AlterarSenhaView, '/alterar-senha', {
      trocarSenha: true,
      email: 'primeiro.acesso.demo@nexmeet.com',
    })
    expect(wrapper.find('[data-testid="aviso-obrigatoria"]').exists()).toBe(true)
    await wrapper.find('#atual').setValue('Demo@1234')
    await wrapper.find('#nova').setValue('Definitiva#99')
    await wrapper.find('#confirmar').setValue('Definitiva#99')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(auth.trocarSenha).toBe(false)
    expect(router.currentRoute.value.name).toBe('home')
  })
})

describe('PerfilView', () => {
  it('mostra nome, e-mail e perfil do usuário logado', async () => {
    const { wrapper } = await montar(PerfilView, '/perfil', { perfil: 'Coordenador' })
    expect(wrapper.find('[data-testid="perfil-nome"]').text()).toBe('Fulano')
    expect(wrapper.find('[data-testid="perfil-email"]').text()).toBe('colaborador.demo@nexmeet.com')
    expect(wrapper.find('[data-testid="perfil-perfil"]').text()).toBe('Coordenador')
  })
})
