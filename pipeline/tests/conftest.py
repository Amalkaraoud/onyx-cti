from __future__ import annotations

import io
import json
import urllib.error
from pathlib import Path
from urllib.parse import urlsplit

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


class FakeResponse(io.BytesIO):
    def __init__(self, body: bytes, status: int = 200, headers: dict | None = None):
        super().__init__(body)
        self.status = status
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


class FakeNet:
    """Serves fixtures by URL path; records every request."""

    def __init__(self, routes: dict[str, object]):
        self.routes = routes
        self.calls: list[str] = []

    def __call__(self, req, timeout):
        url = req.full_url
        self.calls.append(url)
        path = urlsplit(url).path
        handler = self.routes.get(path)
        if handler is None:
            raise urllib.error.HTTPError(url, 404, "not found", None, None)
        if callable(handler):
            return handler(req)
        return FakeResponse(handler)


@pytest.fixture
def routes() -> dict[str, object]:
    epss_rows = json.loads(load("epss_page.json"))
    return {
        "/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack.json": load("attack_mini.json"),
        "/cisagov/kev-data/main/known_exploited_vulnerabilities.json": load("kev_mini.json"),
        "/data/v1/epss": json.dumps(epss_rows).encode(),
        "/downloads/ipblocklist.json": load("feodo_mini.json"),
    }
