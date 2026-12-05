import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises, RouterLinkStub } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import CalendarioView from './CalendarioView.vue'
import SelectField from '../components/SelectField.vue'
import { api } from '../services/api'
import { useAuthStore } from '../stores/auth'
import { formatarData } from '../services/mockData'
import { reserva } from '../test/reservaFalsa'
import { sala } from '../test/salaFalsa'

vi.mock('vue-router', () => ({ useRoute: () => ({ query: {} }), RouterLink: { template: '<a />' } }))
// O desenho do calendário é da biblioteca; aqui testamos o que entregamos a ela.
vi.mock('@fullcalendar/vue3', () => ({ default: { name: 'FullCalendar', props: ['options'], template: '<div />' } }))

const HOJE = formatarData(new Date())

async function montar(lista = [reserva({ data: HOJE })], perfil = 'Colaborador') {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore().perfil = perfil
  vi.spyOn(api, 'get').mockImplementation((url) => {
    if (url === '/salas') return Promise.resolve({ data: { itens: [sala()], total: 1 } })
    if (url === '/configuracoes/horario') return Promise.resolve({ data: { abertura: '07:00:00', fechamento: '19:00:00' } })
    if (url === '/feriados') return Promise.resolve({ data: [] })
    if (url === '/setores') return Promise.resolve({ data: ['Comercial'] })
    return Promise.resolve({ data: lista })
  })
  const w = mount(CalendarioView, { global: { plugins: [pinia], stubs: { RouterLink: RouterLinkStub } } })
  await flushPromises()
  const opcoes = () => w.findComponent({ name: 'FullCalendar' }).props('options')
  opcoes().datesSet({ start: new Date(2030, 0, 1), end: new Date(2030, 1, 1), view: { type: 'dayGridMonth' } })
  await flushPromises()
  return { w, opcoes }
}

const chamadas = () => api.get.mock.calls.filter((c) => c[0] === '/reservas')
const clicar = async (w, id) => {
  await w.find(`[data-testid="${id}"]`).trigger('click')
  await flushPromises()
}

describe('CalendarioView', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it('busca o período visível, usa o horário configurado e oculta canceladas', async () => {
    const { w, opcoes } = await montar([reserva({ data: HOJE }), reserva({ id: 'r2', data: HOJE, status: 'cancelada' })])
    expect(chamadas().at(-1)[1].params).toEqual({ de: '2030-01-01', ate: '2030-01-31' })
    expect(opcoes().slotMinTime).toBe('07:00:00')
    expect(opcoes().events).toHaveLength(1)
    expect(w.findAll('[data-testid="reserva-dia"]')).toHaveLength(1)
  })

  it('filtra por sala', async () => {
    const { w } = await montar()
    w.findComponent(SelectField).vm.$emit('update:modelValue', 's1')
    await flushPromises()
    expect(chamadas().at(-1)[1].params.sala_id).toBe('s1')
  })

  it('filtra por setor', async () => {
    const { w } = await montar()
    w.findAllComponents(SelectField)[1].vm.$emit('update:modelValue', 'Comercial')
    await flushPromises()
    expect(chamadas().at(-1)[1].params.setor).toBe('Comercial')
  })

  it('não oferece reserva nem ações ao visitante', async () => {
    const { w } = await montar([reserva({ data: HOJE })], 'Visitante')
    expect(w.find('[data-testid="nova-reserva"]').exists()).toBe(false)
    expect(w.find('[data-testid="cancelar-reserva"]').exists()).toBe(false)
  })

  it('arrastar só grava depois de confirmar', async () => {
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: {} })
    const { w, opcoes } = await montar([reserva({ data: HOJE, pode_alterar: true })])
    const revert = vi.fn()
    const evento = { id: 'r1', start: new Date(2030, 0, 15, 14), end: new Date(2030, 0, 15, 15) }
    opcoes().eventDrop({ event: evento, revert })
    await flushPromises()
    expect(put).not.toHaveBeenCalled()
    await clicar(w, 'voltar')
    expect(revert).toHaveBeenCalledTimes(1)

    opcoes().eventDrop({ event: evento, revert })
    await flushPromises()
    await clicar(w, 'confirmar')
    expect(put).toHaveBeenCalledWith('/reservas/r1', expect.objectContaining({ data: '2030-01-15', inicio: '14:00', fim: '15:00', sala_id: 's1' }))
  })

  it('desfaz o arraste e mostra o motivo quando a API recusa', async () => {
    vi.spyOn(api, 'put').mockRejectedValue({ response: { data: { detail: 'Conflito de horário' } } })
    const { w, opcoes } = await montar([reserva({ data: HOJE, pode_alterar: true })])
    const revert = vi.fn()
    opcoes().eventDrop({ event: { id: 'r1', start: new Date(2030, 0, 15, 14), end: new Date(2030, 0, 15, 15) }, revert })
    await flushPromises()
    await clicar(w, 'confirmar')
    expect(revert).toHaveBeenCalled()
    expect(w.find('[data-testid="erro-api"]').text()).toContain('Conflito')
  })

  it('cancela a série só depois de confirmar', async () => {
    const del = vi.spyOn(api, 'delete').mockResolvedValue({})
    const { w } = await montar([reserva({ data: HOJE, pode_alterar: true, em_serie: true })])
    await clicar(w, 'cancelar-reserva')
    expect(del).not.toHaveBeenCalled()
    await w.find('[data-testid="serie"]').setValue(true)
    await clicar(w, 'confirmar')
    expect(del).toHaveBeenCalledWith('/reservas/r1', { params: { serie: true } })
  })

  it('aprova uma reserva pendente', async () => {
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: {} })
    const { w } = await montar([reserva({ data: HOJE, status: 'pendente', pode_aprovar: true })], 'Coordenador')
    await clicar(w, 'aprovar')
    await clicar(w, 'confirmar')
    expect(patch).toHaveBeenCalledWith('/reservas/r1/aprovar', null, { params: { serie: false } })
  })
})
