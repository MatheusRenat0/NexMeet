import { formatarData } from './mockData'

// Tons escuros o bastante para texto branco.
const CORES = ['#0f6e80', '#7c4dbd', '#b4530a', '#2563a8', '#a3365f', '#3f7d3a', '#6b5b95', '#8a6d1d']
export const corDaSala = (indice) => CORES[indice % CORES.length]

export function paraEvento(r, cor = CORES[0]) {
  return {
    id: r.id,
    title: `${r.motivo} · ${r.sala_nome}`,
    start: `${r.data}T${r.inicio}`,
    end: `${r.data}T${r.fim}`,
    backgroundColor: cor,
    borderColor: cor,
    textColor: '#ffffff',
    display: 'block',
    editable: !!r.pode_alterar,
    classNames: r.status === 'pendente' ? ['nm-pendente'] : [],
  }
}

const hhmm = (d) => `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`

/** Data e horários depois de arrastar; null se não couber num único dia. */
export function novoPeriodo({ start, end }) {
  if (!start || !end || formatarData(start) !== formatarData(end)) return null
  return { data: formatarData(start), inicio: hhmm(start), fim: hhmm(end) }
}
