// CONTAS DE DEMONSTRAÇÃO — apenas para validar as visões por perfil enquanto o backend
// não tem usuários reais (C-05). Removidas/desativadas quando o login real existir.
export const SENHA_DEMO = 'Demo@1234'

export const contasDemo = [
  { id: 101, nome: 'Admin Demo', email: 'admin.demo@nexmeet.com', perfil: 'Administrador' },
  { id: 102, nome: 'Coordenador Demo', email: 'coordenador.demo@nexmeet.com', perfil: 'Coordenador' },
  { id: 103, nome: 'Colaborador Demo', email: 'colaborador.demo@nexmeet.com', perfil: 'Colaborador' },
  { id: 104, nome: 'Visitante Demo', email: 'visitante.demo@nexmeet.com', perfil: 'Visitante' },
]

/** Retorna a conta demo correspondente ou null. */
export function autenticarDemo(email, senha) {
  const alvo = (email || '').trim().toLowerCase()
  if (senha !== SENHA_DEMO) return null
  return contasDemo.find((c) => c.email === alvo) || null
}
