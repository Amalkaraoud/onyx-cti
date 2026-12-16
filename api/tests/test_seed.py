from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from onyx_api.db import make_engine, session_factory
from onyx_api.models import Base, Indicator
from onyx_api.seed import SYNTHETIC, rebase_synthetic, seed_synthetic
from onyx_api.services import as_utc

DOC_V4 = ("192.0.2.", "198.51.100.", "203.0.113.")


def _sessions():  # type: ignore[no-untyped-def]
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    return session_factory(engine)


def test_synthetic_values_are_documentation_only() -> None:
    for kind, value, _title, _tags, seen in SYNTHETIC:
        if kind == "ipv4":
            assert value.startswith(DOC_V4)
        if kind == "ipv6":
            assert value.startswith("2001:db8:")
        if kind in {"domain", "url", "email"}:
            host = value.split("@")[-1].split("//")[-1].split("/")[0]
            assert host.endswith(".example")
        assert all(s.source.startswith("demo-") for s in seen)


def test_seed_is_idempotent_and_rebase_keeps_ages() -> None:
    sessions = _sessions()
    t0 = datetime(2026, 1, 1, tzinfo=UTC)
    with sessions() as s:
        assert seed_synthetic(s, anchor=t0) == len(SYNTHETIC)
        assert seed_synthetic(s, anchor=t0) == 0
        ind = s.scalars(select(Indicator)).first()
        assert ind is not None
        before = [as_utc(o.last_seen or o.published) for o in ind.observations]
        assert rebase_synthetic(s, now=t0 + timedelta(days=30)) == len(SYNTHETIC)
        s.refresh(ind)
        after = [as_utc(o.last_seen or o.published) for o in ind.observations]
        assert all(a - b == timedelta(days=30) for a, b in zip(after, before, strict=True) if a and b)
        assert rebase_synthetic(s, now=t0 + timedelta(days=30)) == 0
