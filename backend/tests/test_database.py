"""Integração com o MySQL real: rode `docker compose up -d` e `alembic upgrade head`."""
import uuid
from datetime import datetime

import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import DatabaseError, OperationalError
from sqlalchemy.orm import Session

from app.database.base import Base
from app.database.session import engine
from app.models import Perfil, Reserva, Sala, StatusReserva, Usuario


@pytest.fixture
def db():
    try:
        conexao = engine.connect()
    except OperationalError:
        pytest.skip("MySQL indisponível")
    transacao = conexao.begin()
    with Session(bind=conexao) as sessao:
        yield sessao
    transacao.rollback()  # nada fica gravado
    conexao.close()


def _usuario():
    return Usuario(
        nome="Teste", email=f"{uuid.uuid4().hex}@exemplo.com",
        senha_hash="x", perfil=Perfil.COLABORADOR,
    )


def test_todas_as_tabelas_existem(db):
    assert set(Base.metadata.tables) <= set(inspect(db.connection()).get_table_names())


def test_grava_o_valor_do_enum_e_acentos(db):
    u = _usuario()
    u.nome = "João Conceição"
    db.add(u)
    db.flush()
    linha = db.execute(text("select nome, perfil from usuarios where email = :e"), {"e": u.email}).one()
    assert tuple(linha) == ("João Conceição", "colaborador")
    assert db.scalar(select(Usuario).where(Usuario.email == u.email)).id == u.id


def test_banco_recusa_fim_antes_do_inicio(db):
    u, s = _usuario(), Sala(nome="S1", capacidade=4, localizacao="1º andar")
    db.add_all([u, s])
    db.flush()
    db.add(Reserva(
        usuario_id=u.id, sala_id=s.id, motivo="x", status=StatusReserva.CONFIRMADA,
        inicio=datetime(2027, 1, 4, 10), fim=datetime(2027, 1, 4, 9),
    ))
    with pytest.raises(DatabaseError):
        db.flush()
