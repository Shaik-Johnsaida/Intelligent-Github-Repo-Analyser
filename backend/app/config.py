import os
from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR.parent / "data"
REPOS_DIR = DATA_DIR / "repositories"
DATA_DIR.mkdir(exist_ok=True)
REPOS_DIR.mkdir(exist_ok=True)

class Settings(BaseSettings):
    APP_NAME: str = "Intelligent GitHub Repository Analyzer"
    APP_ENV: str = os.getenv("APP_ENV", "dev")
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{DATA_DIR}/repo_intelligence.db"
    )
    REPOS_STORAGE_DIR: str = str(REPOS_DIR)
    MAX_COMMITS_TO_ANALYZE: int = int(os.getenv("MAX_COMMITS_TO_ANALYZE", "500"))
    ANALYSIS_TIMEOUT_SECONDS: int = int(os.getenv("ANALYSIS_TIMEOUT_SECONDS", "600"))
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
