import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import NotificacoesMenu from './NotificacoesMenu.vue'
import { api } from '../services/api'

const item = { id: 'n1', titulo: 'Reserva aprovada', mensagem: '"Demo" na Sala Aurora', criada_em: '2030-01-01T12:00:00Z', lida: false }

describe('NotificacoesMenu', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('mostra o contador e marca como lida ao clicar', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({ data: { itens: [item], nao_lidas: 1 } })
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({})
    const w = mount(NotificacoesMenu)
    await flushPromises()
    expect(w.find('[data-testid="contador"]').text()).toContain('1')
    await w.find('[data-testid="notificacao"]').trigger('click')
    await flushPromises()
    expect(patch).toHaveBeenCalledWith('/notificacoes/n1/lida')
    await w.find('[data-testid="ler-todas"]').trigger('click')
    expect(patch).toHaveBeenCalledWith('/notificacoes/lidas')
  })

  it('consulta periodicamente e para ao sair da tela', async () => {
    vi.useFakeTimers()
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: { itens: [], nao_lidas: 0 } })
    const w = mount(NotificacoesMenu)
    await vi.advanceTimersByTimeAsync(30000)
    expect(get).toHaveBeenCalledTimes(2)
    w.unmount()
    await vi.advanceTimersByTimeAsync(60000)
    expect(get).toHaveBeenCalledTimes(2)
    vi.useRealTimers()
  })
})
