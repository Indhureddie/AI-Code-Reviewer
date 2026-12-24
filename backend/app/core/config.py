"""Application configuration loaded from environment variables."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Always points to the project root folder (AI-Code-Reviewer/)
BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Central settings object for the FastAPI backend."""

    app_name: str = "AI-Assisted Code Review Platform"
    app_env: str = "development"
    debug: bool = True
    app_version: str = "0.2.0"

    # Overridden by DATABASE_URL in the root .env file
    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/ai_code_reviewer"
    )

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()