import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import ConfiguracoesView from './ConfiguracoesView.vue'
import { api } from '../services/api'

async function montar() {
  const w = mount(ConfiguracoesView)
  await flushPromises()
  return w
}

describe('ConfiguracoesView', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.spyOn(api, 'get').mockImplementation((url) =>
      Promise.resolve({
        data: url === '/feriados' ? [{ id: 'f1', data: '2030-12-25', descricao: 'Natal' }] : { abertura: '08:00:00', fechamento: '18:00:00' },
      }),
    )
  })

  it('salva o horário e remove um feriado', async () => {
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: { abertura: '08:00:00', fechamento: '18:00:00' } })
    const del = vi.spyOn(api, 'delete').mockResolvedValue({})
    const w = await montar()
    expect(w.find('[data-testid="feriado"]').text()).toContain('25/12/2030')
    await w.find('[data-testid="form-horario"]').trigger('submit')
    await flushPromises()
    expect(put).toHaveBeenCalledWith('/configuracoes/horario', { abertura: '08:00', fechamento: '18:00' })
    await w.find('[data-testid="remover"]').trigger('click')
    await flushPromises()
    expect(del).toHaveBeenCalledWith('/feriados/f1')
    expect(w.findAll('[data-testid="feriado"]')).toHaveLength(0)
  })

  it('exige data e descrição para o feriado', async () => {
    const post = vi.spyOn(api, 'post')
    const w = await montar()
    await w.find('[data-testid="form-feriado"]').trigger('submit')
    expect(w.find('[data-testid="erro-api"]').text()).toContain('Informe')
    expect(post).not.toHaveBeenCalled()
  })
})
