"""Stateless what-if scoring: nothing is stored."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException
from onyx_engine.scoring import AnalystDecision, Observation, naive_corroboration_count, score_indicator

from ..schemas import ScoreIn

router = APIRouter(prefix="/api", tags=["public"])


@router.post("/score")
def what_if(body: ScoreIn) -> dict[str, Any]:
    """Score observations you supply, with the full explanation. Nothing is saved."""
    try:
        obs = [Observation.build(**o.model_dump(exclude_none=True)) for o in body.observations]
        analyst = (
            AnalystDecision(score=body.analyst, note="what-if", author="you") if body.analyst is not None else None
        )
        result = score_indicator(
            body.kind, obs, now=datetime.now(UTC), analyst=analyst, half_life_hours=body.half_life_hours
        ).to_dict()
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    result["naive_mentions"] = naive_corroboration_count(obs)
    return result
