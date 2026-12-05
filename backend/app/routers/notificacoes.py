import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.auth.dependencies import usuario_liberado
from app.database.session import get_db
from app.models import Notificacao, Usuario, agora

router = APIRouter(prefix="/notificacoes", tags=["notificacoes"])


class NotificacaoSaida(BaseModel):
    id: uuid.UUID
    titulo: str
    mensagem: str
    criada_em: datetime
    lida: bool


class Caixa(BaseModel):
    itens: list[NotificacaoSaida]
    nao_lidas: int


@router.get("", response_model=Caixa)
def listar(usuario: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    minhas = Notificacao.usuario_id == usuario.id
    itens = db.scalars(select(Notificacao).where(minhas).order_by(Notificacao.criada_em.desc()).limit(30))
    nao_lidas = db.scalar(select(func.count()).select_from(Notificacao).where(minhas, Notificacao.lida_em.is_(None)))
    return {
        "nao_lidas": nao_lidas,
        "itens": [
            {"id": n.id, "titulo": n.titulo, "mensagem": n.mensagem,
             "criada_em": n.criada_em.replace(tzinfo=timezone.utc), "lida": n.lida_em is not None}
            for n in itens
        ],
    }


@router.patch("/lidas", status_code=204)
def ler_todas(usuario: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    db.execute(update(Notificacao).where(Notificacao.usuario_id == usuario.id,
                                         Notificacao.lida_em.is_(None)).values(lida_em=agora()))
    db.commit()
    return Response(status_code=204)


@router.patch("/{notificacao_id}/lida", status_code=204)
def ler(notificacao_id: uuid.UUID, usuario: Usuario = Depends(usuario_liberado),
        db: Session = Depends(get_db)):
    n = db.get(Notificacao, notificacao_id)
    if not n or n.usuario_id != usuario.id:  # não revela notificação alheia
        raise HTTPException(404, "Notificação não encontrada")
    n.lida_em = n.lida_em or agora()
    db.commit()
    return Response(status_code=204)
