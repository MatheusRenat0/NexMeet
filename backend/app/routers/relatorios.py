from datetime import date

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.auth.dependencies import exigir_perfil
from app.database.session import get_db
from app.models import Perfil
from app.routers.dashboard import periodo
from app.services import relatorios as service

# Somente Administrador (US-11).
router = APIRouter(prefix="/relatorios", tags=["relatorios"],
                   dependencies=[Depends(exigir_perfil(Perfil.ADMINISTRADOR))])

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _arquivo(conteudo: bytes, tipo: str, de: date, ate: date, extensao: str) -> Response:
    nome = f"reservas_{de.isoformat()}_{ate.isoformat()}.{extensao}"
    return Response(conteudo, media_type=tipo,
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})


@router.get("/reservas.xlsx")
def reservas_excel(p=Depends(periodo), f: service.Filtros = Depends(), db: Session = Depends(get_db)):
    return _arquivo(service.excel(*p, f, service.linhas(db, *p, f)), XLSX, *p, "xlsx")


@router.get("/reservas.pdf")
def reservas_pdf(p=Depends(periodo), f: service.Filtros = Depends(), db: Session = Depends(get_db)):
    return _arquivo(service.pdf(*p, f, service.linhas(db, *p, f)), "application/pdf", *p, "pdf")
