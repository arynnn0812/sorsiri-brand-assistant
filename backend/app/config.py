"""Environment-based configuration.

Values come from environment variables or a local ``.env`` file (never
committed). Missing required values fail fast at startup with a clear message.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import AliasChoices, Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Read from GEMINI_API_KEY (or GOOGLE_API_KEY as a fallback).
    gemini_api_key: SecretStr = Field(
        validation_alias=AliasChoices("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        description="Gemini API key from Google AI Studio.",
    )
    # A model that currently has a free tier on the Gemini API. Override if your quota differs.
    gemini_model: str = Field(default="gemini-3.5-flash", validation_alias="GEMINI_MODEL")
    # Used automatically if the main model is overloaded (503), rate-limited (429) or errors.
    # Set to an empty value to disable.
    gemini_fallback_model: str = Field(default="gemini-3.1-flash-lite", validation_alias="GEMINI_FALLBACK_MODEL")
    # Comma-separated origins allowed to call the agent directly (the Next.js server).
    cors_origins: str = Field(default="http://localhost:3000", validation_alias="CORS_ORIGINS")
    # Hard cap on model requests per user message, so a confused run cannot burn the quota.
    max_model_requests_per_run: int = Field(default=6, ge=1, le=20, validation_alias="MAX_MODEL_REQUESTS")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


class ConfigError(RuntimeError):
    pass


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()  # type: ignore[call-arg]
    except ValidationError as exc:
        missing = [".".join(str(p) for p in e["loc"]) for e in exc.errors() if e["type"] == "missing"]
        if missing:
            raise ConfigError(
                f"Missing required setting(s): {', '.join(missing)}. "
                "Copy backend/.env.example to backend/.env and fill it in."
            ) from exc
        raise ConfigError(f"Invalid configuration: {exc}") from exc
