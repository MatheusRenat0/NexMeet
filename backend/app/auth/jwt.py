from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings


def create_access_token(usuario_id: str, sessao_id: str) -> str:
    """JWT curto (RNF-06). `sid` liga o token à sessão, para o logout revogá-lo."""
    expira = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": usuario_id, "sid": sessao_id, "exp": expira}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "sid", "exp"]},
    )
