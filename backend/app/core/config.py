"""Settings read from environment variables and from backend/.env, the only configuration file (see backend/.env.example)."""

from decimal import Decimal
from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

_DEFAULT_JWT_SECRET = "cambia-questo-segreto-in-produzione"
MIN_JWT_SECRET_LENGTH = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    code_version: str = "dev"  # the commit of the running code, saved in every engine run (see app.core.code_version)
    repo_git_dir: str = ""  # a read-only .git folder to read the commit from when CODE_VERSION is not set (docker compose mounts it)

    # The database URL is built from the POSTGRES_* values, the same ones the database container reads.
    # The default host fits commands run by hand on the local PC; docker compose sets POSTGRES_HOST=db.
    postgres_user: str = "trader"
    postgres_password: SecretStr = SecretStr("trader")
    postgres_db: str = "trader"
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    # A full URL here wins over the POSTGRES_* values (e.g. a database outside docker compose).
    database_url: str = ""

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
    def _build_database_url(self) -> "Settings":
        if not self.database_url:
            url = URL.create(
                "postgresql+psycopg",
                username=self.postgres_user,
                password=self.postgres_password.get_secret_value(),
                host=self.postgres_host,
                port=self.postgres_port,
                database=self.postgres_db,
            )
            self.database_url = url.render_as_string(hide_password=False)
        return self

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
