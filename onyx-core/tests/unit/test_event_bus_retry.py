"""The event bus consumer must survive a transient Redis error and stop cleanly when cancelled."""

import asyncio
import json

from onyx_core.services import event_bus as eb


class _FakeRedis:
    def __init__(self) -> None:
        self.calls = 0

    async def xgroup_create(self, *args, **kwargs):
        raise RuntimeError("BUSYGROUP Consumer Group name already exists")

    async def xreadgroup(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise ConnectionError("redis briefly unavailable")
        if self.calls == 2:
            payload = {
                b"event_type": b"ioc.created",
                b"data": json.dumps({"value": "192.0.2.1"}).encode(),
            }
            return [(b"onyx:events", [(b"1-0", payload)])]
        raise asyncio.CancelledError


class _Svc:
    def __init__(self) -> None:
        self.client = _FakeRedis()


def test_consumer_retries_after_a_redis_error_then_stops_on_cancel(monkeypatch):
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(eb.asyncio, "sleep", fake_sleep)
    bus = eb.EventBus(_Svc())

    async def collect():
        return [item async for item in bus.consume("onyx:events", "g", "c")]

    items = asyncio.run(collect())
    assert items == [("1-0", "ioc.created", {"value": "192.0.2.1"})]
    assert slept == [1.0]
