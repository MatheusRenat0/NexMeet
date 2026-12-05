# ADR-0004 — Notificações sem fila externa, por ora

**Status:** Aceito (provisório)
**Data:** 2026-12-05

## Contexto
A arquitetura prevê Celery, RabbitMQ e WebSocket. O ambiente atual só tem o MySQL.

## Decisão
- A tabela `notificacoes` funciona como fila; um laço dentro da API gera lembretes e envia e-mails.
- O sino consulta a API a cada 30 segundos.

## Consequências
- Positivas: sem novos serviços; falha de e-mail não afeta a reserva (RNF-08).
- Negativas: RNF-02 e RF-30 ficam pendentes; o processamento só roda enquanto a API está no ar.
