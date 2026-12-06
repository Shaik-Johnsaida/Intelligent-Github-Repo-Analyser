import json
import os
from pathlib import Path
from typing import Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR.parent / "data"
REPOS_DIR = DATA_DIR / "repositories"
DATA_DIR.mkdir(parents=True, exist_ok=True)
REPOS_DIR.mkdir(parents=True, exist_ok=True)


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://"):]
    return url


class Settings(BaseSettings):
    APP_NAME: str = "Intelligent GitHub Repository Analyzer"
    APP_ENV: str = os.getenv("APP_ENV", "dev")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    DATABASE_URL: str = _normalize_database_url(
        os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR}/repo_intelligence.db")
    )
    REPOS_STORAGE_DIR: str = os.getenv("REPOS_STORAGE_DIR", str(REPOS_DIR))

    # Security & Rate Limiting
    API_KEY: Optional[str] = None
    RATE_LIMIT_ANALYZE: str = "10/minute"
    RATE_LIMIT_READ: str = "60/minute"
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]

    # Analysis & Resource Limits
    CLONE_DEPTH: int = 500
    MAX_COMMITS_TO_ANALYZE: int = 500
    ANALYSIS_TIMEOUT_SECONDS: int = 600
    MAX_REPO_SIZE_MB: int = 200
    MAX_FILES_TO_SCAN: int = 5000
    MAX_FILE_SIZE_BYTES: int = 512 * 1024
    DATA_RETENTION_DAYS: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_db_url(cls, v: str) -> str:
        return _normalize_database_url(v)

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            stripped = v.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                return json.loads(stripped)
            return [item.strip() for item in stripped.split(",") if item.strip()]
        return v


settings = Settings()
Path(settings.REPOS_STORAGE_DIR).mkdir(parents=True, exist_ok=True)
