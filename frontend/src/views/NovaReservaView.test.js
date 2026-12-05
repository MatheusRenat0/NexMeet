import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises, RouterLinkStub } from '@vue/test-utils'
import NovaReservaView from './NovaReservaView.vue'
import DateField from '../components/DateField.vue'
import TimeField from '../components/TimeField.vue'
import SelectField from '../components/SelectField.vue'
import { api } from '../services/api'
import { formatarData } from '../services/mockData'
import { sala } from '../test/salaFalsa'

const push = vi.fn()
vi.mock('vue-router', () => ({
  useRouter: () => ({ push }),
  useRoute: () => ({ query: {}, params: {} }),
  RouterLink: { template: '<a><slot /></a>' },
}))

const SALAS = [sala({ id: 's1', capacidade: 4 }), sala({ id: 's2', nome: 'Sala Safira', status: 'manutencao' })]

function futuro(dias) {
  const d = new Date()
  d.setDate(d.getDate() + dias)
  return formatarData(d)
}

async function montar() {
  const w = mount(NovaReservaView, { global: { stubs: { RouterLink: RouterLinkStub } } })
  await flushPromises()
  return w
}

async function preencher(w, v) {
  if (v.titulo !== undefined) await w.find('#titulo').setValue(v.titulo)
  if (v.sala !== undefined) await w.findComponent(SelectField).setValue(v.sala)
  if (v.data !== undefined) await w.findComponent(DateField).setValue(v.data)
  if (v.inicio !== undefined) await w.findAllComponents(TimeField)[0].setValue(v.inicio)
  if (v.fim !== undefined) await w.findAllComponents(TimeField)[1].setValue(v.fim)
  if (v.participantes !== undefined) await w.find('#participantes').setValue(String(v.participantes))
  await flushPromises()
}

const enviar = async (w) => {
  await w.find('form').trigger('submit')
  await flushPromises()
}

const VALIDA = { titulo: 'Reunião', sala: 's1', data: futuro(10), inicio: '13:00', fim: '14:00', participantes: 3 }

describe('NovaReservaView', () => {
  let post
  beforeEach(() => {
    push.mockReset()
    vi.restoreAllMocks()
    vi.spyOn(api, 'get').mockImplementation((url) => {
      if (url === '/salas') return Promise.resolve({ data: { itens: SALAS, total: 2 } })
      if (url === '/configuracoes/horario') return Promise.resolve({ data: { abertura: '08:00:00', fechamento: '18:00:00' } })
      if (url === '/feriados') return Promise.resolve({ data: [{ id: 'f', data: futuro(20), descricao: 'Aniversário' }] })
      return Promise.resolve({ data: [{ inicio: '09:00', fim: '10:00', status: 'confirmada' }] })
    })
    post = vi.spyOn(api, 'post').mockResolvedValue({ data: [] })
  })

  it('não envia e mostra erros com o formulário vazio', async () => {
    const w = await montar()
    await enviar(w)
    for (const c of ['titulo', 'salaId', 'participantes']) expect(w.find(`[data-testid="erro-${c}"]`).exists()).toBe(true)
    expect(post).not.toHaveBeenCalled()
  })

  it('avisa capacidade excedida e feriado antes de enviar', async () => {
    const w = await montar()
    await preencher(w, { ...VALIDA, participantes: 9, data: futuro(20) })
    await enviar(w)
    expect(w.find('[data-testid="erro-participantes"]').text()).toContain('4')
    expect(w.find('[data-testid="erro-data"]').text()).toContain('Aniversário')
    expect(post).not.toHaveBeenCalled()
  })

  it('mostra os horários ocupados da sala escolhida', async () => {
    const w = await montar()
    await preencher(w, { sala: 's1' })
    expect(w.find('[data-testid="ocupado"]').text()).toContain('09:00')
  })

  it('envia a reserva com os convidados e volta ao calendário', async () => {
    const w = await montar()
    await preencher(w, VALIDA)
    await w.find('#convidado-nome').setValue('Bia')
    await w.find('#convidado-email').setValue('BIA@x.com')
    await w.find('[data-testid="adicionar-convidado"]').trigger('click')
    await enviar(w)
    expect(post).toHaveBeenCalledWith('/reservas', {
      sala_id: 's1', motivo: 'Reunião', data: futuro(10), inicio: '13:00', fim: '14:00',
      qtd_participantes: 3, participantes: [{ nome: 'Bia', email: 'bia@x.com' }],
      recorrencia: null, repetir_ate: null,
    })
    expect(push).toHaveBeenCalledWith({ path: '/calendario', query: { data: futuro(10) } })
  })

  it('mostra o conflito informado pela API', async () => {
    post.mockRejectedValue({ response: { status: 409, data: { detail: 'Conflito de horário' } } })
    const w = await montar()
    await preencher(w, VALIDA)
    await enviar(w)
    expect(w.find('[data-testid="erro-geral"]').text()).toContain('Conflito')
    expect(push).not.toHaveBeenCalled()
  })

  it('sala em manutenção aparece desabilitada', async () => {
    const w = await montar()
    await w.find('button#sala').trigger('click')
    const opcao = w.findAll('[data-testid="select-opcao"]').find((o) => o.text().includes('Safira'))
    expect(opcao.attributes('aria-disabled')).toBe('true')
  })
})
