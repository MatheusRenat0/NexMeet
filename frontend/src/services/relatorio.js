// Filtros e indicadores do dashboard, calculados sobre as linhas do período.

export const CATEGORIAS = ['Interna', 'Cliente', 'Fornecedor', 'Entrevista', 'Treinamento', 'Workshop', 'Apresentação', 'Projetos', 'Outros']
export const DIAS = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']

const REGRAS = [
  ['Fornecedor', ['fornecedor']],
  ['Cliente', ['cliente']],
  ['Interna', ['interna', 'time', 'equipe']],
  ['Entrevista', ['entrevista']],
  ['Treinamento', ['treinamento']],
  ['Workshop', ['workshop']],
  ['Apresentação', ['apresenta']],
  ['Projetos', ['projeto']],
]

/** Classificação automática pelo texto do motivo. */
export function categoriaDoMotivo(motivo) {
  const t = (motivo || '').toLowerCase()
  return REGRAS.find(([, termos]) => termos.some((x) => t.includes(x)))?.[0] ?? 'Outros'
}

export const FILTROS_VAZIOS = { categoria: '', escritorio: '', andar: '', sala: '', organizador: '', motivo: '', setor: '', busca: '' }

const semAcento = (t) => t.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()

export function filtrar(reservas, f) {
  const busca = semAcento(f.busca.trim())
  return reservas.filter(
    (r) =>
      (!f.categoria || categoriaDoMotivo(r.motivo) === f.categoria) &&
      (!f.escritorio || r.escritorio === f.escritorio) &&
      (!f.andar || r.andar === f.andar) &&
      (!f.sala || r.sala === f.sala) &&
      (!f.organizador || r.organizador === f.organizador) &&
      (!f.motivo || r.motivo === f.motivo) &&
      (!f.setor || r.setor === f.setor) &&
      (!busca || semAcento(`${r.sala} ${r.organizador} ${r.motivo} ${r.escritorio} ${r.setor || ''}`).includes(busca)),
  )
}

const pct = (parte, total) => (total ? Math.round((parte / total) * 1000) / 10 : 0)
const horas = (minutos) => Math.round(minutos / 6) / 10
const maior = (lista) => lista.reduce((a, b) => (b.total > a.total ? b : a), lista[0])

function agrupar(linhas, chave) {
  const mapa = new Map()
  for (const r of linhas) {
    const k = chave(r)
    const atual = mapa.get(k) ?? { rotulo: k, total: 0, minutos: 0 }
    atual.total++
    atual.minutos += r.minutos
    mapa.set(k, atual)
  }
  return [...mapa.values()].sort((a, b) => b.total - a.total || b.minutos - a.minutos || a.rotulo.localeCompare(b.rotulo))
}

export const situacaoDeUso = (reservas) => (reservas <= 2 ? 'Crítica' : reservas <= 5 ? 'Baixa' : 'Adequada')

/**
 * @param base resposta de /dashboard/base
 * @param f filtros da tela
 */
