import pytest

from app.services import limite


@pytest.fixture(autouse=True)
def zerar_limite_de_login():
    limite._falhas.clear()
