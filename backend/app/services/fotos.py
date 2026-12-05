"""Arquivos de foto em disco. O nome é gerado aqui; o enviado pelo cliente é ignorado."""
import uuid
from pathlib import Path

from fastapi import HTTPException

from app.core.config import settings

URL = "/uploads/"


def _extensao(conteudo: bytes) -> str | None:
    # Confere o início do arquivo, sem confiar na extensão ou no Content-Type.
    if conteudo.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if conteudo.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if conteudo[:4] == b"RIFF" and conteudo[8:12] == b"WEBP":
        return "webp"
    return None


def salvar(conteudo: bytes) -> str:
    if len(conteudo) > settings.foto_max_bytes:
        raise HTTPException(413, "A foto deve ter no máximo 5 MB.")
    extensao = _extensao(conteudo)
    if not extensao:
        raise HTTPException(415, "Envie uma imagem JPG, PNG ou WebP.")
    nome = f"{uuid.uuid4().hex}.{extensao}"
    pasta = Path(settings.upload_dir)
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / nome).write_bytes(conteudo)
    return URL + nome


def remover(url: str) -> None:
    (Path(settings.upload_dir) / Path(url).name).unlink(missing_ok=True)
