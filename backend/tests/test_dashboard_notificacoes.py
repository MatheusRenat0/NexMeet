from datetime import date, time, timedelta

from sqlalchemy import select

from app.core.config import settings
from app.models import Notificacao, Perfil, Reserva, StatusReserva, agora
from app.services import email, notificacoes
from tests.test_auth_usuarios import API, cabecalho, client, criar, db, entrar  # noqa: F401
from tests.test_reservas import DIA, como, corpo, horario_padrao, nova_sala, reservar  # noqa: F401


def caixa(client, h):
    return client.get(f"{API}/notificacoes", headers=h).json()


def titulos(client, h):
    return [n["titulo"] for n in caixa(client, h)["itens"]]


def test_mudancas_de_status_notificam_solicitante_e_aprovadores(client, db):
    _, dono = como(client, db)
    _, coordenador = como(client, db, Perfil.COORDENADOR)
    rid = reservar(client, dono, corpo(nova_sala(db, executiva=True))).json()[0]["id"]
    assert "Reserva enviada para aprovação" in titulos(client, dono)
    assert "Reserva aguardando aprovação" in titulos(client, coordenador)
    client.patch(f"{API}/reservas/{rid}/aprovar", headers=coordenador)
    client.delete(f"{API}/reservas/{rid}", headers=dono)
    assert {"Reserva aprovada", "Reserva cancelada"} <= set(titulos(client, dono))


def test_cada_um_ve_e_marca_so_as_suas(client, db):
    _, dono = como(client, db)
    _, outro = como(client, db)
    reservar(client, dono, corpo(nova_sala(db)))
    item = caixa(client, dono)["itens"][0]
    assert caixa(client, outro) == {"itens": [], "nao_lidas": 0}
    assert client.patch(f"{API}/notificacoes/{item['id']}/lida", headers=outro).status_code == 404
    assert client.patch(f"{API}/notificacoes/{item['id']}/lida", headers=dono).status_code == 204
    assert caixa(client, dono)["nao_lidas"] == 0


def test_lembrete_e_enviado_uma_unica_vez(client, db):
    usuario, h = como(client, db)
    sala = nova_sala(db)
    inicio = agora() + timedelta(minutes=10)
    reserva = Reserva(usuario_id=usuario.id, sala_id=sala.id, motivo="Já já", inicio=inicio,
                      fim=inicio + timedelta(hours=1), status=StatusReserva.CONFIRMADA)
    db.add(reserva)
    db.commit()
    notificacoes.gerar_lembretes(db)
    notificacoes.gerar_lembretes(db)
    assert titulos(client, h).count("Lembrete de reunião") == 1


def test_falha_no_email_nao_impede_a_reserva_e_tem_limite(client, db, monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "smtp.invalido")
    envios = []
    monkeypatch.setattr(email, "enviar", lambda *a: envios.append(a) or False)
    usuario, h = como(client, db)
    assert reservar(client, h, corpo(nova_sala(db))).status_code == 201
    for _ in range(5):
        notificacoes.enviar_emails_pendentes(db)
    n = db.scalar(select(Notificacao).where(Notificacao.usuario_id == usuario.id))
    db.refresh(n)
    assert n.email_tentativas == notificacoes.MAX_TENTATIVAS and not n.email_pendente
    assert [a[0] for a in envios].count(usuario.email) == notificacoes.MAX_TENTATIVAS


def test_dashboard_restrito_e_calculado(client, db):
    _, colaborador = como(client, db)
    periodo = {"de": DIA.isoformat(), "ate": DIA.isoformat()}
    assert client.get(f"{API}/dashboard/kpis", headers=colaborador, params=periodo).status_code == 403
    _, admin = como(client, db, Perfil.ADMINISTRADOR)
    antes = client.get(f"{API}/dashboard/kpis", headers=admin, params=periodo).json()
    sala = nova_sala(db)
    reservar(client, colaborador, corpo(sala, "10:00", "11:30"))
    rid = reservar(client, colaborador, corpo(sala, "14:00", "15:00")).json()[0]["id"]
    client.delete(f"{API}/reservas/{rid}", headers=colaborador)

    k = client.get(f"{API}/dashboard/kpis", headers=admin, params=periodo).json()
    assert k["total_reservas"] - antes["total_reservas"] == 1
    assert k["cancelamentos"] - antes["cancelamentos"] == 1
    assert round(k["horas_reservadas"] - antes["horas_reservadas"], 1) == 1.5
    assert 0 < k["taxa_ocupacao"] <= 100

    ranking = client.get(f"{API}/dashboard/ranking-salas", headers=admin, params=periodo).json()
    assert next(i for i in ranking if i["sala"] == sala.nome)["reservas"] == 1
    picos = client.get(f"{API}/dashboard/picos", headers=admin, params=periodo).json()
    por_hora = {i["rotulo"]: i["total"] for i in picos["horas"]}
    assert por_hora["10h"] >= 1 and por_hora["11h"] >= 1
    ruim = {"de": DIA.isoformat(), "ate": (DIA - timedelta(days=1)).isoformat()}
    assert client.get(f"{API}/dashboard/kpis", headers=admin, params=ruim).status_code == 400


def test_base_do_dashboard_traz_escritorio_e_nao_expoe_participantes(client, db):
    _, colaborador = como(client, db)
    _, admin = como(client, db, Perfil.ADMINISTRADOR)
    sala = nova_sala(db)
    sala.escritorio = "Matriz"
    db.commit()
    convidado = {"nome": "Bia", "email": "bia@exemplo.com"}
    reservar(client, colaborador, corpo(sala, participantes=[convidado]))
    periodo = {"de": DIA.isoformat(), "ate": DIA.isoformat()}
    assert client.get(f"{API}/dashboard/base", headers=colaborador, params=periodo).status_code == 403
    r = client.get(f"{API}/dashboard/base", headers=admin, params=periodo)
    linha = next(x for x in r.json()["reservas"] if x["sala"] == sala.nome)
    assert linha["escritorio"] == "Matriz" and linha["minutos"] == 60 and linha["hora"] == 10
    assert "bia@exemplo.com" not in r.text
