import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises, RouterLinkStub } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import SalasView from './SalasView.vue'
import { api } from '../services/api'
import { useAuthStore } from '../stores/auth'
import { sala } from '../test/salaFalsa'

const SALAS = [sala(), sala({ id: 's2', nome: 'Sala Safira', status: 'manutencao' })]

async function montar(perfil = 'Colaborador') {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore().perfil = perfil
  const w = mount(SalasView, { global: { plugins: [pinia], stubs: { RouterLink: RouterLinkStub } } })
  await flushPromises()
  return w
}

const cartoes = (w) => w.findAll('[data-testid="sala"]')

describe('SalasView', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
    vi.spyOn(api, 'get').mockResolvedValue({ data: { itens: SALAS, total: SALAS.length } })
  })

  it('lista as salas da API', async () => {
    const w = await montar()
    expect(cartoes(w)).toHaveLength(2)
    expect(cartoes(w)[0].text()).toContain('TV')
  })

  it('filtra por nome e por status', async () => {
    const w = await montar()
    await w.find('input[type="search"]').setValue('aurora')
    expect(cartoes(w)).toHaveLength(1)
    await w.find('input[type="search"]').setValue('')
    await w.find('select').setValue('manutencao')
    expect(cartoes(w)[0].text()).toContain('Em manutenção')
  })

  it('só o administrador vê cadastrar e editar', async () => {
    expect((await montar()).find('[data-testid="editar"]').exists()).toBe(false)
    const admin = await montar('Administrador')
    expect(admin.find('[data-testid="nova-sala"]').exists()).toBe(true)
    expect(admin.findAll('[data-testid="editar"]')).toHaveLength(2)
  })

  it('mostra o erro da API', async () => {
    api.get.mockRejectedValue(new Error('rede'))
    const w = await montar()
    expect(w.find('[data-testid="erro-api"]').text()).toContain('carregar')
  })
})
