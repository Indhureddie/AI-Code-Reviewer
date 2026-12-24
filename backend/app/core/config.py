"""Application configuration loaded from environment variables."""

from pathlib import Path

try:
    # Import dynamically so static analysis does not report pydantic-settings
    # as an unresolved import when it is not installed in the current
    # environment.
    import importlib

    BaseSettings = importlib.import_module("pydantic_settings").BaseSettings
except ImportError:
    # Compatibility fallback for installations that still provide BaseSettings
    # from Pydantic (or Pydantic v1), where pydantic-settings is optional.
    from pydantic import BaseSettings


BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Central settings object for the FastAPI backend."""

    app_name: str = "AI-Assisted Code Review Platform"
    app_env: str = "development"
    debug: bool = True
    app_version: str = "0.4.0"

    # Database
    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/"
        "ai_code_reviewer"
    )

    # AI Explanation Engine (Google Gemini)
    llm_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"
    llm_timeout_seconds: float = 25.0

    class Config:
        env_file = BASE_DIR / ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
