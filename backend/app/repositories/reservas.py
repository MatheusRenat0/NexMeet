import uuid
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Acao, Configuracao, Feriado, LogAuditoria, Reserva, StatusReserva, Usuario


def por_id(db: Session, reserva_id: uuid.UUID) -> Reserva | None:
    return db.get(Reserva, reserva_id)


def no_periodo(db: Session, de: datetime, ate: datetime, sala_id=None, usuario_id=None,
               setor: str | None = None) -> list[Reserva]:
    consulta = select(Reserva).where(Reserva.inicio < ate, Reserva.fim > de).order_by(Reserva.inicio)
    if sala_id:
        consulta = consulta.where(Reserva.sala_id == sala_id)
    if usuario_id:
        consulta = consulta.where(Reserva.usuario_id == usuario_id)
    if setor:  # setor de quem organizou
        consulta = consulta.where(Reserva.usuario.has(Usuario.setor == setor))
    return list(db.scalars(consulta).unique().all())


def conflito(db: Session, sala_id: uuid.UUID, inicio: datetime, fim: datetime, ignorar=None) -> Reserva | None:
    """RN-01 e RN-09: só reservas canceladas liberam o horário."""
    consulta = select(Reserva).where(
        Reserva.sala_id == sala_id, Reserva.status != StatusReserva.CANCELADA,
        Reserva.inicio < fim, Reserva.fim > inicio,
    )
    if ignorar:
        consulta = consulta.where(Reserva.id != ignorar)
    return db.scalars(consulta.limit(1)).unique().first()


def serie(db: Session, grupo: uuid.UUID) -> list[Reserva]:
    consulta = select(Reserva).where(Reserva.recorrencia_grupo_id == grupo).order_by(Reserva.inicio)
    return list(db.scalars(consulta).unique().all())


def horario(db: Session) -> Configuracao:
    return db.get(Configuracao, 1)


def feriados(db: Session) -> list[Feriado]:
    return list(db.scalars(select(Feriado).order_by(Feriado.data)).all())


def feriado_em(db: Session, dia: date) -> Feriado | None:
    return db.scalar(select(Feriado).where(Feriado.data == dia))


def registrar(db: Session, autor: Usuario, entidade: str, entidade_id: uuid.UUID, acao: Acao, texto: str) -> None:
    db.add(LogAuditoria(
        usuario_id=autor.id, entidade=entidade, entidade_id=entidade_id,
        acao=acao, detalhes={"descricao": texto},
    ))
