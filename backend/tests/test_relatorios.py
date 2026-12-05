import io

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

from app.models import Perfil
from app.services.relatorios import categoria
from tests.test_auth_usuarios import API, cabecalho, client, criar, db, entrar  # noqa: F401
from tests.test_reservas import DIA, como, corpo, horario_padrao, nova_sala, reservar  # noqa: F401

PERIODO = {"de": DIA.isoformat(), "ate": DIA.isoformat()}


def test_categorias_iguais_as_da_tela():
    assert categoria("Reunião com fornecedor") == "Fornecedor"
    assert categoria("Demo para CLIENTE") == "Cliente"
    assert categoria("Daily do time") == "Interna"
    assert categoria("Almoço") == "Outros"


@pytest.mark.parametrize("perfil", [Perfil.COORDENADOR, Perfil.COLABORADOR, Perfil.VISITANTE])
def test_somente_admin_exporta(client, db, perfil):
    _, h = como(client, db, perfil)
    for formato in ("pdf", "xlsx"):
        assert client.get(f"{API}/relatorios/reservas.{formato}", headers=h, params=PERIODO).status_code == 403


def preparar(client, db):
    _, colaborador = como(client, db)
    _, admin = como(client, db, Perfil.ADMINISTRADOR)
    sala, outra = nova_sala(db), nova_sala(db)
    reservar(client, colaborador, corpo(sala, "10:30", "11:30", motivo="=HYPERLINK(1) cliente"))
    reservar(client, colaborador, corpo(outra, "14:00", "15:00", motivo="Daily do time 😀"))
    return admin, sala, outra


def test_excel_aplica_filtros_e_nao_cria_formulas(client, db):
    admin, sala, outra = preparar(client, db)
    r = client.get(f"{API}/relatorios/reservas.xlsx", headers=admin, params={**PERIODO, "sala": sala.nome})
    assert r.status_code == 200 and f"reservas_{DIA}_{DIA}.xlsx" in r.headers["content-disposition"]
    livro = load_workbook(io.BytesIO(r.content))
    linhas = list(livro["Reservas"].iter_rows(min_row=2))
    assert len(linhas) == 1
    motivo = linhas[0][7]
    assert motivo.value == "=HYPERLINK(1) cliente" and motivo.data_type == "s"
    assert linhas[0][1].value == "10:30" and linhas[0][8].value == "Cliente"
    assert f"sala: {sala.nome}" in livro["Resumo"]["B2"].value


def test_pdf_traz_os_dados_filtrados_e_aceita_emoji(client, db):
    admin, sala, outra = preparar(client, db)
    r = client.get(f"{API}/relatorios/reservas.pdf", headers=admin, params={**PERIODO, "categoria": "Interna"})
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    texto = " ".join(p.extract_text() for p in PdfReader(io.BytesIO(r.content)).pages)
    assert "Daily do time" in texto and "HYPERLINK" not in texto
    vazio = client.get(f"{API}/relatorios/reservas.pdf", headers=admin, params={**PERIODO, "busca": "zzzz"})
    assert vazio.status_code == 200
