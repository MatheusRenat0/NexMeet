"""Regras de reserva (RN-01 a RN-09, RN-11). Datas entram no fuso local e são gravadas em UTC."""
import calendar
import uuid
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import (Acao, Participante, Perfil, Recorrencia, Reserva, StatusReserva, StatusSala,
                        Usuario, agora)
from app.repositories import reservas as repo
from app.repositories import salas as salas_repo
from app.services import notificacoes

MAX_OCORRENCIAS = 52
APROVADORES = (Perfil.COORDENADOR, Perfil.ADMINISTRADOR)


def para_utc(dia: date, hora: time) -> datetime:
    local = datetime.combine(dia, hora, ZoneInfo(settings.fuso))
    return local.astimezone(timezone.utc).replace(tzinfo=None)


def para_local(instante: datetime) -> datetime:
    return instante.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(settings.fuso))


def datas_da_serie(primeira: date, recorrencia: Recorrencia | None, ate: date | None) -> list[date]:
    if not recorrencia:
        return [primeira]
    datas, i = [], 0
    while True:
        if recorrencia == Recorrencia.MENSAL:
            ano, mes = divmod(primeira.month - 1 + i, 12)
            ano, mes = primeira.year + ano, mes + 1
            if date(ano, mes, 1) > ate:
                break
            # Meses sem o dia (ex.: 31) são pulados.
            existe = primeira.day <= calendar.monthrange(ano, mes)[1]
            dia = date(ano, mes, primeira.day) if existe else None
        else:
            dia = primeira + timedelta(days=i * (1 if recorrencia == Recorrencia.DIARIA else 7))
            if dia > ate:
                break
        if dia and dia <= ate:
            datas.append(dia)
        if len(datas) > MAX_OCORRENCIAS:
            raise HTTPException(400, f"A repetição passa de {MAX_OCORRENCIAS} ocorrências.")
        i += 1
    return datas


def _pode_reservar(usuario: Usuario) -> None:
    if usuario.perfil == Perfil.VISITANTE:  # RN-11
        raise HTTPException(403, "Visitantes apenas consultam a disponibilidade.")


def _travar_sala(db: Session, sala_id: uuid.UUID, quantidade: int):
    # A trava serializa reservas concorrentes da mesma sala até o commit.
    sala = salas_repo.por_id(db, sala_id, travar=True)
    if not sala or sala.status == StatusSala.INATIVA:
        raise HTTPException(404, "Sala não encontrada")
    if sala.status == StatusSala.MANUTENCAO:  # RN-04
        raise HTTPException(409, "Sala em manutenção não pode ser reservada.")
    if quantidade > sala.capacidade:  # RN-05
        raise HTTPException(400, f"A sala comporta no máximo {sala.capacidade} pessoas.")
    return sala


def _periodo(db: Session, sala_id, dia: date, inicio: time, fim: time, ignorar=None) -> tuple[datetime, datetime]:
    quando = dia.strftime("%d/%m/%Y")
    if fim <= inicio:
        raise HTTPException(400, "O término deve ser depois do início.")
    horario = repo.horario(db)
    if inicio < horario.abertura or fim > horario.fechamento:  # RN-02
        raise HTTPException(400, f"Reservas só podem ocorrer entre {horario.abertura:%H:%M} e {horario.fechamento:%H:%M}.")
    feriado = repo.feriado_em(db, dia)
    if feriado:  # RN-03
        raise HTTPException(400, f"{quando} é feriado ({feriado.descricao}).")
    if salas_repo.manutencao_no_dia(db, sala_id, dia):  # RN-04, RF-11
        raise HTTPException(409, f"A sala estará em manutenção em {quando}.")
    de, ate = para_utc(dia, inicio), para_utc(dia, fim)
    if de < agora():
        raise HTTPException(400, "Não é possível reservar um horário que já passou.")
    outra = repo.conflito(db, sala_id, de, ate, ignorar)
    if outra:  # RN-01
        a, b = para_local(outra.inicio), para_local(outra.fim)
        raise HTTPException(409, f"Conflito de horário em {quando}: sala já reservada das {a:%H:%M} às {b:%H:%M}.")
    return de, ate


def criar(db: Session, usuario: Usuario, dados) -> list[Reserva]:
    _pode_reservar(usuario)
    sala = _travar_sala(db, dados.sala_id, dados.qtd_participantes)
    datas = datas_da_serie(dados.data, dados.recorrencia, dados.repetir_ate)
    grupo = uuid.uuid4() if dados.recorrencia else None
    status = StatusReserva.PENDENTE if sala.executiva else StatusReserva.CONFIRMADA  # RN-06
    # Valida todas antes de gravar: a série entra inteira ou não entra.
    periodos = [_periodo(db, sala.id, d, dados.inicio, dados.fim) for d in datas]
    criadas = []
    for de, ate in periodos:
        reserva = Reserva(
            usuario=usuario, sala=sala, inicio=de, fim=ate, status=status, motivo=dados.motivo,
            qtd_participantes=dados.qtd_participantes, recorrencia=dados.recorrencia,
            recorrencia_grupo_id=grupo,
            participantes=[Participante(nome=p.nome, email=p.email) for p in dados.participantes],
        )
        db.add(reserva)
        db.flush()
        repo.registrar(db, usuario, "reserva", reserva.id, Acao.CRIACAO, "Reserva criada")
        criadas.append(reserva)
    pendente = status == StatusReserva.PENDENTE
    titulo = "Reserva enviada para aprovação" if pendente else "Reserva confirmada"
    notificacoes.avisar_solicitante(db, criadas[0], titulo, len(criadas))
    if pendente:
        notificacoes.avisar_aprovadores(db, criadas[0], len(criadas))
    db.commit()
    return criadas


