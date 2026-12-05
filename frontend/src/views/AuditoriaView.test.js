import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import AuditoriaView from './AuditoriaView.vue'
import SelectField from '../components/SelectField.vue'
import { api } from '../services/api'

const registro = { id: 'a1', data: '2030-01-01T12:00:00Z', usuario: 'Ana', entidade: 'reserva', acao: 'criacao', descricao: 'Reserva criada' }
const consultas = () => api.get.mock.calls.filter((c) => c[0] === '/auditoria').map((c) => c[1].params)

async function montar() {
  const w = mount(AuditoriaView)
  await flushPromises()
  return w
}

describe('AuditoriaView', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.spyOn(api, 'get').mockImplementation((url) =>
      Promise.resolve({ data: url === '/auditoria' ? { itens: [registro], total: 45 } : { itens: [], total: 0 } }),
    )
  })

  it('lista os registros e pagina', async () => {
    const w = await montar()
    expect(w.find('[data-testid="registro"]').text()).toContain('Reserva criada')
    expect(w.find('[data-testid="resumo"]').text()).toContain('página 1 de 3')
    await w.find('[data-testid="proxima"]').trigger('click')
    await flushPromises()
    expect(consultas().at(-1)).toEqual({ page: 2, page_size: 20 })
  })

  it('filtrar volta para a primeira página', async () => {
    const w = await montar()
    await w.find('[data-testid="proxima"]').trigger('click')
    w.findAllComponents(SelectField)[1].vm.$emit('update:modelValue', 'login')
    await flushPromises()
    expect(consultas().at(-1)).toEqual({ acao: 'login', page: 1, page_size: 20 })
  })
})
