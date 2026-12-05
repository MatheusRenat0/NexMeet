import { describe, it, expect } from 'vitest'
import { perfilPermitido, PODE_RESERVAR, SOMENTE_ADMIN, PODE_APROVAR } from './permissoes'

describe('perfilPermitido', () => {
  it('rota sem restrição é liberada para qualquer perfil', () => {
    expect(perfilPermitido('Visitante', undefined)).toBe(true)
    expect(perfilPermitido(null, [])).toBe(true)
  })

  it('visitante não reserva (RN-11)', () => {
    expect(perfilPermitido('Visitante', PODE_RESERVAR)).toBe(false)
    expect(perfilPermitido('Colaborador', PODE_RESERVAR)).toBe(true)
  })

  it('somente administrador acessa a administração', () => {
    expect(perfilPermitido('Administrador', SOMENTE_ADMIN)).toBe(true)
    expect(perfilPermitido('Coordenador', SOMENTE_ADMIN)).toBe(false)
  })

  it('coordenador e administrador aprovam', () => {
    expect(perfilPermitido('Coordenador', PODE_APROVAR)).toBe(true)
    expect(perfilPermitido('Colaborador', PODE_APROVAR)).toBe(false)
  })

  it('sem perfil, rota restrita é negada', () => {
    expect(perfilPermitido(null, SOMENTE_ADMIN)).toBe(false)
  })
})
