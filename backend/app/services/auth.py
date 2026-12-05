import logging
import threading
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth.jwt import create_access_token
from app.core import security
from app.core.config import settings
from app.models import Acao, Sessao, TokenRecuperacao, Usuario, agora
from app.repositories import usuarios as repo
from app.services import email as correio

log = logging.getLogger("uvicorn.error")

CREDENCIAIS = "E-mail ou senha inválidos"
# Usado quando o e-mail não existe, para o tempo de resposta não revelar isso.
_HASH_FALSO = security.gerar_hash(security.novo_token())


def _tokens(sessao: Sessao, usuario: Usuario, refresh: str) -> dict:
    return {
        "access_token": create_access_token(str(usuario.id), str(sessao.id)),
        "refresh_token": refresh,
        "usuario": usuario,
    }


def login(db: Session, email: str, senha: str) -> dict:
    usuario = repo.por_email(db, email)
    confere = security.conferir_senha(senha, usuario.senha_hash if usuario else _HASH_FALSO)
    if not usuario or not confere or not usuario.ativo:  # RN-13
        raise HTTPException(401, CREDENCIAIS)
    refresh = security.novo_token()
    sessao = Sessao(
        usuario=usuario, token_hash=security.hash_token(refresh),
        expira_em=agora() + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(sessao)
    repo.registrar(db, usuario, usuario, Acao.LOGIN, "Login")  # RF-32
    db.commit()
    return _tokens(sessao, usuario, refresh)


def renovar(db: Session, refresh: str) -> dict:
    sessao = repo.sessao_por_hash(db, security.hash_token(refresh))
    if not sessao or sessao.revogada_em or sessao.expira_em <= agora() or not sessao.usuario.ativo:
        raise HTTPException(401, "Sessão expirada. Entre novamente.")
    novo = security.novo_token()  # rotação: o anterior deixa de valer
    sessao.token_hash = security.hash_token(novo)
    db.commit()
    return _tokens(sessao, sessao.usuario, novo)


def logout(db: Session, sessao: Sessao) -> None:
    sessao.revogada_em = agora()
    db.commit()


def alterar_senha(db: Session, sessao: Sessao, atual: str, nova: str) -> None:
    usuario = sessao.usuario
    if not security.conferir_senha(atual, usuario.senha_hash):
        raise HTTPException(400, "Senha atual incorreta.")
    if atual == nova:
        raise HTTPException(400, "A nova senha deve ser diferente da atual.")
    usuario.senha_hash = security.gerar_hash(nova)
    usuario.trocar_senha = False
    repo.revogar_sessoes(db, usuario.id, exceto=sessao.id)
    repo.registrar(db, usuario, usuario, Acao.EDICAO, "Senha alterada")
    db.commit()


def solicitar_recuperacao(db: Session, email: str) -> None:
    """Nunca revela se o e-mail existe."""
    usuario = repo.por_email(db, email)
    if not usuario or not usuario.ativo:
        return
    token = security.novo_token()
    db.add(TokenRecuperacao(
        usuario_id=usuario.id, token_hash=security.hash_token(token),
        expira_em=agora() + timedelta(minutes=settings.recuperacao_expire_minutes),
    ))
    db.commit()
    link = f"{settings.frontend_url}/redefinir-senha/{token}"
    if correio.configurado():
        texto = f"Para redefinir sua senha, acesse (vale {settings.recuperacao_expire_minutes} minutos):\n{link}"
        # Em outra thread: o tempo de resposta não revela se o e-mail existe.
        threading.Thread(
            target=correio.enviar, args=(usuario.email, "NexMeet: redefinição de senha", texto), daemon=True
        ).start()
    elif settings.environment == "development":
        log.warning("Link de recuperação (dev): %s", link)


def redefinir_senha(db: Session, token: str, nova: str) -> None:
    registro = repo.recuperacao_por_hash(db, security.hash_token(token))
    if not registro or registro.usado_em or registro.expira_em <= agora():
        raise HTTPException(400, "Link inválido ou expirado. Peça um novo.")
    usuario = repo.por_id(db, registro.usuario_id)
    if not usuario.ativo:
        raise HTTPException(400, "Link inválido ou expirado. Peça um novo.")
    usuario.senha_hash = security.gerar_hash(nova)
    usuario.trocar_senha = False
    registro.usado_em = agora()  # uso único
    repo.revogar_sessoes(db, usuario.id)
    repo.registrar(db, usuario, usuario, Acao.EDICAO, "Senha redefinida por recuperação")
    db.commit()