export function calcular(base, f) {
  const filtradas = filtrar(base.reservas, f)
  const linhas = filtradas.filter((r) => r.status !== 'cancelada') // canceladas só contam como cancelamento
  const total = linhas.length
  const minutos = linhas.reduce((s, r) => s + r.minutos, 0)

  // Salas que os filtros de local permitem, inclusive as que não tiveram nenhuma reserva.
  const salas = base.salas.filter(
    (s) => (!f.escritorio || s.escritorio === f.escritorio) && (!f.andar || s.andar === f.andar) && (!f.sala || s.nome === f.sala),
  )
  const ids = new Set(salas.map((s) => s.id))
  const confirmados = linhas.filter((r) => r.status === 'confirmada' && ids.has(r.sala_id)).reduce((s, r) => s + r.minutos, 0)
  const capacidade = salas.length * base.dias_uteis * base.horas_por_dia * 60

  const categorias = CATEGORIAS.map((c) => {
    const qtd = linhas.filter((r) => categoriaDoMotivo(r.motivo) === c).length
    return { rotulo: c, total: qtd, pct: pct(qtd, total) }
  })
  const porCategoria = Object.fromEntries(categorias.map((c) => [c.rotulo, c]))

  // Dia da semana de uma data AAAA-MM-DD, com segunda = 0.
  const diaDaSemana = (data) => (new Date(`${data}T12:00:00`).getDay() + 6) % 7
  const dias = DIAS.map((nome, i) => ({ rotulo: nome, total: linhas.filter((r) => diaDaSemana(r.data) === i).length }))
  const horasDoDia = []
  const primeira = Math.min(8, ...linhas.map((r) => r.hora))
  const ultima = Math.max(17, ...linhas.map((r) => r.hora))
  for (let h = primeira; h <= ultima; h++) horasDoDia.push({ hora: h, total: linhas.filter((r) => r.hora === h).length })

  const usoPorSala = new Map(agrupar(linhas, (r) => r.sala_id).map((g) => [g.rotulo, g]))
  const todasAsSalas = salas.map((s) => ({
    ...s,
    total: usoPorSala.get(s.id)?.total ?? 0,
    horas: horas(usoPorSala.get(s.id)?.minutos ?? 0),
  }))

  const topSalas = agrupar(linhas, (r) => r.sala).slice(0, 10).map((g) => ({ ...g, horas: horas(g.minutos) }))
  const porEscritorio = agrupar(linhas, (r) => r.escritorio || 'Não informado')
  const porAndar = agrupar(linhas, (r) => (r.escritorio ? `${r.escritorio} · ${r.andar}` : r.andar)).slice(0, 10)

  const diaPico = maior(dias)
  const horaPico = maior(horasDoDia)
  const baixaUtilizacao = todasAsSalas.filter((s) => s.total <= 5).length

  return {
    total,
    horas: horas(minutos),
    media: total ? Math.round(minutos / total) : 0,
    salasUtilizadas: usoPorSala.size,
    ocupacao: Math.min(100, pct(confirmados, capacidade)),
    cancelamentos: filtradas.length - total,
    pendentes: linhas.filter((r) => r.status === 'pendente').length,
    interna: porCategoria.Interna,
    cliente: porCategoria.Cliente,
    fornecedor: porCategoria.Fornecedor,
    categorias,
    dias,
    diaPico: { ...diaPico, pct: pct(diaPico.total, total) },
    horasDoDia,
    horaPico,
    topSalas,
    porEscritorio,
    porAndar,
    porSetor: agrupar(linhas, (r) => r.setor || 'Não informado'),
    organizadores: agrupar(linhas, (r) => r.organizador).slice(0, 10).map((g) => ({ ...g, horas: horas(g.minutos), pct: pct(g.total, total) })),
    subutilizadas: [...todasAsSalas].sort((a, b) => a.total - b.total || a.horas - b.horas).slice(0, 10)
      .map((s) => ({ ...s, situacao: situacaoDeUso(s.total) })),
    baixaUtilizacao,
  }
}

const n = (v) => v.toLocaleString('pt-BR')

export function resumoDoPeriodo(a) {
  if (!a.total) return 'Nenhuma reserva corresponde ao período e aos filtros. Ajuste os critérios para ver o resumo.'
  const h = String(a.horaPico.hora).padStart(2, '0')
  const partes = [`No período foram registradas ${n(a.total)} reuniões, somando ${n(a.horas)} horas de uso das salas.`]
  const lider = a.porEscritorio[0]
  if (lider && lider.rotulo !== 'Não informado') partes.push(`O escritório ${lider.rotulo} concentrou a maior parte das reservas (${n(lider.total)}).`)
  partes.push(`O dia mais movimentado é ${a.diaPico.rotulo.toLowerCase()} e o pico de início das reuniões é às ${h}h.`)
  partes.push(
    a.baixaUtilizacao
      ? `${a.baixaUtilizacao} sala(s) têm 5 reservas ou menos, uma possível oportunidade de redistribuição.`
      : 'Nenhuma sala está com baixa utilização.',
  )
  return partes.join(' ')
}
