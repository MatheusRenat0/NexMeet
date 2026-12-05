"""Tabelas de docs/04-database/modelagem-banco.md. Datas gravadas sempre em UTC."""
import enum
import uuid
from datetime import date, datetime, time, timezone

from sqlalchemy import JSON, CheckConstraint, Column, Enum, ForeignKey, Index, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def agora() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def enum_de(tipo: type[enum.Enum]) -> Enum:
    # Grava o valor ("administrador"), não o nome do membro.
    return Enum(tipo, values_callable=lambda t: [m.value for m in t])


class Perfil(enum.Enum):
    ADMINISTRADOR = "administrador"
    COORDENADOR = "coordenador"
    COLABORADOR = "colaborador"
    VISITANTE = "visitante"


class StatusSala(enum.Enum):
    DISPONIVEL = "disponivel"
    MANUTENCAO = "manutencao"
    INATIVA = "inativa"


class StatusReserva(enum.Enum):
    PENDENTE = "pendente"
    CONFIRMADA = "confirmada"
    CANCELADA = "cancelada"


class Recorrencia(enum.Enum):
    DIARIA = "diaria"
    SEMANAL = "semanal"
    MENSAL = "mensal"


class Acao(enum.Enum):
    CRIACAO = "criacao"
    EDICAO = "edicao"
    CANCELAMENTO = "cancelamento"
    EXCLUSAO = "exclusao"
    LOGIN = "login"


class ComId:
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)


class Usuario(ComId, Base):
    __tablename__ = "usuarios"

    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    perfil: Mapped[Perfil] = mapped_column(enum_de(Perfil))
    setor: Mapped[str] = mapped_column(String(80), default="", server_default="")
    ativo: Mapped[bool] = mapped_column(default=True)
    trocar_senha: Mapped[bool] = mapped_column(default=False, server_default="0")
    criado_em: Mapped[datetime] = mapped_column(default=agora)
    atualizado_em: Mapped[datetime] = mapped_column(default=agora, onupdate=agora)


class Sessao(ComId, Base):
    """Uma por login. Guarda o hash do refresh token vigente; revogável (RF-03)."""

    __tablename__ = "sessoes"

    usuario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expira_em: Mapped[datetime]
    revogada_em: Mapped[datetime | None]
    criado_em: Mapped[datetime] = mapped_column(default=agora)

    usuario: Mapped[Usuario] = relationship()


class TokenRecuperacao(ComId, Base):
    __tablename__ = "tokens_recuperacao"

    usuario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expira_em: Mapped[datetime]
    usado_em: Mapped[datetime | None]


class Sala(ComId, Base):
    __tablename__ = "salas"
    __table_args__ = (CheckConstraint("capacidade > 0", name="capacidade_positiva"),)

    nome: Mapped[str] = mapped_column(String(120))
    capacidade: Mapped[int]
    localizacao: Mapped[str] = mapped_column(String(120))  # andar
    escritorio: Mapped[str] = mapped_column(String(120), default="", server_default="")
    executiva: Mapped[bool] = mapped_column(default=False)
    status: Mapped[StatusSala] = mapped_column(enum_de(StatusSala), default=StatusSala.DISPONIVEL)
    criado_em: Mapped[datetime] = mapped_column(default=agora)

    recursos: Mapped[list["Recurso"]] = relationship(
        secondary="sala_recurso", order_by="Recurso.nome", lazy="selectin"
    )
    fotos: Mapped[list["SalaFoto"]] = relationship(
        cascade="all, delete-orphan", order_by="SalaFoto.url", lazy="selectin"
    )


class Manutencao(ComId, Base):
    """Período de manutenção, em dias inteiros (início e fim inclusive)."""

    __tablename__ = "manutencoes"
    __table_args__ = (
        CheckConstraint("fim >= inicio", name="periodo_valido"),
        Index(None, "sala_id", "inicio", "fim"),
    )

    sala_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("salas.id", ondelete="CASCADE"))
    inicio: Mapped[date]
    fim: Mapped[date]
    motivo: Mapped[str] = mapped_column(String(255), default="")


