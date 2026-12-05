import uuid
from datetime import date, time
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator

from app.models import Recorrencia, StatusReserva

Motivo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Nome = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class ParticipanteDados(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nome: Nome
    email: EmailStr


class ReservaDados(BaseModel):
    sala_id: uuid.UUID
    motivo: Motivo
    data: date
    inicio: time
    fim: time
    qtd_participantes: int = Field(ge=1, le=10000)
    participantes: list[ParticipanteDados] = Field(default=[], max_length=200)


class ReservaNova(ReservaDados):
    recorrencia: Recorrencia | None = None
    repetir_ate: date | None = None

    @model_validator(mode="after")
    def conferir_recorrencia(self):
        if self.recorrencia and (not self.repetir_ate or self.repetir_ate < self.data):
            raise ValueError("Informe até quando a reserva se repete.")
        return self


class ReservaSaida(BaseModel):
    id: uuid.UUID
    sala_id: uuid.UUID
    sala_nome: str
    usuario_id: uuid.UUID
    responsavel: str
    motivo: str
    data: date
    inicio: str
    fim: str
    qtd_participantes: int
    participantes: list[ParticipanteDados]
    status: StatusReserva
    recorrencia: Recorrencia | None
    em_serie: bool
    pode_alterar: bool
    pode_aprovar: bool


class Horario(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    abertura: time
    fechamento: time

    @model_validator(mode="after")
    def conferir(self):
        if self.fechamento <= self.abertura:
            raise ValueError("O fechamento deve ser depois da abertura.")
        return self


class FeriadoDados(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    data: date
    descricao: Nome


class FeriadoSaida(FeriadoDados):
    id: uuid.UUID


class Ocupacao(BaseModel):
    inicio: str
    fim: str
    status: StatusReserva
