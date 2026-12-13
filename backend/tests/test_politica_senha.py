import pytest
from pydantic import ValidationError

from app.schemas.auth import RedefinirRequest


@pytest.mark.parametrize("senha", ["abcdefgh", "12345678", "curta1"])
def test_senha_fora_da_politica_e_recusada(senha):
    with pytest.raises(ValidationError):
        RedefinirRequest(token="t", nova=senha)


def test_senha_valida_e_aceita():
    assert RedefinirRequest(token="t", nova="senha1234").nova == "senha1234"
