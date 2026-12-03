"""Environment-based configuration for the CarbonIQ backend.

All deployment-specific values come from environment variables (see .env.example).
No secrets are hardcoded.
"""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CARBONIQ_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # "development" | "production"
    env: str = "development"

    # Comma-separated list of allowed CORS origins. Never use "*" in production.
    cors_origins: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]

    log_level: str = "INFO"

    # Optional GitHub API token (public_repo is not required for public repos,
    # only increases rate limit). Never exposed to React or API responses.
    github_token: str = ""
    github_repo: str = "pragatilikestocode/CarbonIQ-intelligent-energy-and-carbon-analytics."

    # Maximum number of rows returned per page from list endpoints.
    max_page_size: int = 100


@lru_cache
def get_settings() -> Settings:
    return Settings()
