# ADR-0003 — MySQL como banco de dados

**Status:** Aceito
**Data:** 2026-12-05

## Contexto
O ADR-0001 definiu PostgreSQL. Antes de existir qualquer código de banco, o responsável pelo projeto decidiu usar MySQL.

## Decisão
- MySQL 8.4, rodando via Docker Compose, com SQLAlchemy, Alembic e o driver PyMySQL.

## Alternativas consideradas
- PostgreSQL (decisão anterior) — permite impedir reservas sobrepostas com uma restrição no próprio banco.

## Consequências
- Conflito de horário (RN-01) depende da aplicação: travar a sala com `SELECT ... FOR UPDATE` e testar concorrência contra MySQL real.
- DDL no MySQL não é transacional: uma migration que falha no meio deixa o esquema parcial.
