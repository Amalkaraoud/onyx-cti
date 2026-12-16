"""Settings read from the environment, validated before the app starts.

The API refuses to start with a weak signing secret, and it never creates an
account with a default password: the first administrator exists only if both
``ONYX_ADMIN_USERNAME`` and ``ONYX_ADMIN_PASSWORD`` are set.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

MIN_SECRET_BYTES = 32
MIN_PASSWORD_LENGTH = 12


class ConfigError(RuntimeError):
    """Raised when the environment cannot run the API safely."""


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, value: str | None, default: int, low: int, high: int) -> int:
    if value is None or value.strip() == "":
        return default
    try:
        number = int(value)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer") from exc
    if not low <= number <= high:
        raise ConfigError(f"{name} must be between {low} and {high}")
    return number


def normalise_database_url(url: str) -> str:
    """Use the psycopg 3 driver for PostgreSQL URLs written by hosting providers."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    environment: str = "development"
    cors_origins: tuple[str, ...] = ()
    read_only: bool = False
    token_minutes: int = 30
    proxy_hops: int = 0
    admin_username: str | None = None
    admin_password: str | None = field(default=None, repr=False)
    rate_limit_per_minute: int = 120
    login_attempts_per_minute: int = 5
    max_body_bytes: int = 64 * 1024

    @property
    def production(self) -> bool:
        return self.environment == "production"

    def validate(self) -> Settings:
        if len(self.jwt_secret.encode("utf-8")) < MIN_SECRET_BYTES:
            raise ConfigError(f"ONYX_JWT_SECRET must be at least {MIN_SECRET_BYTES} bytes")
        if self.environment not in {"development", "test", "production"}:
            raise ConfigError("ONYX_ENV must be development, test or production")
        if self.production and self.database_url.startswith("sqlite"):
            raise ConfigError("production needs a PostgreSQL DATABASE_URL")
        if self.production and any(o == "*" for o in self.cors_origins):
            raise ConfigError("ONYX_CORS_ORIGINS cannot be '*' in production")
        if bool(self.admin_username) != bool(self.admin_password):
            raise ConfigError("set both ONYX_ADMIN_USERNAME and ONYX_ADMIN_PASSWORD, or neither")
        if self.admin_password is not None and len(self.admin_password) < MIN_PASSWORD_LENGTH:
            raise ConfigError(f"ONYX_ADMIN_PASSWORD must be at least {MIN_PASSWORD_LENGTH} characters")
        return self

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Settings:
        e = dict(os.environ if env is None else env)
        database_url = e.get("DATABASE_URL", "").strip()
        if not database_url:
            raise ConfigError("DATABASE_URL is required")
        origins = tuple(o.strip().rstrip("/") for o in e.get("ONYX_CORS_ORIGINS", "").split(",") if o.strip())
        return cls(
            database_url=normalise_database_url(database_url),
            jwt_secret=e.get("ONYX_JWT_SECRET", ""),
            environment=e.get("ONYX_ENV", "development").strip().lower(),
            cors_origins=origins,
            read_only=_bool(e.get("ONYX_READ_ONLY")),
            token_minutes=_int("ONYX_TOKEN_MINUTES", e.get("ONYX_TOKEN_MINUTES"), 30, 5, 24 * 60),
            proxy_hops=_int("ONYX_PROXY_HOPS", e.get("ONYX_PROXY_HOPS"), 0, 0, 5),
            admin_username=(e.get("ONYX_ADMIN_USERNAME") or "").strip() or None,
            admin_password=e.get("ONYX_ADMIN_PASSWORD") or None,
            rate_limit_per_minute=_int("ONYX_RATE_LIMIT", e.get("ONYX_RATE_LIMIT"), 120, 10, 10_000),
        ).validate()
