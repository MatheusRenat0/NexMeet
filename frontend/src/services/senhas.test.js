import { describe, it, expect } from 'vitest'
import { validarNovaSenha } from './senhas'
import {
  solicitarRecuperacao,
  verificarTokenRecuperacao,
  redefinirSenha,
  alterarSenha,
  VALIDADE_RECUPERACAO_MIN,
} from './auth'
import { autenticarDemo, SENHA_DEMO } from './contasDemo'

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

describe('recuperação de senha', () => {
  const email = 'visitante.demo@nexmeet.com'

  it('rejeita e-mail vazio ou inválido', async () => {
    await expect(solicitarRecuperacao('')).rejects.toHaveProperty('erros.email')
    await expect(solicitarRecuperacao('abc')).rejects.toHaveProperty('erros.email')
  })

  it('e-mail desconhecido responde "enviado" sem token (não revela cadastro)', async () => {
    const r = await solicitarRecuperacao('naoexiste@x.com')
    expect(r).toEqual({ enviado: true })
  })

  it('o token vale 30 minutos e depois expira', async () => {
    const t0 = 1_000_000
    const { token } = await solicitarRecuperacao(email, t0)
    expect(verificarTokenRecuperacao(token, t0 + (VALIDADE_RECUPERACAO_MIN - 1) * 60_000)).toBe('ok')
    expect(verificarTokenRecuperacao(token, t0 + (VALIDADE_RECUPERACAO_MIN + 1) * 60_000)).toBe('expirado')
  })

  it('token desconhecido é inválido', () => {
    expect(verificarTokenRecuperacao('nada')).toBe('invalido')
  })

  it('redefine a senha, o login passa a usar a nova e o link é de uso único', async () => {
    const { token } = await solicitarRecuperacao(email)
    await redefinirSenha({ token, nova: 'NovaSenha#1', confirmar: 'NovaSenha#1' })
    expect(autenticarDemo(email, 'NovaSenha#1')).not.toBeNull()
    expect(autenticarDemo(email, SENHA_DEMO)).toBeNull()
    await expect(redefinirSenha({ token, nova: 'Outra#12345', confirmar: 'Outra#12345' })).rejects.toHaveProperty('erros.geral')
    // devolve a senha original para não afetar outros testes
    const volta = await solicitarRecuperacao(email)
    await redefinirSenha({ token: volta.token, nova: SENHA_DEMO, confirmar: SENHA_DEMO })
  })

  it('recusa redefinir com link expirado', async () => {
    const { token } = await solicitarRecuperacao(email, 0)
    const depois = (VALIDADE_RECUPERACAO_MIN + 1) * 60_000
    await expect(redefinirSenha({ token, nova: 'NovaSenha#1', confirmar: 'NovaSenha#1' }, depois)).rejects.toHaveProperty('erros.geral', 'Link expirado. Peça um novo.')
  })

  it('valida a nova senha ao redefinir', async () => {
    const { token } = await solicitarRecuperacao(email)
    await expect(redefinirSenha({ token, nova: 'curta', confirmar: 'curta' })).rejects.toHaveProperty('erros.nova')
  })
})

describe('alterar senha', () => {
  const email = 'colaborador.demo@nexmeet.com'

  it('recusa a senha atual incorreta', async () => {
    await expect(alterarSenha({ email, atual: 'errada123', nova: 'NovaSenha#1', confirmar: 'NovaSenha#1' })).rejects.toHaveProperty('erros.atual', 'Senha atual incorreta.')
  })

  it('altera quando a atual confere', async () => {
    await alterarSenha({ email, atual: SENHA_DEMO, nova: 'NovaSenha#1', confirmar: 'NovaSenha#1' })
    expect(autenticarDemo(email, 'NovaSenha#1')).not.toBeNull()
    await alterarSenha({ email, atual: 'NovaSenha#1', nova: SENHA_DEMO, confirmar: SENHA_DEMO })
  })

  it('conta fora do mock não valida a atual aqui (o backend valida)', async () => {
    await expect(alterarSenha({ email: 'admin@nexmeet.com', atual: 'qualquer', nova: 'NovaSenha#1', confirmar: 'NovaSenha#1' })).resolves.toEqual({ ok: true })
  })
})
