const linha = (extra) => ({
  sala_id: 's1', sala: 'Sala Aurora', escritorio: 'Matriz', andar: '1º andar', organizador: 'Ana', setor: 'Comercial',
  motivo: 'Demo para cliente', data: '2030-01-07', hora: 10, minutos: 60, status: 'confirmada', ...extra,
})
const sala = (id, nome, escritorio) => ({ id, nome, escritorio, andar: '1º andar' })

export const base = {
  dias_uteis: 10,
  horas_por_dia: 10,
  salas: [sala('s1', 'Sala Aurora', 'Matriz'), sala('s2', 'Sala Atlântico', 'Filial'), sala('s3', 'Sala Cedro', 'Filial')],
  reservas: [
    linha({ id: 1 }),
    linha({ id: 2, motivo: 'Daily do time', minutos: 120 }),
    linha({ id: 3, sala_id: 's2', sala: 'Sala Atlântico', escritorio: 'Filial', organizador: 'Bia', setor: 'Financeiro', motivo: 'Almoço', data: '2030-01-08', hora: 14, status: 'pendente' }),
    linha({ id: 4, status: 'cancelada' }),
  ],
}
