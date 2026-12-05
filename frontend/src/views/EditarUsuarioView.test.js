import { describe, it, expect, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import EditarUsuarioView from './EditarUsuarioView.vue'
import { useAuthStore } from '../stores/auth'
import { instalarApiFalsa } from '../test/apiFalsa'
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
  let falsa
  beforeEach(() => {
    localStorage.clear()
    falsa = instalarApiFalsa()
  })

  it('carrega os dados atuais do usuário no formulário', async () => {
    const { wrapper } = await montar('u4')
    expect(wrapper.find('#nome').element.value).toBe('Carlos Lima')
    expect(wrapper.find('#email').element.value).toBe('carlos.lima@empresa.com')
    expect(wrapper.find('[data-testid="status"]').text()).toBe('Ativo')
  })

  it('usuário inexistente mostra aviso', async () => {
    const { wrapper } = await montar('nada')
    expect(wrapper.find('[data-testid="nao-encontrado"]').exists()).toBe(true)
    expect(wrapper.find('form').exists()).toBe(false)
  })

  it('mostra erros inline e não salva com dados inválidos', async () => {
    const { wrapper, router } = await montar('u2')
    await wrapper.find('#nome').setValue('')
    await wrapper.find('#email').setValue('invalido')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="erro-nome"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="erro-email"]').exists()).toBe(true)
    expect(router.currentRoute.value.path).toBe('/usuarios/u2/editar')
  })

  it('recusa e-mail que já pertence a outro usuário', async () => {
    const { wrapper } = await montar('u5')
    await wrapper.find('#email').setValue('ana.souza@empresa.com')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(wrapper.find('[data-testid="erro-email"]').text()).toMatch(/Já existe/)
  })

  it('salva pela API e volta para a lista', async () => {
    const { wrapper, router } = await montar('u6')
    await wrapper.find('#nome').setValue('Juliana Matos Souza')
    await wrapper.find('form').trigger('submit')
    await flushPromises()
    expect(falsa.put).toHaveBeenCalledWith('/usuarios/u6', { nome: 'Juliana Matos Souza', email: 'juliana.matos@empresa.com', perfil: 'colaborador', setor: '' })
    expect(router.currentRoute.value.path).toBe('/usuarios')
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
