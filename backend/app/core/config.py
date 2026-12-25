"""Application configuration loaded from environment variables."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Always points to the project root folder (AI-Code-Reviewer/) in local dev.
# Inside Docker, /.env does not exist and environment variables are used instead.
BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Central settings object for the FastAPI backend."""

    app_name: str = "AI-Assisted Code Review Platform"
    app_env: str = "development"
    debug: bool = True
    app_version: str = "1.0.0"

    # Overridden by DATABASE_URL in the root .env file or container env
    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/ai_code_reviewer"
    )

    # Comma-separated list of allowed frontend origins
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:3000,http://127.0.0.1:3000"
    )

    # AI Explanation Engine (Google Gemini)
    llm_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"
    llm_timeout_seconds: float = 25.0

    # GitHub Integration (Phase 5)
    github_token: str = ""
    github_timeout_seconds: float = 15.0

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()