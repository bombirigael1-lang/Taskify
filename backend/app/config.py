"""Configuration centralisée de l'application MyTasks."""

from functools import lru_cache
import secrets
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_DEV_FALLBACK_SECRET = secrets.token_hex(32)


class Settings(BaseSettings):
    """Paramètres de configuration chargés depuis l'environnement ou .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "MyTasks"
    app_version: str = "1.0.0"
    api_v1_prefix: str = "/api/v1"
    environment: str = Field(default="development")
    debug: bool = False

    secret_key: str = Field(default=_DEV_FALLBACK_SECRET)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, ge=5, le=1440)

    database_url: str = "sqlite:///./mytasks.db"
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:5500",
            "http://127.0.0.1:5500",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ]
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Accepte une chaîne séparée par des virgules ou une liste Python."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        """Exige une clé suffisamment longue."""
        if len(value) < 32:
            raise ValueError("SECRET_KEY doit contenir au moins 32 caractères.")
        return value


@lru_cache
def get_settings() -> Settings:
    """Retourne l'instance mise en cache des paramètres de configuration."""
    settings = Settings()
    if settings.environment.lower() == "production" and settings.secret_key in {
        _DEV_FALLBACK_SECRET,
        "change-this-to-a-secure-random-64-char-secret-key-in-production",
    }:
        raise ValueError("Une SECRET_KEY explicite est obligatoire en production.")
    return settings
