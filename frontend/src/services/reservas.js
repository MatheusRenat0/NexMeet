import { formatarData } from './mockData'

// Valor usado até o horário configurado chegar da API (RN-02).
export const HORARIO_COMERCIAL = { inicio: '08:00', fim: '18:00' }

/**
 * Validação de UX no cliente. A regra oficial é aplicada pelo backend (N-03).
 * Conflito concorrente e feriados (RN-01, RN-03) são decididos pelo backend.
 * @returns {Object} mapa campo -> mensagem; vazio quando válido
 */
export function validarReserva(dados, { salas, reservas = [], horario = HORARIO_COMERCIAL }) {
  const erros = {}
  const { salaId, data, inicio, fim, participantes, titulo } = dados

  if (!titulo || !titulo.trim()) erros.titulo = 'Informe o motivo da reunião.'

  const sala = salas.find((s) => String(s.id) === String(salaId))
  if (!salaId) erros.salaId = 'Selecione uma sala.'
  else if (!sala) erros.salaId = 'Sala inválida.'
  else if (sala.status === 'manutencao') erros.salaId = 'Sala em manutenção não pode ser reservada.'

  if (!data) erros.data = 'Informe a data.'
  else if (data < formatarData(new Date())) erros.data = 'A data não pode estar no passado.'

  if (!inicio) erros.inicio = 'Informe o horário de início.'
  if (!fim) erros.fim = 'Informe o horário de término.'

  if (inicio && fim) {
    if (fim <= inicio) erros.fim = 'O término deve ser depois do início.'
    else if (inicio < horario.inicio || fim > horario.fim) {
      erros.inicio = `Reservas só podem ocorrer entre ${horario.inicio} e ${horario.fim}.`
    }
  }

  const qtd = Number(participantes)
  if (!participantes || !Number.isInteger(qtd) || qtd < 1) erros.participantes = 'Informe o número de participantes.'
  else if (sala && qtd > sala.capacidade) erros.participantes = `A sala comporta no máximo ${sala.capacidade} pessoas.`

  if (!erros.salaId && !erros.data && !erros.inicio && !erros.fim && sala) {
    const conflito = reservas.find(
      (r) => r.salaId === sala.id && r.data === data && r.status !== 'cancelada' && inicio < r.fim && fim > r.inicio,
    )
    if (conflito) erros.inicio = `Conflito com "${conflito.titulo}" (${conflito.inicio}–${conflito.fim}) nesta sala.`
  }

  return erros
}
