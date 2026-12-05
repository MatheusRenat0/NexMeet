import { api } from './api'

const dados = async (chamada) => (await chamada).data

export const dashboardService = {
  base: (params) => dados(api.get('/dashboard/base', { params })),
}

export const notificacoesService = {
  listar: () => dados(api.get('/notificacoes')),
  ler: (id) => api.patch(`/notificacoes/${id}/lida`),
  lerTodas: () => api.patch('/notificacoes/lidas'),
}
