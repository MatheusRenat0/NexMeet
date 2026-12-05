"""Consulta dos registros de auditoria (RN-18, RF-31, RF-32). Somente leitura."""
import uuid
from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.dependencies import exigir_perfil
from app.database.session import get_db
from app.models import Acao, LogAuditoria, Perfil, Usuario
from app.services.reservas import para_utc

router = APIRouter(prefix="/auditoria", tags=["auditoria"],
                   dependencies=[Depends(exigir_perfil(Perfil.ADMINISTRADOR))])


class Registro(BaseModel):
    id: uuid.UUID
    data: datetime
    usuario: str
    entidade: str
    entidade_id: uuid.UUID
    acao: Acao
    descricao: str


class Pagina(BaseModel):
    itens: list[Registro]
    total: int


@router.get("", response_model=Pagina)
def listar(de: date | None = None, ate: date | None = None, entidade: str | None = None,
           acao: Acao | None = None, usuario_id: uuid.UUID | None = None,
           page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
           db: Session = Depends(get_db)):
    filtros = []
    if de:
        filtros.append(LogAuditoria.criado_em >= para_utc(de, time.min))
    if ate:
        filtros.append(LogAuditoria.criado_em < para_utc(ate + timedelta(days=1), time.min))
    if entidade:
        filtros.append(LogAuditoria.entidade == entidade)
    if acao:
        filtros.append(LogAuditoria.acao == acao)
    if usuario_id:
        filtros.append(LogAuditoria.usuario_id == usuario_id)

    total = db.scalar(select(func.count()).select_from(LogAuditoria).where(*filtros))
    consulta = (
        select(LogAuditoria, Usuario.nome)
        .join(Usuario, Usuario.id == LogAuditoria.usuario_id)
        .where(*filtros)
        .order_by(LogAuditoria.criado_em.desc(), LogAuditoria.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return {"total": total, "itens": [
        {"id": r.id, "data": r.criado_em.replace(tzinfo=timezone.utc), "usuario": nome,
         "entidade": r.entidade, "entidade_id": r.entidade_id, "acao": r.acao,
         "descricao": (r.detalhes or {}).get("descricao", "")}
        for r, nome in db.execute(consulta)
    ]}
