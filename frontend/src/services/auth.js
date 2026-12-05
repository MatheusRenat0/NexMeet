import { buscarContaDemo, senhaDemo, definirSenhaDemo } from './contasDemo'
import { validarNovaSenha } from './senhas'

// RF-04: o link de recuperação vale 30 minutos.
export const VALIDADE_RECUPERACAO_MIN = 30

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const recuperacoes = new Map() // token -> { email, expiraEm }

function novoToken() {
  return `rec-${Math.random().toString(36).slice(2)}${Date.now().toString(36)}`
}

/**
 * Pede o link de recuperação. Sempre responde "enviado" para não revelar se o e-mail
 * existe. Como não há envio de e-mail (N-06), o token é devolvido só para a demonstração.
 */
export function solicitarRecuperacao(email, agora = Date.now()) {
  const alvo = (email || '').trim().toLowerCase()
  if (!alvo) return Promise.reject({ erros: { email: 'Informe o e-mail.' } })
  if (!EMAIL.test(alvo)) return Promise.reject({ erros: { email: 'Informe um e-mail válido.' } })

  const conta = buscarContaDemo(alvo)
  if (!conta) return Promise.resolve({ enviado: true })

  const token = novoToken()
  recuperacoes.set(token, { email: conta.email, expiraEm: agora + VALIDADE_RECUPERACAO_MIN * 60_000 })
  return Promise.resolve({ enviado: true, token })
}

/** @returns {'ok'|'invalido'|'expirado'} */
export function verificarTokenRecuperacao(token, agora = Date.now()) {
  const reg = recuperacoes.get(token)
  if (!reg) return 'invalido'
  return agora > reg.expiraEm ? 'expirado' : 'ok'
}

/** Define a nova senha a partir do link. Rejeita com `{ erros }`. */
export function redefinirSenha({ token, nova, confirmar }, agora = Date.now()) {
  const situacao = verificarTokenRecuperacao(token, agora)
  if (situacao === 'invalido') return Promise.reject({ erros: { geral: 'Link inválido. Peça um novo.' } })
  if (situacao === 'expirado') return Promise.reject({ erros: { geral: 'Link expirado. Peça um novo.' } })

  const erros = validarNovaSenha({ nova, confirmar })
  if (Object.keys(erros).length) return Promise.reject({ erros })

  const { email } = recuperacoes.get(token)
  definirSenhaDemo(email, nova)
  recuperacoes.delete(token) // uso único
  return Promise.resolve({ ok: true })
}

/** Alteração de senha de quem já está logado (RF-05). Rejeita com `{ erros }`. */
export function alterarSenha({ email, atual, nova, confirmar }) {
  const erros = validarNovaSenha({ atual, nova, confirmar }, { exigirAtual: true })
  const vigente = senhaDemo(email)
  // Contas fora do mock (ex.: admin da API) não têm senha conhecida aqui: o backend validará.
  if (!erros.atual && vigente !== undefined && atual !== vigente) erros.atual = 'Senha atual incorreta.'
  if (Object.keys(erros).length) return Promise.reject({ erros })

  definirSenhaDemo(email, nova)
  return Promise.resolve({ ok: true })
}
