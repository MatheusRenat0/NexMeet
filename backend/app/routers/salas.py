import uuid

from fastapi import APIRouter, Depends, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.auth.dependencies import exigir_perfil, usuario_liberado
from app.core.config import settings
from app.database.session import get_db
from app.models import Perfil, Usuario
from app.repositories import salas as repo
from app.schemas import salas as schemas
from app.services import manutencoes
from app.services import salas as service

# Consulta: qualquer perfil logado. Alterações: só Administrador (RNF-05).
admin = exigir_perfil(Perfil.ADMINISTRADOR)
router = APIRouter(tags=["salas"])


def _com_afetadas(resultado):
    sala, afetadas = resultado
    dados = schemas.SalaSaida.model_validate(sala).model_dump()
    return {**dados, "reservas_afetadas": afetadas}


@router.get("/recursos", response_model=list[schemas.RecursoSaida])
def listar_recursos(_: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    return repo.recursos(db)


@router.get("/salas", response_model=schemas.PaginaSalas)
def listar(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
           usuario: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    itens, total = repo.listar(db, page, page_size, usuario.perfil == Perfil.ADMINISTRADOR)
    return {"itens": itens, "total": total}


@router.get("/salas/{sala_id}", response_model=schemas.SalaSaida)
def obter(sala_id: uuid.UUID, usuario: Usuario = Depends(usuario_liberado), db: Session = Depends(get_db)):
    return service.obter(db, sala_id, usuario)


@router.post("/salas", response_model=schemas.SalaSaida, status_code=201)
def criar(dados: schemas.SalaDados, autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return service.salvar(db, autor, dados)


@router.put("/salas/{sala_id}", response_model=schemas.SalaSaida)
def editar(sala_id: uuid.UUID, dados: schemas.SalaDados,
           autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return service.salvar(db, autor, dados, sala_id)


@router.patch("/salas/{sala_id}/manutencao", response_model=schemas.StatusSaida)
def manutencao(sala_id: uuid.UUID, dados: schemas.ManutencaoDados,
               autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return _com_afetadas(service.manutencao(db, autor, sala_id, dados.em_manutencao))


@router.patch("/salas/{sala_id}/ativar", response_model=schemas.StatusSaida)
def ativar(sala_id: uuid.UUID, dados: schemas.AtivaDados,
           autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return _com_afetadas(service.ativar(db, autor, sala_id, dados.ativa))


@router.delete("/salas/{sala_id}", status_code=204)
def excluir(sala_id: uuid.UUID, autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    service.excluir(db, autor, sala_id)
    return Response(status_code=204)


@router.post("/salas/{sala_id}/fotos", response_model=schemas.SalaSaida, status_code=201)
def adicionar_foto(sala_id: uuid.UUID, arquivo: UploadFile,
                   autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    conteudo = arquivo.file.read(settings.foto_max_bytes + 1)
    return service.adicionar_foto(db, autor, sala_id, conteudo)


@router.delete("/salas/{sala_id}/fotos/{foto_id}", response_model=schemas.SalaSaida)
def remover_foto(sala_id: uuid.UUID, foto_id: uuid.UUID,
                 autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return service.remover_foto(db, autor, sala_id, foto_id)


@router.get("/salas/{sala_id}/manutencoes", response_model=list[schemas.ManutencaoSaida])
def listar_manutencoes(sala_id: uuid.UUID, usuario: Usuario = Depends(usuario_liberado),
                       db: Session = Depends(get_db)):
    return manutencoes.listar(db, usuario, sala_id)


@router.post("/salas/{sala_id}/manutencoes", response_model=schemas.ManutencaoSaida, status_code=201)
def agendar_manutencao(sala_id: uuid.UUID, dados: schemas.ManutencaoPeriodo,
                       autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return manutencoes.agendar(db, autor, sala_id, dados)


@router.delete("/salas/{sala_id}/manutencoes/{manutencao_id}", status_code=204)
def remover_manutencao(sala_id: uuid.UUID, manutencao_id: uuid.UUID,
                       autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    manutencoes.remover(db, autor, sala_id, manutencao_id)
    return Response(status_code=204)