def obter(db: Session, reserva_id: uuid.UUID) -> Reserva:
    reserva = repo.por_id(db, reserva_id)
    if not reserva:
        raise HTTPException(404, "Reserva não encontrada")
    return reserva


def _dono_ou_admin(usuario: Usuario, reserva: Reserva) -> bool:  # RN-07
    return usuario.perfil == Perfil.ADMINISTRADOR or (
        reserva.usuario_id == usuario.id and usuario.perfil != Perfil.VISITANTE
    )


def _alteravel(usuario: Usuario, reserva: Reserva) -> bool:
    return (_dono_ou_admin(usuario, reserva) and reserva.status != StatusReserva.CANCELADA
            and reserva.fim > agora())


def _exigir_alteravel(usuario: Usuario, reserva: Reserva) -> None:
    if not _dono_ou_admin(usuario, reserva):
        raise HTTPException(403, "Só quem criou a reserva ou um Administrador pode alterá-la.")
    if not _alteravel(usuario, reserva):
        raise HTTPException(400, "Reservas canceladas ou encerradas não podem ser alteradas.")


def editar(db: Session, usuario: Usuario, reserva_id: uuid.UUID, dados) -> Reserva:
    """Altera uma ocorrência. Em sala executiva, volta a aguardar aprovação."""
    reserva = obter(db, reserva_id)
    _exigir_alteravel(usuario, reserva)
    sala = _travar_sala(db, dados.sala_id, dados.qtd_participantes)
    db.refresh(reserva, with_for_update=True)
    _exigir_alteravel(usuario, reserva)
    reserva.inicio, reserva.fim = _periodo(db, sala.id, dados.data, dados.inicio, dados.fim, reserva.id)
    reserva.sala, reserva.motivo = sala, dados.motivo
    reserva.qtd_participantes = dados.qtd_participantes
    reserva.participantes = [Participante(nome=p.nome, email=p.email) for p in dados.participantes]
    reserva.status = StatusReserva.PENDENTE if sala.executiva else StatusReserva.CONFIRMADA
    reserva.aprovado_por = None
    repo.registrar(db, usuario, "reserva", reserva.id, Acao.EDICAO, "Reserva alterada")
    reserva.lembrete_enviado_em = None  # o novo horário merece novo lembrete
    db.flush()
    notificacoes.avisar_solicitante(db, reserva, "Reserva alterada")
    if reserva.status == StatusReserva.PENDENTE:
        notificacoes.avisar_aprovadores(db, reserva)
    db.commit()
    return reserva


def cancelar(db: Session, usuario: Usuario, reserva_id: uuid.UUID, serie: bool) -> None:
    reserva = obter(db, reserva_id)
    _exigir_alteravel(usuario, reserva)
    alvos = [reserva]
    if serie and reserva.recorrencia_grupo_id:  # RN-08: só as que ainda não terminaram
        alvos = [r for r in repo.serie(db, reserva.recorrencia_grupo_id) if _alteravel(usuario, r)]
    for r in alvos:
        r.status = StatusReserva.CANCELADA
        repo.registrar(db, usuario, "reserva", r.id, Acao.CANCELAMENTO, "Reserva cancelada")
    if alvos:
        notificacoes.avisar_solicitante(db, alvos[0], "Reserva cancelada", len(alvos))
    db.commit()


def decidir(db: Session, usuario: Usuario, reserva_id: uuid.UUID, aprovar: bool, serie: bool) -> Reserva:
    reserva = obter(db, reserva_id)
    db.refresh(reserva, with_for_update=True)
    if reserva.status != StatusReserva.PENDENTE:
        raise HTTPException(409, "A reserva não está aguardando aprovação.")
    alvos = [reserva]
    if serie and reserva.recorrencia_grupo_id:
        alvos = [r for r in repo.serie(db, reserva.recorrencia_grupo_id) if r.status == StatusReserva.PENDENTE]
    for r in alvos:
        r.status = StatusReserva.CONFIRMADA if aprovar else StatusReserva.CANCELADA
        r.aprovado_por = usuario.id if aprovar else None
        repo.registrar(db, usuario, "reserva", r.id, Acao.EDICAO if aprovar else Acao.CANCELAMENTO,
                       "Reserva aprovada" if aprovar else "Reserva recusada")
    notificacoes.avisar_solicitante(
        db, alvos[0], "Reserva aprovada" if aprovar else "Reserva recusada", len(alvos))
    db.commit()
    return reserva


def saida(reserva: Reserva, usuario: Usuario) -> dict:
    inicio, fim = para_local(reserva.inicio), para_local(reserva.fim)
    ve_participantes = reserva.usuario_id == usuario.id or usuario.perfil in APROVADORES
    return {
        "id": reserva.id, "sala_id": reserva.sala_id, "sala_nome": reserva.sala.nome,
        "usuario_id": reserva.usuario_id, "responsavel": reserva.usuario.nome, "motivo": reserva.motivo,
        "data": inicio.date(), "inicio": f"{inicio:%H:%M}", "fim": f"{fim:%H:%M}",
        "qtd_participantes": reserva.qtd_participantes,
        "participantes": reserva.participantes if ve_participantes else [],
        "status": reserva.status, "recorrencia": reserva.recorrencia,
        "em_serie": reserva.recorrencia_grupo_id is not None,
        "pode_alterar": _alteravel(usuario, reserva),
        "pode_aprovar": usuario.perfil in APROVADORES and reserva.status == StatusReserva.PENDENTE,
    }
