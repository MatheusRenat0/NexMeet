import { proximasReservas, indicadores, rankingSalas } from './mockData'

// Interface assíncrona estável: ao integrar a API, só o corpo destas funções muda.
const resolver = (valor) => Promise.resolve(structuredClone(valor))

export const dashboardService = {
  indicadores: () => resolver(indicadores),
  proximasReservas: () => resolver(proximasReservas),
  rankingSalas: () => resolver(rankingSalas),
}

export { usuariosService } from './usuariosApi'
export { salasService } from './salasApi'
export { reservasService, configuracoesService } from './reservasApi'
