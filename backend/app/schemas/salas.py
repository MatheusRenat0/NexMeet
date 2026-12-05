import uuid
from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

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


class ManutencaoPeriodo(BaseModel):
    inicio: date
    fim: date
    motivo: Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)] = ""

    @model_validator(mode="after")
    def conferir(self):
        if self.fim < self.inicio:
            raise ValueError("O fim deve ser igual ou posterior ao início.")
        if (self.fim - self.inicio).days > 365:
            raise ValueError("O período não pode passar de um ano.")
        return self


class ManutencaoSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    inicio: date
    fim: date
    motivo: str
    reservas_afetadas: int = 0
