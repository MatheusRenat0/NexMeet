import { vi } from 'vitest'
import { api } from '../services/api'

const NOMES = ['Ana Souza', 'Bruno Teixeira', 'Camila Rocha', 'Carlos Lima', 'Diego Martins', 'Juliana Matos']

/** Substitui os métodos do cliente HTTP por um cadastro em memória. */
export function instalarApiFalsa() {
  const usuarios = NOMES.map((nome, i) => ({
    id: `u${i + 1}`,
    nome,
    email: `${nome.toLowerCase().replace(' ', '.')}@empresa.com`,
    perfil: i === 4 ? 'visitante' : 'colaborador',
    ativo: i !== 2,
    trocar_senha: false,
  }))
  const achar = (url) => usuarios.find((u) => u.id === url.split('/')[2])
  const ok = (data) => Promise.resolve({ data: structuredClone(data) })
  const erro = (status, detail) => Promise.reject({ response: { status, data: { detail } } })

  return {
    usuarios,
    get: vi.spyOn(api, 'get').mockImplementation((url) => {
      if (url === '/usuarios') return ok({ itens: usuarios, total: usuarios.length })
      if (url.endsWith('/historico')) return ok([])
      return achar(url) ? ok(achar(url)) : erro(404, 'Usuário não encontrado')
    }),
    post: vi.spyOn(api, 'post').mockImplementation((url, corpo) => ok({ id: 'novo', ...corpo })),
    put: vi.spyOn(api, 'put').mockImplementation((url, corpo) => ok({ ...achar(url), ...corpo })),
    patch: vi.spyOn(api, 'patch').mockImplementation((url, { ativo }) => ok(Object.assign(achar(url), { ativo }))),
  }
}
