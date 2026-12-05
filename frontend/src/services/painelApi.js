import { api } from './api'

const dados = async (chamada) => (await chamada).data

export const dashboardService = {
  kpis: (params) => dados(api.get('/dashboard/kpis', { params })),
  ranking: (params) => dados(api.get('/dashboard/ranking-salas', { params })),
  picos: (params) => dados(api.get('/dashboard/picos', { params })),
}

export const notificacoesService = {
  listar: () => dados(api.get('/notificacoes')),
  ler: (id) => api.patch(`/notificacoes/${id}/lida`),
  lerTodas: () => api.patch('/notificacoes/lidas'),
}
