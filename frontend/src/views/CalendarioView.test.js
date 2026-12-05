import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises, RouterLinkStub } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import CalendarioView from './CalendarioView.vue'
import { api } from '../services/api'
import { useAuthStore } from '../stores/auth'
import { formatarData } from '../services/mockData'
import { reserva } from '../test/reservaFalsa'

vi.mock('vue-router', () => ({ useRoute: () => ({ query: {} }), RouterLink: { template: '<a />' } }))

const HOJE = formatarData(new Date())

async function montar(lista = [reserva({ data: HOJE })], perfil = 'Colaborador') {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore().perfil = perfil
  vi.spyOn(api, 'get').mockResolvedValue({ data: lista })
  const w = mount(CalendarioView, { global: { plugins: [pinia], stubs: { RouterLink: RouterLinkStub } } })
  await flushPromises()
  return w
}

describe('CalendarioView', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it('busca o mês atual e lista as reservas de hoje, sem as canceladas', async () => {
    const w = await montar([reserva({ data: HOJE }), reserva({ id: 'r2', data: HOJE, status: 'cancelada' })])
    const hoje = new Date()
    const total = new Date(hoje.getFullYear(), hoje.getMonth() + 1, 0).getDate()
    expect(w.findAll('[data-testid="dia"]')).toHaveLength(total)
    expect(w.findAll('[data-testid="reserva-dia"]')).toHaveLength(1)
    expect(api.get.mock.calls[0][1].params.de.endsWith('-01')).toBe(true)
  })

  it('recarrega ao mudar de mês e mostra estado vazio', async () => {
    const w = await montar([])
    await w.find('button[aria-label="Próximo mês"]').trigger('click')
    await flushPromises()
    expect(api.get).toHaveBeenCalledTimes(2)
    expect(w.find('[data-testid="dia-vazio"]').exists()).toBe(true)
  })

  it('só mostra as ações que a API permite e não oferece reserva ao visitante', async () => {
    const w = await montar([reserva({ data: HOJE })], 'Visitante')
    expect(w.find('[data-testid="nova-reserva"]').exists()).toBe(false)
    for (const a of ['editar', 'cancelar-reserva', 'aprovar']) expect(w.find(`[data-testid="${a}"]`).exists()).toBe(false)
  })

  it('cancela a série só depois de confirmar', async () => {
    const del = vi.spyOn(api, 'delete').mockResolvedValue({})
    const w = await montar([reserva({ data: HOJE, pode_alterar: true, em_serie: true })])
    await w.find('[data-testid="cancelar-reserva"]').trigger('click')
    expect(del).not.toHaveBeenCalled()
    await w.find('[data-testid="serie"]').setValue(true)
    await w.find('[data-testid="confirmar"]').trigger('click')
    await flushPromises()
    expect(del).toHaveBeenCalledWith('/reservas/r1', { params: { serie: true } })
  })

  it('aprova uma reserva pendente', async () => {
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: {} })
    const w = await montar([reserva({ data: HOJE, status: 'pendente', pode_aprovar: true })], 'Coordenador')
    await w.find('[data-testid="aprovar"]').trigger('click')
    await w.find('[data-testid="confirmar"]').trigger('click')
    await flushPromises()
    expect(patch).toHaveBeenCalledWith('/reservas/r1/aprovar', null, { params: { serie: false } })
  })
})
