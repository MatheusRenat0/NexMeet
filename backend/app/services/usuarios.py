import uuid

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.models import Acao, Perfil, Usuario
from app.repositories import usuarios as repo

EMAIL_EM_USO = "Já existe um usuário com este e-mail."


def obter(db: Session, usuario_id: uuid.UUID) -> Usuario:
    usuario = repo.por_id(db, usuario_id)
    if not usuario:
        raise HTTPException(404, "Usuário não encontrado")
    return usuario


def _salvar_email_unico(db: Session) -> None:
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, EMAIL_EM_USO)


def criar(db: Session, autor: Usuario | None, nome: str, email: str, perfil: Perfil,
          senha: str, trocar_senha: bool = True, setor: str = "") -> Usuario:
    email = email.strip().lower()
    if repo.por_email(db, email):
        raise HTTPException(409, EMAIL_EM_USO)
    usuario = Usuario(
        nome=nome, email=email, perfil=perfil, setor=setor,
        senha_hash=security.gerar_hash(senha), trocar_senha=trocar_senha,
    )
    db.add(usuario)
    _salvar_email_unico(db)
    repo.registrar(db, autor or usuario, usuario, Acao.CRIACAO,
                   f"Usuário cadastrado com o perfil {perfil.value.capitalize()}")
    db.commit()
    return usuario


def editar(db: Session, autor: Usuario, usuario_id: uuid.UUID, nome: str, email: str,
           perfil: Perfil, setor: str = "") -> Usuario:
    usuario = obter(db, usuario_id)
    email = email.strip().lower()
    # Evita que o sistema fique sem administrador por engano.
    if usuario.id == autor.id and perfil != usuario.perfil:
        raise HTTPException(400, "Você não pode alterar o próprio perfil.")

    mudancas = []
    if nome != usuario.nome:
        mudancas.append(f'Nome alterado de "{usuario.nome}" para "{nome}"')
    if email != usuario.email:
        mudancas.append(f"E-mail alterado de {usuario.email} para {email}")
    if perfil != usuario.perfil:
        mudancas.append(f"Perfil alterado de {usuario.perfil.value.capitalize()} para {perfil.value.capitalize()}")

    if setor != usuario.setor:
        mudancas.append(f'Setor alterado de "{usuario.setor or "—"}" para "{setor or "—"}"')

    usuario.nome, usuario.email, usuario.perfil, usuario.setor = nome, email, perfil, setor
    _salvar_email_unico(db)
    for descricao in mudancas:
        repo.registrar(db, autor, usuario, Acao.EDICAO, descricao)
    db.commit()
    return usuario


def definir_ativo(db: Session, autor: Usuario, usuario_id: uuid.UUID, ativo: bool) -> Usuario:
    usuario = obter(db, usuario_id)
    if usuario.id == autor.id and not ativo:
        raise HTTPException(400, "Você não pode inativar a própria conta.")
    if usuario.ativo != ativo:
        usuario.ativo = ativo
        if not ativo:
            repo.revogar_sessoes(db, usuario.id)
        repo.registrar(db, autor, usuario, Acao.EDICAO,
                       "Usuário ativado" if ativo else "Usuário inativado")
        db.commit()
    return usuario
