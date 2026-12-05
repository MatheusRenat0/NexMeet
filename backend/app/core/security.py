"""Hash de senha com scrypt (RNF-03) e tokens opacos. Só biblioteca padrão."""
import base64
import hashlib
import hmac
import secrets

N, R, P = 2**15, 8, 1
MAXMEM = 64 * 1024 * 1024


def _scrypt(senha: str, sal: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(senha.encode(), salt=sal, n=n, r=r, p=p, maxmem=MAXMEM)


def gerar_hash(senha: str) -> str:
    sal = secrets.token_bytes(16)
    partes = ["scrypt", str(N), str(R), str(P)]
    partes += [base64.b64encode(x).decode() for x in (sal, _scrypt(senha, sal, N, R, P))]
    return "$".join(partes)


def conferir_senha(senha: str, armazenado: str) -> bool:
    try:
        _, n, r, p, sal, esperado = armazenado.split("$")
        calculado = _scrypt(senha, base64.b64decode(sal), int(n), int(r), int(p))
        return hmac.compare_digest(calculado, base64.b64decode(esperado))
    except ValueError:
        return False


def novo_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    # Tokens aleatórios longos: SHA-256 basta, e o banco nunca guarda o original.
    return hashlib.sha256(token.encode()).hexdigest()
