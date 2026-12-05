import { api, mensagemDeErro } from './api'
import { paraApi, paraRotulo } from './perfis'
import { validarUsuario } from './usuarios'

const daApi = (u) => ({ ...u, perfil: paraRotulo(u.perfil) })
const corpo = (d) => ({ nome: d.nome.trim(), email: d.email.trim().toLowerCase(), perfil: paraApi(d.perfil), setor: (d.setor || '').trim() })

function falha(e) {
  const texto = mensagemDeErro(e, 'Não foi possível salvar. Tente novamente.')
  return { erros: e.response?.status === 409 ? { email: texto } : { geral: texto } }
}

export const usuariosService = {
  async listar() {
    const todos = []
    for (let page = 1; ; page++) {
      const { data } = await api.get('/usuarios', { params: { page, page_size: 100 } })
      todos.push(...data.itens.map(daApi))
      if (!data.itens.length || todos.length >= data.total) return todos
    }
  },

  obter: async (id) => daApi((await api.get(`/usuarios/${id}`)).data),

  historico: async (id) => (await api.get(`/usuarios/${id}/historico`)).data,

  /** Cadastra com senha temporária (RF-06). Rejeita com `{ erros }`. */
  async criar(dados) {
    const erros = validarUsuario(dados, { usuarios: [] })
    if (Object.keys(erros).length) throw { erros }
    try {
      return daApi((await api.post('/usuarios', { ...corpo(dados), senha: dados.senha })).data)
    } catch (e) {
      throw falha(e)
    }
  },

  /** Edita nome, e-mail e perfil (RF-06, RN-12). Rejeita com `{ erros }`. */
  async editar(id, dados) {
    const erros = validarUsuario(dados, { usuarios: [], exigirSenha: false })
    if (Object.keys(erros).length) throw { erros }
    try {
      return daApi((await api.put(`/usuarios/${id}`, corpo(dados))).data)
    } catch (e) {
      throw falha(e)
    }
  },

  alterarStatus: async (id, ativo) => daApi((await api.patch(`/usuarios/${id}/ativar`, { ativo })).data),
}
