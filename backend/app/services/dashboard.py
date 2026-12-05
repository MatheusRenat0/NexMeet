"""Indicadores (RF-23 a RF-25). Canceladas só contam como cancelamento."""
from collections import Counter
from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import Session

from app.models import StatusReserva, StatusSala
from app.repositories import reservas as repo
from app.repositories import salas as salas_repo
from app.services.reservas import para_local, para_utc


def _periodo(db: Session, de: date, ate: date):
    return repo.no_periodo(db, para_utc(de, time.min), para_utc(ate + timedelta(days=1), time.min))


def _horas(inicio: datetime, fim: datetime) -> float:
    return (fim - inicio).total_seconds() / 3600


def _salas_ativas(db: Session):
    itens, _ = salas_repo.listar(db, 1, 10000, incluir_inativas=False)
    return itens


def kpis(db: Session, de: date, ate: date) -> dict:
    # Conta pela data de início, no fuso local.
    todas = [r for r in _periodo(db, de, ate) if de <= para_local(r.inicio).date() <= ate]
    validas = [r for r in todas if r.status != StatusReserva.CANCELADA]
    horas = sum(_horas(r.inicio, r.fim) for r in validas)

    salas = _salas_ativas(db)
    ids = {s.id for s in salas}
    horario = repo.horario(db)
    feriados = {f.data for f in repo.feriados(db)}
    dias = sum(1 for i in range((ate - de).days + 1) if de + timedelta(days=i) not in feriados)
    por_dia = _horas(datetime.combine(de, horario.abertura), datetime.combine(de, horario.fechamento))
    disponiveis = len(salas) * dias * por_dia
    ocupadas = sum(_horas(r.inicio, r.fim) for r in validas
                   if r.status == StatusReserva.CONFIRMADA and r.sala_id in ids)
    return {
        "total_reservas": len(validas),
        "horas_reservadas": round(horas, 1),
        "taxa_ocupacao": round(min(100.0, 100 * ocupadas / disponiveis), 1) if disponiveis else 0.0,
        "cancelamentos": len(todas) - len(validas),
        "media_minutos": round(60 * horas / len(validas)) if validas else 0,
        "pendentes": sum(1 for r in validas if r.status == StatusReserva.PENDENTE),
        "salas_disponiveis": sum(1 for s in salas if s.status == StatusSala.DISPONIVEL),
    }


def _validas(db: Session, de: date, ate: date):
    return [r for r in _periodo(db, de, ate)
            if r.status != StatusReserva.CANCELADA and de <= para_local(r.inicio).date() <= ate]


def ranking(db: Session, de: date, ate: date) -> list[dict]:
    totais = {s.id: {"sala": s.nome, "reservas": 0, "horas": 0.0} for s in _salas_ativas(db)}
    for r in _validas(db, de, ate):
        item = totais.setdefault(r.sala_id, {"sala": r.sala.nome, "reservas": 0, "horas": 0.0})
        item["reservas"] += 1
        item["horas"] = round(item["horas"] + _horas(r.inicio, r.fim), 1)
    return sorted(totais.values(), key=lambda i: (-i["reservas"], -i["horas"], i["sala"]))


def picos(db: Session, de: date, ate: date) -> dict:
    horas, dias = Counter(), Counter()
    for r in _validas(db, de, ate):
        inicio, fim = para_local(r.inicio), para_local(r.fim)
        dias[inicio.weekday()] += 1
        # Conta cada hora cheia que a reunião toca.
        ultima = (fim - timedelta(seconds=1)).hour
        for h in range(inicio.hour, ultima + 1):
            horas[h] += 1
    horario = repo.horario(db)
    primeira = min([horario.abertura.hour, *horas])
    ultima = max([horario.fechamento.hour - 1, *horas])
    nomes = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
    return {
        "horas": [{"rotulo": f"{h:02d}h", "total": horas[h]} for h in range(primeira, ultima + 1)],
        "dias": [{"rotulo": n, "total": dias[i]} for i, n in enumerate(nomes)],
    }


def base(db: Session, de: date, ate: date) -> dict:
    """Linhas do período para a tela filtrar e agregar. Sem e-mails de participantes."""
    horario = repo.horario(db)
    feriados = {f.data for f in repo.feriados(db)}
    reservas = []
    for r in _periodo(db, de, ate):
        inicio = para_local(r.inicio)
        if not de <= inicio.date() <= ate:
            continue
        reservas.append({
            "id": r.id, "sala_id": r.sala_id, "sala": r.sala.nome, "escritorio": r.sala.escritorio,
            "andar": r.sala.localizacao, "organizador": r.usuario.nome, "setor": r.usuario.setor, "motivo": r.motivo,
            "data": inicio.date(), "hora": inicio.hour, "minuto": inicio.minute,
            "minutos": round((r.fim - r.inicio).total_seconds() / 60), "status": r.status,
        })
    return {
        "reservas": reservas,
        "salas": [{"id": s.id, "nome": s.nome, "escritorio": s.escritorio, "andar": s.localizacao}
                  for s in _salas_ativas(db)],
        "dias_uteis": sum(1 for i in range((ate - de).days + 1) if de + timedelta(days=i) not in feriados),
        "horas_por_dia": _horas(datetime.combine(de, horario.abertura), datetime.combine(de, horario.fechamento)),
    }
