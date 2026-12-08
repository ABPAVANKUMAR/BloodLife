
import warnings
from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "BloodLife API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    # Database configuration (Neon PostgreSQL or SQLite)
    DATABASE_URL: str | None = None

    # Frontend configuration (supports comma-separated origins for CORS)
    FRONTEND_URL: str = "http://localhost:5173"
    ALLOWED_ORIGINS: str | None = None

    # Security configuration
    SECRET_KEY: str = "change-this-secret-key-before-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # AI / Ollama configuration
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen3"

    # SMTP / Email configuration
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM_EMAIL: str = "noreply@bloodlife.org"
    SMTP_FROM_NAME: str = "BloodLife Platform"
    SMTP_TLS: bool = True

    model_config = SettingsConfigDict(
        env_file=(str(_BASE_DIR / ".env"), ".env"),
        extra="ignore"
    )

    @field_validator("ENVIRONMENT", "DATABASE_URL", "FRONTEND_URL", "ALLOWED_ORIGINS", "SECRET_KEY", mode="before")
    @classmethod
    def _strip_string_env_vars(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value

    @property
    def primary_frontend_url(self) -> str:
        """Return the primary frontend URL stripped of trailing slashes."""
        parts = [u.strip().rstrip("/") for u in (self.FRONTEND_URL or "").split(",") if u.strip()]
        return parts[0] if parts else "http://localhost:5173"

    def validate_production_security(self) -> None:
        if self.ENVIRONMENT.lower() == "production":
            if self.SECRET_KEY == "change-this-secret-key-before-production" or len(self.SECRET_KEY) < 32:
                raise ValueError("CRITICAL SECURITY VIOLATION: Production SECRET_KEY must be a cryptographically strong secret of at least 32 characters.")
            if not self.DATABASE_URL or self.DATABASE_URL.strip().startswith("sqlite"):
                raise ValueError("CRITICAL CONFIGURATION ERROR: Production deployment requires a PostgreSQL DATABASE_URL (not SQLite).")


settings = Settings()

