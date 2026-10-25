import { salas, proximasReservas, indicadores, rankingSalas, reservas } from './mockData'
import { usuarios } from './mockUsuarios'
import { validarReserva } from './reservas'
import { validarUsuario } from './usuarios'

// Interface assíncrona estável: ao integrar a API, só o corpo destas funções muda.
const resolver = (valor) => Promise.resolve(structuredClone(valor))

export const salasService = {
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

// RF-08: histórico de alterações por usuário (simulado em memória; mais recente primeiro).
const historicos = new Map()
function registrarHistorico(usuarioId, autor, descricao) {
  const lista = historicos.get(usuarioId) ?? []
  lista.unshift({ data: new Date().toISOString(), autor: autor || 'Sistema', descricao })
  historicos.set(usuarioId, lista)
}

export const usuariosService = {
  obter(id) {
    const u = usuarios.find((x) => x.id === Number(id))
    return u ? resolver(u) : Promise.reject(new Error('not-found'))
  },

  historico: (id) => resolver(historicos.get(Number(id)) ?? []),

  /**
   * Edita nome, e-mail e perfil (RF-06). Só administrador (RN-12), garantido pela rota
   * no frontend e, de verdade, pelo backend. Registra cada mudança no histórico (RF-08).
   * Rejeita com `{ erros }` se inválido.
   */
  editar(id, dados, autor) {
    const u = usuarios.find((x) => x.id === Number(id))
    if (!u) return Promise.reject(new Error('not-found'))
    const erros = validarUsuario(dados, { usuarios, idAtual: u.id, exigirSenha: false })
    if (Object.keys(erros).length) return Promise.reject({ erros })

    const novo = { nome: dados.nome.trim(), email: dados.email.trim().toLowerCase(), perfil: dados.perfil }
    if (novo.nome !== u.nome) registrarHistorico(u.id, autor, `Nome alterado de "${u.nome}" para "${novo.nome}"`)
    if (novo.email !== u.email) registrarHistorico(u.id, autor, `E-mail alterado de ${u.email} para ${novo.email}`)
    if (novo.perfil !== u.perfil) registrarHistorico(u.id, autor, `Perfil alterado de ${u.perfil} para ${novo.perfil}`)
    Object.assign(u, novo)
    return resolver(u)
  },

  listar: () => resolver(usuarios),

  /**
   * Cadastra um usuário (RF-06), ativo, com senha temporária. A senha NÃO é guardada no
   * mock; quando o backend existir, o payload { nome, email, perfil, senha } segue para
   * a API, que grava o hash e marca o primeiro acesso para troca obrigatória de senha.
   * Rejeita com `{ erros }` se inválido.
   */
  criar(dados, autor) {
    const erros = validarUsuario(dados, { usuarios })
    if (Object.keys(erros).length) return Promise.reject({ erros })
    const novo = {
      id: Math.max(0, ...usuarios.map((u) => u.id)) + 1,
      nome: dados.nome.trim(),
      email: dados.email.trim().toLowerCase(),
      perfil: dados.perfil,
      ativo: true,
      trocarSenhaNoPrimeiroAcesso: true,
    }
    usuarios.push(novo)
    registrarHistorico(novo.id, autor, `Usuário cadastrado com o perfil ${novo.perfil}`)
    return resolver(novo)
  },

  /** Ativa ou inativa um usuário (RF-06). Simulado em memória. */
  alterarStatus(id, autor) {
    const u = usuarios.find((x) => x.id === id)
    if (!u) return Promise.reject(new Error('Usuário não encontrado'))
    u.ativo = !u.ativo
    registrarHistorico(u.id, autor, u.ativo ? 'Usuário ativado' : 'Usuário inativado')
    return resolver(u)
  },
}