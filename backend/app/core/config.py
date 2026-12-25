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
    app_version: str = "0.5.0"

    # Overridden by DATABASE_URL in the root .env file
    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/ai_code_reviewer"
    )

    # AI Explanation Engine (Google Gemini)
    llm_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"
    llm_timeout_seconds: float = 25.0

    # GitHub Integration (Phase 5)
    github_token: str = ""
    github_timeout_seconds: float = 15.0

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()