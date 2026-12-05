from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import exigir_perfil
from app.database.session import get_db
from app.models import Perfil
from app.services import dashboard as service

# Administrador e Coordenador (docs/07-ui).
router = APIRouter(
    prefix="/dashboard", tags=["dashboard"],
    dependencies=[Depends(exigir_perfil(Perfil.ADMINISTRADOR, Perfil.COORDENADOR))],
)


def periodo(de: date, ate: date) -> tuple[date, date]:
    if ate < de or (ate - de).days > 366:
        raise HTTPException(400, "Período inválido.")
    return de, ate


@router.get("/kpis")
def kpis(p=Depends(periodo), db: Session = Depends(get_db)):
    return service.kpis(db, *p)


@router.get("/ranking-salas")
def ranking(p=Depends(periodo), db: Session = Depends(get_db)):
    return service.ranking(db, *p)


@router.get("/picos")
def picos(p=Depends(periodo), db: Session = Depends(get_db)):
    return service.picos(db, *p)


@router.get("/base")
def base(p=Depends(periodo), db: Session = Depends(get_db)):
    return service.base(db, *p)
