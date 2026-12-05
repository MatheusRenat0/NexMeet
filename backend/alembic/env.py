from alembic import context
from sqlalchemy import create_engine

import app.models  # noqa: F401  (registra as tabelas no metadata)
from app.core.config import settings
from app.database.base import Base


def run() -> None:
    if context.is_offline_mode():
        context.configure(url=settings.database_url, target_metadata=Base.metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_engine(settings.database_url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


run()
