import uuid

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Acao, Sala, SalaFoto, StatusSala, Usuario
from app.repositories import salas as repo
from app.services import fotos


def obter(db: Session, sala_id: uuid.UUID, usuario: Usuario | None = None, travar: bool = False) -> Sala:
    sala = repo.por_id(db, sala_id, travar)
    oculta = usuario is not None and usuario.perfil.value != "administrador"
    if not sala or (oculta and sala.status == StatusSala.INATIVA):
        raise HTTPException(404, "Sala não encontrada")
    return sala


def _recursos(db: Session, ids: list[uuid.UUID]):
    encontrados = repo.recursos(db, ids)
    if len(encontrados) != len(set(ids)):
        raise HTTPException(400, "Recurso inexistente.")
    return encontrados


def salvar(db: Session, autor: Usuario, dados, sala_id: uuid.UUID | None = None) -> Sala:
    sala = obter(db, sala_id) if sala_id else Sala()
    # RN-15: mudar a capacidade não mexe nas reservas já confirmadas.
    sala.nome, sala.capacidade = dados.nome, dados.capacidade
    sala.localizacao, sala.executiva = dados.localizacao, dados.executiva
    sala.escritorio = dados.escritorio
    sala.recursos = _recursos(db, dados.recurso_ids)
    db.add(sala)
    db.flush()
    if sala_id:
        repo.registrar(db, autor, sala, Acao.EDICAO, "Dados da sala alterados")
    else:
        repo.registrar(db, autor, sala, Acao.CRIACAO, f"Sala {sala.nome} cadastrada")
    db.commit()
    return sala


def definir_status(db: Session, autor: Usuario, sala: Sala, status: StatusSala) -> tuple[Sala, int]:
    if sala.status != status:
        sala.status = status
        repo.registrar(db, autor, sala, Acao.EDICAO, f"Status alterado para {status.value}")
        db.commit()
    afetadas = 0
    if status != StatusSala.DISPONIVEL:
        afetadas = repo.contar_reservas(db, sala.id, apenas_futuras_ativas=True)
    return sala, afetadas


def manutencao(db: Session, autor: Usuario, sala_id: uuid.UUID, em_manutencao: bool):
    sala = obter(db, sala_id, travar=True)
    if sala.status == StatusSala.INATIVA:
        raise HTTPException(400, "Reative a sala antes de alterar a manutenção.")
    novo = StatusSala.MANUTENCAO if em_manutencao else StatusSala.DISPONIVEL
    return definir_status(db, autor, sala, novo)


def ativar(db: Session, autor: Usuario, sala_id: uuid.UUID, ativa: bool):
    sala = obter(db, sala_id, travar=True)
    if ativa and sala.status != StatusSala.INATIVA:
        return sala, 0
    return definir_status(db, autor, sala, StatusSala.DISPONIVEL if ativa else StatusSala.INATIVA)


def excluir(db: Session, autor: Usuario, sala_id: uuid.UUID) -> None:
    sala = obter(db, sala_id, travar=True)
    if repo.contar_reservas(db, sala.id, apenas_futuras_ativas=True):  # RN-14
        raise HTTPException(409, "A sala tem reservas futuras. Inative-a em vez de excluir.")
    if repo.contar_reservas(db, sala.id):
        raise HTTPException(409, "A sala tem histórico de reservas. Inative-a em vez de excluir.")
    urls = [f.url for f in sala.fotos]
    repo.registrar(db, autor, sala, Acao.EXCLUSAO, f"Sala {sala.nome} excluída")
    db.delete(sala)
    db.commit()
    for url in urls:
        fotos.remover(url)


def adicionar_foto(db: Session, autor: Usuario, sala_id: uuid.UUID, conteudo: bytes) -> Sala:
    sala = obter(db, sala_id, travar=True)
    if len(sala.fotos) >= settings.fotos_por_sala:
        raise HTTPException(400, f"Limite de {settings.fotos_por_sala} fotos por sala.")
    sala.fotos.append(SalaFoto(url=fotos.salvar(conteudo)))
    repo.registrar(db, autor, sala, Acao.EDICAO, "Foto adicionada")
    db.commit()
    return sala


def remover_foto(db: Session, autor: Usuario, sala_id: uuid.UUID, foto_id: uuid.UUID) -> Sala:
    sala = obter(db, sala_id, travar=True)
    foto = next((f for f in sala.fotos if f.id == foto_id), None)
    if not foto:
        raise HTTPException(404, "Foto não encontrada")
    url = foto.url
    sala.fotos.remove(foto)
    repo.registrar(db, autor, sala, Acao.EDICAO, "Foto removida")
    db.commit()
    fotos.remover(url)
    return sala
