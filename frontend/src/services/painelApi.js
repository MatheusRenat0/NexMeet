import { api } from './api'

const dados = async (chamada) => (await chamada).data

export const dashboardService = {
  base: (params) => dados(api.get('/dashboard/base', { params })),
}

export const relatoriosService = {
  /** Baixa o relatório com os filtros da tela. `formato`: 'xlsx' ou 'pdf'. */
  async baixar(formato, periodo, filtros) {
    const usados = Object.fromEntries(Object.entries(filtros).filter(([, v]) => v))
    let resposta
    try {
      resposta = await api.get(`/relatorios/reservas.${formato}`, {
        params: { ...periodo, ...usados },
        responseType: 'blob',
        timeout: 60000,
      })
    } catch (e) {
      // Com responseType blob, a mensagem de erro também chega como blob.
      const texto = await e.response?.data?.text?.().catch(() => '')
      if (texto) e.response.data = JSON.parse(texto)
      throw e
    }
    const link = document.createElement('a')
    link.href = URL.createObjectURL(resposta.data)
    link.download = `reservas_${periodo.de}_${periodo.ate}.${formato}`
    link.click()
    URL.revokeObjectURL(link.href)
  },
}

export const auditoriaService = {
  listar: (params) => dados(api.get('/auditoria', { params })),
}

export const notificacoesService = {
  listar: () => dados(api.get('/notificacoes')),
  ler: (id) => api.patch(`/notificacoes/${id}/lida`),
  lerTodas: () => api.patch('/notificacoes/lidas'),
}
