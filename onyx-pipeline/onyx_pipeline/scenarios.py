"""Synthetic, clearly labelled scenarios for the Signal Lab.

They use IP addresses from the documentation ranges (RFC 5737), so no real
host is ever named, and fictional source names starting with ``demo-``, so no
real organisation is quoted as having said anything. Each scenario is computed
with the same scoring engine that scores real data; only the inputs are invented.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from onyx_core.intel.history import score_timeline
from onyx_core.intel.scoring import (
    Observation,
    naive_corroboration_count,
    score_indicator,
)


def _t(base: datetime, days: float) -> str:
    return (base + timedelta(days=days)).isoformat().replace("+00:00", "Z")


def same_start_divergent(base: datetime) -> dict[str, Any]:
    # Each sighting is its own statement, made public when it happened, so a
    # replay never sees a sighting before it occurred.
    def seen(source: str, day: float) -> dict[str, Any]:
        return {"source": source, "first_seen": _t(base, day), "last_seen": _t(base, day)}

    a = [
        seen("demo-sandbox-lab", 0),
        seen("demo-honeypot-net", 2),
        seen("demo-sector-isac", 5),
        seen("demo-community-list", 9),
        seen("demo-honeypot-net", 14),
        seen("demo-sandbox-lab", 20),
        seen("demo-sector-isac", 25),
        seen("demo-sandbox-lab", 28),
    ]
    b = [
        seen("demo-sandbox-lab", 0),
        {
            "source": "demo-vendor-review",
            "verdict": "false_positive",
            "published": _t(base, 12),
            "reference": "Synthetic vendor note: shared hosting address, reported in error.",
        },
    ]
    return {
        "id": "same-start-divergent",
        "step_hours": 12,
        "title": "Same starting score, opposite futures",
        "question": (
            "Two addresses enter the platform on the same day with the same score. Why do they end so far apart?"
        ),
        "indicators": [
            {
                "label": "203.0.113.10",
                "type": "ipv4",
                "observations": a,
                "story": "Three more independent sources confirm it and keep seeing it active.",
            },
            {
                "label": "203.0.113.20",
                "type": "ipv4",
                "observations": b,
                "story": "Nobody sees it again, then a vendor reports it as a false positive.",
            },
        ],
    }


def copies_vs_independent(base: datetime) -> dict[str, Any]:
    original = {
        "source": "demo-community-list",
        "first_seen": _t(base, 0),
        "last_seen": _t(base, 0),
        "published": _t(base, 0),
    }
    # Aggregators republish the original report later; their copy carries the
    # original sighting time, not a new one.
    copies = [
        {
            "source": name,
            "upstream": "demo-community-list",
            "last_seen": _t(base, 0),
            "published": _t(base, 0.5 + i / 2),
        }
        for i, name in enumerate(("demo-aggregator-1", "demo-aggregator-2", "demo-aggregator-3", "demo-aggregator-4"))
    ]
    independent = [
        {"source": "demo-community-list", "first_seen": _t(base, 0), "last_seen": _t(base, 0)},
        {"source": "demo-honeypot-net", "first_seen": _t(base, 0.5), "last_seen": _t(base, 0.5)},
        {"source": "demo-sector-isac", "first_seen": _t(base, 1), "last_seen": _t(base, 1)},
    ]
    return {
        "id": "copies-vs-independent",
        "step_hours": 3,
        "title": "Five mentions are not five confirmations",
        "question": "One address appears in five feeds, another in three. Which one is better corroborated?",
        "indicators": [
            {
                "label": "198.51.100.7",
                "type": "ipv4",
                "observations": [original, *copies],
                "story": "One original report, republished by four aggregators.",
            },
            {
                "label": "198.51.100.8",
                "type": "ipv4",
                "observations": independent,
                "story": "Three sources that each observed it on their own.",
            },
        ],
    }


def build(now: datetime, days: int = 30) -> list[dict[str, Any]]:
    base = (now - timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)
    out = []
    for sc in (same_start_divergent(base), copies_vs_independent(base + timedelta(days=days - 4))):
        for ind in sc["indicators"]:
            final = score_indicator(ind["type"], ind["observations"], now=now)
            ind["final"] = final.to_dict()
            ind["naive_mentions"] = naive_corroboration_count(final_obs(ind["observations"]))
            ind["timeline"] = [
                p.to_dict()
                for p in score_timeline(ind["type"], ind["observations"], end=now, step_hours=sc["step_hours"])
            ]
        sc["synthetic"] = True
        sc["evaluated_at"] = now.isoformat().replace("+00:00", "Z")
        out.append(sc)
    return out


def final_obs(observations: list[dict[str, Any]]) -> list[Observation]:
    return [Observation.build(**o) for o in observations]
