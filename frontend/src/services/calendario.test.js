import { describe, it, expect } from 'vitest'
import { paraEvento, novoPeriodo, corDaSala } from './calendario'
import { reserva } from '../test/reservaFalsa'

describe('calendário: conversões', () => {
  it('monta o evento e só permite arrastar o que a API autoriza', () => {
    const e = paraEvento(reserva({ status: 'pendente' }), '#000')
    expect(e).toMatchObject({ start: '2030-01-10T09:00', end: '2030-01-10T10:00', editable: false, classNames: ['nm-pendente'] })
    expect(paraEvento(reserva({ pode_alterar: true })).editable).toBe(true)
  })

  it('converte o novo período e recusa o que atravessa dias', () => {
    expect(novoPeriodo({ start: new Date(2030, 0, 11, 14, 30), end: new Date(2030, 0, 11, 16, 0) })).toEqual({ data: '2030-01-11', inicio: '14:30', fim: '16:00' })
    expect(novoPeriodo({ start: new Date(2030, 0, 11, 23), end: new Date(2030, 0, 12, 1) })).toBeNull()
    expect(novoPeriodo({ start: new Date(), end: null })).toBeNull()
  })

  it('repete a paleta quando há muitas salas', () => {
    expect(corDaSala(8)).toBe(corDaSala(0))
  })
})
