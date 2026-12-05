"""recursos iniciais (RF-10)

Revision ID: 0003
Revises: 0002
"""
import uuid

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

NOMES = ["Ar-condicionado", "HDMI", "Microfone", "Projetor", "Quadro", "TV", "Webcam"]
recursos = sa.table("recursos", sa.column("id", sa.Uuid()), sa.column("nome", sa.String()))


def upgrade() -> None:
    op.bulk_insert(recursos, [{"id": uuid.uuid4(), "nome": n} for n in NOMES])


def downgrade() -> None:
    op.execute(recursos.delete().where(recursos.c.nome.in_(NOMES)))
