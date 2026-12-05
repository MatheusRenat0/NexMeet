import axios from 'axios'

export const URL_BASE = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

export const api = axios.create({ baseURL: `${URL_BASE}/api/v1`, timeout: 15000 })

// A store de autenticação registra aqui como ler e atualizar a sessão (evita import circular).
let sessao = null
export function configurarSessao(ganchos) {
  sessao = ganchos
}

api.interceptors.request.use((config) => {
  const token = sessao?.tokens().access
  if (token && !config.headers.Authorization) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Uma única renovação por vez: o refresh token é rotacionado e só vale uma vez.
let renovando = null
function renovar() {
  renovando ??= axios
    .post(`${URL_BASE}/api/v1/auth/refresh`, { refresh_token: sessao.tokens().refresh })
    .then((r) => sessao.renovada(r.data))
    .finally(() => (renovando = null))
  return renovando
}

const SEM_RENOVACAO = ['/auth/login', '/auth/logout']

api.interceptors.response.use(undefined, async (erro) => {
  const { config, response } = erro
  if (response?.status !== 401 || !sessao?.tokens().refresh || config._repetida || SEM_RENOVACAO.includes(config.url)) {
    throw erro
  }
  try {
    await renovar()
  } catch (falha) {
    // Só encerra a sessão se o servidor recusou; falha de rede não desloga.
    if (falha.response?.status === 401) sessao.expirada()
    throw erro
  }
  delete config.headers.Authorization
  config._repetida = true
  return api(config)
})

/** Mensagem legível de um erro da API. */
export function mensagemDeErro(erro, padrao) {
  const detalhe = erro?.response?.data?.detail
  return typeof detalhe === 'string' ? detalhe : padrao
}
