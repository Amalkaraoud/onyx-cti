"""JSON in, JSON out: the single entry point the browser edition calls.

The public web edition runs this exact module inside Pyodide (CPython compiled
to WebAssembly), so a score shown in the browser is computed by the same code
that the API and the test suite exercise. Requests are validated and bounded
because they come from page state that a visitor can edit.
"""

from __future__ import annotations

import json
from typing import Any

from onyx_core.intel import ALGORITHM_VERSION
from onyx_core.intel import convergence as conv
from onyx_core.intel.history import score_timeline
from onyx_core.intel.model import HALF_LIFE_HOURS, MAX_HALF_LIFE_HOURS, MIN_HALF_LIFE_HOURS
from onyx_core.intel.scoring import (
    AnalystDecision,
    Observation,
    naive_corroboration_count,
    score_indicator,
)

MAX_OBSERVATIONS = 200
MAX_PROFILES = 400
MAX_TECHNIQUES = 1000
ALLOWED_TYPES = tuple(HALF_LIFE_HOURS)


class BridgeError(ValueError):
    pass


def _observations(req: dict[str, Any]) -> list[Observation]:
    raw = req.get("observations")
    if not isinstance(raw, list) or not raw:
        raise BridgeError("observations must be a non-empty list")
    if len(raw) > MAX_OBSERVATIONS:
        raise BridgeError(f"at most {MAX_OBSERVATIONS} observations")
    out = []
    for item in raw:
        if not isinstance(item, dict):
            raise BridgeError("each observation must be an object")
        keys = {
            "source",
            "first_seen",
            "last_seen",
            "published",
            "upstream",
            "verdict",
            "reference",
            "grade",
        }
        out.append(Observation.build(**{k: v for k, v in item.items() if k in keys}))
    return out


def _type(req: dict[str, Any]) -> str:
    t = req.get("type")
    if t not in ALLOWED_TYPES:
        raise BridgeError(f"type must be one of {ALLOWED_TYPES}")
    return str(t)


def _score_kwargs(req: dict[str, Any]) -> dict[str, Any]:
    kw: dict[str, Any] = {}
    if req.get("context") is not None:
        kw["context_relevance"] = float(req["context"])
    analyst = req.get("analyst")
    if analyst is not None:
        score = int(analyst)
        if not 0 <= score <= 100:
            raise BridgeError("analyst must be within 0-100")
        kw["analyst"] = AnalystDecision(score=score, note="what-if", author="you")
    half_life = req.get("half_life_hours")
    if half_life is not None:
        try:
            value = float(half_life)
        except (TypeError, ValueError) as exc:
            raise BridgeError("half_life_hours must be a number") from exc
        if not MIN_HALF_LIFE_HOURS <= value <= MAX_HALF_LIFE_HOURS:
            raise BridgeError("half_life_hours must be between 1 and 8760")
        kw["half_life_hours"] = value
    return kw


def _score(req: dict[str, Any]) -> dict[str, Any]:
    obs = _observations(req)
    result = score_indicator(_type(req), obs, now=req.get("now"), **_score_kwargs(req))
    out = result.to_dict()
    out["naive_mentions"] = naive_corroboration_count(obs)
    return out


def _timeline(req: dict[str, Any]) -> dict[str, Any]:
    step = float(req.get("step_hours", 24))
    if not 1 <= step <= 24 * 30:
        raise BridgeError("step_hours must be between 1 and 720")
    points = score_timeline(
        _type(req), _observations(req), end=req.get("end"), step_hours=step, **_score_kwargs(req)
    )
    return {"points": [p.to_dict() for p in points]}


def _profiles(req: dict[str, Any]) -> dict[str, set[str]]:
    raw = req.get("profiles")
    if not isinstance(raw, dict) or not raw or len(raw) > MAX_PROFILES:
        raise BridgeError(f"profiles must be an object with 1 to {MAX_PROFILES} entries")
    out = {}
    for k, v in raw.items():
        if not isinstance(v, list) or len(v) > MAX_TECHNIQUES:
            raise BridgeError("each profile must be a list of technique ids")
        out[str(k)[:40]] = {str(t)[:20] for t in v}
    return out


def _compare(req: dict[str, Any]) -> dict[str, Any]:
    profiles = _profiles(req)
    level = req.get("level", "technique")
    if level not in ("technique", "parent"):
        raise BridgeError("level must be 'technique' or 'parent'")
    profiles = {k: conv.normalise(v, level) for k, v in profiles.items()}
    try:
        sim = conv.compare(str(req.get("a")), str(req.get("b")), profiles)
    except KeyError as exc:
        raise BridgeError("unknown group") from exc
    return {
        "a": sim.a,
        "b": sim.b,
        "jaccard": sim.jaccard,
        "weighted": sim.weighted,
        "shared": sim.shared,
        "distinctive_shared": sim.distinctive_shared,
        "only_a": sim.only_a,
        "only_b": sim.only_b,
        "warnings": sim.warnings,
        "caveat": sim.caveat,
    }


HANDLERS = {"score": _score, "timeline": _timeline, "compare": _compare}


def handle(request_json: str) -> str:
    """Never raises: errors come back as ``{"ok": false, "error": ...}``."""
    try:
        req = json.loads(request_json)
        if not isinstance(req, dict):
            raise BridgeError("request must be a JSON object")
        op = req.get("op")
        if op == "version":
            return json.dumps({"ok": True, "result": {"algorithm_version": ALGORITHM_VERSION}})
        if op not in HANDLERS:
            raise BridgeError(f"unknown op {op!r}")
        return json.dumps({"ok": True, "result": HANDLERS[op](req)})
    except (BridgeError, ValueError, TypeError, KeyError) as exc:
        return json.dumps({"ok": False, "error": str(exc)[:300]})
