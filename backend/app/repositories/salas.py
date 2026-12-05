import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Acao, LogAuditoria, Recurso, Reserva, Sala, StatusReserva, StatusSala, Usuario, agora


def por_id(db: Session, sala_id: uuid.UUID, travar: bool = False) -> Sala | None:
    return db.get(Sala, sala_id, with_for_update=travar or None)


def listar(db: Session, pagina: int, tamanho: int, incluir_inativas: bool) -> tuple[list[Sala], int]:
    filtro = [] if incluir_inativas else [Sala.status != StatusSala.INATIVA]
    total = db.scalar(select(func.count()).select_from(Sala).where(*filtro))
    consulta = select(Sala).where(*filtro).order_by(Sala.nome, Sala.id)
    itens = db.scalars(consulta.offset((pagina - 1) * tamanho).limit(tamanho)).all()
    return list(itens), total


def recursos(db: Session, ids: list[uuid.UUID] | None = None) -> list[Recurso]:
    consulta = select(Recurso).order_by(Recurso.nome)
    if ids is not None:
        consulta = consulta.where(Recurso.id.in_(ids))
    return list(db.scalars(consulta).all())


def contar_reservas(db: Session, sala_id: uuid.UUID, apenas_futuras_ativas: bool = False) -> int:
    consulta = select(func.count()).select_from(Reserva).where(Reserva.sala_id == sala_id)
    if apenas_futuras_ativas:
        consulta = consulta.where(Reserva.fim > agora(), Reserva.status != StatusReserva.CANCELADA)
    return db.scalar(consulta)


def registrar(db: Session, autor: Usuario, sala: Sala, acao: Acao, descricao: str) -> None:
    db.add(LogAuditoria(
        usuario_id=autor.id, entidade="sala", entidade_id=sala.id,
        acao=acao, detalhes={"descricao": descricao},
    ))
