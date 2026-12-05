"""Fluxos da API contra o MySQL real; tudo é desfeito ao fim de cada teste."""
import logging
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.database.session import engine, get_db
from app.main import app
from app.models import Perfil
from app.services import usuarios

SENHA = "Senha-de-teste-1"
NOVA = "Outra-senha-2"
API = "/api/v1"


@pytest.fixture
def db():
    try:
        conexao = engine.connect()
    except OperationalError:
        pytest.skip("MySQL indisponível")
    transacao = conexao.begin()
    with Session(bind=conexao, join_transaction_mode="create_savepoint", expire_on_commit=False) as s:
        yield s
    transacao.rollback()
    conexao.close()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def criar(db, perfil=Perfil.ADMINISTRADOR, trocar=False):
    email = f"{uuid.uuid4().hex}@exemplo.com"
    return usuarios.criar(db, None, "Pessoa Teste", email, perfil, SENHA, trocar)


def entrar(client, usuario, senha=SENHA):
    return client.post(f"{API}/auth/login", json={"email": usuario.email, "senha": senha})


def cabecalho(resposta):
    return {"Authorization": f"Bearer {resposta.json()['access_token']}"}


def test_login_nao_expoe_hash_e_senha_nao_fica_em_texto(client, db):
    u = criar(db)
    r = entrar(client, u)
    assert r.status_code == 200
    assert "senha_hash" not in r.json()["usuario"]
    assert SENHA not in u.senha_hash
    assert entrar(client, u, "errada-123").status_code == 401


def test_refresh_rotaciona_e_logout_revoga(client, db):
    r = entrar(client, criar(db))
    antigo = r.json()["refresh_token"]
    novo = client.post(f"{API}/auth/refresh", json={"refresh_token": antigo})
    assert novo.status_code == 200
    assert client.post(f"{API}/auth/refresh", json={"refresh_token": antigo}).status_code == 401
    assert client.post(f"{API}/auth/logout", headers=cabecalho(novo)).status_code == 204
    assert client.get(f"{API}/auth/me", headers=cabecalho(novo)).status_code == 401
    token = novo.json()["refresh_token"]
    assert client.post(f"{API}/auth/refresh", json={"refresh_token": token}).status_code == 401


@pytest.mark.parametrize("perfil", [Perfil.COORDENADOR, Perfil.COLABORADOR, Perfil.VISITANTE])
def test_somente_admin_acessa_usuarios(client, db, perfil):
    h = cabecalho(entrar(client, criar(db, perfil)))
    assert client.get(f"{API}/usuarios", headers=h).status_code == 403


def test_sem_token_e_401(client):
    assert client.get(f"{API}/usuarios").status_code == 401


def test_primeiro_acesso_bloqueia_ate_trocar_a_senha(client, db):
    u = criar(db, trocar=True)
    h = cabecalho(entrar(client, u))
    assert client.get(f"{API}/usuarios", headers=h).status_code == 403
    r = client.put(f"{API}/auth/change-password", headers=h, json={"atual": SENHA, "nova": NOVA})
    assert r.status_code == 204
    assert client.get(f"{API}/usuarios", headers=h).status_code == 200


def test_admin_cria_edita_inativa_e_ve_historico(client, db):
    admin = criar(db)
    h = cabecalho(entrar(client, admin))
    dados = {"nome": "Maria Silva", "email": f"{uuid.uuid4().hex}@exemplo.com",
             "perfil": "colaborador", "senha": SENHA}
    r = client.post(f"{API}/usuarios", headers=h, json=dados)
    assert r.status_code == 201 and r.json()["trocar_senha"] is True
    assert client.post(f"{API}/usuarios", headers=h, json=dados).status_code == 409
    uid = r.json()["id"]

    edicao = {**dados, "perfil": "coordenador"}
    assert client.put(f"{API}/usuarios/{uid}", headers=h, json=edicao).status_code == 200

    sessao = client.post(f"{API}/auth/login", json={"email": dados["email"], "senha": SENHA})
    assert client.patch(f"{API}/usuarios/{uid}/ativar", headers=h, json={"ativo": False}).status_code == 200
    assert client.get(f"{API}/auth/me", headers=cabecalho(sessao)).status_code == 401
    assert client.post(f"{API}/auth/login", json={"email": dados["email"], "senha": SENHA}).status_code == 401

    textos = [i["descricao"] for i in client.get(f"{API}/usuarios/{uid}/historico", headers=h).json()]
    assert "Usuário inativado" in textos
    assert any("Coordenador" in t for t in textos)


def test_admin_nao_inativa_nem_rebaixa_a_si_mesmo(client, db):
    admin = criar(db)
    h = cabecalho(entrar(client, admin))
    url = f"{API}/usuarios/{admin.id}"
    assert client.patch(f"{url}/ativar", headers=h, json={"ativo": False}).status_code == 400
    dados = {"nome": admin.nome, "email": admin.email, "perfil": "visitante"}
    assert client.put(url, headers=h, json=dados).status_code == 400


def test_recuperacao_de_senha_usa_link_uma_vez(client, db, caplog):
    u = criar(db)
    antiga = entrar(client, u)
    with caplog.at_level(logging.WARNING, logger="uvicorn.error"):
        assert client.post(f"{API}/auth/forgot-password", json={"email": u.email}).status_code == 202
    token = caplog.records[-1].getMessage().rsplit("/", 1)[1]
    corpo = {"token": token, "nova": NOVA}
    assert client.post(f"{API}/auth/reset-password", json=corpo).status_code == 204
    assert client.post(f"{API}/auth/reset-password", json=corpo).status_code == 400
    assert client.get(f"{API}/auth/me", headers=cabecalho(antiga)).status_code == 401
    assert entrar(client, u, NOVA).status_code == 200