class Recurso(ComId, Base):
    __tablename__ = "recursos"

    nome: Mapped[str] = mapped_column(String(60), unique=True)


sala_recurso = Table(
    "sala_recurso",
    Base.metadata,
    Column("sala_id", ForeignKey("salas.id", ondelete="CASCADE"), primary_key=True),
    Column("recurso_id", ForeignKey("recursos.id", ondelete="CASCADE"), primary_key=True),
)


class SalaFoto(ComId, Base):
    __tablename__ = "sala_fotos"

    sala_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("salas.id", ondelete="CASCADE"))
    url: Mapped[str] = mapped_column(String(500))


class Reserva(ComId, Base):
    __tablename__ = "reservas"
    __table_args__ = (
        CheckConstraint("fim > inicio", name="periodo_valido"),
        Index(None, "sala_id", "inicio", "fim"),
    )

    # Sem CASCADE: o histórico de reservas é preservado (RN-13, RN-14).
    usuario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("usuarios.id"))
    sala_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("salas.id"))
    inicio: Mapped[datetime]
    fim: Mapped[datetime]
    status: Mapped[StatusReserva] = mapped_column(enum_de(StatusReserva))
    motivo: Mapped[str] = mapped_column(String(255))
    qtd_participantes: Mapped[int] = mapped_column(default=1, server_default="1")
    recorrencia: Mapped[Recorrencia | None] = mapped_column(enum_de(Recorrencia))
    recorrencia_grupo_id: Mapped[uuid.UUID | None] = mapped_column(index=True)
    aprovado_por: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("usuarios.id"))
    criado_em: Mapped[datetime] = mapped_column(default=agora)
    lembrete_enviado_em: Mapped[datetime | None]  # RN-17: enviado uma única vez

    sala: Mapped[Sala] = relationship(lazy="joined")
    usuario: Mapped[Usuario] = relationship(foreign_keys=[usuario_id], lazy="joined")
    participantes: Mapped[list["Participante"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin"
    )


class Configuracao(Base):
    """Linha única (id = 1) com o horário comercial (RN-02, RF-33)."""

    __tablename__ = "configuracoes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    abertura: Mapped[time]
    fechamento: Mapped[time]


class Notificacao(ComId, Base):
    __tablename__ = "notificacoes"
    __table_args__ = (Index(None, "usuario_id", "criada_em"),)

    usuario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"))
    reserva_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("reservas.id", ondelete="CASCADE"))
    titulo: Mapped[str] = mapped_column(String(120))
    mensagem: Mapped[str] = mapped_column(String(500))
    criada_em: Mapped[datetime] = mapped_column(default=agora)
    lida_em: Mapped[datetime | None]
    # Fila de e-mail: pendente é marcado só quando há SMTP configurado.
    email_pendente: Mapped[bool] = mapped_column(default=False, index=True)
    email_tentativas: Mapped[int] = mapped_column(default=0)
    email_enviado_em: Mapped[datetime | None]

    usuario: Mapped[Usuario] = relationship()


class Participante(ComId, Base):
    __tablename__ = "participantes"

    reserva_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reservas.id", ondelete="CASCADE"))
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254))


class Feriado(ComId, Base):
    __tablename__ = "feriados"

    data: Mapped[date] = mapped_column(unique=True)
    descricao: Mapped[str] = mapped_column(String(120))


class LogAuditoria(ComId, Base):
    __tablename__ = "logs_auditoria"
    __table_args__ = (Index(None, "entidade", "entidade_id"),)

    usuario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("usuarios.id"))
    entidade: Mapped[str] = mapped_column(String(40))
    entidade_id: Mapped[uuid.UUID]
    acao: Mapped[Acao] = mapped_column(enum_de(Acao))
    detalhes: Mapped[dict | None] = mapped_column(JSON)
    criado_em: Mapped[datetime] = mapped_column(default=agora)
