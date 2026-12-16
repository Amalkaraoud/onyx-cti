import pytest

from onyx_api.config import ConfigError, Settings, normalise_database_url

GOOD = {"DATABASE_URL": "sqlite://", "ONYX_JWT_SECRET": "s" * 32}


def test_refuses_weak_secret() -> None:
    with pytest.raises(ConfigError, match="at least 32 bytes"):
        Settings.from_env({**GOOD, "ONYX_JWT_SECRET": "short"})


def test_requires_database_url() -> None:
    with pytest.raises(ConfigError, match="DATABASE_URL"):
        Settings.from_env({"ONYX_JWT_SECRET": "s" * 32})


def test_production_refuses_sqlite_and_wildcard_cors() -> None:
    with pytest.raises(ConfigError, match="PostgreSQL"):
        Settings.from_env({**GOOD, "ONYX_ENV": "production"})
    with pytest.raises(ConfigError, match="cannot be"):
        Settings.from_env(
            {**GOOD, "ONYX_ENV": "production", "DATABASE_URL": "postgres://u:p@h/db", "ONYX_CORS_ORIGINS": "*"}
        )


def test_no_default_admin() -> None:
    s = Settings.from_env(GOOD)
    assert s.admin_username is None and s.admin_password is None
    with pytest.raises(ConfigError, match="both"):
        Settings.from_env({**GOOD, "ONYX_ADMIN_USERNAME": "admin"})
    with pytest.raises(ConfigError, match="12 characters"):
        Settings.from_env({**GOOD, "ONYX_ADMIN_USERNAME": "admin", "ONYX_ADMIN_PASSWORD": "short"})


def test_secret_not_in_repr() -> None:
    s = Settings.from_env({**GOOD, "ONYX_ADMIN_USERNAME": "admin", "ONYX_ADMIN_PASSWORD": "a-long-password-123"})
    assert "a-long-password-123" not in repr(s)


def test_database_url_driver() -> None:
    assert normalise_database_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert (
        normalise_database_url("postgresql://u:p@h/db?sslmode=require")
        == "postgresql+psycopg://u:p@h/db?sslmode=require"
    )
    assert normalise_database_url("sqlite://") == "sqlite://"


def test_bad_integer() -> None:
    with pytest.raises(ConfigError, match="integer"):
        Settings.from_env({**GOOD, "ONYX_TOKEN_MINUTES": "ten"})
    with pytest.raises(ConfigError, match="between"):
        Settings.from_env({**GOOD, "ONYX_TOKEN_MINUTES": "1"})
