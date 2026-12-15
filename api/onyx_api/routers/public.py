"""Read-only endpoints open to everyone."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from onyx_engine import ALGORITHM_VERSION
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session, selectinload

from .. import __version__
from ..deps import db
from ..models import Group, Indicator, Meta, Vulnerability
from ..services import group_dict, indicator_detail, indicator_summary, iso, nearest_groups

router = APIRouter(prefix="/api", tags=["public"])


@router.get("/health")
def health(request: Request, session: Session = Depends(db)) -> dict[str, Any]:
    """Liveness and database check. Used by the hosting platform and the web client."""
    try:
        session.execute(text("SELECT 1"))
        database = "ok"
    except Exception:  # noqa: BLE001
        database = "unavailable"
    return {
        "status": "ok" if database == "ok" else "degraded",
        "database": database,
        "version": __version__,
        "algorithm_version": ALGORITHM_VERSION,
        "read_only": request.app.state.settings.read_only,
        "time": iso(datetime.now(UTC)),
    }


@router.get("/meta")
def meta(session: Session = Depends(db)) -> dict[str, Any]:
    """Where the data comes from, under which terms, and when it was retrieved."""
    dataset = session.get(Meta, "dataset")
    counts = {
        "indicators": session.scalar(select(func.count()).select_from(Indicator)) or 0,
        "synthetic_indicators": session.scalar(
            select(func.count()).select_from(Indicator).where(Indicator.synthetic.is_(True))
        )
        or 0,
        "vulnerabilities": session.scalar(select(func.count()).select_from(Vulnerability)) or 0,
        "groups": session.scalar(select(func.count()).select_from(Group)) or 0,
    }
    return {
        "dataset": dataset.value if dataset else None,
        "counts": counts,
        "synthetic_notice": "Indicators marked synthetic use documentation-only addresses and fictional "
        "sources. They describe no real infrastructure.",
        "score_notice": "Scores are heuristic confidence estimates, not probabilities.",
    }


@router.get("/indicators")
def list_indicators(
    session: Session = Depends(db),
    kind: str | None = Query(default=None, max_length=16),
    q: str | None = Query(default=None, max_length=100),
    state: str | None = Query(default=None, max_length=16),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100_000),
) -> dict[str, Any]:
    stmt = select(Indicator).options(selectinload(Indicator.observations), selectinload(Indicator.decisions))
    if kind:
        stmt = stmt.where(Indicator.kind == kind)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(Indicator.value).like(like), func.lower(Indicator.title).like(like)))
    rows = list(session.scalars(stmt.order_by(Indicator.id)))
    now = datetime.now(UTC)
    items = [indicator_summary(i, now) for i in rows]
    if state:
        items = [i for i in items if i["state"] == state]
    items.sort(key=lambda i: (-i["score"], i["id"]))
    return {"total": len(items), "items": items[offset : offset + limit], "evaluated_at": iso(now)}


@router.get("/indicators/{indicator_id}")
def get_indicator(indicator_id: int, session: Session = Depends(db)) -> dict[str, Any]:
    ind = session.get(Indicator, indicator_id)
    if ind is None:
        raise HTTPException(404, "indicator not found")
    return indicator_detail(ind)


@router.get("/vulnerabilities")
def list_vulnerabilities(
    session: Session = Depends(db),
    q: str | None = Query(default=None, max_length=100),
    ransomware: bool | None = None,
    sort: Literal["date_added", "epss", "due_date"] = "date_added",
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=100_000),
) -> dict[str, Any]:
    stmt = select(Vulnerability)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Vulnerability.cve).like(like),
                func.lower(Vulnerability.vendor).like(like),
                func.lower(Vulnerability.product).like(like),
                func.lower(Vulnerability.name).like(like),
            )
        )
    if ransomware is not None:
        stmt = stmt.where(Vulnerability.ransomware_use.is_(ransomware))
    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    column = {"date_added": Vulnerability.date_added, "epss": Vulnerability.epss, "due_date": Vulnerability.due_date}[
        sort
    ]
    stmt = stmt.order_by(column.desc().nulls_last(), Vulnerability.cve).limit(limit).offset(offset)
    items = [
        {
            "cve": v.cve,
            "vendor": v.vendor,
            "product": v.product,
            "name": v.name,
            "date_added": iso(v.date_added),
            "due_date": iso(v.due_date),
            "ransomware_use": v.ransomware_use,
            "cwes": v.cwes,
            "epss": v.epss,
            "epss_percentile": v.epss_percentile,
        }
        for v in session.scalars(stmt)
    ]
    return {"total": total, "items": items}


@router.get("/vulnerabilities/{cve}")
def get_vulnerability(cve: str, session: Session = Depends(db)) -> dict[str, Any]:
    v = session.get(Vulnerability, cve.upper()[:32])
    if v is None:
        raise HTTPException(404, "vulnerability not in the catalogue snapshot")
    return {
        "cve": v.cve,
        "vendor": v.vendor,
        "product": v.product,
        "name": v.name,
        "description": v.description,
        "date_added": iso(v.date_added),
        "due_date": iso(v.due_date),
        "ransomware_use": v.ransomware_use,
        "cwes": v.cwes,
        "epss": v.epss,
        "epss_percentile": v.epss_percentile,
    }


@router.get("/groups")
def list_groups(
    session: Session = Depends(db),
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=100_000),
) -> dict[str, Any]:
    stmt = select(Group)
    if q:
        stmt = stmt.where(or_(func.lower(Group.name).like(f"%{q.lower()}%"), func.lower(Group.id) == q.lower()))
    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = session.scalars(stmt.order_by(Group.name).limit(limit).offset(offset))
    return {"total": total, "items": [group_dict(g) for g in rows]}


@router.get("/groups/{group_id}")
def get_group(group_id: str, session: Session = Depends(db)) -> dict[str, Any]:
    g = session.get(Group, group_id.upper()[:16])
    if g is None:
        raise HTTPException(404, "group not found")
    out = group_dict(g, with_description=True)
    out["nearest"] = nearest_groups(g.id, list(session.scalars(select(Group))))
    out["caveat"] = (
        "Behavioral similarity is not attribution. Shared techniques can come from shared tooling, "
        "imitation of public tradecraft or uneven documentation."
    )
    return out
