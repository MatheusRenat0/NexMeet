"""Notificações no sistema e por e-mail (RF-28, RF-29, RN-16, RN-17)."""
from datetime import timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Notificacao, Perfil, Reserva, StatusReserva, Usuario, agora
from app.services import email

MAX_TENTATIVAS = 3


def _quando(reserva: Reserva) -> str:
    local = reserva.inicio.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(settings.fuso))
    return f"{local:%d/%m/%Y às %H:%M}"


def _criar(db: Session, usuario: Usuario, reserva: Reserva, titulo: str, extra: str = "") -> None:
    texto = f'"{reserva.motivo}" na {reserva.sala.nome}, em {_quando(reserva)}.{extra}'
    db.add(Notificacao(
        usuario_id=usuario.id, reserva_id=reserva.id, titulo=titulo,
        mensagem=texto[:500], email_pendente=email.configurado(),
    ))


def avisar_solicitante(db: Session, reserva: Reserva, titulo: str, ocorrencias: int = 1) -> None:
    extra = f" Série com {ocorrencias} ocorrências." if ocorrencias > 1 else ""
    _criar(db, reserva.usuario, reserva, titulo, extra)


def avisar_aprovadores(db: Session, reserva: Reserva, ocorrencias: int = 1) -> None:
    consulta = select(Usuario).where(
        Usuario.perfil.in_([Perfil.COORDENADOR, Perfil.ADMINISTRADOR]),
        Usuario.ativo, Usuario.id != reserva.usuario_id,
    )
    extra = f" Pedido de {reserva.usuario.nome}."
    if ocorrencias > 1:
        extra += f" Série com {ocorrencias} ocorrências."
    for usuario in db.scalars(consulta):
        _criar(db, usuario, reserva, "Reserva aguardando aprovação", extra)


def gerar_lembretes(db: Session) -> int:
    limite = agora() + timedelta(minutes=settings.lembrete_minutos)
    consulta = select(Reserva).where(
        Reserva.status == StatusReserva.CONFIRMADA, Reserva.lembrete_enviado_em.is_(None),
        Reserva.inicio > agora(), Reserva.inicio <= limite,
    )
    enviados = 0
    for reserva in db.scalars(consulta).unique().all():
        # Marca antes, de forma condicional: com vários processos, só um envia.
        marcou = db.execute(
            update(Reserva)
            .where(Reserva.id == reserva.id, Reserva.lembrete_enviado_em.is_(None))
            .values(lembrete_enviado_em=agora())
        ).rowcount
        if marcou and reserva.usuario.ativo:
            _criar(db, reserva.usuario, reserva, "Lembrete de reunião")
            enviados += 1
    db.commit()
    return enviados


def enviar_emails_pendentes(db: Session) -> int:
    if not email.configurado():
        return 0
    consulta = select(Notificacao).where(Notificacao.email_pendente).order_by(Notificacao.criada_em).limit(50)
    enviados = 0
    for n in db.scalars(consulta).all():
        tentativa = n.email_tentativas
        reservou = db.execute(
            update(Notificacao)
            .where(Notificacao.id == n.id, Notificacao.email_pendente,
                   Notificacao.email_tentativas == tentativa)
            .values(email_tentativas=tentativa + 1)
        ).rowcount
        db.commit()
        if not reservou:
            continue
        ok = email.enviar(n.usuario.email, f"NexMeet: {n.titulo}", n.mensagem)
        n.email_pendente = not ok and tentativa + 1 < MAX_TENTATIVAS
        if ok:
            n.email_enviado_em = agora()
            enviados += 1
        db.commit()
    return enviados
