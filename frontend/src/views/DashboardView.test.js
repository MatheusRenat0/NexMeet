import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import DashboardView from './DashboardView.vue'
import DateField from '../components/DateField.vue'
import SelectField from '../components/SelectField.vue'
import { api } from '../services/api'
import { useAuthStore } from '../stores/auth'
import { base } from '../test/baseFalsa'
import { reserva } from '../test/reservaFalsa'

async function montar(perfil) {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore().perfil = perfil
  const w = mount(DashboardView, { global: { plugins: [pinia] } })
  await flushPromises()
  return w
}

const total = (w) => w.findAll('[data-testid="kpi"]')[0].text()

describe('DashboardView', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
    vi.spyOn(api, 'get').mockImplementation((url) =>
      Promise.resolve({ data: url === '/dashboard/base' ? base : [reserva(), reserva({ id: 'r2', status: 'cancelada' })] }),
    )
  })

  it('mostra resumo, indicadores e tabelas ao administrador', async () => {
    const w = await montar('Administrador')
    expect(w.find('[data-testid="resumo"]').text()).toContain('3 reuniões')
    expect(w.findAll('[data-testid="kpi"]')).toHaveLength(7)
    expect(w.findAll('[data-testid="kpi-categoria"]')).toHaveLength(3)
    expect(w.findAll('[data-testid="organizador"]')).toHaveLength(2)
    expect(w.findAll('[data-testid="subutilizada"]')).toHaveLength(3)
    expect(w.findAll('[data-testid="reserva"]')).toHaveLength(1)
  })

  it('filtra sem nova consulta e limpa os filtros', async () => {
    const w = await montar('Administrador')
    const chamadas = api.get.mock.calls.length
    w.find('[data-testid="filtro-escritorio"]').findComponent(SelectField).vm.$emit('update:modelValue', 'Filial')
    await flushPromises()
    expect(total(w)).toContain('1')
    expect(w.findAll('[data-testid="organizador"]')).toHaveLength(1)
    await w.find('#f-busca').setValue('zzz')
    expect(w.find('[data-testid="resumo"]').text()).toContain('Nenhuma reserva')
    expect(api.get.mock.calls.length).toBe(chamadas)
    await w.find('[data-testid="limpar"]').trigger('click')
    await flushPromises()
    expect(w.findAll('[data-testid="organizador"]')).toHaveLength(2)
  })

  it('mudar o período consulta a API de novo', async () => {
    const w = await montar('Coordenador')
    w.findAllComponents(DateField)[0].vm.$emit('update:modelValue', '2020-01-01')
    await flushPromises()
    const consultas = api.get.mock.calls.filter((c) => c[0] === '/dashboard/base')
    expect(consultas.at(-1)[1].params.de).toBe('2020-01-01')
  })

  it('exporta com o período e os filtros da tela', async () => {
    URL.createObjectURL = vi.fn(() => 'blob:x')
    URL.revokeObjectURL = vi.fn()
    const clique = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    const w = await montar('Administrador')
    await w.find('#f-busca').setValue('aurora')
    await w.find('[data-testid="exportar-pdf"]').trigger('click')
    await flushPromises()
    const [url, opcoes] = api.get.mock.calls.at(-1)
    expect(url).toBe('/relatorios/reservas.pdf')
    expect(Object.keys(opcoes.params)).toEqual(['de', 'ate', 'busca'])
    expect(clique).toHaveBeenCalled()
  })

  it('mostra o motivo quando a exportação falha', async () => {
    const w = await montar('Administrador')
    api.get.mockRejectedValue({ response: { data: new Blob(['{"detail":"Reduza o período."}']) } })
    await w.find('[data-testid="exportar-xlsx"]').trigger('click')
    await vi.waitFor(() => expect(w.find('[data-testid="erro-api"]').text()).toContain('Reduza'))
  })

  it('coordenador vê o painel, mas não exporta', async () => {
    const w = await montar('Coordenador')
    expect(w.find('[data-testid="exportar-pdf"]').exists()).toBe(false)
  })

  it('colaborador vê só a agenda', async () => {
    const w = await montar('Colaborador')
    expect(w.find('[data-testid="filtros"]').exists()).toBe(false)
    expect(api.get.mock.calls.map((c) => c[0])).toEqual(['/reservas'])
  })
})
