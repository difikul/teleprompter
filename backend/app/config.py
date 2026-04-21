from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"
FRONTEND_DIR = BACKEND_DIR.parent / "frontend"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = f"sqlite+aiosqlite:///{DATA_DIR / 'app.db'}"
    secret_key: str = "dev-secret-change-me-in-production-min-32-chars"
    cookie_secure: bool = False
    cookie_domain: str | None = None
    session_days: int = 14
    frontend_dir: Path = FRONTEND_DIR


settings = Settings()
