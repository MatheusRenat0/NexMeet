import uuid
from datetime import timedelta

import pytest

from app.core.config import settings
from app.models import Perfil, Reserva, StatusReserva, agora
from tests.test_auth_usuarios import API, cabecalho, client, criar, db, entrar  # noqa: F401

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32


@pytest.fixture(autouse=True)
def pasta_temporaria(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    return tmp_path


def como(client, db, perfil=Perfil.ADMINISTRADOR):
    usuario = criar(db, perfil)
    return usuario, cabecalho(entrar(client, usuario))


def nova_sala(client, h, **extra):
    recurso = client.get(f"{API}/recursos", headers=h).json()[0]
    dados = {"nome": f"Sala {uuid.uuid4().hex[:6]}", "capacidade": 8, "localizacao": "1º andar",
             "recurso_ids": [recurso["id"]], **extra}
    r = client.post(f"{API}/salas", headers=h, json=dados)
    assert r.status_code == 201, r.text
    return r.json()


def reservar(db, usuario, sala_id):
    inicio = agora() + timedelta(days=2)
    db.add(Reserva(usuario_id=usuario.id, sala_id=uuid.UUID(sala_id), motivo="x",
                   status=StatusReserva.CONFIRMADA, inicio=inicio, fim=inicio + timedelta(hours=1)))
    db.commit()


def test_recursos_previstos_existem(client, db):
    _, h = como(client, db)
    nomes = {r["nome"] for r in client.get(f"{API}/recursos", headers=h).json()}
    assert {"TV", "HDMI", "Webcam", "Projetor", "Ar-condicionado", "Quadro", "Microfone"} <= nomes


@pytest.mark.parametrize("perfil", [Perfil.COORDENADOR, Perfil.COLABORADOR, Perfil.VISITANTE])
def test_demais_perfis_consultam_mas_nao_alteram(client, db, perfil):
    _, admin = como(client, db)
    sala = nova_sala(client, admin)
    _, h = como(client, db, perfil)
    url = f"{API}/salas/{sala['id']}"
    assert client.get(url, headers=h).status_code == 200
    assert client.post(f"{API}/salas", headers=h, json={}).status_code == 403
    assert client.delete(url, headers=h).status_code == 403
    assert client.post(f"{url}/fotos", headers=h, files={"arquivo": ("a.png", PNG)}).status_code == 403


def test_validacao_e_edicao(client, db):
    _, h = como(client, db)
    sala = nova_sala(client, h)
    url = f"{API}/salas/{sala['id']}"
    ruim = {"nome": "S2", "capacidade": 0, "localizacao": "Térreo"}
    assert client.put(url, headers=h, json=ruim).status_code == 422
    ruim = {**ruim, "capacidade": 3, "recurso_ids": [str(uuid.uuid4())]}
    assert client.put(url, headers=h, json=ruim).status_code == 400
    r = client.put(url, headers=h, json={**ruim, "recurso_ids": [], "executiva": True})
    assert r.status_code == 200 and r.json()["recursos"] == [] and r.json()["executiva"] is True


def test_manutencao_sinaliza_reservas_e_inativa_some_para_os_demais(client, db):
    admin, h = como(client, db)
    sala = nova_sala(client, h)
    reservar(db, admin, sala["id"])
    url = f"{API}/salas/{sala['id']}"
    r = client.patch(f"{url}/manutencao", headers=h, json={"em_manutencao": True})
    assert r.json()["status"] == "manutencao" and r.json()["reservas_afetadas"] == 1
    assert client.patch(f"{url}/ativar", headers=h, json={"ativa": False}).json()["status"] == "inativa"
    _, colaborador = como(client, db, Perfil.COLABORADOR)
    assert client.get(url, headers=colaborador).status_code == 404
    assert client.get(url, headers=h).status_code == 200


def test_sala_com_reserva_nao_e_excluida(client, db):
    admin, h = como(client, db)
    sala = nova_sala(client, h)
    reservar(db, admin, sala["id"])
    r = client.delete(f"{API}/salas/{sala['id']}", headers=h)
    assert r.status_code == 409 and "futuras" in r.json()["detail"]
    livre = nova_sala(client, h)
    assert client.delete(f"{API}/salas/{livre['id']}", headers=h).status_code == 204
    assert client.get(f"{API}/salas/{livre['id']}", headers=h).status_code == 404


def test_fotos_validadas_pelo_conteudo(client, db, pasta_temporaria, monkeypatch):
    _, h = como(client, db)
    sala = nova_sala(client, h)
    url = f"{API}/salas/{sala['id']}/fotos"
    falsa = {"arquivo": ("foto.png", b"<script>alert(1)</script>", "image/png")}
    assert client.post(url, headers=h, files=falsa).status_code == 415
    monkeypatch.setattr(settings, "foto_max_bytes", 16)
    assert client.post(url, headers=h, files={"arquivo": ("a.png", PNG)}).status_code == 413
    monkeypatch.setattr(settings, "foto_max_bytes", 1024)

    r = client.post(url, headers=h, files={"arquivo": ("../../x.html", PNG)})
    assert r.status_code == 201
    foto = r.json()["fotos"][0]
    assert foto["url"].startswith("/uploads/") and foto["url"].endswith(".png")
    assert len(list(pasta_temporaria.iterdir())) == 1
    assert client.delete(f"{url}/{foto['id']}", headers=h).json()["fotos"] == []
    assert list(pasta_temporaria.iterdir()) == []
