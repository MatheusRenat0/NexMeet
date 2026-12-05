import { salas, proximasReservas, indicadores, rankingSalas, reservas } from './mockData'
import { validarReserva } from './reservas'

// Interface assíncrona estável: ao integrar a API, só o corpo destas funções muda.
const resolver = (valor) => Promise.resolve(structuredClone(valor))

// Salas fictícias usadas só pelas reservas simuladas (calendário e nova reserva).
export const salasDemoService = {
  listar: () => resolver(salas),
}

export const dashboardService = {
  indicadores: () => resolver(indicadores),
  proximasReservas: () => resolver(proximasReservas),
  rankingSalas: () => resolver(rankingSalas),
}

export const reservasService = {
  listar: () => resolver(reservas),

  /**
   * Cria uma reserva (simulada, em memória). Rejeita com `{ erros }` se inválida.
   * RN-06: sala executiva fica "pendente" até aprovação.
   */
  criar(dados, responsavel) {
    const erros = validarReserva(dados, { salas, reservas })
    if (Object.keys(erros).length) return Promise.reject({ erros })

    const sala = salas.find((s) => s.id === Number(dados.salaId))
    const nova = {
      id: Math.max(0, ...reservas.map((r) => r.id)) + 1,
      titulo: dados.titulo.trim(),
      salaId: sala.id,
      data: dados.data,
      inicio: dados.inicio,
      fim: dados.fim,
      participantes: Number(dados.participantes),
      responsavel,
      status: sala.executiva ? 'pendente' : 'confirmada',
    }
    reservas.push(nova)
    return resolver(nova)
  },
}

export { usuariosService } from './usuariosApi'
export { salasService } from './salasApi'
