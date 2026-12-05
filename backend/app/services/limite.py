"""Limite de tentativas de login, em memória (a API roda em um único processo)."""
import threading
import time

from fastapi import HTTPException

from app.core.config import settings

_falhas: dict[tuple[str, str], list[float]] = {}
_trava = threading.Lock()


def _recentes(chave) -> list[float]:
    corte = time.monotonic() - settings.login_janela_minutos * 60
    lista = [t for t in _falhas.get(chave, []) if t > corte]
    if lista:
        _falhas[chave] = lista
    else:
        _falhas.pop(chave, None)
    return lista


def conferir(email: str, ip: str) -> None:
    with _trava:
        if len(_recentes((email.lower(), ip))) >= settings.login_max_falhas:
            raise HTTPException(
                429, f"Muitas tentativas. Aguarde {settings.login_janela_minutos} minutos.",
                {"Retry-After": str(settings.login_janela_minutos * 60)},
            )


def registrar_falha(email: str, ip: str) -> None:
    with _trava:
        if len(_falhas) > 10000:  # evita crescimento sem fim
            for chave in list(_falhas):
                _recentes(chave)
        _falhas.setdefault((email.lower(), ip), []).append(time.monotonic())


def limpar(email: str, ip: str) -> None:
    with _trava:
        _falhas.pop((email.lower(), ip), None)
