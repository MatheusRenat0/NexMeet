import { describe, it, expect, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import EditarUsuarioView from './EditarUsuarioView.vue'
import { useAuthStore } from '../stores/auth'
import { usuariosService } from '../services'
import { validarUsuario } from '../services/usuarios'

const vazio = { template: '<div />' }

async function montar(id) {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.token = 'tok'
  auth.nome = 'Admin Demo'
  auth.perfil = 'Administrador'
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/usuarios', name: 'usuarios', component: vazio },
      { path: '/usuarios/:id/editar', component: EditarUsuarioView },
    ],
  })
  router.push(`/usuarios/${id}/editar`)
  await router.isReady()
  const wrapper = mount(EditarUsuarioView, { global: { plugins: [pinia, router] } })
  await flushPromises()
  return { wrapper, router }
}

describe('EditarUsuarioView', () => {
  beforeEach(() => localStorage.clear())

  it('carrega os dados atuais do usuário no formulário', async () => {
    const { wrapper } = await montar(3)
    expect(wrapper.find('#nome').element.value).toBe('Carlos Lima')
    expect(wrapper.find('#email').element.value).toBe('carlos.lima@empresa.com')
    expect(wrapper.find('[data-testid="status"]').text()).toBe('Ativo')
  })

  it('usuário inexistente mostra aviso', async () => {
    const { wrapper } = await montar(9999)
    expect(wrapper.find('[data-testid="nao-encontrado"]').exists()).toBe(true)
    expect(wrapper.find('form').exists()).toBe(false)
  })

  it('mostra erros inline e não salva com dados inválidos', async () => {
    const { wrapper, router } = await montar(4)
    await wrapper.find('#nome').setValue('')
    await wrapper.find('#email').setValue('invalido')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="erro-nome"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="erro-email"]').exists()).toBe(true)
    expect(router.currentRoute.value.path).toBe('/usuarios/4/editar')
  })

  it('recusa e-mail que já pertence a outro usuário', async () => {
    const { wrapper } = await montar(5)
    await wrapper.find('#email').setValue('ana.souza@empresa.com')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="erro-email"]').text()).toMatch(/Já existe/)
  })

  it('salva, volta para a lista e registra no histórico com o autor', async () => {
    const { wrapper, router } = await montar(8)
    await wrapper.find('#nome').setValue('Juliana Matos Souza')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/usuarios')
    const h = await usuariosService.historico(8)
    expect(h[0].descricao).toContain('Juliana Matos Souza')
    expect(h[0].autor).toBe('Admin Demo')
  })
})

describe('usuariosService.editar e histórico', () => {
  it('registra a mudança de perfil (RN-12) e mantém e-mail próprio sem erro de duplicidade', async () => {
    await usuariosService.editar(12, { nome: 'Fernanda Dias', email: 'fernanda.dias@empresa.com', perfil: 'Coordenador' }, 'Admin Demo')
    const h = await usuariosService.historico(12)
    expect(h).toHaveLength(1)
    expect(h[0].descricao).toBe('Perfil alterado de Colaborador para Coordenador')
    expect((await usuariosService.obter(12)).perfil).toBe('Coordenador')
  })

  it('sem mudanças não gera histórico', async () => {
    await usuariosService.editar(11, { nome: 'Diego Martins', email: 'diego.martins@empresa.com', perfil: 'Visitante' }, 'x')
    expect(await usuariosService.historico(11)).toHaveLength(0)
  })

  it('inativar e ativar entram no histórico, mais recente primeiro', async () => {
    await usuariosService.alterarStatus(9, 'Admin Demo')
    await usuariosService.alterarStatus(9, 'Admin Demo')
    const h = await usuariosService.historico(9)
    expect(h.map((x) => x.descricao)).toEqual(['Usuário ativado', 'Usuário inativado'])
  })

  it('rejeita perfil inválido', async () => {
    await expect(usuariosService.editar(10, { nome: 'Camila Rocha', email: 'camila.rocha@empresa.com', perfil: 'Root' }, 'x')).rejects.toHaveProperty('erros.perfil')
  })
})

describe('validarUsuario na edição', () => {
  const lista = [{ id: 1, email: 'a@x.com' }, { id: 2, email: 'b@x.com' }]

  it('ignora a senha quando exigirSenha é falso', () => {
    const e = validarUsuario({ nome: 'Fulano', email: 'a@x.com', perfil: 'Colaborador' }, { usuarios: lista, idAtual: 1, exigirSenha: false })
    expect(e).toEqual({})
  })

  it('continua exigindo a senha no cadastro', () => {
    const e = validarUsuario({ nome: 'Fulano', email: 'c@x.com', perfil: 'Colaborador' }, { usuarios: lista })
    expect(e.senha).toBeTruthy()
  })
})
