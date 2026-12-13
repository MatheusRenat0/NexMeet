import { describe, it, expect } from 'vitest'
import { validarNovaSenha } from './senhas'

describe('validarNovaSenha', () => {
  it('exige nova senha e confirmação', () => {
    expect(validarNovaSenha({ nova: '', confirmar: '' }).nova).toBeTruthy()
    expect(validarNovaSenha({ nova: 'abcdefg1', confirmar: 'x' }).confirmar).toBeTruthy()
  })

  it('exige tamanho mínimo', () => {
    expect(validarNovaSenha({ nova: 'abc', confirmar: 'abc' }).nova).toMatch(/ao menos/)
  })

  it('com senha atual: exige a atual e rejeita nova igual', () => {
    expect(validarNovaSenha({ nova: 'abcdefg1', confirmar: 'abcdefg1' }, { exigirAtual: true }).atual).toBeTruthy()
    const e = validarNovaSenha({ atual: 'abcdefg1', nova: 'abcdefg1', confirmar: 'abcdefg1' }, { exigirAtual: true })
    expect(e.nova).toMatch(/diferente/)
  })

  it('aceita dados válidos', () => {
    expect(validarNovaSenha({ nova: 'abcdefg1', confirmar: 'abcdefg1' })).toEqual({})
  })

  it('exige ao menos uma letra e um número', () => {
    expect(validarNovaSenha({ nova: 'abcdefgh', confirmar: 'abcdefgh' }).nova).toMatch(/letra e um número/)
    expect(validarNovaSenha({ nova: '12345678', confirmar: '12345678' }).nova).toMatch(/letra e um número/)
  })
})
