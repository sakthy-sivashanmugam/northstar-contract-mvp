"""Application settings loaded from environment variables (or backend/.env)."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

# backend/ (this file is backend/app/core/config.py).
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr
    db_echo: bool = False

    # Fallback recipient for expiry alerts when a contract has no Procurement Owner.
    shared_mailbox_email: str = "procurement-shared@northstar.example"

    # Local directory where the file email sandbox captures alert emails. Never real email.
    # A relative path is resolved against backend/, whatever the working directory.
    email_sandbox_dir: Path = Path("email_sandbox")

    # In-process scheduler for the expiry alert job (starts with the API). Tests disable it.
    alert_scheduler_enabled: bool = True
    alert_job_interval_minutes: int = Field(default=60, ge=1, le=24 * 60)

    # Auth. Optional here so DB scripts (init_db, seed) run without it;
    # the API refuses to start unless it is set (see app.main).
    jwt_secret_key: SecretStr | None = None
    access_token_expire_minutes: int = Field(default=60, ge=1, le=24 * 60)
    bcrypt_rounds: int = Field(default=12, ge=4, le=15)

    # Local-development password given to every seeded user. Unset = seeded users cannot log in.
    seed_user_password: SecretStr | None = None

    # Origins allowed to call the API from a browser (Vite dev server by default).
    cors_origins: list[str] = ["http://localhost:5173"]

    @field_validator("email_sandbox_dir")
    @classmethod
    def _resolve_sandbox_dir(cls, value: Path) -> Path:
        return value if value.is_absolute() else BACKEND_DIR / value

    @property
    def database_url(self) -> URL:
        # URL.create escapes special characters in credentials safely.
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # required values come from the environment
