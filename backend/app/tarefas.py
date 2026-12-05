"""Processamento em segundo plano dentro da API (substitui Celery/RabbitMQ por ora)."""
import asyncio
import logging

from app.core.config import settings
from app.database.session import SessionLocal
from app.services import notificacoes

log = logging.getLogger("uvicorn.error")


def executar_uma_vez() -> None:
    with SessionLocal() as db:
        notificacoes.gerar_lembretes(db)
        notificacoes.enviar_emails_pendentes(db)


async def laco() -> None:
    while True:
        try:
            await asyncio.to_thread(executar_uma_vez)
        except Exception:  # o laço não pode morrer por uma falha pontual
            log.exception("Falha nas tarefas em segundo plano")
        await asyncio.sleep(settings.tarefas_intervalo_segundos)
