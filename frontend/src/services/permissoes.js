// Controle de acesso VISUAL por perfil. É só experiência de uso: a segurança real
// é do backend (RNF-05). Ao integrar a API, o perfil virá do JWT / `/auth/me`.
export const ADMIN = 'Administrador'
export const COORDENADOR = 'Coordenador'
export const COLABORADOR = 'Colaborador'
export const VISITANTE = 'Visitante'

export const TODOS = [ADMIN, COORDENADOR, COLABORADOR, VISITANTE]

// RN-11: visitante não cria reservas.
export const PODE_RESERVAR = [ADMIN, COORDENADOR, COLABORADOR]
export const PODE_APROVAR = [ADMIN, COORDENADOR]
export const SOMENTE_ADMIN = [ADMIN]

/** true quando `roles` não é restrito ou inclui o perfil. */
export function perfilPermitido(perfil, roles) {
  if (!roles || roles.length === 0) return true
  return !!perfil && roles.includes(perfil)
}
