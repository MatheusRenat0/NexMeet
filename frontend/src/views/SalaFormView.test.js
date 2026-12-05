import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createRouter, createMemoryHistory } from 'vue-router'
import SalaFormView from './SalaFormView.vue'
import { api } from '../services/api'
import { sala } from '../test/salaFalsa'

const vazio = { template: '<div />' }

async function montar(caminho) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/salas', component: vazio },
      { path: '/salas/nova', component: SalaFormView },
      { path: '/salas/:id/editar', component: SalaFormView },
    ],
  })
  router.push(caminho)
  await router.isReady()
  const w = mount(SalaFormView, { global: { plugins: [router] } })
  await flushPromises()
  return { w, router }
}

const clicar = async (w, id) => {
  await w.find(`[data-testid="${id}"]`).trigger('click')
  await flushPromises()
}

describe('SalaFormView', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.spyOn(api, 'get').mockImplementation((url) =>
      Promise.resolve({
        data: url === '/recursos' ? [{ id: 'r1', nome: 'TV' }]
          : url.endsWith('/manutencoes') ? [{ id: 'm1', inicio: '2030-01-10', fim: '2030-01-12', motivo: 'Pintura', reservas_afetadas: 1 }]
          : sala(),
      }),
    )
  })

  it('não envia com campos obrigatórios vazios', async () => {
    const post = vi.spyOn(api, 'post')
    const { w } = await montar('/salas/nova')
    await w.find('form').trigger('submit')
    for (const c of ['nome', 'capacidade', 'localizacao']) expect(w.find(`[data-testid="erro-${c}"]`).exists()).toBe(true)
    expect(post).not.toHaveBeenCalled()
  })

  it('cadastra e segue para a edição, onde ficam as fotos', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: sala({ id: 'nova1' }) })
    const { w, router } = await montar('/salas/nova')
    await w.find('#nome').setValue('Sala Cedro')
    await w.find('#capacidade').setValue('4')
    await w.find('#localizacao').setValue('Térreo')
    await w.find('input[value="r1"]').setValue(true)
    await w.find('form').trigger('submit')
    await flushPromises()
    expect(post).toHaveBeenCalledWith('/salas', { nome: 'Sala Cedro', capacidade: 4, localizacao: 'Térreo', escritorio: '', executiva: false, recurso_ids: ['r1'] })
    expect(router.currentRoute.value.path).toBe('/salas/nova1/editar')
  })

  it('manutenção avisa sobre reservas a remanejar', async () => {
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: sala({ status: 'manutencao', reservas_afetadas: 2 }) })
    const { w } = await montar('/salas/s1/editar')
    await clicar(w, 'manutencao')
    expect(patch).toHaveBeenCalledWith('/salas/s1/manutencao', { em_manutencao: true })
    expect(w.find('[data-testid="aviso"]').text()).toContain('2 reserva(s)')
  })

  it('exclui só depois de confirmar e mostra a recusa da API', async () => {
    const del = vi.spyOn(api, 'delete').mockRejectedValue({ response: { data: { detail: 'A sala tem reservas futuras.' } } })
    const { w } = await montar('/salas/s1/editar')
    await clicar(w, 'excluir')
    expect(del).not.toHaveBeenCalled()
    await clicar(w, 'confirmar')
    expect(del).toHaveBeenCalledWith('/salas/s1')
    expect(w.find('[data-testid="erro-geral"]').text()).toContain('reservas futuras')
  })

  it('guarda as fotos no cadastro, envia depois de criar e atualiza a prévia', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: sala({ id: 'nova1' }) })
    const { w } = await montar('/salas/nova')
    const escolher = async (arquivo) => {
      const campo = w.find('#foto')
      Object.defineProperty(campo.element, 'files', { value: [arquivo], configurable: true })
      await campo.trigger('change')
    }
    await escolher(new File(['x'], 'a.gif', { type: 'image/gif' }))
    expect(w.find('[data-testid="erro-foto"]').text()).toContain('JPG')
    await escolher(new File(['x'], 'a.png', { type: 'image/png' }))
    expect(w.findAll('[data-testid="foto-pendente"]')).toHaveLength(1)
    expect(post).not.toHaveBeenCalled()

    await w.find('#nome').setValue('Sala Cedro')
    await w.find('#capacidade').setValue('4')
    await w.find('#localizacao').setValue('Térreo')
    expect(w.find('[data-testid="previa"]').text()).toContain('Sala Cedro')
    await w.find('form').trigger('submit')
    await flushPromises()
    expect(post.mock.calls.map((c) => c[0])).toEqual(['/salas', '/salas/nova1/fotos'])
  })

  it('lista e remove períodos de manutenção', async () => {
    const del = vi.spyOn(api, 'delete').mockResolvedValue({})
    const { w } = await montar('/salas/s1/editar')
    expect(w.find('[data-testid="periodo-manutencao"]').text()).toContain('10/01/2030 a 12/01/2030')
    await w.find('[data-testid="form-manutencao"]').trigger('submit')
    expect(w.find('[data-testid="erro-geral"]').text()).toContain('período')
    await clicar(w, 'remover-manutencao')
    expect(del).toHaveBeenCalledWith('/salas/s1/manutencoes/m1')
    expect(w.findAll('[data-testid="periodo-manutencao"]')).toHaveLength(0)
  })
})
