
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    database_url: str
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    cors_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        extra="ignore",
        case_sensitive=False,
    )


settings = Settings()

if not settings.database_url.startswith("postgresql+psycopg://"):
    raise ValueError(
        "Only PostgreSQL is supported. "
        "Set DATABASE_URL in your backend/.env file."
    )
