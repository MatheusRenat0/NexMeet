import { describe, it, expect } from 'vitest'
import { validarNovaSenha } from './senhas'

describe('validarNovaSenha', () => {
  it('exige nova senha e confirmação', () => {
    expect(validarNovaSenha({ nova: '', confirmar: '' }).nova).toBeTruthy()
    expect(validarNovaSenha({ nova: 'abcdefgh', confirmar: 'x' }).confirmar).toBeTruthy()
  })

  it('exige tamanho mínimo', () => {
    expect(validarNovaSenha({ nova: 'abc', confirmar: 'abc' }).nova).toMatch(/ao menos/)
  })

  it('com senha atual: exige a atual e rejeita nova igual', () => {
    expect(validarNovaSenha({ nova: 'abcdefgh', confirmar: 'abcdefgh' }, { exigirAtual: true }).atual).toBeTruthy()
    const e = validarNovaSenha({ atual: 'abcdefgh', nova: 'abcdefgh', confirmar: 'abcdefgh' }, { exigirAtual: true })
    expect(e.nova).toMatch(/diferente/)
  })

  it('aceita dados válidos', () => {
    expect(validarNovaSenha({ nova: 'abcdefgh', confirmar: 'abcdefgh' })).toEqual({})
  })
})
