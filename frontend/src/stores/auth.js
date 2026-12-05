import { defineStore } from 'pinia'
import { api, configurarSessao } from '../services/api'
import { paraRotulo } from '../services/perfis'

const STORAGE_KEY = 'nexmeet_token'
const REFRESH_KEY = 'nexmeet_refresh'
const USER_KEY = 'nexmeet_user'
const CHAVES = [STORAGE_KEY, REFRESH_KEY, USER_KEY]

function readStored(key) {
  return localStorage.getItem(key) || sessionStorage.getItem(key)
}

function readStoredUser() {
  try {
    return JSON.parse(readStored(USER_KEY)) || {}
  } catch {
    return {}
  }
}

export const useAuthStore = defineStore('auth', {
  state: () => {
    const user = readStoredUser()
    return {
      token: readStored(STORAGE_KEY),
      email: user.email || null,
      nome: user.nome || null,
      perfil: user.perfil || null,
      // true: a senha atual é temporária e precisa ser trocada antes de usar o sistema.
      trocarSenha: !!user.trocarSenha,
    }
  },

  getters: {
    isAuthenticated: (state) => !!state.token,
  },

  actions: {
    _persistir(storage, { access_token, refresh_token, usuario }) {
      this.token = access_token
      this.email = usuario.email
      this.nome = usuario.nome
      this.perfil = paraRotulo(usuario.perfil)
      this.trocarSenha = usuario.trocar_senha
      storage.setItem(STORAGE_KEY, access_token)
      storage.setItem(REFRESH_KEY, refresh_token)
      this._persistirUsuario()
    },

    _persistirUsuario() {
      const storage = localStorage.getItem(STORAGE_KEY) ? localStorage : sessionStorage
      const { email, nome, perfil, trocarSenha } = this
      storage.setItem(USER_KEY, JSON.stringify({ email, nome, perfil, trocarSenha }))
    },

    /**
     * @param {string} email
     * @param {string} senha
     * @param {boolean} lembrarDeMim - true: sobrevive ao fechar o navegador
     * (localStorage); false: some ao fechar a aba (sessionStorage).
     */
    async login(email, senha, lembrarDeMim = false) {
      const { data } = await api.post('/auth/login', { email, senha })
      this._limpar()
      this._persistir(lembrarDeMim ? localStorage : sessionStorage, data)
    },

    /** Chamado após trocar a senha com sucesso: libera o uso normal do sistema. */
    senhaAlterada() {
      this.trocarSenha = false
      this._persistirUsuario()
    },

    _limpar() {
      this.token = null
      this.email = null
      this.nome = null
      this.perfil = null
      this.trocarSenha = false
      for (const key of CHAVES) {
        localStorage.removeItem(key)
        sessionStorage.removeItem(key)
      }
    },

    logout() {
      // Revoga a sessão no servidor (RF-03) sem travar a saída se a API estiver fora.
      if (this.token) {
        api.post('/auth/logout', null, { headers: { Authorization: `Bearer ${this.token}` } })?.catch(() => {})
      }
      this._limpar()
    },

    /** Liga o cliente HTTP a esta store (chamado uma vez no main.js). */
    conectarApi(aoExpirar) {
      configurarSessao({
        tokens: () => ({ access: readStored(STORAGE_KEY), refresh: readStored(REFRESH_KEY) }),
        renovada: (dados) =>
          this._persistir(localStorage.getItem(REFRESH_KEY) ? localStorage : sessionStorage, dados),
        expirada: () => {
          this._limpar()
          aoExpirar()
        },
      })
    },
  },
})
