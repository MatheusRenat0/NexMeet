from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.models import Perfil
from tests.test_auth_usuarios import API, SENHA, cabecalho, client, criar, db, entrar  # noqa: F401
from tests.test_reservas import DIA, como, corpo, horario_padrao, nova_sala, reservar  # noqa: F401


def test_login_bloqueia_apos_falhas_repetidas(client, db):
    u = criar(db)
    for _ in range(5):
        assert entrar(client, u, "errada-123").status_code == 401
    r = entrar(client, u, SENHA)
    assert r.status_code == 429 and r.headers["retry-after"] == "900"
    assert entrar(client, criar(db)).status_code == 200  # outra conta não é afetada


def test_acerto_zera_a_contagem(client, db):
    u = criar(db)
    for _ in range(2):
        for _ in range(4):
            entrar(client, u, "errada-123")
        assert entrar(client, u).status_code == 200


def test_producao_recusa_segredo_vazio_ou_curto():
    for segredo in ("", "curto"):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, environment="production", jwt_secret_key=segredo)


def test_auditoria_so_para_admin_com_filtros(client, db):
    _, colaborador = como(client, db)
    assert client.get(f"{API}/auditoria", headers=colaborador).status_code == 403
    admin, h = como(client, db, Perfil.ADMINISTRADOR)
    reservar(client, h, corpo(nova_sala(db)))
    params = {"usuario_id": str(admin.id), "entidade": "reserva", "acao": "criacao"}
    r = client.get(f"{API}/auditoria", headers=h, params=params).json()
    assert r["total"] == 1
    assert r["itens"][0]["descricao"] == "Reserva criada" and r["itens"][0]["usuario"] == admin.nome
    todos = client.get(f"{API}/auditoria", headers=h, params={"usuario_id": str(admin.id), "page_size": 1}).json()
    assert len(todos["itens"]) == 1 and todos["total"] >= 2  # login + reserva
    assert client.delete(f"{API}/auditoria", headers=h).status_code == 405


def test_manutencao_por_periodo_bloqueia_e_sinaliza(client, db):
    _, colaborador = como(client, db)
    _, admin = como(client, db, Perfil.ADMINISTRADOR)
    sala = nova_sala(db)
    reservar(client, colaborador, corpo(sala))
    url = f"{API}/salas/{sala.id}/manutencoes"
    periodo = {"inicio": DIA.isoformat(), "fim": (DIA + timedelta(days=2)).isoformat(), "motivo": "Pintura"}
    assert client.post(url, headers=colaborador, json=periodo).status_code == 403
    r = client.post(url, headers=admin, json=periodo)
    assert r.status_code == 201 and r.json()["reservas_afetadas"] == 1

    bloqueada = reservar(client, colaborador, corpo(sala, "14:00", "15:00", dia=DIA + timedelta(days=1)))
    assert bloqueada.status_code == 409 and "manutenção" in bloqueada.json()["detail"]
    assert reservar(client, colaborador, corpo(sala, dia=DIA + timedelta(days=3))).status_code == 201
    assert client.get(url, headers=colaborador).json()[0]["motivo"] == "Pintura"

    invertido = {"inicio": periodo["fim"], "fim": periodo["inicio"]}
    assert client.post(url, headers=admin, json=invertido).status_code == 422
    assert client.delete(f"{url}/{r.json()['id']}", headers=admin).status_code == 204
    assert reservar(client, colaborador, corpo(sala, "14:00", "15:00", dia=DIA + timedelta(days=1))).status_code == 201
