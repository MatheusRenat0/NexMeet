# Progresso de execução — NexMeet

Base: plano de execução da auditoria (ondas 0 a 7). Decisões Q1 a Q6 ainda não respondidas; valem os padrões do plano. Q5: o usuário confirmou que não há segredo real a rotacionar.

| ID | Pri. | Estado | Commit | Arquivos | Testes | Pendências |
|---|---|---|---|---|---|---|
| C-01 | P1 | Concluída | `633aa0c` | `.gitignore`, índice do git | `git ls-files` sem `node_modules` e `.pyc` | Mensagem do commit cita 16 `.pyc`; o correto é 10. Falta rodar `npm install` e conferir `git status`. |
| S-05 | P3 | Auditoria concluída; correção pendente (precisa de autorização) | (docs) | Nenhum código alterado | `pip-audit`: pyjwt 2.9.0 (21 vulns, correção em 2.15.0) e starlette 0.38.6 (14 vulns, correção em 1.3.1). `npm audit`: 5 high (nanoid, source-map-js e outras, todas com `npm audit fix`). Versões do `package.json` existem no registro (pinia 4.1.0, vite 8.3.4, axios 1.20.0). | Atualizar pyjwt, fastapi (traz o starlette) e rodar `npm audit fix`: exige autorização e testes. |
| Cadastro de usuário com senha (N-01, só UI) | P1 | Parcial: UI com validação no cliente | `3e654df` | `views/NovoUsuarioView.vue` (+ teste), `services/usuarios.js` (+ teste), `services/index.js` | `npm test`: 95 passaram (15 arquivos). `npm run build` OK. Senha mínima de 8 caracteres (provisório) e confirmação. | **Backend (C-05/F-01/F-02):** receber `{ nome, email, perfil, senha }`, gravar hash (RNF-03) e marcar `must_change_password`; no primeiro login, forçar a troca de senha antes de liberar o acesso. Hoje o front só marca `trocarSenhaNoPrimeiroAcesso` no mock e não guarda a senha. Falta a tela de troca de senha (RF-05). Política de senha oficial a definir. |
| SelectField + formulários em largura total (UI) | P2 | Concluído (visual não verificado no navegador) | `42d5116` | `components/SelectField.vue` (+ teste), `DateField.vue`, `TimeField.vue`, `views/NovaReservaView.vue` (+ teste) | `npm test`: 89 passaram. `npm run build` OK. | Sem navegação por setas no seletor. Filtros das listagens (Salas, Usuários) ainda usam `<select>` nativo. |
| Cadastro de usuário (N-01, só UI) | P1 | Parcial: UI com validação no cliente | `8aa8b69` | `views/NovoUsuarioView.vue` (+ teste), `services/usuarios.js` (+ teste), `services/index.js`, `views/UsuariosView.vue`, `router/index.js` | `npm test`: 82 passaram (14 arquivos). `npm run build` OK. Validação: nome, e-mail (formato e unicidade), perfil (RN-10). | Cadastro sem senha: acesso depende de convite por e-mail (RF-04/N-06), ainda inexistente. Falta edição de usuário, alteração de perfil restrita a Administrador (RN-12) e histórico (RF-08). |
| Seletores de data e hora (UI) | P2 | Concluído (visual não verificado no navegador) | `a69966c` | `components/DateField.vue`, `components/TimeField.vue` (+ testes), `views/NovaReservaView.vue` (+ teste) | `npm test`: 69 passaram (12 arquivos). `npm run build` OK. | Horários só de 30 em 30 min (não aceita ex.: 09:15). Navegação por teclado limitada a Esc para fechar. |
| Tela Usuários (N-01, só UI) | P1 | Parcial: UI com dados simulados | `a2804fd` | `views/UsuariosView.vue` (+ teste), `services/mockUsuarios.js`, `services/index.js`, `router/index.js`, `components/AppLayout.vue` | `npm test`: 55 passaram (10 arquivos). `npm run build` OK. | Sem cadastro/edição de usuário nem alteração de perfil (RF-06, RN-12). Ativar/inativar é simulado. Sem controle de acesso: depende de F-01. |
| Tela Nova reserva (N-03, só UI) | P1 | Parcial: UI com validação no cliente | `263dfb6` | `views/NovaReservaView.vue` (+ teste), `services/reservas.js` (+ teste), `services/index.js`, `views/CalendarioView.vue`, `router/index.js`, `components/AppLayout.vue` | `npm test`: 48 passaram. Validação cobre RN-01, 02, 04, 05, 06. | Horário comercial 08:00–18:00 é provisório (RN-02/N-07a). RN-03 (feriados), recorrência (RN-08), participantes nominais e edição/cancelamento não implementados. A regra oficial precisa ser aplicada no backend, inclusive sob concorrência. |
| Tela Calendário (N-04, versão inicial) | P2 | Parcial: só visão mensal, dados simulados | `b1c84b7` | `views/CalendarioView.vue` (+ teste), `services/`, `router/index.js`, `components/AppLayout.vue` | `npm test`: 29 passaram. | Sem visão diária/semanal, drag-and-drop e filtros (RF-20 a RF-22). Feito sem FullCalendar. |
| Layout de referência (UI) | P3 | Concluído (visual não verificado no navegador) | `95c08ca` | `style.css`, `main.js`, `stores/ui.js`, `components/AppLayout.vue` (+ teste), `views/DashboardView.vue`, `views/SalasView.vue` | `npm test`: 25 passaram. `npm run build` OK; classes dos tokens presentes no CSS gerado. | `LoginView` não foi redesenhada (herda o tema escuro por padrão). Perfil, Alterar senha e FAQ não existem ainda. Push notifications/PWA da referência não foram portados. |
| N-08 (parcial) + telas Dashboard e Salas | P3 | Parcial: UI com dados simulados | `232d39f` | `components/AppLayout.vue`, `views/DashboardView.vue`, `views/SalasView.vue`, `services/`, `router/index.js`, remove `HomeView.vue`, 3 arquivos de teste | `npm test`: 22 passaram (6 arquivos). `npm run build` OK. Aparência não verificada no navegador. | Menu por perfil depende de F-01. Dados são fictícios (`services/mockData.js`). Falta cadastro de sala, reservas e calendário. Infra (C-03) adiada a pedido do usuário para o fim. |
| T-02 | P1 | Concluída | `6904b94` | `frontend/package.json`, `package-lock.json`, `vite.config.js`, `src/stores/auth.test.js`, `src/router/index.test.js`, `src/views/LoginView.test.js` | `npm test`: 13 passaram (3 arquivos). `npm run build` OK. | Sem cobertura de `HomeView`; CI fica para T-03. |
| C-02 | P0 | Concluída | `ccdb436` | `backend/app/core/config.py`, `main.py`, `.env.example`, `tests/test_config.py` | Pytest: 4 passaram. Import do app OK. `production` sem segredo falha ao iniciar. | `class Config` do pydantic em desuso (O-02). |

