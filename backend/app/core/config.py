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

    cors_origins: list[str] = ["http://localhost:5173"]
    frontend_url: str = "http://localhost:5173"

    # Horário comercial e feriados valem neste fuso; o banco grava UTC.
    fuso: str = "America/Sao_Paulo"

    upload_dir: str = "uploads"
    foto_max_bytes: int = 5 * 1024 * 1024
    fotos_por_sala: int = 10

    # A senha vem do .env; o padrão não carrega segredo.
    database_url: str = "mysql+pymysql://nexmeet@127.0.0.1:3307/nexmeet?charset=utf8mb4"

    @model_validator(mode="after")
    def exigir_segredo_fora_de_desenvolvimento(self):
        if self.environment != "development" and self.jwt_secret_key == DEV_JWT_SECRET:
            raise ValueError(
                "JWT_SECRET_KEY deve ser definido fora do ambiente de desenvolvimento"
            )
        return self


settings = Settings()
