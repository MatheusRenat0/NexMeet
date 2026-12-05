"""Dados de teste para visualizar o sistema. Só roda em desenvolvimento.

    python -m app.seed            cria (apaga e recria os de teste, se já existirem)
    python -m app.seed --remover  apaga somente o que este script criou

Os registros de teste têm IDs fixos (uuid5), por isso a remoção não toca nos seus.
"""
import argparse
import random
import secrets
import sys
import uuid
from datetime import date, time, timedelta

from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import settings
from app.database.session import SessionLocal
from app.models import (Feriado, LogAuditoria, Notificacao, Participante, Perfil, Recurso, Reserva, Sala,
                        StatusReserva, StatusSala, Usuario, agora)
from app.services.reservas import para_utc

DOMINIO = "teste.nexmeet.com"

USUARIOS = [
    ("Ana Souza", "ana", Perfil.COORDENADOR),
    ("Paulo Reis", "paulo", Perfil.COORDENADOR),
    ("Carlos Lima", "carlos", Perfil.COLABORADOR),
    ("Marina Alves", "marina", Perfil.COLABORADOR),
    ("Rafael Costa", "rafael", Perfil.COLABORADOR),
    ("Juliana Matos", "juliana", Perfil.COLABORADOR),
    ("Diego Martins", "diego", Perfil.VISITANTE),
]

ESCRITORIOS = {"Sala Aurora": "Matriz", "Sala Horizonte": "Matriz", "Auditório Nex": "Matriz",
               "Sala Atlântico": "Filial Paulista", "Sala Cedro": "Filial Paulista", "Sala Safira": "Filial Paulista"}

# nome, capacidade, localização, executiva, status, recursos, peso (frequência de uso)
SALAS = [
    ("Sala Aurora", 8, "1º andar", False, StatusSala.DISPONIVEL, ["Projetor", "Quadro", "Webcam"], 10),
    ("Sala Horizonte", 12, "1º andar", True, StatusSala.DISPONIVEL, ["TV", "Webcam", "Ar-condicionado"], 5),
    ("Sala Atlântico", 20, "2º andar", False, StatusSala.DISPONIVEL, ["Projetor", "Microfone", "HDMI"], 8),
    ("Sala Cedro", 4, "2º andar", False, StatusSala.DISPONIVEL, ["TV", "Quadro"], 4),
    ("Auditório Nex", 60, "Térreo", True, StatusSala.DISPONIVEL, ["Projetor", "Microfone", "Ar-condicionado"], 2),
    ("Sala Safira", 6, "3º andar", False, StatusSala.MANUTENCAO, ["Projetor", "Ar-condicionado"], 0),
]

MOTIVOS = ["Planejamento semanal", "Daily do time", "Demo para cliente", "Entrevista técnica", "Retrospectiva",
           "Alinhamento comercial", "Treinamento de onboarding", "Revisão de orçamento", "Workshop de design",
           "Reunião de diretoria", "1:1", "Kickoff de projeto",
           "Reunião com cliente", "Reunião com fornecedor", "Reunião interna", "Apresentação de resultados"]


SETORES = {"ana": "Comercial", "paulo": "Tecnologia", "carlos": "Tecnologia", "marina": "Recursos Humanos",
           "rafael": "Comercial", "juliana": "Financeiro", "diego": "Financeiro"}


def fixo(chave: str) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"nexmeet-seed/{chave}")


def feriados_do_ano(ano: int):
    return [(date(ano, 1, 1), "Confraternização Universal"), (date(ano, 4, 21), "Tiradentes"),
            (date(ano, 5, 1), "Dia do Trabalho"), (date(ano, 9, 7), "Independência"),
            (date(ano, 11, 15), "Proclamação da República"), (date(ano, 12, 25), "Natal")]


def remover(db: Session) -> None:
    usuarios = [fixo(f"usuario/{login}") for _, login, _ in USUARIOS]
    salas = [fixo(f"sala/{s[0]}") for s in SALAS]
    # Inclui reservas feitas por você em salas de teste, ou por usuários de teste.
    reservas = db.scalars(
        select(Reserva.id).where(or_(Reserva.sala_id.in_(salas), Reserva.usuario_id.in_(usuarios)))
    ).all()
    db.execute(delete(Notificacao).where(or_(Notificacao.reserva_id.in_(reservas),
                                             Notificacao.usuario_id.in_(usuarios))))
    db.execute(delete(Participante).where(Participante.reserva_id.in_(reservas)))
    db.execute(delete(Reserva).where(Reserva.id.in_(reservas)))
    # Reservas suas aprovadas por um coordenador de teste continuam, sem o aprovador.
    db.execute(update(Reserva).where(Reserva.aprovado_por.in_(usuarios)).values(aprovado_por=None))
    db.execute(delete(LogAuditoria).where(LogAuditoria.usuario_id.in_(usuarios)))
    for sala in db.scalars(select(Sala).where(Sala.id.in_(salas))):
        db.delete(sala)
    ano = date.today().year
    datas = [fixo(f"feriado/{d}") for a in (ano - 1, ano, ano + 1) for d, _ in feriados_do_ano(a)]
    db.execute(delete(Feriado).where(Feriado.id.in_(datas)))
    db.flush()
    db.execute(delete(Usuario).where(Usuario.id.in_(usuarios)))


