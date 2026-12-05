export const sala = (extra = {}) => ({
  id: 's1',
  nome: 'Sala Aurora',
  capacidade: 8,
  localizacao: '1º andar',
  executiva: false,
  status: 'disponivel',
  recursos: [{ id: 'r1', nome: 'TV' }],
  fotos: [],
  ...extra,
})
