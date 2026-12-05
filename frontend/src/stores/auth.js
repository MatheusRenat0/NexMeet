import { defineStore } from 'pinia'
import axios from 'axios'
import { autenticarDemo } from '../services/contasDemo'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
const STORAGE_KEY = 'nexmeet_token'
const USER_KEY = 'nexmeet_user'

// O login real do backend ainda só conhece o administrador (C-05 pendente).
const PERFIL_PADRAO_API = 'Administrador'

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
    _persistirUsuario() {
      const storage = localStorage.getItem(STORAGE_KEY) ? localStorage : sessionStorage
      storage.setItem(
        USER_KEY,
        JSON.stringify({ email: this.email, nome: this.nome, perfil: this.perfil, trocarSenha: this.trocarSenha }),
      )
    },

    /**
     * @param {string} email
     * @param {string} senha
     * @param {boolean} lembrarDeMim - true: sobrevive ao fechar o navegador
     * (localStorage); false: some ao fechar a aba (sessionStorage).
     */
    async login(email, senha, lembrarDeMim = false) {
      const demo = autenticarDemo(email, senha)
      if (demo) {
        this.token = `demo.${demo.id}`
        this.email = demo.email
        this.nome = demo.nome
        this.perfil = demo.perfil
        this.trocarSenha = !!demo.trocarSenha
      } else {
        const response = await axios.post(`${API_URL}/api/v1/auth/login`, { email, senha })
        this.token = response.data.access_token
        this.email = email
        this.nome = null
        this.perfil = response.data.perfil || PERFIL_PADRAO_API
        this.trocarSenha = !!response.data.must_change_password
      }

      const storage = lembrarDeMim ? localStorage : sessionStorage
      storage.setItem(STORAGE_KEY, this.token)
      this._persistirUsuario()
    },

    /** Chamado após trocar a senha com sucesso: libera o uso normal do sistema. */
    senhaAlterada() {
      this.trocarSenha = false
      this._persistirUsuario()
    },

    logout() {
      this.token = null
      this.email = null
      this.nome = null
      this.perfil = null
      this.trocarSenha = false
      for (const key of [STORAGE_KEY, USER_KEY]) {
        localStorage.removeItem(key)
        sessionStorage.removeItem(key)
      }
    },
  },
})
