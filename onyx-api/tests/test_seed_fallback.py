"""The bundled seed file must never pass for live, verified intelligence."""

import asyncio

import pytest

from onyx_api.services import osint_integrations as oi


def test_seed_fallback_is_off_unless_enabled(monkeypatch):
    monkeypatch.delenv("ONYX_SEED_FALLBACK", raising=False)
    assert oi.seed_fallback_enabled() is False
    monkeypatch.setenv("ONYX_SEED_FALLBACK", "true")
    assert oi.seed_fallback_enabled() is True


def test_seed_records_are_labelled_and_copied():
    original = [{"value": "192.0.2.1", "confidence": 98}]
    marked = oi.mark_seed(original)
    assert marked[0]["data_origin"] == oi.SEED_ORIGIN
    assert marked[0]["verified"] is False
    assert "not live" in marked[0]["provenance_note"]
    assert "data_origin" not in original[0]


def test_static_cache_marks_every_record(monkeypatch):
    monkeypatch.setattr(oi, "_static_cache", None)
    cache = oi._load_static_cache()
    assert cache["iocs"] and cache["threat_actors"]
    for rec in cache["iocs"] + cache["threat_actors"]:
        assert rec["verified"] is False and rec["data_origin"] == oi.SEED_ORIGIN


class _Redis:
    class client:  # noqa: N801 - mimics the attribute layout of RedisService
        @staticmethod
        async def get(key):
            return None

        @staticmethod
        async def setex(*a):
            return None


@pytest.mark.parametrize("enabled, expect_data", [("false", False), ("true", True)])
def test_api_failure_without_cache(monkeypatch, enabled, expect_data):
    monkeypatch.setenv("ONYX_SEED_FALLBACK", enabled)
    monkeypatch.setattr(oi, "_static_cache", None)

    @oi.redis_cache_decorator("feed")
    async def failing():
        raise RuntimeError("upstream down")

    failing.redis_svc = _Redis()
    data = asyncio.run(failing())
    assert bool(data) is expect_data
    assert all(d["verified"] is False for d in data)
