from pydantic import BaseModel, EmailStr, Field

from app.schemas.usuarios import SENHA, UsuarioSaida


class LoginRequest(BaseModel):
    email: EmailStr
    senha: str = Field(max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    usuario: UsuarioSaida


class RefreshRequest(BaseModel):
    refresh_token: str


class RecuperarRequest(BaseModel):
    email: EmailStr


class RedefinirRequest(BaseModel):
    token: str
    nova: str = SENHA


class AlterarSenhaRequest(BaseModel):
    atual: str = Field(max_length=128)
    nova: str = SENHA
