import uuid
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Acao, Manutencao, Usuario
from app.repositories import salas as repo
from app.services import salas as salas_service
from app.services.reservas import para_utc


def _hoje():
    return datetime.now(ZoneInfo(settings.fuso)).date()


def _afetadas(db: Session, m: Manutencao) -> int:
    return repo.reservas_entre(db, m.sala_id, para_utc(m.inicio, time.min),
                               para_utc(m.fim + timedelta(days=1), time.min))


def _saida(db: Session, m: Manutencao) -> dict:
    return {"id": m.id, "inicio": m.inicio, "fim": m.fim, "motivo": m.motivo,
            "reservas_afetadas": _afetadas(db, m)}


def listar(db: Session, usuario: Usuario, sala_id: uuid.UUID) -> list[dict]:
    salas_service.obter(db, sala_id, usuario)
    return [_saida(db, m) for m in repo.manutencoes(db, sala_id, _hoje())]


def agendar(db: Session, autor: Usuario, sala_id: uuid.UUID, dados) -> dict:
    # Mesma trava das reservas: nenhuma reserva nova entra enquanto o período é gravado.
    sala = salas_service.obter(db, sala_id, travar=True)
    if dados.fim < _hoje():
        raise HTTPException(400, "O período já terminou.")
    m = Manutencao(sala_id=sala.id, inicio=dados.inicio, fim=dados.fim, motivo=dados.motivo)
    db.add(m)
    db.flush()
    repo.registrar(db, autor, sala, Acao.EDICAO,
                   f"Manutenção agendada de {m.inicio:%d/%m/%Y} a {m.fim:%d/%m/%Y}")
    resultado = _saida(db, m)
    db.commit()
    return resultado


def remover(db: Session, autor: Usuario, sala_id: uuid.UUID, manutencao_id: uuid.UUID) -> None:
    sala = salas_service.obter(db, sala_id, travar=True)
    m = db.get(Manutencao, manutencao_id)
    if not m or m.sala_id != sala.id:
        raise HTTPException(404, "Manutenção não encontrada")
    repo.registrar(db, autor, sala, Acao.EDICAO,
                   f"Manutenção de {m.inicio:%d/%m/%Y} a {m.fim:%d/%m/%Y} removida")
    db.delete(m)
    db.commit()
