# NexMeet

Sistema de reservas de salas de reunião, com Vue 3, FastAPI e MySQL. Projeto de portfólio.

## O que faz

- Login com JWT, refresh token revogável, recuperação de senha e perfis (Administrador, Coordenador, Colaborador, Visitante), validados no servidor.
- Salas com recursos, fotos e manutenção (imediata ou programada).
- Reservas com bloqueio de conflito (inclusive simultâneo), horário comercial, feriados, capacidade, recorrência, participantes e aprovação.
- Calendário por mês, semana e dia, com arrastar para reagendar.
- Dashboard com filtros e exportação em PDF e Excel.
- Notificações no sistema e por e-mail (com SMTP configurado) e auditoria.

## Rodar tudo com Docker

1. Copie `.env.example` para `.env` e preencha as senhas e o `JWT_SECRET_KEY`.
2. `docker compose --profile app up -d --build`
3. Crie o primeiro administrador: `docker compose exec api python -m app.cli criar-admin voce@empresa.com "Seu Nome"`
4. Abra http://localhost:8080

Sem SMTP configurado, a recuperação de senha por e-mail não funciona neste modo. Para publicar na internet falta colocar HTTPS na frente.

## Desenvolvimento

- Banco: `docker compose up -d`
- API: veja [backend/README.md](backend/README.md) (inclui dados de teste)
- Interface: em `frontend/`, `npm install` e `npm run dev` (http://localhost:5173)

## Testes

- Backend (precisa do MySQL): em `backend/`, `pip install -r requirements-dev.txt` e `pytest`
- Frontend: em `frontend/`, `npm test`

O GitHub Actions roda os dois e constrói as imagens.

## Documentação

A pasta [docs](docs/) reúne o planejamento original. O que mudou durante a execução está em [docs/PROGRESSO.md](docs/PROGRESSO.md) e nos registros de decisão em [docs/08-decisions](docs/08-decisions/). Redis, RabbitMQ, Celery e WebSocket estavam previstos e ainda não foram adotados.
