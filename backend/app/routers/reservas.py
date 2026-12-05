import uuid
from datetime import date, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import exigir_perfil, usuario_liberado
from app.database.session import get_db
from app.models import Acao, Feriado, Perfil, StatusReserva, Usuario
from app.repositories import reservas as repo
from app.repositories import usuarios as usuarios_repo
from app.schemas import reservas as schemas
from app.services import reservas as service
from app.services import salas as salas_service

router = APIRouter(tags=["reservas"])
admin = exigir_perfil(Perfil.ADMINISTRADOR)
aprovador = exigir_perfil(*service.APROVADORES)


def _intervalo(de: date, ate: date):
    if ate < de or (ate - de).days > 366:
        raise HTTPException(400, "Período inválido.")
    return service.para_utc(de, time.min), service.para_utc(ate + timedelta(days=1), time.min)


@router.get("/reservas", response_model=list[schemas.ReservaSaida])
def listar(de: date, ate: date, sala_id: uuid.UUID | None = None, usuario_id: uuid.UUID | None = None,
           setor: str | None = None, usuario: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    inicio, fim = _intervalo(de, ate)
    return [service.saida(r, usuario) for r in repo.no_periodo(db, inicio, fim, sala_id, usuario_id, setor)]


@router.post("/reservas", response_model=list[schemas.ReservaSaida], status_code=201)
def criar(dados: schemas.ReservaNova, usuario: Usuario = Depends(usuario_liberado),
          db: Session = Depends(get_db)):
    return [service.saida(r, usuario) for r in service.criar(db, usuario, dados)]


@router.get("/reservas/{reserva_id}", response_model=schemas.ReservaSaida)
def obter(reserva_id: uuid.UUID, usuario: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    return service.saida(service.obter(db, reserva_id), usuario)


@router.put("/reservas/{reserva_id}", response_model=schemas.ReservaSaida)
def editar(reserva_id: uuid.UUID, dados: schemas.ReservaDados,
           usuario: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    return service.saida(service.editar(db, usuario, reserva_id, dados), usuario)


@router.delete("/reservas/{reserva_id}", status_code=204)
def cancelar(reserva_id: uuid.UUID, serie: bool = Query(False),
             usuario: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    service.cancelar(db, usuario, reserva_id, serie)
    return Response(status_code=204)


@router.patch("/reservas/{reserva_id}/aprovar", response_model=schemas.ReservaSaida)
def aprovar(reserva_id: uuid.UUID, serie: bool = Query(False),
            usuario: Usuario = Depends(aprovador), db: Session = Depends(get_db)):
    return service.saida(service.decidir(db, usuario, reserva_id, True, serie), usuario)


@router.patch("/reservas/{reserva_id}/reprovar", response_model=schemas.ReservaSaida)
def reprovar(reserva_id: uuid.UUID, serie: bool = Query(False),
             usuario: Usuario = Depends(aprovador), db: Session = Depends(get_db)):
    return service.saida(service.decidir(db, usuario, reserva_id, False, serie), usuario)


@router.get("/salas/{sala_id}/disponibilidade", response_model=list[schemas.Ocupacao])
def disponibilidade(sala_id: uuid.UUID, data: date, usuario: Usuario = Depends(usuario_liberado),
                    db: Session = Depends(get_db)):
    """Horários ocupados da sala no dia."""
    salas_service.obter(db, sala_id, usuario)
    inicio, fim = _intervalo(data, data)
    return [
        {"inicio": f"{service.para_local(r.inicio):%H:%M}", "fim": f"{service.para_local(r.fim):%H:%M}",
         "status": r.status}
        for r in repo.no_periodo(db, inicio, fim, sala_id)
        if r.status != StatusReserva.CANCELADA
    ]


@router.get("/setores", response_model=list[str])
def setores(_: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    return usuarios_repo.setores(db)


@router.get("/configuracoes/horario", response_model=schemas.Horario)
def ver_horario(_: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    return repo.horario(db)


@router.put("/configuracoes/horario", response_model=schemas.Horario)
def salvar_horario(dados: schemas.Horario, autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    atual = repo.horario(db)
    atual.abertura, atual.fechamento = dados.abertura, dados.fechamento
    repo.registrar(db, autor, "configuracao", uuid.UUID(int=1), Acao.EDICAO,
                   f"Horário comercial: {dados.abertura:%H:%M} às {dados.fechamento:%H:%M}")
    db.commit()
    return atual


@router.get("/feriados", response_model=list[schemas.FeriadoSaida])
def feriados(_: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    return repo.feriados(db)


@router.post("/feriados", response_model=schemas.FeriadoSaida, status_code=201)
def criar_feriado(dados: schemas.FeriadoDados, autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    feriado = Feriado(data=dados.data, descricao=dados.descricao)
    db.add(feriado)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Já existe um feriado nesta data.")
    repo.registrar(db, autor, "feriado", feriado.id, Acao.CRIACAO, f"Feriado {feriado.data}")
    db.commit()
    return feriado


@router.delete("/feriados/{feriado_id}", status_code=204)
def excluir_feriado(feriado_id: uuid.UUID, autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    feriado = db.get(Feriado, feriado_id)
    if not feriado:
        raise HTTPException(404, "Feriado não encontrado")
    repo.registrar(db, autor, "feriado", feriado.id, Acao.EXCLUSAO, f"Feriado {feriado.data}")
    db.delete(feriado)
    db.commit()
    return Response(status_code=204)
