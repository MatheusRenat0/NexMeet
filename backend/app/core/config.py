from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_JWT_SECRET = "dev-secret-troque-em-producao"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "NexMeet API"
    environment: str = "development"

    jwt_secret_key: str = DEV_JWT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    recuperacao_expire_minutes: int = 30
    login_max_falhas: int = 5
    login_janela_minutos: int = 15

    cors_origins: list[str] = ["http://localhost:5173"]
    frontend_url: str = "http://localhost:5173"

    # Horário comercial e feriados valem neste fuso; o banco grava UTC.
    fuso: str = "America/Sao_Paulo"

    # E-mail: sem SMTP_HOST as notificações ficam só no sistema.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_remetente: str = "nao-responda@nexmeet.local"
    smtp_tls: bool = True

    # Lembrete antes da reunião (RN-17) e frequência do processamento em segundo plano.
    lembrete_minutos: int = 30
    tarefas_ativas: bool = True
    tarefas_intervalo_segundos: int = 60

    upload_dir: str = "uploads"
    foto_max_bytes: int = 5 * 1024 * 1024
    fotos_por_sala: int = 10

    # A senha vem do .env; o padrão não carrega segredo.
    database_url: str = "mysql+pymysql://nexmeet@127.0.0.1:3307/nexmeet?charset=utf8mb4"

    @model_validator(mode="after")
    def exigir_segredo_fora_de_desenvolvimento(self):
        fraco = self.jwt_secret_key == DEV_JWT_SECRET or len(self.jwt_secret_key) < 32
        if self.environment != "development" and fraco:
            raise ValueError(
                "Fora de desenvolvimento, defina JWT_SECRET_KEY com ao menos 32 caracteres"
            )
        return self


settings = Settings()
