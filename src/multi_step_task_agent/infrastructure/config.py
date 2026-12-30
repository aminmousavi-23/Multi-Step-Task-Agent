"""Environment-backed settings for outer infrastructure adapters."""

from __future__ import annotations

from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Runtime settings loaded from the environment and an optional local ``.env`` file."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        case_sensitive=False,
    )

    llm_provider: Literal["local", "openai_compatible"] = "local"
    llm_model: str = Field(default="llama3.2:3b", min_length=1, max_length=200)
    ollama_host: str = Field(default="http://127.0.0.1:11434", min_length=1, max_length=2_000)
    llm_timeout_seconds: float = Field(default=120, gt=0, le=600)
    openai_base_url: str = Field(
        default="https://api.openai.com/v1", min_length=1, max_length=2_000
    )
    openai_api_key: SecretStr | None = None

    @model_validator(mode="after")
    def validate_provider_configuration(self) -> "Settings":
        ollama = urlsplit(self.ollama_host)
        if ollama.scheme not in {"http", "https"} or not ollama.hostname:
            raise ValueError("OLLAMA_HOST must be an HTTP or HTTPS URL with a host")
        if self.llm_provider == "openai_compatible":
            if self.openai_api_key is None or not self.openai_api_key.get_secret_value().strip():
                raise ValueError("OPENAI_API_KEY is required for the openai_compatible provider")
            parsed = urlsplit(self.openai_base_url)
            is_local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
            if parsed.scheme != "https" and not (parsed.scheme == "http" and is_local):
                raise ValueError("OPENAI_BASE_URL must use HTTPS except for localhost")
            if not parsed.hostname:
                raise ValueError("OPENAI_BASE_URL must include a valid host")
        return self
