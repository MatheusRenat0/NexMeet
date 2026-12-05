import { describe, it, expect } from 'vitest'
import { FILTROS_VAZIOS, calcular, categoriaDoMotivo, filtrar, resumoDoPeriodo } from './relatorio'
import { base } from '../test/baseFalsa'

const com = (extra) => ({ ...FILTROS_VAZIOS, ...extra })

describe('relatório do dashboard', () => {
  it('classifica o motivo em categorias', () => {
    expect(categoriaDoMotivo('Reunião com fornecedor')).toBe('Fornecedor')
    expect(categoriaDoMotivo('Demo para CLIENTE')).toBe('Cliente')
    expect(categoriaDoMotivo('Daily do time')).toBe('Interna')
    expect(categoriaDoMotivo('Almoço')).toBe('Outros')
  })

  it('combina filtros e a busca ignora acentos', () => {
    // inclui a cancelada: ela é contada à parte nos indicadores
    expect(filtrar(base.reservas, com({ escritorio: 'Matriz', categoria: 'Cliente' }))).toHaveLength(2)
    expect(filtrar(base.reservas, com({ busca: 'atlantico' }))).toHaveLength(1)
    expect(filtrar(base.reservas, com({ organizador: 'Ana', sala: 'Sala Atlântico' }))).toHaveLength(0)
  })

  it('calcula indicadores sem contar canceladas e inclui sala sem uso', () => {
    const a = calcular(base, FILTROS_VAZIOS)
    expect(a).toMatchObject({ total: 3, horas: 4, media: 80, salasUtilizadas: 2, cancelamentos: 1, pendentes: 1 })
    expect(a.cliente).toMatchObject({ total: 1, pct: 33.3 })
    // 180 min confirmados em 3 salas x 10 dias x 10 h
    expect(a.ocupacao).toBe(1)
    expect(a.subutilizadas[0]).toMatchObject({ nome: 'Sala Cedro', total: 0, situacao: 'Crítica' })
    expect(a.organizadores[0]).toMatchObject({ rotulo: 'Ana', total: 2, pct: 66.7 })
    expect(a.diaPico.rotulo).toBe('Segunda')
    expect(a.horaPico.hora).toBe(10)
    expect(a.porEscritorio[0]).toMatchObject({ rotulo: 'Matriz', total: 2 })
  })

  it('filtra e agrupa por setor', () => {
    expect(calcular(base, com({ setor: 'Financeiro' })).total).toBe(1)
    expect(calcular(base, FILTROS_VAZIOS).porSetor.map((s) => [s.rotulo, s.total])).toEqual([['Comercial', 2], ['Financeiro', 1]])
  })

  it('resume o período e avisa quando não há dados', () => {
    expect(resumoDoPeriodo(calcular(base, FILTROS_VAZIOS))).toContain('3 reuniões')
    expect(resumoDoPeriodo(calcular(base, com({ busca: 'zzz' })))).toContain('Nenhuma reserva')
  })
})
