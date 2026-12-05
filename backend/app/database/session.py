from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# pool_pre_ping/pool_recycle: o MySQL derruba conexões ociosas.
engine = create_engine(
    settings.database_url, pool_pre_ping=True, pool_recycle=3600,
    isolation_level="READ COMMITTED",  # necessário para a trava de reserva (RN-01)
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Dependência do FastAPI: uma sessão por requisição."""
    with SessionLocal() as db:
        yield db
