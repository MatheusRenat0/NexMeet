"""Autenticação e RBAC, validados no backend em toda requisição (RNF-04, RNF-05)."""
import uuid

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth.jwt import decode_access_token
from app.database.session import get_db
from app.models import Perfil, Sessao, Usuario, agora

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

NAO_AUTENTICADO = HTTPException(401, "Token inválido ou expirado", {"WWW-Authenticate": "Bearer"})


def sessao_atual(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> Sessao:
    try:
        dados = decode_access_token(token)
        sessao = db.get(Sessao, uuid.UUID(dados["sid"]))
    except (jwt.PyJWTError, ValueError):
        raise NAO_AUTENTICADO
    if (
        sessao is None
        or sessao.revogada_em is not None
        or sessao.expira_em <= agora()
        or str(sessao.usuario_id) != dados["sub"]
        or not sessao.usuario.ativo  # RN-13
    ):
        raise NAO_AUTENTICADO
    return sessao


def usuario_autenticado(sessao: Sessao = Depends(sessao_atual)) -> Usuario:
    """Qualquer usuário logado, mesmo com troca de senha pendente."""
    return sessao.usuario


def usuario_liberado(usuario: Usuario = Depends(usuario_autenticado)) -> Usuario:
    if usuario.trocar_senha:
        raise HTTPException(403, "Troque a senha temporária para continuar")
    return usuario


def exigir_perfil(*perfis: Perfil):
    def verificar(usuario: Usuario = Depends(usuario_liberado)) -> Usuario:
        if usuario.perfil not in perfis:
            raise HTTPException(403, "Seu perfil não permite esta ação")
        return usuario

    return verificar
