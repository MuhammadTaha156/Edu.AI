"""Application settings loaded from environment variables and backend/.env.

Rules enforced here:
- Secrets are SecretStr and are never included in error messages, logs or summaries.
- Missing or invalid required settings stop the application with a clear message
  that names the variables but never prints their values.
- The original variable names MONGODB_URL, DATABASE_NAME and SECRET_KEY are accepted
  as aliases, so an existing .env keeps working.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]

# Later files override earlier ones, so backend/.env wins over the legacy location.
ENV_FILES = (
    BACKEND_DIR / "venv" / ".env",  # legacy location, read only
    BACKEND_DIR / ".env",
)

MIN_JWT_SECRET_LENGTH = 32
_FORBIDDEN_DB_NAME_CHARS = set('/\\. "$*<>:|?')


class ConfigurationError(RuntimeError):
    """Raised when the configuration is missing or invalid. The message never contains values."""


def _alias(*names: str) -> AliasChoices:
    return AliasChoices(*names)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
        case_sensitive=False,
    )

    # --- environment
    app_env: Literal["development", "test", "production"] = Field(
        default="development", validation_alias=_alias("APP_ENV")
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", validation_alias=_alias("LOG_LEVEL")
    )
    demo_mode: bool = Field(default=False, validation_alias=_alias("DEMO_MODE"))

    # --- MongoDB (required)
    mongodb_uri: SecretStr = Field(validation_alias=_alias("MONGODB_URI", "MONGODB_URL"))
    db_name: str = Field(validation_alias=_alias("DB_NAME", "DATABASE_NAME"))
    mongo_server_selection_timeout_ms: int = Field(
        default=5000, ge=100, le=60000, validation_alias=_alias("MONGO_SERVER_SELECTION_TIMEOUT_MS")
    )

    # --- password hashing (bcrypt cost; tests lower it for speed, production requires 12+)
    bcrypt_rounds: int = Field(default=12, ge=4, le=15, validation_alias=_alias("BCRYPT_ROUNDS"))

    # --- JWT (required)
    jwt_secret: SecretStr = Field(validation_alias=_alias("JWT_SECRET", "SECRET_KEY"))
    jwt_expire_minutes: int = Field(default=60, ge=1, le=1440, validation_alias=_alias("JWT_EXPIRE_MINUTES"))
    jwt_issuer: str = Field(default="edu-ai", validation_alias=_alias("JWT_ISSUER"))
    jwt_audience: str = Field(default="edu-ai-web", validation_alias=_alias("JWT_AUDIENCE"))

    # --- web
    frontend_url: str = Field(default="http://localhost:5173", validation_alias=_alias("FRONTEND_URL"))
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173", validation_alias=_alias("CORS_ORIGINS")
    )

    # --- email (decision D-02: provider pending)
    email_backend: Literal["log", "smtp"] = Field(default="log", validation_alias=_alias("EMAIL_BACKEND"))
    email_from: str = Field(default="no-reply@eduai.local", validation_alias=_alias("EMAIL_FROM"))
    smtp_host: str | None = Field(default=None, validation_alias=_alias("SMTP_HOST"))
    smtp_port: int = Field(default=587, ge=1, le=65535, validation_alias=_alias("SMTP_PORT"))
    smtp_user: str | None = Field(default=None, validation_alias=_alias("SMTP_USER"))
    smtp_password: SecretStr | None = Field(default=None, validation_alias=_alias("SMTP_PASSWORD"))

    # --- ML (pending; used from Phase 10)
    model_artifact_dir: str = Field(default="../ml/artifacts", validation_alias=_alias("MODEL_ARTIFACT_DIR"))
    model_version: str | None = Field(default=None, validation_alias=_alias("MODEL_VERSION"))

    # ------------------------------------------------------------------ validators
    @field_validator("mongodb_uri")
    @classmethod
    def _check_mongodb_uri(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value().strip()
        if not raw.startswith(("mongodb://", "mongodb+srv://")):
            raise ValueError("must start with mongodb:// or mongodb+srv://")
        return SecretStr(raw)

    @field_validator("db_name")
    @classmethod
    def _check_db_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        if len(value) > 63:
            raise ValueError("must be at most 63 characters")
        if any(ch in _FORBIDDEN_DB_NAME_CHARS for ch in value):
            raise ValueError("contains characters MongoDB does not allow in a database name")
        return value

    @field_validator("jwt_secret")
    @classmethod
    def _check_jwt_secret_not_empty(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("must not be empty")
        return value

    @field_validator("email_from", "jwt_issuer", "jwt_audience", "frontend_url")
    @classmethod
    def _strip_non_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        return value

    @field_validator("smtp_host", "smtp_user", "model_version", mode="before")
    @classmethod
    def _blank_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("smtp_password", mode="before")
    @classmethod
    def _blank_secret_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _production_rules(self) -> "Settings":
        if self.app_env == "production":
            problems = []
            if not self.jwt_secret_is_strong:
                problems.append(f"JWT_SECRET must be at least {MIN_JWT_SECRET_LENGTH} characters in production")
            if self.email_backend == "log":
                problems.append("EMAIL_BACKEND=log is for development only and is not allowed in production")
            if self.demo_mode:
                problems.append("DEMO_MODE must be false in production")
            if self.bcrypt_rounds < 12:
                problems.append("BCRYPT_ROUNDS must be at least 12 in production")
            if problems:
                raise ValueError("; ".join(problems))
        return self

    # ------------------------------------------------------------------ derived values
    @property
    def jwt_secret_is_strong(self) -> bool:
        return len(self.jwt_secret.get_secret_value()) >= MIN_JWT_SECRET_LENGTH

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    def safe_summary(self) -> dict:
        """Configuration facts that are safe to log or show. Contains no secrets and no host names."""
        scheme = self.mongodb_uri.get_secret_value().split("://", 1)[0]
        return {
            "app_env": self.app_env,
            "database_name": self.db_name,
            "mongodb_configured": True,
            "mongodb_scheme": scheme,
            "jwt_secret_configured": True,
            "jwt_secret_meets_minimum_length": self.jwt_secret_is_strong,
            "jwt_expire_minutes": self.jwt_expire_minutes,
            "email_backend": self.email_backend,
            "cors_origins": self.cors_origin_list,
            "demo_mode": self.demo_mode,
            "log_level": self.log_level,
            "env_files_found": [str(p.relative_to(BACKEND_DIR.parent)) for p in ENV_FILES if p.exists()],
        }


def _env_names_for(loc_name: str) -> str:
    """Map a pydantic error location (field name or first alias) to the accepted variable names."""
    for field_name, field in Settings.model_fields.items():
        alias = field.validation_alias
        if isinstance(alias, AliasChoices):
            choices = [str(c) for c in alias.choices]
            if loc_name == field_name or loc_name in choices:
                return " or ".join(choices)
    return loc_name


def load_settings() -> Settings:
    """Load settings, raising ConfigurationError without echoing any value."""
    try:
        return Settings()
    except ValidationError as exc:
        lines = []
        for err in exc.errors(include_input=False, include_url=False, include_context=False):
            loc = err.get("loc") or ()
            first = str(loc[0]) if loc else "settings"
            name = _env_names_for(first)
            reason = "is required but missing" if err.get("type") == "missing" else err.get("msg", "is invalid")
            lines.append(f"  - {name}: {reason}")
        raise ConfigurationError(
            "Invalid or missing configuration. Fix backend/.env (see backend/.env.example). Values are never shown.\n"
            + "\n".join(lines)
        ) from None


@lru_cache
def get_settings() -> Settings:
    return load_settings()


def clear_settings_cache() -> None:
    get_settings.cache_clear()
