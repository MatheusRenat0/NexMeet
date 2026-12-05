import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Acao, LogAuditoria, Sessao, TokenRecuperacao, Usuario, agora


def por_id(db: Session, usuario_id: uuid.UUID) -> Usuario | None:
    return db.get(Usuario, usuario_id)


def por_email(db: Session, email: str) -> Usuario | None:
    return db.scalar(select(Usuario).where(Usuario.email == email.strip().lower()))


def listar(db: Session, pagina: int, tamanho: int) -> tuple[list[Usuario], int]:
    total = db.scalar(select(func.count()).select_from(Usuario))
    consulta = select(Usuario).order_by(Usuario.nome, Usuario.id)
    itens = db.scalars(consulta.offset((pagina - 1) * tamanho).limit(tamanho)).all()
    return list(itens), total


def sessao_por_hash(db: Session, token_hash: str) -> Sessao | None:
    # FOR UPDATE: duas renovações simultâneas não podem usar o mesmo refresh token.
    return db.scalar(select(Sessao).where(Sessao.token_hash == token_hash).with_for_update())


def recuperacao_por_hash(db: Session, token_hash: str) -> TokenRecuperacao | None:
    consulta = select(TokenRecuperacao).where(TokenRecuperacao.token_hash == token_hash)
    return db.scalar(consulta.with_for_update())


def revogar_sessoes(db: Session, usuario_id: uuid.UUID, exceto: uuid.UUID | None = None) -> None:
    comando = update(Sessao).where(Sessao.usuario_id == usuario_id, Sessao.revogada_em.is_(None))
    if exceto:
        comando = comando.where(Sessao.id != exceto)
    db.execute(comando.values(revogada_em=agora()))


def registrar(db: Session, autor: Usuario, alvo: Usuario, acao: Acao, descricao: str) -> None:
    """Log de auditoria, só inserção (RN-18)."""
    db.add(LogAuditoria(
        usuario_id=autor.id, entidade="usuario", entidade_id=alvo.id,
        acao=acao, detalhes={"descricao": descricao},
    ))


def historico(db: Session, usuario_id: uuid.UUID) -> list[tuple[LogAuditoria, str]]:
    consulta = (
        select(LogAuditoria, Usuario.nome)
        .join(Usuario, Usuario.id == LogAuditoria.usuario_id)
        .where(
            LogAuditoria.entidade == "usuario",
            LogAuditoria.entidade_id == usuario_id,
            LogAuditoria.acao != Acao.LOGIN,
        )
        .order_by(LogAuditoria.criado_em.desc())
    )
    return db.execute(consulta).all()


def setores(db: Session) -> list[str]:
    consulta = select(Usuario.setor).where(Usuario.setor != "").distinct().order_by(Usuario.setor)
    return list(db.scalars(consulta))
