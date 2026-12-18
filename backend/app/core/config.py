"""Application settings and external integration configuration."""

from __future__ import annotations

import base64
import hashlib
from functools import lru_cache
from pathlib import Path
from typing import Dict, List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "MINDSPACE"
    environment: str = "development"
    debug: bool = True
    secret_key: str = "mindspace-dev-secret-change-before-production-deployment-2026"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    database_url: str = f"sqlite:///{(ROOT_DIR / 'mindspace_dev.db').as_posix()}"
    data_encryption_key: str = ""

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_postgres_driver(cls, v: str) -> str:
        if isinstance(v, str):
            val = v.strip()
            if val.startswith("postgres://"):
                return "postgresql+psycopg://" + val[len("postgres://"):]
            if val.startswith("postgresql://"):
                return "postgresql+psycopg://" + val[len("postgresql://"):]
        return v

    # Email / Organization Mail
    mail_provider: str = "smtp"
    from_email: str = "work64994@gmail.com"
    from_name: str = "MindSpace Wellbeing Support"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = "work64994@gmail.com"
    smtp_password: str = ""
    smtp_use_tls: bool = True
    mail_webhook_url: str = ""
    mail_webhook_secret: str = ""
    brevo_api_key: str = ""
    resend_api_key: str = ""

    # OAuth 2.0 Providers
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/v1/auth/oauth/google/callback"

    microsoft_client_id: str = ""
    microsoft_client_secret: str = ""
    microsoft_tenant_id: str = "common"
    microsoft_redirect_uri: str = "http://localhost:8000/api/v1/auth/oauth/microsoft/callback"

    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: str = "http://localhost:8000/api/v1/auth/oauth/github/callback"

    # CALMI LLM Provider
    llm_provider: str = "rule_based"
    llm_model: str = "gemini-2.0-flash"
    llm_api_key: str = ""
    llm_base_url: str = ""

    # Privacy & Rate Limiting
    min_anonymity_group_size: int = 5
    rate_limit_per_minute: int = 120

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def fernet_key(self) -> bytes:
        """Return a valid 32-byte URL-safe base64 Fernet key."""
        if self.data_encryption_key:
            return self.data_encryption_key.encode("utf-8")
        digest = hashlib.sha256(self.secret_key.encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest)

    def oauth_provider_status(self) -> Dict[str, Dict[str, object]]:
        """Report honest configuration status and redirect URIs for OAuth providers."""
        return {
            "google": {
                "configured": bool(self.google_client_id and self.google_client_secret),
                "redirect_uri": self.google_redirect_uri,
            },
            "microsoft": {
                "configured": bool(self.microsoft_client_id and self.microsoft_client_secret),
                "redirect_uri": self.microsoft_redirect_uri,
                "tenant": self.microsoft_tenant_id,
            },
            "github": {
                "configured": bool(self.github_client_id and self.github_client_secret),
                "redirect_uri": self.github_redirect_uri,
            },
        }

    def mail_status(self) -> Dict[str, object]:
        """Return active mail delivery mode without leaking credentials."""
        if self.mail_webhook_url:
            mode = "gmail_https_bridge"
        elif self.brevo_api_key:
            mode = "brevo"
        elif self.resend_api_key:
            mode = "resend"
        elif self.smtp_host and self.smtp_user and self.smtp_password:
            mode = "smtp"
        else:
            mode = "local_outbox"
        return {
            "mode": mode,
            "from_email": self.from_email,
            "from_name": self.from_name,
        }

    def llm_status(self) -> Dict[str, object]:
        """Report active CALMI LLM backend mode without leaking API keys."""
        has_key = bool(self.llm_api_key)
        provider = self.llm_provider.lower()
        live_external = provider in {"gemini", "openai", "anthropic"} and has_key
        return {
            "provider": provider if live_external or provider == "ollama" else "rule_based_nlp",
            "configured_provider": provider,
            "model": self.llm_model,
            "external_llm_configured": live_external,
        }

    def all_api_keys_active(self) -> bool:
        """True when external LLM, Mail, and OAuth provider keys are all configured."""
        mail_ok = bool(
            self.mail_webhook_url
            or self.brevo_api_key
            or self.resend_api_key
            or (self.smtp_host and self.smtp_user and self.smtp_password)
        )
        llm_ok = bool(self.llm_api_key or self.llm_provider.lower() == "ollama")
        oauth_ok = bool(
            self.google_client_id
            and self.google_client_secret
            and self.microsoft_client_id
            and self.microsoft_client_secret
            and self.github_client_id
            and self.github_client_secret
        )
        return mail_ok and llm_ok and oauth_ok


@lru_cache
def get_settings() -> Settings:
    return Settings()
