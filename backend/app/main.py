import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app import tarefas
from app.routers import auditoria, auth, dashboard, health, notificacoes, relatorios, reservas, salas, usuarios

Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)



@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    tarefa = asyncio.create_task(tarefas.laco()) if settings.tarefas_ativas else None
    yield
    if tarefa:
        tarefa.cancel()


app = FastAPI(title=settings.app_name, lifespan=ciclo_de_vida)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(usuarios.router, prefix="/api/v1")
app.include_router(salas.router, prefix="/api/v1")
app.include_router(reservas.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(relatorios.router, prefix="/api/v1")
app.include_router(auditoria.router, prefix="/api/v1")
app.include_router(notificacoes.router, prefix="/api/v1")

# Fotos são públicas por URL de nome aleatório: <img> não envia o token.
app.mount("/uploads", StaticFiles(directory=settings.upload_dir, check_dir=False), name="uploads")