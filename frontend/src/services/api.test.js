import { describe, it, expect, vi, afterEach } from 'vitest'
import axios from 'axios'
import { api, configurarSessao } from './api'

const recusa = (config) => Promise.reject({ config, response: { status: 401 } })

describe('cliente da API', () => {
  afterEach(() => vi.restoreAllMocks())

  it('em 401, renova o token uma vez e repete as requisições', async () => {
    let access = 'velho'
    configurarSessao({
      tokens: () => ({ access, refresh: 'r' }),
      renovada: (d) => (access = d.access_token),
      expirada: vi.fn(),
    })
    const post = vi.spyOn(axios, 'post').mockResolvedValue({ data: { access_token: 'novo' } })
    api.defaults.adapter = (c) =>
      c.headers.Authorization === 'Bearer novo' ? Promise.resolve({ data: 'ok', config: c }) : recusa(c)

    const respostas = await Promise.all([api.get('/a'), api.get('/b')])
    expect(respostas.map((r) => r.data)).toEqual(['ok', 'ok'])
    expect(post).toHaveBeenCalledTimes(1)
  })

  it('encerra a sessão se a renovação for recusada', async () => {
    const expirada = vi.fn()
    configurarSessao({ tokens: () => ({ access: 'x', refresh: 'r' }), renovada: vi.fn(), expirada })
    vi.spyOn(axios, 'post').mockRejectedValue({ response: { status: 401 } })
    api.defaults.adapter = recusa
    await expect(api.get('/a')).rejects.toBeTruthy()
    expect(expirada).toHaveBeenCalled()
  })
})
