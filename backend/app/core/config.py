"""Settings read from environment variables (see .env.example)."""

from decimal import Decimal
from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_JWT_SECRET = "cambia-questo-segreto-in-produzione"
MIN_JWT_SECRET_LENGTH = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://trader:trader@db:5432/trader"

    # How often (seconds) the engine checks whether a candle has closed.
    engine_tick_seconds: int = 60

    # Signing key of access tokens. Must always be changed in production.
    jwt_secret: SecretStr = SecretStr(_DEFAULT_JWT_SECRET)
    jwt_expire_minutes: int = 480  # one working day; automatic renewal comes with the security phase

    # The login cookie travels over HTTPS only. Secure by default, so a server with a missing setting stays safe.
    # Browsers accept it on http://127.0.0.1 and http://localhost too; set COOKIE_SECURE=false only for other plain-http hosts.
    cookie_secure: bool = True

    # Fernet key that encrypts API and wallet keys in the database.
    # Generate it with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    secrets_key: SecretStr | None = None

    # Market data quality checks: a 1-minute candle is suspicious if it moves more than
    # this fraction from the previous close, or if its high-low range exceeds it (0.1 = 10%).
    quality_max_move: Decimal = Decimal("0.1")
    quality_max_range: Decimal = Decimal("0.1")

    # If true, OpenTelemetry spans are printed to the console.
    otel_console: bool = False

    @model_validator(mode="after")
    def _production_needs_real_secrets(self) -> "Settings":
        if self.app_env == "production":
            secret = self.jwt_secret.get_secret_value()
            if secret == _DEFAULT_JWT_SECRET or len(secret) < MIN_JWT_SECRET_LENGTH:
                raise ValueError(f"In production JWT_SECRET must be set and at least {MIN_JWT_SECRET_LENGTH} characters long")
            if self.secrets_key is None:
                raise ValueError("In production SECRETS_KEY must be set (it encrypts the exchange and wallet keys)")
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
