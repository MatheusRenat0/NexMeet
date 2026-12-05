import { api, mensagemDeErro } from './api'
import { validarNovaSenha } from './senhas'

// RF-04: o link de recuperação vale 30 minutos (aplicado pelo backend).
export const VALIDADE_RECUPERACAO_MIN = 30

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

/** A API sempre responde "enviado", para não revelar se o e-mail existe. */
export async function solicitarRecuperacao(email) {
  const alvo = (email || '').trim().toLowerCase()
  if (!alvo) throw { erros: { email: 'Informe o e-mail.' } }
  if (!EMAIL.test(alvo)) throw { erros: { email: 'Informe um e-mail válido.' } }
  await api.post('/auth/forgot-password', { email: alvo })
}

/** Define a nova senha a partir do link. Rejeita com `{ erros }`. */
export async function redefinirSenha({ token, nova, confirmar }) {
  const erros = validarNovaSenha({ nova, confirmar })
  if (Object.keys(erros).length) throw { erros }
  try {
    await api.post('/auth/reset-password', { token, nova })
  } catch (e) {
    throw { erros: { geral: mensagemDeErro(e, 'Não foi possível redefinir a senha.') } }
  }
}

/** Alteração de senha de quem já está logado (RF-05). Rejeita com `{ erros }`. */
export async function alterarSenha({ atual, nova, confirmar }) {
  const erros = validarNovaSenha({ atual, nova, confirmar }, { exigirAtual: true })
  if (Object.keys(erros).length) throw { erros }
  try {
    await api.put('/auth/change-password', { atual, nova })
  } catch (e) {
    const texto = mensagemDeErro(e, 'Não foi possível alterar a senha.')
    throw { erros: texto.startsWith('Senha atual') ? { atual: texto } : { geral: texto } }
  }
}
