import threading
import uuid
from datetime import date, time, timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.exc import OperationalError

from app.database.session import SessionLocal, engine
from app.models import (Configuracao, Feriado, LogAuditoria, Perfil, Recorrencia, Reserva, Sala,
                        Usuario)
from app.schemas.reservas import ReservaNova
from app.services import reservas as service
from tests.test_auth_usuarios import API, cabecalho, client, criar, db, entrar  # noqa: F401

# Um dia de semana futuro e fora de feriados reais cadastrados nos testes.
DIA = date.today() + timedelta(days=400)


@pytest.fixture(autouse=True)
def horario_padrao(request):
    if "db" in request.fixturenames:
        sessao = request.getfixturevalue("db")
        config = sessao.get(Configuracao, 1)
        config.abertura, config.fechamento = time(8), time(18)
        sessao.execute(delete(Feriado))  # desfeito no rollback do teste
        sessao.commit()


def como(client, db, perfil=Perfil.COLABORADOR):
    usuario = criar(db, perfil)
    return usuario, cabecalho(entrar(client, usuario))


def nova_sala(db, executiva=False, capacidade=6):
    sala = Sala(nome=f"S-{uuid.uuid4().hex[:6]}", capacidade=capacidade, localizacao="Térreo",
                executiva=executiva)
    db.add(sala)
    db.commit()
    return sala


def corpo(sala, inicio="10:00", fim="11:00", dia=DIA, **extra):
    return {"sala_id": str(sala.id), "motivo": "Planejamento", "data": dia.isoformat(),
            "inicio": inicio, "fim": fim, "qtd_participantes": 3, **extra}


def reservar(client, h, dados):
    return client.post(f"{API}/reservas", headers=h, json=dados)


def test_conflito_so_quando_ha_sobreposicao_e_cancelar_libera(client, db):
    _, h = como(client, db)
    sala = nova_sala(db)
    primeira = reservar(client, h, corpo(sala))
    assert primeira.status_code == 201
    assert primeira.json()[0]["inicio"] == "10:00" and primeira.json()[0]["status"] == "confirmada"
    r = reservar(client, h, corpo(sala, "10:30", "11:30"))
    assert r.status_code == 409 and "das 10:00 às 11:00" in r.json()["detail"]
    assert reservar(client, h, corpo(sala, "11:00", "12:00")).status_code == 201  # encostada
    rid = primeira.json()[0]["id"]
    assert client.delete(f"{API}/reservas/{rid}", headers=h).status_code == 204
    assert reservar(client, h, corpo(sala)).status_code == 201  # RN-09


def test_regras_de_horario_capacidade_feriado_passado_e_visitante(client, db):
    _, h = como(client, db)
    sala = nova_sala(db)
    assert reservar(client, h, corpo(sala, "07:00", "08:30")).status_code == 400
    assert reservar(client, h, corpo(sala, "11:00", "10:00")).status_code == 400
    assert reservar(client, h, corpo(sala, qtd_participantes=7)).status_code == 400
    assert reservar(client, h, corpo(sala, dia=date.today() - timedelta(days=1))).status_code == 400
    db.add(Feriado(data=DIA, descricao="Dia teste"))
    db.commit()
    assert "feriado" in reservar(client, h, corpo(sala)).json()["detail"]
    _, visitante = como(client, db, Perfil.VISITANTE)
    assert reservar(client, visitante, corpo(sala)).status_code == 403


def test_sala_executiva_precisa_de_aprovacao(client, db):
    _, h = como(client, db)
    rid = reservar(client, h, corpo(nova_sala(db, executiva=True))).json()[0]["id"]
    url = f"{API}/reservas/{rid}"
    assert client.get(url, headers=h).json()["status"] == "pendente"
    assert client.patch(f"{url}/aprovar", headers=h).status_code == 403
    _, coordenador = como(client, db, Perfil.COORDENADOR)
    assert client.patch(f"{url}/aprovar", headers=coordenador).json()["status"] == "confirmada"
    assert client.patch(f"{url}/reprovar", headers=coordenador).status_code == 409


def test_so_dono_ou_admin_altera(client, db):
    _, dono = como(client, db)
    sala = nova_sala(db)
    convidado = {"nome": "Ana", "email": "ana@exemplo.com"}
    rid = reservar(client, dono, corpo(sala, participantes=[convidado])).json()[0]["id"]
    url = f"{API}/reservas/{rid}"
    _, outro = como(client, db)
    assert client.get(url, headers=outro).json()["participantes"] == []
    assert client.put(url, headers=outro, json=corpo(sala, "14:00", "15:00")).status_code == 403
    assert client.delete(url, headers=outro).status_code == 403
    r = client.put(url, headers=dono, json=corpo(sala, "10:30", "11:30"))
    assert r.status_code == 200 and r.json()["inicio"] == "10:30"
    _, admin = como(client, db, Perfil.ADMINISTRADOR)
    assert client.delete(url, headers=admin).status_code == 204


