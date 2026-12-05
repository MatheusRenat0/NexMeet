from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.auth.dependencies import sessao_atual, usuario_autenticado
from app.database.session import get_db
from app.models import Sessao, Usuario
from app.schemas import auth as schemas
from app.schemas.usuarios import UsuarioSaida
from app.services import auth as service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=schemas.TokenResponse)
def login(dados: schemas.LoginRequest, db: Session = Depends(get_db)):
    return service.login(db, dados.email, dados.senha)


@router.post("/refresh", response_model=schemas.TokenResponse)
def refresh(dados: schemas.RefreshRequest, db: Session = Depends(get_db)):
    return service.renovar(db, dados.refresh_token)


@router.post("/logout", status_code=204)
def logout(sessao: Sessao = Depends(sessao_atual), db: Session = Depends(get_db)):
    service.logout(db, sessao)
    return Response(status_code=204)


@router.get("/me", response_model=UsuarioSaida)
def me(usuario: Usuario = Depends(usuario_autenticado)):
    return usuario


@router.post("/forgot-password", status_code=202)
def forgot_password(dados: schemas.RecuperarRequest, db: Session = Depends(get_db)):
    service.solicitar_recuperacao(db, dados.email)
    return {"enviado": True}


@router.post("/reset-password", status_code=204)
def reset_password(dados: schemas.RedefinirRequest, db: Session = Depends(get_db)):
    service.redefinir_senha(db, dados.token, dados.nova)
    return Response(status_code=204)


@router.put("/change-password", status_code=204)
def change_password(
    dados: schemas.AlterarSenhaRequest,
    sessao: Sessao = Depends(sessao_atual),
    db: Session = Depends(get_db),
):
    service.alterar_senha(db, sessao, dados.atual, dados.nova)
    return Response(status_code=204)
