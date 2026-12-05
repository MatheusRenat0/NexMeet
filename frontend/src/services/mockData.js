// DADOS SIMULADOS — substituir pela API real quando o dashboard for integrado (etapa 8).
export const proximasReservas = [
  { id: 101, titulo: 'Planejamento semanal', sala: 'Sala Aurora', inicio: '09:00', fim: '10:00', responsavel: 'Ana Souza' },
  { id: 102, titulo: 'Demo para cliente', sala: 'Sala Atlântico', inicio: '10:30', fim: '12:00', responsavel: 'Carlos Lima' },
  { id: 103, titulo: 'Entrevista técnica', sala: 'Sala Cedro', inicio: '14:00', fim: '15:00', responsavel: 'Marina Alves' },
  { id: 104, titulo: 'Treinamento de onboarding', sala: 'Auditório Nex', inicio: '15:30', fim: '17:30', responsavel: 'Paulo Reis' },
]

export const indicadores = {
  reservasHoje: 14,
  taxaOcupacao: 68,
  salasDisponiveis: 3,
  pendentesAprovacao: 2,
}

export const rankingSalas = [
  { nome: 'Sala Atlântico', reservas: 42 },
  { nome: 'Sala Aurora', reservas: 36 },
  { nome: 'Auditório Nex', reservas: 25 },
  { nome: 'Sala Horizonte', reservas: 19 },
  { nome: 'Sala Cedro', reservas: 11 },
]

// Data local no formato AAAA-MM-DD.
export function formatarData(d) {
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${mm}-${dd}`
}
