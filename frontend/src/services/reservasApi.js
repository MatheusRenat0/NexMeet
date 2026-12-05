import { api } from './api'

const dados = async (chamada) => (await chamada).data
const hm = (t) => t.slice(0, 5)
const horarioDaApi = (h) => ({ inicio: hm(h.abertura), fim: hm(h.fechamento) })

export const reservasService = {
  listar: (params) => dados(api.get('/reservas', { params })),
  obter: (id) => dados(api.get(`/reservas/${id}`)),
  setores: () => dados(api.get('/setores')),
  criar: (corpo) => dados(api.post('/reservas', corpo)),
  editar: (id, corpo) => dados(api.put(`/reservas/${id}`, corpo)),
  cancelar: (id, serie = false) => api.delete(`/reservas/${id}`, { params: { serie } }),
  aprovar: (id, serie = false) => dados(api.patch(`/reservas/${id}/aprovar`, null, { params: { serie } })),
  reprovar: (id, serie = false) => dados(api.patch(`/reservas/${id}/reprovar`, null, { params: { serie } })),
  disponibilidade: (salaId, data) => dados(api.get(`/salas/${salaId}/disponibilidade`, { params: { data } })),
}

export const configuracoesService = {
  horario: async () => horarioDaApi(await dados(api.get('/configuracoes/horario'))),
  salvarHorario: async ({ inicio, fim }) =>
    horarioDaApi(await dados(api.put('/configuracoes/horario', { abertura: inicio, fechamento: fim }))),
  feriados: () => dados(api.get('/feriados')),
  criarFeriado: (feriado) => dados(api.post('/feriados', feriado)),
  excluirFeriado: (id) => api.delete(`/feriados/${id}`),
}