def criar(db: Session, senha: str) -> int:
    sorteio = random.Random(2026)  # mesma distribuição a cada execução
    hash_senha = security.gerar_hash(senha)
    usuarios = {}
    for nome, login, perfil in USUARIOS:
        usuarios[login] = Usuario(id=fixo(f"usuario/{login}"), nome=nome, email=f"{login}@{DOMINIO}",
                                  perfil=perfil, senha_hash=hash_senha, setor=SETORES[login])
    db.add_all(usuarios.values())

    recursos = {r.nome: r for r in db.scalars(select(Recurso))}
    salas = []
    for nome, capacidade, local, executiva, status, itens, peso in SALAS:
        sala = Sala(id=fixo(f"sala/{nome}"), nome=nome, capacidade=capacidade, localizacao=local,
                    executiva=executiva, status=status, escritorio=ESCRITORIOS[nome], recursos=[recursos[i] for i in itens if i in recursos])
        db.add(sala)
        salas.append((sala, peso))

    hoje = date.today()
    existentes = set(db.scalars(select(Feriado.data)))
    feriados = set(existentes)
    for ano in (hoje.year - 1, hoje.year, hoje.year + 1):
        for dia, descricao in feriados_do_ano(ano):
            feriados.add(dia)
            if dia not in existentes and abs((dia - hoje).days) <= 200:
                db.add(Feriado(id=fixo(f"feriado/{dia}"), data=dia, descricao=descricao))
    db.flush()

    autores = [u for u in usuarios.values() if u.perfil != Perfil.VISITANTE]
    ativas = [s for s, peso in salas if peso]
    pesos = [peso for _, peso in salas if peso]
    # Horários mais disputados no meio da manhã e da tarde.
    inicios = [8, 9, 9, 10, 10, 10, 11, 13, 14, 14, 14, 15, 15, 16, 17]
    total = 0
    for deslocamento in range(-60, 31):
        dia = hoje + timedelta(days=deslocamento)
        if dia.weekday() >= 5 or dia in feriados:
            continue
        ocupado: dict[uuid.UUID, set[int]] = {}
        for _ in range(sorteio.randint(3, 8)):
            sala = sorteio.choices(ativas, pesos)[0]
            hora, duracao = sorteio.choice(inicios), sorteio.choice([1, 1, 1, 2])
            blocos = set(range(hora, hora + duracao))
            if hora + duracao > 18 or blocos & ocupado.setdefault(sala.id, set()):
                continue
            ocupado[sala.id] |= blocos
            autor = sorteio.choice(autores)
            if sorteio.random() < 0.08:
                status = StatusReserva.CANCELADA
            elif sala.executiva and deslocamento >= 0 and sorteio.random() < 0.5:
                status = StatusReserva.PENDENTE
            else:
                status = StatusReserva.CONFIRMADA
            convidados = sorteio.sample([u for u in autores if u is not autor], sorteio.randint(0, 3))
            inicio = para_utc(dia, time(hora))
            db.add(Reserva(
                usuario=autor, sala=sala, motivo=sorteio.choice(MOTIVOS), status=status,
                inicio=inicio, fim=para_utc(dia, time(hora + duracao)),
                qtd_participantes=min(sala.capacidade, len(convidados) + sorteio.randint(1, 4)),
                participantes=[Participante(nome=u.nome, email=u.email) for u in convidados],
                # Passadas não precisam de lembrete.
                lembrete_enviado_em=agora() if inicio < agora() else None,
            ))
            total += 1

    # Um aviso no sino de quem pode aprovar (inclusive a sua conta).
    db.flush()
    aprovadores = db.scalars(select(Usuario).where(
        Usuario.perfil.in_([Perfil.ADMINISTRADOR, Perfil.COORDENADOR]), Usuario.ativo)).all()
    exemplo = db.scalar(select(Reserva).where(Reserva.status == StatusReserva.PENDENTE,
                                              Reserva.inicio > agora()).order_by(Reserva.inicio).limit(1))
    if exemplo:
        for aprovador in aprovadores:
            db.add(Notificacao(usuario_id=aprovador.id, reserva_id=exemplo.id,
                               titulo="Reserva aguardando aprovação",
                               mensagem=f'"{exemplo.motivo}" na {exemplo.sala.nome}. Pedido de {exemplo.usuario.nome}.'))
    return total


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.seed")
    parser.add_argument("--remover", action="store_true")
    parser.add_argument("--senha", help="senha das contas de teste (mínimo de 8 caracteres)")
    args = parser.parse_args()
    if settings.environment != "development":
        sys.exit("Dados de teste só podem ser usados em desenvolvimento.")

    with SessionLocal() as db:
        remover(db)
        if args.remover:
            db.commit()
            print("Dados de teste removidos.")
            return
        senha = args.senha or secrets.token_urlsafe(9)  # nenhuma senha fica no código
        if len(senha) < 8:
            sys.exit("A senha precisa ter ao menos 8 caracteres.")
        total = criar(db, senha)
        db.commit()
    print(f"{len(USUARIOS)} usuários, {len(SALAS)} salas e {total} reservas de teste criados.")
    print(f"Contas de teste: {', '.join(f'{login}@{DOMINIO}' for _, login, _ in USUARIOS)}")
    print(f"Senha de todas (anote; muda a cada execução): {senha}")


if __name__ == "__main__":
    main()
