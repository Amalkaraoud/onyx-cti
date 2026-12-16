"""Loading data: the open-source snapshot and the synthetic indicators.

Synthetic indicators use only values reserved for documentation (RFC 5737 and
RFC 3849 addresses, RFC 2606 ``.example`` names, hashes of labelled strings) and
fictional sources whose names start with ``demo-``. They describe no real
infrastructure and no real organisation.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from onyx_engine.indicators import canonicalize
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import SCHEMA_VERSION, AuditEvent, Group, Indicator, Meta, Observation, User, Vulnerability
from .security import hash_password
from .services import as_utc

MAX_SNAPSHOT_BYTES = 20 * 1024 * 1024


def _parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    return as_utc(datetime.fromisoformat(str(value).replace("Z", "+00:00")))


def _read_json(path: Path) -> Any:
    if path.stat().st_size > MAX_SNAPSHOT_BYTES:
        raise ValueError(f"{path.name} is larger than {MAX_SNAPSHOT_BYTES} bytes")
    # Data only: parsed as JSON, never evaluated or executed.
    return json.loads(path.read_text(encoding="utf-8"))


def load_snapshot(session: Session, directory: Path) -> dict[str, int]:
    """Replace groups and vulnerabilities with the snapshot built by onyx-pipeline."""
    attack = _read_json(directory / "attack.json")
    cves = _read_json(directory / "cves.json")
    manifest = _read_json(directory / "manifest.json")

    session.query(Group).delete()
    for g in attack.get("groups", []):
        session.add(
            Group(
                id=str(g["id"])[:16],
                name=str(g.get("name", ""))[:200],
                aliases=[str(a)[:100] for a in g.get("aliases", [])][:30],
                description=str(g.get("description", ""))[:5000],
                techniques=[str(t)[:16] for t in g.get("techniques", [])][:1000],
                url=str(g.get("url", ""))[:300],
            )
        )
    session.query(Vulnerability).delete()
    for v in cves.get("vulnerabilities", []):
        session.add(
            Vulnerability(
                cve=str(v["cve"])[:32],
                vendor=str(v.get("vendor") or "")[:200],
                product=str(v.get("product") or "")[:200],
                name=str(v.get("name") or "")[:400],
                description=str(v.get("description") or "")[:5000],
                date_added=_parse_time(v.get("date_added")),
                due_date=_parse_time(v.get("due_date")),
                ransomware_use=bool(v.get("ransomware_use")),
                cwes=[str(c)[:16] for c in v.get("cwes") or []][:20],
                epss=v.get("epss"),
                epss_percentile=v.get("epss_percentile"),
            )
        )
    sources = [
        {
            "id": s["source"]["id"],
            "name": s["source"]["name"],
            "publisher": s["source"]["publisher"],
            "license": s["source"]["license"],
            "attribution": s["source"]["attribution"],
            "terms_url": s["source"]["terms_url"],
            "terms_checked_on": s["source"]["terms_checked_on"],
            "homepage": s["source"]["homepage"],
            "status": s["status"],
            "records": s["records"],
            "retrieved_at": s["retrieved_at"],
        }
        for s in manifest.get("sources", [])
    ]
    _set_meta(
        session,
        "dataset",
        {
            "generated_at": manifest.get("generated_at"),
            "schema_version": manifest.get("schema_version"),
            "notice": manifest.get("notice"),
            "attack_version": attack.get("attack_version"),
            "attack_copyright": attack.get("copyright"),
            "kev_catalog": cves.get("meta", {}).get("catalog_version"),
            "sources": sources,
        },
    )
    session.commit()
    return {"groups": len(attack.get("groups", [])), "vulnerabilities": len(cves.get("vulnerabilities", []))}


def _set_meta(session: Session, key: str, value: dict[str, Any]) -> None:
    row = session.get(Meta, key)
    if row is None:
        session.add(Meta(key=key, value=value))
    else:
        row.value = value


@dataclass(frozen=True)
class Seen:
    source: str
    first: float | None = None  # days before the anchor
    last: float | None = None
    published: float | None = None
    upstream: str | None = None
    verdict: str = "malicious"


def _sha256(label: str) -> str:
    return hashlib.sha256(f"onyx-community-synthetic:{label}".encode()).hexdigest()


# (kind, value, title, tags, observations). Each entry shows one behaviour of the model.
# fmt: off
SYNTHETIC: list[tuple[str, str, str, list[str], list[Seen]]] = [
    ("ipv4", "198.51.100.23", "Three independent sightings this week", ["c2", "demo"],
     [Seen("demo-national-cert", 4, 0.5), Seen("demo-sandbox-lab", 3, 1), Seen("demo-honeypot-net", 2, 0.2)]),
    ("ipv4", "203.0.113.77", "Four mentions, one origin: aggregators copying one list", ["scanner", "demo"],
     [Seen("demo-community-list", 6, 2), Seen("demo-aggregator-1", None, None, 1, "demo-community-list"),
      Seen("demo-aggregator-2", None, None, 1, "demo-community-list"),
      Seen("demo-aggregator-3", None, None, 0.5, "demo-community-list")]),
    ("ipv4", "192.0.2.144", "Not seen for three weeks: obsolete", ["c2", "demo"],
     [Seen("demo-sector-isac", 40, 21), Seen("demo-honeypot-net", 35, 22)]),
    ("domain", "update-check.example", "A trusted reviewer contradicts two reports", ["phishing", "demo"],
     [Seen("demo-community-list", 9, 3), Seen("demo-honeypot-net", 8, 2), Seen("demo-vendor-review", 1, 1, verdict="benign")]),
    ("domain", "secure-invoice.example", "Freshly registered lure domain", ["phishing", "demo"],
     [Seen("demo-sector-isac", 2, 0.3), Seen("demo-sandbox-lab", 1, 0.5)]),
    ("url", "http://login-portal.example/verify/account", "Republished today, last observed nine days ago", ["phishing", "demo"],
     [Seen("demo-community-list", 12, 9), Seen("demo-aggregator-4", None, None, 0.2, "demo-community-list")]),
    ("url", "https://cdn-assets.example/js/loader.js", "Only a publication date: weaker evidence", ["loader", "demo"],
     [Seen("demo-aggregator-2", None, None, 1)]),
    ("sha256", _sha256("loader-2024"), "Old sample: a file hash never fully expires", ["malware", "demo"],
     [Seen("demo-sandbox-lab", 400, 380)]),
    ("sha256", _sha256("dropper-recent"), "Recent dropper seen by two labs", ["malware", "dropper", "demo"],
     [Seen("demo-sandbox-lab", 3, 1), Seen("demo-national-cert", 2, 2)]),
    ("ipv6", "2001:db8:4f::17", "IPv6 relay seen by one honeypot", ["relay", "demo"],
     [Seen("demo-honeypot-net", 1, 0.1)]),
    ("email", "billing@invoice-notice.example", "Sender address used in an invoice campaign", ["phishing", "demo"],
     [Seen("demo-sector-isac", 10, 4), Seen("demo-community-list", 9, 5)]),
    ("ipv4", "198.51.100.200", "Retracted by its only source", ["demo"],
     [Seen("demo-community-list", 5, 3), Seen("demo-community-list", None, None, 1, verdict="retracted")]),
    ("ja3", hashlib.md5(b"onyx-community-synthetic:ja3", usedforsecurity=False).hexdigest(),
     "TLS client fingerprint of a commodity loader", ["fingerprint", "demo"],
     [Seen("demo-sandbox-lab", 30, 6), Seen("demo-vendor-review", 25, 10)]),
    ("domain", "telemetry-sync.example", "Single low-grade source", ["demo"],
     [Seen("demo-aggregator-1", 2, 1)]),
]
# fmt: on


def seed_synthetic(session: Session, anchor: datetime | None = None) -> int:
    """Insert the synthetic indicators that are not there yet. Returns how many were added."""
    now = anchor or datetime.now(UTC)

    def at(days: float | None) -> datetime | None:
        return None if days is None else now - timedelta(days=days)

    added = 0
    for kind, raw, title, tags, seen in SYNTHETIC:
        value = canonicalize(kind, raw).value
        exists = session.scalar(select(Indicator.id).where(Indicator.kind == kind, Indicator.value == value))
        if exists:
            continue
        ind = Indicator(kind=kind, value=value, title=title, tags=sorted(tags), synthetic=True, anchored_at=now)
        for s in seen:
            ind.observations.append(
                Observation(
                    source=s.source,
                    upstream=s.upstream,
                    verdict=s.verdict,
                    first_seen=at(s.first),
                    last_seen=at(s.last),
                    published=at(s.published),
                    seeded=True,
                )
            )
        session.add(ind)
        added += 1
    session.commit()
    return added


def _shift(value: datetime | None, delta: timedelta) -> datetime | None:
    v = as_utc(value)
    return None if v is None else v + delta


def rebase_synthetic(session: Session, now: datetime | None = None) -> int:
    """Move seeded timestamps forward so the demo keeps its intended ages."""
    now = now or datetime.now(UTC)
    moved = 0
    for ind in session.scalars(select(Indicator).where(Indicator.anchored_at.is_not(None))):
        anchored = as_utc(ind.anchored_at)
        if anchored is None:
            continue
        delta = now - anchored
        if delta <= timedelta(0):
            continue
        for o in ind.observations:
            if not o.seeded:
                continue
            o.first_seen = _shift(o.first_seen, delta)
            o.last_seen = _shift(o.last_seen, delta)
            o.published = _shift(o.published, delta)
        ind.anchored_at = now
        moved += 1
    session.commit()
    return moved


def ensure_admin(session: Session, username: str | None, password: str | None) -> bool:
    """Create the first administrator from the environment. Never with a default password."""
    if not username or not password:
        return False
    if session.scalar(select(User).where(User.username == username)):
        return False
    session.add(User(username=username, password_hash=hash_password(password), role="admin"))
    session.add(AuditEvent(actor="system", action="user.bootstrap", target=username, detail={"role": "admin"}))
    session.commit()
    return True


def mark_schema(session: Session) -> None:
    _set_meta(session, "schema", {"version": SCHEMA_VERSION})
    session.commit()


def is_empty(session: Session) -> bool:
    return (session.scalar(select(func.count()).select_from(Group)) or 0) == 0
