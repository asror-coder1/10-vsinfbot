from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Bilimdon Arena"
    environment: str = "development"
    debug: bool = False
    timezone: str = "Asia/Tashkent"
    api_v1_prefix: str = "/api/v1"

    database_url: str = Field(default="", validation_alias="DATABASE_URL")
    database_pool_size: int = Field(default=5, ge=1, le=20)
    database_max_overflow: int = Field(default=10, ge=0, le=50)

    jwt_secret: SecretStr = Field(default="change-this-development-secret-at-least-32-chars")
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = Field(default=30, ge=5, le=1440)

    telegram_bot_token: SecretStr | None = None
    telegram_webhook_secret: SecretStr | None = None
    telegram_webhook_url: str | None = None
    telegram_polling: bool = False
    super_admin_telegram_ids: list[int] = Field(default_factory=list)


def normalize_database_url(value: str) -> str:
    """Convert standard PostgreSQL URLs to SQLAlchemy asyncpg URLs."""
    if not value:
        return ""

    url = value.strip()
    if "USER:PASSWORD@HOST/DATABASE" in url:
        return ""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://"):]

    parts = urlsplit(url)
    query = [(key, val) for key, val in parse_qsl(parts.query, keep_blank_values=True)
             if key not in {"sslmode", "channel_binding"}]

    # Neon requires TLS. asyncpg receives SSL mode via connect_args in db/session.py.
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.database_url = normalize_database_url(settings.database_url)
    return settings
