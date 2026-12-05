import io
import uuid

from openpyxl import load_workbook

from app.models import Perfil
from tests.test_auth_usuarios import API, SENHA, cabecalho, client, criar, db, entrar  # noqa: F401
from tests.test_reservas import DIA, como, corpo, horario_padrao, nova_sala, reservar  # noqa: F401


def test_setor_no_usuario_e_nos_filtros(client, db):
    _, admin = como(client, db, Perfil.ADMINISTRADOR)
    setor = f"Setor {uuid.uuid4().hex[:6]}"
    dados = {"nome": "Pessoa do Setor", "email": f"{uuid.uuid4().hex}@exemplo.com",
             "perfil": "colaborador", "senha": SENHA, "setor": f"  {setor}  "}
    criado = client.post(f"{API}/usuarios", headers=admin, json=dados).json()
    assert criado["setor"] == setor
    assert setor in client.get(f"{API}/setores", headers=admin).json()

    dono, do_setor = como(client, db)
    dono.setor = setor
    db.commit()
    _, sem_setor = como(client, db)
    sala = nova_sala(db)
    reservar(client, do_setor, corpo(sala, "10:00", "11:00"))
    reservar(client, sem_setor, corpo(sala, "14:00", "15:00"))

    periodo = {"de": DIA.isoformat(), "ate": DIA.isoformat()}
    lista = client.get(f"{API}/reservas", headers=admin, params={**periodo, "setor": setor}).json()
    assert [r["inicio"] for r in lista] == ["10:00"]
    base = client.get(f"{API}/dashboard/base", headers=admin, params=periodo).json()
    assert {r["setor"] for r in base["reservas"] if r["sala"] == sala.nome} == {setor, ""}
    arquivo = client.get(f"{API}/relatorios/reservas.xlsx", headers=admin, params={**periodo, "setor": setor})
    linhas = list(load_workbook(io.BytesIO(arquivo.content))["Reservas"].iter_rows(min_row=2, values_only=True))
    assert len(linhas) == 1 and linhas[0][10] == setor

    url = f"{API}/usuarios/{criado['id']}"
    edicao = {k: dados[k] for k in ("nome", "email", "perfil")}
    assert client.put(url, headers=admin, json={**edicao, "setor": "Outro"}).json()["setor"] == "Outro"
    textos = [h["descricao"] for h in client.get(f"{url}/historico", headers=admin).json()]
    assert any(t.startswith("Setor alterado") for t in textos)
