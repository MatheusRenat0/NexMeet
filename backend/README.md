# Backend NexMeet

## Subir o ambiente (PowerShell)

1. Na raiz: copie `.env.example` para `.env` e defina as senhas.
2. Em `backend/`: copie `.env.example` para `.env` e ajuste a senha em `DATABASE_URL`.
3. Na raiz: `docker compose up -d --wait`
4. Em `backend/`, com o venv ativo:

```
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.cli criar-admin voce@empresa.com "Seu Nome"
uvicorn app.main:app --reload
pytest
```

Recuperação de senha: ainda não há envio de e-mail. Em desenvolvimento, o link aparece no log do uvicorn.

## Dados de teste (somente desenvolvimento)

```
python -m app.seed            # cria usuários, salas, reservas e feriados; mostra a senha
python -m app.seed --remover  # apaga só o que o script criou
```

## Windows com Controle de Aplicativo

Se aparecer `DLL load failed ... _processors_cy`, instale o SQLAlchemy sem os binários:

```
$env:DISABLE_SQLALCHEMY_CEXT = "1"
pip install --force-reinstall --no-deps --no-cache-dir --no-binary sqlalchemy sqlalchemy==2.1.10
```
