FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

RUN useradd --system --uid 10001 nexmeet && mkdir -p /app/uploads && chown nexmeet /app/uploads
USER nexmeet

EXPOSE 8000
# Um único processo: o limite de login e as tarefas em segundo plano ficam em memória.
# Os cabeçalhos do proxy são confiáveis porque a porta só existe na rede interna do Compose.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
