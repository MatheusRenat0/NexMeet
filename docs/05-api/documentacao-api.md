# Documentação da API — NexMeet

> Este documento descreve o contrato planejado da API REST (FastAPI). Os endpoints serão implementados a partir da Fase 3 em diante; esta é a especificação inicial derivada dos requisitos funcionais.
>
> Quando a API estiver implementada, este documento deve ser substituído/complementado pelo Swagger/OpenAPI gerado automaticamente pelo FastAPI (`/docs` e `/openapi.json`).

## Convenções

- Base path: `/api/v1` (exceção: `/health`, na raiz)
- Autenticação: `Authorization: Bearer <token>` (JWT)
- Formato: JSON
- Paginação: `?page=1&page_size=20` nas listagens
- Erros seguem o padrão:
```json
{ "detail": "mensagem de erro" }
```

## Autenticação — `/auth`
| Método | Rota | Descrição | Requisito |
|---|---|---|---|
| GET | `/auth/me` | Dados do usuário logado | RF-01 |
| POST | `/auth/login` | Autentica e retorna access + refresh token | RF-01, RF-02 |
| POST | `/auth/refresh` | Renova o access token | RF-02 |
| POST | `/auth/logout` | Invalida o token atual | RF-03 |
| POST | `/auth/forgot-password` | Envia e-mail de recuperação | RF-04 |
| POST | `/auth/reset-password` | Redefine senha via token | RF-04 |
| PUT | `/auth/change-password` | Altera senha do usuário logado | RF-05 |

## Usuários — `/usuarios`
| Método | Rota | Descrição | Perfil |
|---|---|---|---|
| GET | `/usuarios` | Lista usuários | Administrador |
| POST | `/usuarios` | Cria usuário | Administrador |
| GET | `/usuarios/{id}` | Detalha usuário | Administrador |
| PUT | `/usuarios/{id}` | Edita usuário | Administrador |
| PATCH | `/usuarios/{id}/ativar` | Ativa/inativa usuário (`{ "ativo": bool }`) | Administrador |
| GET | `/usuarios/{id}/historico` | Histórico de alterações | Administrador |

## Salas — `/salas`
| Método | Rota | Descrição | Perfil |
|---|---|---|---|
| GET | `/salas` | Lista salas (com filtros) | Todos |
| POST | `/salas` | Cadastra sala | Administrador |
| GET | `/salas/{id}` | Detalha sala | Todos |
| PUT | `/salas/{id}` | Edita sala | Administrador |
| PATCH | `/salas/{id}/manutencao` | Liga/desliga manutenção (`{ "em_manutencao": bool }`) | Administrador |
| PATCH | `/salas/{id}/ativar` | Inativa/reativa (`{ "ativa": bool }`) | Administrador |
| DELETE | `/salas/{id}` | Exclui sala sem reservas (RN-14) | Administrador |
| POST | `/salas/{id}/fotos` | Envia foto (multipart `arquivo`; JPG, PNG, WebP; 5 MB) | Administrador |
| DELETE | `/salas/{id}/fotos/{foto_id}` | Remove foto | Administrador |
| GET / POST | `/salas/{id}/manutencoes` | Lista / agenda manutenção por período | Todos / Administrador |
| DELETE | `/salas/{id}/manutencoes/{manutencao_id}` | Remove período | Administrador |
| GET | `/recursos` | Lista recursos disponíveis | Todos |
| GET | `/salas/{id}/disponibilidade` | Consulta horários livres | Todos |

## Reservas — `/reservas`
| Método | Rota | Descrição | Perfil |
|---|---|---|---|
| GET | `/reservas` | Lista reservas (filtros: sala, período, usuário) | Todos (exceto Visitante cria) |
| POST | `/reservas` | Cria reserva | Colaborador+ |
| GET | `/reservas/{id}` | Detalha reserva | Todos |
| PUT | `/reservas/{id}` | Edita reserva | Dono / Administrador |
| DELETE | `/reservas/{id}` | Cancela reserva | Dono / Administrador |
| PATCH | `/reservas/{id}/aprovar` | Aprova reserva executiva (`?serie=true`) | Coordenador / Administrador |
| PATCH | `/reservas/{id}/reprovar` | Reprova reserva executiva (`?serie=true`) | Coordenador / Administrador |

`GET /setores` lista os setores cadastrados. `GET /reservas`, o dashboard e os relatórios aceitam filtro por `setor` (o de quem organizou).

`GET /reservas` exige `de` e `ate` (AAAA-MM-DD, até 366 dias). `DELETE /reservas/{id}?serie=true` cancela a série. Datas e horas usam o fuso `America/Sao_Paulo`.

## Configurações
| Método | Rota | Perfil |
|---|---|---|
| GET | `/configuracoes/horario`, `/feriados` | Todos |
| PUT | `/configuracoes/horario` | Administrador |
| POST / DELETE | `/feriados`, `/feriados/{id}` | Administrador |

## Dashboard — `/dashboard`
| Método | Rota | Descrição |
|---|---|---|
| GET | `/dashboard/kpis` | KPIs gerais (ocupação, total, cancelamentos) |
| GET | `/dashboard/ranking-salas` | Salas mais/menos usadas |
| GET | `/dashboard/picos` | Horários de pico e dias mais movimentados |

`GET /dashboard/base` devolve as reservas do período (sem dados de participantes), as salas ativas e as horas úteis; é a rota usada pela tela.

Todas as rotas do dashboard exigem `de` e `ate`, para Administrador e Coordenador.

## Notificações
| Método | Rota | Descrição |
|---|---|---|
| GET | `/notificacoes` | Últimas 30 do usuário e total não lido |
| PATCH | `/notificacoes/{id}/lida` | Marca como lida |
| PATCH | `/notificacoes/lidas` | Marca todas como lidas |

## Relatórios — `/relatorios`
| Método | Rota | Descrição |
|---|---|---|
| GET | `/relatorios/reservas.pdf` | Exporta relatório em PDF |
| GET | `/relatorios/reservas.xlsx` | Exporta relatório em Excel |

Somente Administrador. Parâmetros: `de` e `ate` (obrigatórios) e, opcionais, `categoria`, `escritorio`, `andar`, `sala`, `organizador`, `motivo`, `busca`. Limite de 5000 linhas.

## Auditoria — `/auditoria`
| Método | Rota | Descrição | Perfil |
|---|---|---|---|
| GET | `/auditoria` | Lista logs (filtros: entidade, usuário, período) | Administrador |

Filtros: `de`, `ate`, `entidade`, `acao`, `usuario_id`, `page`, `page_size`. Login: após 5 falhas para o mesmo e-mail e IP, responde 429 por 15 minutos.

## WebSocket
| Canal | Descrição |
|---|---|
| `/ws/reservas` | Eventos em tempo real: nova reserva, cancelamento, sala indisponível |
