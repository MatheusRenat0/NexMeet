"""Cria o primeiro administrador: python -m app.cli criar-admin EMAIL "Nome completo" """
import argparse
import getpass
import sys

from fastapi import HTTPException
from pydantic import ValidationError

from app.database.session import SessionLocal
from app.models import Perfil
from app.schemas.usuarios import UsuarioNovo
from app.services import usuarios


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="comando", required=True)
    criar = sub.add_parser("criar-admin")
    criar.add_argument("email")
    criar.add_argument("nome")
    args = parser.parse_args()

    senha = getpass.getpass("Senha (mínimo 8, com letra e número): ")
    if senha != getpass.getpass("Repita a senha: "):
        sys.exit("As senhas não conferem.")
    try:
        dados = UsuarioNovo(nome=args.nome, email=args.email, perfil=Perfil.ADMINISTRADOR, senha=senha)
        with SessionLocal() as db:
            usuarios.criar(db, None, dados.nome, dados.email, dados.perfil, dados.senha, trocar_senha=False)
    except ValidationError as erro:
        sys.exit("; ".join(f"{e['loc'][0]}: {e['msg']}" for e in erro.errors()))
    except HTTPException as erro:
        sys.exit(erro.detail)
    print("Administrador criado.")


if __name__ == "__main__":
    main()
