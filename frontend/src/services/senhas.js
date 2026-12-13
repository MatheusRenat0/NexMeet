import { SENHA_MINIMA, senhaSemLetraENumero, MSG_LETRA_E_NUMERO } from './usuarios'

/**
 * Validação de UX da nova senha (RF-04, RF-05). A regra oficial vem do backend.
 * @param {{atual?: string, nova: string, confirmar: string}} dados
 * @param {{exigirAtual?: boolean}} opcoes - na recuperação por link não há senha atual
 * @returns {Object} mapa campo -> mensagem; vazio quando válido
 */
export function validarNovaSenha(dados, { exigirAtual = false } = {}) {
  const erros = {}
  const { atual = '', nova = '', confirmar = '' } = dados

  if (exigirAtual && !atual) erros.atual = 'Informe a senha atual.'

  if (!nova) erros.nova = 'Informe a nova senha.'
  else if (nova.length < SENHA_MINIMA) erros.nova = `A senha deve ter ao menos ${SENHA_MINIMA} caracteres.`
  else if (senhaSemLetraENumero(nova)) erros.nova = MSG_LETRA_E_NUMERO
  else if (exigirAtual && nova === atual) erros.nova = 'A nova senha deve ser diferente da atual.'

  if (!erros.nova && confirmar !== nova) erros.confirmar = 'As senhas não conferem.'

  return erros
}
