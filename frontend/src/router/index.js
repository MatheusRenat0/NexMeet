import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { perfilPermitido, PODE_RESERVAR, SOMENTE_ADMIN } from '../services/permissoes'
import LoginView from '../views/LoginView.vue'
import RecuperarSenhaView from '../views/RecuperarSenhaView.vue'
import RedefinirSenhaView from '../views/RedefinirSenhaView.vue'
import AppLayout from '../components/AppLayout.vue'
import DashboardView from '../views/DashboardView.vue'
import SalasView from '../views/SalasView.vue'
import SalaFormView from '../views/SalaFormView.vue'
import NovaReservaView from '../views/NovaReservaView.vue'
import UsuariosView from '../views/UsuariosView.vue'
import NovoUsuarioView from '../views/NovoUsuarioView.vue'
import EditarUsuarioView from '../views/EditarUsuarioView.vue'
import PerfilView from '../views/PerfilView.vue'
import AlterarSenhaView from '../views/AlterarSenhaView.vue'
import SemAcessoView from '../views/SemAcessoView.vue'
import ConfiguracoesView from '../views/ConfiguracoesView.vue'
import AuditoriaView from '../views/AuditoriaView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'login', component: LoginView },
    { path: '/recuperar-senha', name: 'recuperar-senha', component: RecuperarSenhaView },
    { path: '/redefinir-senha/:token', name: 'redefinir-senha', component: RedefinirSenhaView },
    {
      path: '/',
      component: AppLayout,
      meta: { requiresAuth: true },
      children: [
        { path: '', name: 'home', component: DashboardView },
        { path: 'calendario', name: 'calendario', component: () => import('../views/CalendarioView.vue') },
        { path: 'reservas/nova', name: 'nova-reserva', component: NovaReservaView, meta: { roles: PODE_RESERVAR } },
        { path: 'reservas/:id/editar', name: 'editar-reserva', component: NovaReservaView, meta: { roles: PODE_RESERVAR } },
        { path: 'configuracoes', name: 'configuracoes', component: ConfiguracoesView, meta: { roles: SOMENTE_ADMIN } },
        { path: 'auditoria', name: 'auditoria', component: AuditoriaView, meta: { roles: SOMENTE_ADMIN } },
        { path: 'salas', name: 'salas', component: SalasView },
        { path: 'salas/nova', name: 'nova-sala', component: SalaFormView, meta: { roles: SOMENTE_ADMIN } },
        { path: 'salas/:id/editar', name: 'editar-sala', component: SalaFormView, meta: { roles: SOMENTE_ADMIN } },
        { path: 'usuarios', name: 'usuarios', component: UsuariosView, meta: { roles: SOMENTE_ADMIN } },
        { path: 'usuarios/novo', name: 'novo-usuario', component: NovoUsuarioView, meta: { roles: SOMENTE_ADMIN } },
        { path: 'usuarios/:id/editar', name: 'editar-usuario', component: EditarUsuarioView, meta: { roles: SOMENTE_ADMIN } },
        { path: 'perfil', name: 'perfil', component: PerfilView },
        { path: 'alterar-senha', name: 'alterar-senha', component: AlterarSenhaView },
        { path: 'sem-acesso', name: 'sem-acesso', component: SemAcessoView },
      ],
    },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.matched.some((r) => r.meta.requiresAuth) && !auth.isAuthenticated) {
    return { name: 'login' }
  }
  // Primeiro acesso: senha temporária precisa ser trocada antes de qualquer outra tela.
  if (auth.isAuthenticated && auth.trocarSenha && to.name !== 'alterar-senha') {
    return { name: 'alterar-senha' }
  }
  // Restrição visual por perfil (a regra real é do backend, RNF-05).
  const restrito = to.matched.some((r) => !perfilPermitido(auth.perfil, r.meta.roles))
  if (restrito) return { name: 'sem-acesso' }
})

export default router