## Atualização de 2026-12-05
- Banco trocado para MySQL 8.4 (ADR-0003); base com SQLAlchemy e Alembic (`81ecbe1`).
- Autenticação e usuários reais: scrypt, refresh token rotativo e revogável, RBAC no backend, CRUD com histórico, log de login; contas demo removidas. Isso encerra as pendências de autenticação e usuários das linhas acima.
- Dependências do backend atualizadas. Restam 5 alertas moderados no frontend (ferramenta de teste; correção exige mudança incompatível).

## Etapa 3: salas
- API e telas de salas: cadastro, edição, recursos, fotos, manutenção, inativação e exclusão (RN-14), com auditoria.
- Fotos em disco (`backend/uploads`), públicas por URL de nome aleatório. No deploy precisam de volume e entrar no backup.

## Etapa 4: reservas (e horário/feriados)
- API com RN-01 a RN-09 e RN-11; conflito protegido por trava na sala, com teste de concorrência no MySQL real.
- Recorrência (até 52 ocorrências; a série entra inteira ou não entra), participantes, aprovação e disponibilidade.
- Telas: nova/editar reserva, ações no calendário e Configurações.
- Decisões a confirmar: Administrador também aprova; editar reserva de sala executiva volta a pendente; editar altera só uma ocorrência.

## Etapa 5: dashboard e notificações
- KPIs, ranking, horários de pico e dias, por período (Administrador e Coordenador).
- Notificações no sistema e por e-mail (com SMTP configurado), lembrete único antes da reunião (ADR-0004).
- Ocupação: horas confirmadas / (salas ativas × dias sem feriado × horário comercial). Fins de semana contam.

## Etapa 6: calendário e dados de teste
- Visões mensal, semanal e diária (FullCalendar), filtro por sala, legenda e arrastar/redimensionar com confirmação.
- `python -m app.seed` gera dados de teste.

## Dashboard com filtros
- Baseado no relatório de referência enviado: resumo, indicadores, categorias por motivo, padrões, ranking, organizadores e salas subutilizadas, com filtros.
- Campo `escritorio` nas salas. Importação de planilha não foi incluída; exportação PDF/Excel entregue na etapa de relatórios.
- SMTP: adiado a pedido do usuário.
- Tempo real por WebSocket (RF-30) e fila externa (RNF-02).
- E-mail ainda não testado com um servidor SMTP real.
- Configurar SMTP em produção.
- Política de senha oficial (hoje: mínimo de 8 caracteres).
- Tokens ficam no storage do navegador; avaliar cookie HttpOnly antes de produção.

## Relatórios
- Exportação PDF e Excel a partir do dashboard, com os mesmos filtros (RF-26, RF-27).
- Gerados na própria requisição; a fila (RNF-02) continua pendente.

## Auditoria, segurança e entrega
- Tela e API de auditoria; limite de tentativas de login; manutenção por período.
- Docker para o sistema completo e GitHub Actions.
- Correção: o `requirements.txt` ainda fixava versões antigas; agora fixa as atualizadas.

## Filtro por setor
- Cada usuário tem um setor; a reserva conta para o setor de quem a organizou (o atual, sem histórico de mudanças).
- Disponível no calendário, no dashboard e nos relatórios (RF-22).

## Política de senha
- 8 a 128 caracteres, com ao menos uma letra e um número; validada no backend e no formulário. Vale para novas senhas (cadastro, redefinição, alteração); senhas já existentes não mudam.

## Próximas etapas
1. SMTP (adiado pelo usuário) e publicação com HTTPS e backup.
2. Tokens em cookie HttpOnly.
3. Se necessário: WebSocket, fila e cache.
