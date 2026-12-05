import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.models import Perfil

# Política provisória (a oficial ainda não foi definida).
SENHA = Field(min_length=8, max_length=128)
Nome = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120)]
Setor = Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)]


class UsuarioSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nome: str
    email: str
    perfil: Perfil
    setor: str
    ativo: bool
    trocar_senha: bool


class UsuarioDados(BaseModel):
    nome: Nome
    email: EmailStr
    perfil: Perfil  # exatamente um perfil (RN-10)
    setor: Setor = ""


class UsuarioNovo(UsuarioDados):
    senha: str = SENHA


class AtivoDados(BaseModel):
    ativo: bool


class Pagina(BaseModel):
    itens: list[UsuarioSaida]
    total: int


class HistoricoItem(BaseModel):
    data: datetime
    autor: str
    descricao: str
