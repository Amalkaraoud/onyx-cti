from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from onyx_api.app import create_app
from onyx_api.config import Settings

SNAPSHOT = Path(__file__).resolve().parents[2] / "data" / "snapshot"
SECRET = "test-secret-" + "x" * 40
ADMIN_PASSWORD = "correct horse battery staple"


# Set ONYX_TEST_DATABASE_URL to run the suite against PostgreSQL (CI does).
TEST_DB = os.environ.get("ONYX_TEST_DATABASE_URL", "sqlite://")


def _fresh_database(url: str) -> None:
    if url.startswith("sqlite"):
        return
    from onyx_api.config import normalise_database_url
    from onyx_api.db import make_engine
    from onyx_api.models import Base

    engine = make_engine(normalise_database_url(url))
    Base.metadata.drop_all(engine)
    engine.dispose()


def make_settings(**overrides: object) -> Settings:
    _fresh_database(TEST_DB)
    from onyx_api.config import normalise_database_url

    base: dict[str, object] = {
        "database_url": normalise_database_url(TEST_DB),
        "jwt_secret": SECRET,
        "environment": "test",
        "cors_origins": ("https://example.github.io",),
        "admin_username": "admin",
        "admin_password": ADMIN_PASSWORD,
        "rate_limit_per_minute": 1000,
    }
    base.update(overrides)
    return Settings(**base).validate()  # type: ignore[arg-type]


@pytest.fixture()
def client() -> Iterator[TestClient]:
    app = create_app(make_settings(), snapshot_dir=SNAPSHOT)
    with TestClient(app) as c:
        yield c


def token(client: TestClient, username: str = "admin", password: str = ADMIN_PASSWORD) -> str:
    r = client.post("/api/auth/token", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return str(r.json()["access_token"])


def auth(t: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {t}"}
