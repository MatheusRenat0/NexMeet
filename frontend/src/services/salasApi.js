import { api, URL_BASE } from './api'

const daApi = (s) => ({ ...s, fotos: s.fotos.map((f) => ({ ...f, src: `${URL_BASE}${f.url}` })) })
const um = async (chamada) => daApi((await chamada).data)

export const salasService = {
  async listar() {
    const todas = []
    for (let page = 1; ; page++) {
      const { data } = await api.get('/salas', { params: { page, page_size: 100 } })
      todas.push(...data.itens.map(daApi))
      if (!data.itens.length || todas.length >= data.total) return todas
    }
  },
  recursos: async () => (await api.get('/recursos')).data,
  obter: (id) => um(api.get(`/salas/${id}`)),
  criar: (dados) => um(api.post('/salas', dados)),
  editar: (id, dados) => um(api.put(`/salas/${id}`, dados)),
  manutencao: (id, em_manutencao) => um(api.patch(`/salas/${id}/manutencao`, { em_manutencao })),
  ativar: (id, ativa) => um(api.patch(`/salas/${id}/ativar`, { ativa })),
  excluir: (id) => api.delete(`/salas/${id}`),
  manutencoes: async (id) => (await api.get(`/salas/${id}/manutencoes`)).data,
  agendarManutencao: async (id, periodo) => (await api.post(`/salas/${id}/manutencoes`, periodo)).data,
  removerManutencao: (id, manutencaoId) => api.delete(`/salas/${id}/manutencoes/${manutencaoId}`),
  adicionarFoto(id, arquivo) {
    const corpo = new FormData()
    corpo.append('arquivo', arquivo)
    return um(api.post(`/salas/${id}/fotos`, corpo))
  },
  removerFoto: (id, fotoId) => um(api.delete(`/salas/${id}/fotos/${fotoId}`)),
}

/** Validação de UX; a regra oficial é do backend. */
export function validarSala({ nome, capacidade, localizacao }) {
  const erros = {}
  if ((nome || '').trim().length < 2) erros.nome = 'Informe o nome da sala.'
  const n = Number(capacidade)
  if (!Number.isInteger(n) || n < 1) erros.capacidade = 'Informe a capacidade (número inteiro maior que zero).'
  if ((localizacao || '').trim().length < 2) erros.localizacao = 'Informe a localização.'
  return erros
}
