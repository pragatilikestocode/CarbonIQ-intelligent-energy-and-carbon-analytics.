"""Environment-based configuration for the CarbonIQ backend.

All deployment-specific values come from environment variables (see .env.example).
No secrets are hardcoded.
"""
from functools import lru_cache
from pathlib import Path
from typing import List
from urllib.parse import urlsplit

from pydantic import field_validator, model_validator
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
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173"
    )

    log_level: str = "INFO"

    # Optional GitHub API token (public_repo is not required for public repos,
    # only increases rate limit). Never exposed to React or API responses.
    github_token: str = ""
    github_repo: str = "pragatilikestocode/CarbonIQ-intelligent-energy-and-carbon-analytics."

    # Maximum number of rows returned per page from list endpoints.
    max_page_size: int = 100

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | List[str]) -> str:
        if isinstance(value, str):
            value = value.strip()
            if value.startswith("["):
                import json
                value = json.loads(value)
            else:
                value = value.split(",")
        if not isinstance(value, list):
            raise ValueError("CARBONIQ_CORS_ORIGINS must be a comma-separated string or JSON array")
        origins = [origin.strip().rstrip("/") for origin in value if isinstance(origin, str) and origin.strip()]
        return ",".join(origins)

    @property
    def allowed_cors_origins(self) -> List[str]:
        return [origin for origin in self.cors_origins.split(",") if origin]

    @model_validator(mode="after")
    def validate_production_cors(self) -> "Settings":
        if self.env.lower() == "production":
            origins = self.allowed_cors_origins
            invalid_origins = [
                origin for origin in origins
                if origin == "*"
                or urlsplit(origin).scheme != "https"
                or not urlsplit(origin).netloc
                or urlsplit(origin).path not in ("", "/")
                or urlsplit(origin).query
                or urlsplit(origin).fragment
            ]
            if not origins or invalid_origins:
                raise ValueError(
                    "Production requires explicit HTTPS origins in CARBONIQ_CORS_ORIGINS; "
                    "wildcards and URL paths are not allowed"
                )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
