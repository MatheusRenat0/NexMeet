import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth.dependencies import exigir_perfil
from app.database.session import get_db
from app.models import Perfil, Usuario
from app.repositories import usuarios as repo
from app.schemas import usuarios as schemas
from app.services import usuarios as service

# Todo o módulo é restrito ao Administrador (RF-06, RN-12).
admin = exigir_perfil(Perfil.ADMINISTRADOR)
router = APIRouter(prefix="/usuarios", tags=["usuarios"], dependencies=[Depends(admin)])


@router.get("", response_model=schemas.Pagina)
def listar(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
           db: Session = Depends(get_db)):
    itens, total = repo.listar(db, page, page_size)
    return {"itens": itens, "total": total}


@router.post("", response_model=schemas.UsuarioSaida, status_code=201)
def criar(dados: schemas.UsuarioNovo, autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return service.criar(db, autor, dados.nome, dados.email, dados.perfil, dados.senha, setor=dados.setor)


@router.get("/{usuario_id}", response_model=schemas.UsuarioSaida)
def obter(usuario_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.obter(db, usuario_id)


@router.put("/{usuario_id}", response_model=schemas.UsuarioSaida)
def editar(usuario_id: uuid.UUID, dados: schemas.UsuarioDados,
           autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return service.editar(db, autor, usuario_id, dados.nome, dados.email, dados.perfil, dados.setor)


@router.patch("/{usuario_id}/ativar", response_model=schemas.UsuarioSaida)
def ativar(usuario_id: uuid.UUID, dados: schemas.AtivoDados,
           autor: Usuario = Depends(admin), db: Session = Depends(get_db)):
    return service.definir_ativo(db, autor, usuario_id, dados.ativo)


@router.get("/{usuario_id}/historico", response_model=list[schemas.HistoricoItem])
def historico(usuario_id: uuid.UUID, db: Session = Depends(get_db)):
    service.obter(db, usuario_id)
    return [
        {"data": log.criado_em.isoformat() + "Z", "autor": autor, "descricao": log.detalhes["descricao"]}
        for log, autor in repo.historico(db, usuario_id)
    ]
