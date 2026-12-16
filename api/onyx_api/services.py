"""Glue between stored rows and the scoring engine."""

from __future__ import annotations

from datetime import UTC, datetime
from functools import lru_cache
from typing import Any

from onyx_engine import convergence
from onyx_engine.indicators import defang
from onyx_engine.scoring import AnalystDecision, naive_corroboration_count, score_indicator
from onyx_engine.scoring import Observation as EngineObservation

from .models import Decision, Group, Indicator, Observation


def as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def iso(value: datetime | None) -> str | None:
    v = as_utc(value)
    return v.isoformat().replace("+00:00", "Z") if v else None


def engine_observation(o: Observation) -> EngineObservation:
    return EngineObservation.build(
        source=o.source,
        upstream=o.upstream,
        verdict=o.verdict,
        grade=o.grade,
        first_seen=as_utc(o.first_seen),
        last_seen=as_utc(o.last_seen),
        published=as_utc(o.published),
        reference=o.reference,
    )


def latest_decision(ind: Indicator) -> Decision | None:
    return ind.decisions[-1] if ind.decisions else None


def score(ind: Indicator, now: datetime | None = None) -> dict[str, Any]:
    obs = [engine_observation(o) for o in ind.observations]
    d = latest_decision(ind)
    analyst = AnalystDecision(score=d.score, note=d.note, author=d.author, at=as_utc(d.at)) if d else None
    result = score_indicator(ind.kind, obs, now=now or datetime.now(UTC), analyst=analyst).to_dict()
    result["naive_mentions"] = naive_corroboration_count(obs)
    return result


def observation_dict(o: Observation) -> dict[str, Any]:
    return {
        "id": o.id,
        "source": o.source,
        "upstream": o.upstream,
        "verdict": o.verdict,
        "grade": o.grade,
        "first_seen": iso(o.first_seen),
        "last_seen": iso(o.last_seen),
        "published": iso(o.published),
        "reference": o.reference,
        "created_by": o.created_by,
    }


def indicator_summary(ind: Indicator, now: datetime | None = None) -> dict[str, Any]:
    s = score(ind, now)
    return {
        "id": ind.id,
        "kind": ind.kind,
        "value": ind.value,
        "display": defang(ind.value),
        "title": ind.title,
        "tags": ind.tags,
        "synthetic": ind.synthetic,
        "observations": len(ind.observations),
        "score": round(s["composite"] * 100),
        "state": s["state"],
        "independent_lineages": len(s["independent_lineages"]),
        "copies_ignored": len(s["copies_ignored"]),
        "summary": s["summary"],
    }


def indicator_detail(ind: Indicator, now: datetime | None = None) -> dict[str, Any]:
    out = indicator_summary(ind, now)
    out["explanation"] = score(ind, now)
    out["observations"] = [observation_dict(o) for o in ind.observations]
    out["decisions"] = [
        {"id": d.id, "score": d.score, "note": d.note, "author": d.author, "at": iso(d.at)} for d in ind.decisions
    ]
    out["created_by"] = ind.created_by
    out["created_at"] = iso(ind.created_at)
    return out


def group_dict(g: Group, with_description: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": g.id,
        "name": g.name,
        "aliases": g.aliases,
        "techniques": len(g.techniques),
        "url": g.url,
    }
    if with_description:
        out["description"] = g.description
        out["technique_ids"] = sorted(g.techniques)
    return out


@lru_cache(maxsize=4)
def _profiles(key: tuple[tuple[str, tuple[str, ...]], ...]) -> dict[str, set[str]]:
    return {gid: set(techniques) for gid, techniques in key}


def nearest_groups(target: str, groups: list[Group], top: int = 5) -> list[dict[str, Any]]:
    key = tuple(sorted((g.id, tuple(sorted(g.techniques))) for g in groups if g.techniques))
    profiles = _profiles(key)
    if target not in profiles:
        return []
    names = {g.id: g.name for g in groups}
    return [
        {
            "id": s.b,
            "name": names.get(s.b, s.b),
            "weighted": round(s.weighted, 4),
            "jaccard": round(s.jaccard, 4),
            "shared": len(s.shared),
            "distinctive": list(s.distinctive_shared)[:5],
            "warnings": list(s.warnings),
        }
        for s in convergence.nearest(target, profiles, top=top)
    ]