def test_serie_entra_inteira_ou_nao_entra(client, db):
    _, h = como(client, db)
    sala = nova_sala(db)
    reservar(client, h, corpo(sala, dia=DIA + timedelta(days=14)))
    semanal = corpo(sala, recorrencia="semanal", repetir_ate=(DIA + timedelta(days=21)).isoformat())
    assert reservar(client, h, semanal).status_code == 409
    periodo = {"de": DIA.isoformat(), "ate": (DIA + timedelta(days=30)).isoformat(), "sala_id": str(sala.id)}
    assert len(client.get(f"{API}/reservas", headers=h, params=periodo).json()) == 1

    r = reservar(client, h, {**semanal, "inicio": "14:00", "fim": "15:00"})
    assert r.status_code == 201 and len(r.json()) == 4
    ids = [x["id"] for x in r.json()]
    client.delete(f"{API}/reservas/{ids[0]}", headers=h)
    assert client.get(f"{API}/reservas/{ids[1]}", headers=h).json()["status"] == "confirmada"
    client.delete(f"{API}/reservas/{ids[1]}", headers=h, params={"serie": True})
    assert client.get(f"{API}/reservas/{ids[3]}", headers=h).json()["status"] == "cancelada"


def test_serie_mensal_pula_meses_sem_o_dia():
    datas = service.datas_da_serie(date(2027, 1, 31), Recorrencia.MENSAL, date(2027, 5, 31))
    assert datas == [date(2027, 1, 31), date(2027, 3, 31), date(2027, 5, 31)]


def test_somente_admin_configura_horario_e_feriados(client, db):
    _, h = como(client, db)
    novo = {"abertura": "09:00", "fechamento": "17:00"}
    assert client.put(f"{API}/configuracoes/horario", headers=h, json=novo).status_code == 403
    _, admin = como(client, db, Perfil.ADMINISTRADOR)
    assert client.put(f"{API}/configuracoes/horario", headers=admin, json=novo).status_code == 200
    assert reservar(client, h, corpo(nova_sala(db), "08:00", "09:30")).status_code == 400
    feriado = {"data": DIA.isoformat(), "descricao": "Teste"}
    assert client.post(f"{API}/feriados", headers=h, json=feriado).status_code == 403
    assert client.post(f"{API}/feriados", headers=admin, json=feriado).status_code == 201
    assert client.post(f"{API}/feriados", headers=admin, json=feriado).status_code == 409


def test_concorrencia_apenas_uma_reserva_vence():
    """Conexões reais e simultâneas (RN-01). Grava de verdade e limpa ao final."""
    try:
        engine.connect().close()
    except OperationalError:
        pytest.skip("MySQL indisponível")
    with SessionLocal() as s:
        usuarios = [criar(s, Perfil.COLABORADOR) for _ in range(6)]
        sala = nova_sala(s)
        ids, sala_id = [u.id for u in usuarios], sala.id
    largada, resultados = threading.Barrier(len(ids)), []
    dados = ReservaNova(sala_id=sala_id, motivo="x", data=DIA, inicio=time(10), fim=time(11),
                        qtd_participantes=1)

    def tentar(usuario_id):
        with SessionLocal() as s:
            usuario = s.get(Usuario, usuario_id)  # leitura antes da trava, como na API
            largada.wait()
            try:
                service.criar(s, usuario, dados)
                resultados.append(201)
            except HTTPException as erro:
                resultados.append(erro.status_code)

    try:
        threads = [threading.Thread(target=tentar, args=(i,)) for i in ids]
        for t in threads:
            t.start()
        for t in threads:
            t.join(30)
        assert sorted(resultados) == [201] + [409] * (len(ids) - 1)
    finally:
        with SessionLocal() as s:
            s.execute(delete(LogAuditoria).where(LogAuditoria.usuario_id.in_(ids)))
            s.execute(delete(Reserva).where(Reserva.sala_id == sala_id))
            s.execute(delete(Sala).where(Sala.id == sala_id))
            s.execute(delete(Usuario).where(Usuario.id.in_(ids)))
            s.commit()
