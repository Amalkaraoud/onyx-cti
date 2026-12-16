"""Writes: analysts record indicators, observations and decisions. Everything is audited."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from onyx_engine.indicators import IndicatorError, canonicalize
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import Principal, admin, analyst, audit, db, writable
from ..models import AuditEvent, Decision, Indicator, Observation
from ..schemas import DecisionIn, IndicatorIn, ObservationIn
from ..services import indicator_detail, iso

router = APIRouter(prefix="/api", tags=["analyst"])
MAX_OBSERVATIONS_PER_INDICATOR = 200


def _observation(o: ObservationIn, author: str) -> Observation:
    return Observation(
        source=o.source,
        upstream=o.upstream,
        verdict=o.verdict,
        grade=o.grade,
        first_seen=o.first_seen,
        last_seen=o.last_seen,
        published=o.published,
        reference=o.reference,
        created_by=author,
    )


@router.post("/indicators", status_code=201, dependencies=[Depends(writable)])
def create_indicator(
    body: IndicatorIn, request: Request, user: Principal = Depends(analyst), session: Session = Depends(db)
) -> dict[str, Any]:
    try:
        canonical = canonicalize(body.kind, body.value)
    except IndicatorError as exc:
        raise HTTPException(422, f"value: {exc}") from exc
    if session.scalar(select(Indicator.id).where(Indicator.kind == canonical.type, Indicator.value == canonical.value)):
        raise HTTPException(409, "this indicator already exists; add an observation to it instead")
    ind = Indicator(
        kind=canonical.type,
        value=canonical.value,
        title=body.title,
        tags=body.tags,
        synthetic=False,
        created_by=user.username,
    )
    ind.observations.extend(_observation(o, user.username) for o in body.observations)
    session.add(ind)
    session.flush()
    audit(
        session,
        request,
        user.username,
        "indicator.create",
        f"{ind.kind}:{ind.value}",
        id=ind.id,
        observations=len(body.observations),
    )
    session.commit()
    return indicator_detail(ind)


@router.post("/indicators/{indicator_id}/observations", status_code=201, dependencies=[Depends(writable)])
def add_observation(
    indicator_id: int,
    body: ObservationIn,
    request: Request,
    user: Principal = Depends(analyst),
    session: Session = Depends(db),
) -> dict[str, Any]:
    ind = session.get(Indicator, indicator_id)
    if ind is None:
        raise HTTPException(404, "indicator not found")
    if len(ind.observations) >= MAX_OBSERVATIONS_PER_INDICATOR:
        raise HTTPException(409, "this indicator has reached its observation limit")
    ind.observations.append(_observation(body, user.username))
    audit(
        session,
        request,
        user.username,
        "observation.add",
        f"{ind.kind}:{ind.value}",
        id=ind.id,
        source=body.source,
        verdict=body.verdict,
    )
    session.commit()
    return indicator_detail(ind)


@router.post("/indicators/{indicator_id}/decisions", status_code=201, dependencies=[Depends(writable)])
def add_decision(
    indicator_id: int,
    body: DecisionIn,
    request: Request,
    user: Principal = Depends(analyst),
    session: Session = Depends(db),
) -> dict[str, Any]:
    ind = session.get(Indicator, indicator_id)
    if ind is None:
        raise HTTPException(404, "indicator not found")
    ind.decisions.append(Decision(score=body.score, note=body.note, author=user.username))
    audit(session, request, user.username, "decision.add", f"{ind.kind}:{ind.value}", id=ind.id, score=body.score)
    session.commit()
    return indicator_detail(ind)


@router.get("/audit", tags=["admin"])
def audit_log(
    _: Principal = Depends(admin),
    session: Session = Depends(db),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    rows = session.scalars(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(limit).offset(offset))
    return {
        "items": [
            {
                "id": e.id,
                "at": iso(e.at),
                "actor": e.actor,
                "action": e.action,
                "target": e.target,
                "detail": e.detail,
                "client": e.client,
            }
            for e in rows
        ]
    }
