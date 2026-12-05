import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import DashboardView from './DashboardView.vue'
import { api } from '../services/api'
import { useAuthStore } from '../stores/auth'
import { reserva } from '../test/reservaFalsa'

const RESPOSTAS = {
  '/dashboard/kpis': { total_reservas: 12, horas_reservadas: 18.5, taxa_ocupacao: 41.5, cancelamentos: 2, media_minutos: 92, pendentes: 1, salas_disponiveis: 3 },
  '/dashboard/ranking-salas': [{ sala: 'Aurora', reservas: 8, horas: 12 }, { sala: 'Cedro', reservas: 4, horas: 6.5 }],
  '/dashboard/picos': { horas: [{ rotulo: '09h', total: 5 }], dias: [{ rotulo: 'Seg', total: 0 }] },
  '/reservas': [reserva(), reserva({ id: 'r2', status: 'cancelada' })],
}

async function montar(perfil) {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore().perfil = perfil
  const w = mount(DashboardView, { global: { plugins: [pinia] } })
  await flushPromises()
  return w
}

describe('DashboardView', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
    vi.spyOn(api, 'get').mockImplementation((url) => Promise.resolve({ data: RESPOSTAS[url] }))
  })

  it('mostra indicadores, gráficos e próximas reservas ao administrador', async () => {
    const w = await montar('Administrador')
    expect(w.findAll('[data-testid="kpi"]')).toHaveLength(6)
    expect(w.text()).toContain('41,5%')
    expect(w.findAll('[data-testid="reserva"]')).toHaveLength(1)
    expect(w.text()).toContain('Salas menos utilizadas')
    // série toda zerada mostra o aviso em vez de barras vazias
    expect(w.text()).toContain('Sem reservas no período.')
  })

  it('colaborador vê só a agenda e não consulta os indicadores', async () => {
    const w = await montar('Colaborador')
    expect(w.findAll('[data-testid="kpi"]')).toHaveLength(0)
    expect(api.get.mock.calls.map((c) => c[0])).toEqual(['/reservas'])
  })
})
