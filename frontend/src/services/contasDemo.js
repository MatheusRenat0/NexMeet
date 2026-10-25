// CONTAS DE DEMONSTRAÇÃO — apenas para validar as visões por perfil enquanto o backend
// não tem usuários reais (C-05). Removidas/desativadas quando o login real existir.
export const SENHA_DEMO = 'Demo@1234'

export const contasDemo = [
  { id: 101, nome: 'Admin Demo', email: 'admin.demo@nexmeet.com', perfil: 'Administrador' },
  { id: 102, nome: 'Coordenador Demo', email: 'coordenador.demo@nexmeet.com', perfil: 'Coordenador' },
  { id: 103, nome: 'Colaborador Demo', email: 'colaborador.demo@nexmeet.com', perfil: 'Colaborador' },
  { id: 104, nome: 'Visitante Demo', email: 'visitante.demo@nexmeet.com', perfil: 'Visitante' },
  // Simula um usuário recém-cadastrado: precisa trocar a senha temporária no primeiro acesso.
  {
    id: 105,
    nome: 'Novo Usuário Demo',
    email: 'primeiro.acesso.demo@nexmeet.com',
    perfil: 'Colaborador',
    trocarSenha: true,
  },
]

// Senhas em memória: alterações (recuperar/alterar senha) valem até recarregar a página.
const senhas = new Map(contasDemo.map((c) => [c.email, SENHA_DEMO]))

const normalizar = (email) => (email || '').trim().toLowerCase()

export function buscarContaDemo(email) {
  const alvo = normalizar(email)
  return contasDemo.find((c) => c.email === alvo) || null
}

/** Senha vigente da conta demo (ou undefined se o e-mail não for de uma conta demo). */
export function senhaDemo(email) {
  return senhas.get(normalizar(email))
}

export function definirSenhaDemo(email, nova) {
  const alvo = normalizar(email)
  if (senhas.has(alvo)) senhas.set(alvo, nova)
}

/** Retorna a conta demo correspondente ou null. */
export function autenticarDemo(email, senha) {
  const conta = buscarContaDemo(email)
  if (!conta || senhaDemo(conta.email) !== senha) return null
  return conta
}
