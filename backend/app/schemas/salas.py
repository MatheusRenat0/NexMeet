import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models import StatusSala

Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]


class RecursoSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nome: str


class FotoSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    url: str


class SalaSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nome: str
    capacidade: int
    localizacao: str
    escritorio: str
    executiva: bool
    status: StatusSala
    recursos: list[RecursoSaida]
    fotos: list[FotoSaida]


class SalaDados(BaseModel):
    nome: Texto
    capacidade: int = Field(ge=1, le=10000)
    localizacao: Texto
    escritorio: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ""
    executiva: bool = False
    recurso_ids: list[uuid.UUID] = []


class ManutencaoDados(BaseModel):
    em_manutencao: bool


class AtivaDados(BaseModel):
    ativa: bool


class StatusSaida(SalaSaida):
    reservas_afetadas: int  # US-08: reservas futuras a remanejar


class PaginaSalas(BaseModel):
    itens: list[SalaSaida]
    total: int
