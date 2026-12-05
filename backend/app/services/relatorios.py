"""Exportação de reservas em Excel e PDF (RF-26, RF-27), com os filtros do dashboard."""
import io
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy.orm import Session

from app.core.config import settings
from app.services import dashboard

MAX_LINHAS = 5000

# Mesmas regras de frontend/src/services/relatorio.js.
REGRAS = [
    ("Fornecedor", ["fornecedor"]), ("Cliente", ["cliente"]), ("Interna", ["interna", "time", "equipe"]),
    ("Entrevista", ["entrevista"]), ("Treinamento", ["treinamento"]), ("Workshop", ["workshop"]),
    ("Apresentação", ["apresenta"]), ("Projetos", ["projeto"]),
]
STATUS = {"confirmada": "Confirmada", "pendente": "Pendente", "cancelada": "Cancelada"}

COLUNAS = ["Data", "Início", "Duração (min)", "Sala", "Escritório", "Andar", "Organizador", "Motivo",
           "Categoria", "Status", "Setor"]


@dataclass
class Filtros:
    categoria: str = ""
    escritorio: str = ""
    andar: str = ""
    sala: str = ""
    organizador: str = ""
    motivo: str = ""
    busca: str = ""
    setor: str = ""

    def descricao(self) -> str:
        usados = [f"{nome}: {valor}" for nome, valor in vars(self).items() if valor]
        return "; ".join(usados) or "nenhum"


def categoria(motivo: str) -> str:
    texto = motivo.lower()
    return next((nome for nome, termos in REGRAS if any(t in texto for t in termos)), "Outros")


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c)).lower()


def linhas(db: Session, de: date, ate: date, f: Filtros) -> list[dict]:
    busca = _sem_acento(f.busca.strip())
    resultado = []
    for r in dashboard.base(db, de, ate)["reservas"]:
        r = {**r, "categoria": categoria(r["motivo"]), "status": r["status"].value}
        if any(getattr(f, campo) and r[campo] != getattr(f, campo)
               for campo in ("categoria", "escritorio", "andar", "sala", "organizador", "motivo", "setor")):
            continue
        if busca and busca not in _sem_acento(f"{r['sala']} {r['organizador']} {r['motivo']} {r['escritorio']} {r['setor']}"):
            continue
        resultado.append(r)
    if len(resultado) > MAX_LINHAS:
        raise HTTPException(400, f"O relatório passa de {MAX_LINHAS} linhas. Reduza o período ou filtre mais.")
    return resultado


def totais(dados: list[dict]) -> list[tuple[str, object]]:
    validas = [r for r in dados if r["status"] != "cancelada"]
    minutos = sum(r["minutos"] for r in validas)
    return [
        ("Reservas (sem canceladas)", len(validas)),
        ("Horas reservadas", round(minutos / 60, 1)),
        ("Duração média (min)", round(minutos / len(validas)) if validas else 0),
        ("Cancelamentos", len(dados) - len(validas)),
        ("Salas utilizadas", len({r["sala"] for r in validas})),
    ]


def _cabecalho(de: date, ate: date, f: Filtros) -> list[tuple[str, str]]:
    agora = datetime.now(ZoneInfo(settings.fuso))
    return [("Período", f"{de:%d/%m/%Y} a {ate:%d/%m/%Y}"), ("Filtros", f.descricao()),
            ("Gerado em", f"{agora:%d/%m/%Y %H:%M}")]


def _linha(r: dict) -> list:
    return [r["data"], f"{r['hora']:02d}:{r['minuto']:02d}", r["minutos"], r["sala"], r["escritorio"],
            r["andar"], r["organizador"], r["motivo"], r["categoria"], STATUS[r["status"]], r["setor"]]


def excel(de: date, ate: date, f: Filtros, dados: list[dict]) -> bytes:
    livro = Workbook()
    resumo = livro.active
    resumo.title = "Resumo"
    for par in [*_cabecalho(de, ate, f), ("", ""), *totais(dados)]:
        resumo.append(list(par))
    resumo.column_dimensions["A"].width, resumo.column_dimensions["B"].width = 28, 60

    aba = livro.create_sheet("Reservas")
    aba.append(COLUNAS)
    for r in dados:
        aba.append(_linha(r))
    for celula in aba[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="0F4C5C")
        celula.alignment = Alignment(vertical="center")
    for letra, largura in zip("ABCDEFGHIJK", [12, 8, 14, 22, 18, 14, 24, 36, 14, 12, 18]):
        aba.column_dimensions[letra].width = largura
    for linha in aba.iter_rows(min_row=2):
        linha[0].number_format = "dd/mm/yyyy"
    aba.freeze_panes = "A2"
    aba.auto_filter.ref = aba.dimensions

    # Texto digitado por usuários nunca vira fórmula (ex.: um motivo começando com "=").
    for planilha in livro.worksheets:
        for linha in planilha.iter_rows():
            for celula in linha:
                if isinstance(celula.value, str):
                    celula.data_type = "s"

    saida = io.BytesIO()
    livro.save(saida)
    return saida.getvalue()


def _latin(texto: object) -> str:
    # As fontes padrão do PDF cobrem o português; o que ficar fora vira "?".
    return str(texto).encode("latin-1", "replace").decode("latin-1")


def pdf(de: date, ate: date, f: Filtros, dados: list[dict]) -> bytes:
    doc = FPDF(orientation="landscape", format="A4")
    doc.set_auto_page_break(True, margin=12)
    doc.add_page()
    doc.set_font("helvetica", "B", 16)
    doc.cell(0, 8, _latin("NexMeet - Relatório de utilização das salas"), new_x="LMARGIN", new_y="NEXT")
    doc.set_font("helvetica", size=9)
    for nome, valor in _cabecalho(de, ate, f):
        doc.multi_cell(0, 5, _latin(f"{nome}: {valor}"), new_x="LMARGIN", new_y="NEXT")
    doc.ln(2)
    doc.set_font("helvetica", "B", 10)
    doc.multi_cell(0, 5, _latin("   |   ".join(f"{n}: {v}" for n, v in totais(dados))),
                   new_x="LMARGIN", new_y="NEXT")
    doc.ln(3)

    if not dados:
        doc.set_font("helvetica", size=10)
        doc.cell(0, 6, _latin("Nenhuma reserva no período e filtros escolhidos."))
        return bytes(doc.output())

    doc.set_font("helvetica", size=8)
    # O cabeçalho da tabela se repete em cada página.
    with doc.table(col_widths=(18, 11, 10, 28, 24, 16, 28, 40, 22, 19, 22), text_align="LEFT",
                   line_height=4.5) as tabela:
        titulo = tabela.row()
        for coluna in COLUNAS:
            titulo.cell(_latin("Min." if coluna == "Duração (min)" else coluna))
        for r in dados:
            linha = tabela.row()
            valores = _linha(r)
            valores[0] = f"{r['data']:%d/%m/%Y}"
            for valor in valores:
                linha.cell(_latin(valor))
    return bytes(doc.output())
