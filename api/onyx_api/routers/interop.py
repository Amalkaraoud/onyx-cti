"""Exports for other security tools: STIX 2.1, MISP, Sigma, YARA and a read-only TAXII 2.1 server.

Everything here is read-only and public, like the indicator list it is built from. Exports are
generated on request from the same scores the web client shows, so a file and the screen agree.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..deps import db
from ..interop import rules, stix
from ..models import Indicator
from ..services import as_utc, indicator_summary, iso

router = APIRouter(tags=["interoperability"])

TAXII = "application/taxii+json;version=2.1"
STIX_MEDIA = "application/stix+json;version=2.1"
API_ROOT = "onyx"
COLLECTION_ID = "8b9d1c3e-5f0a-4e7b-9c2d-1a6f3e8b0d47"
_ACCEPTED = ("application/taxii+json", "application/json", "*/*", "application/*")
_STIX_ID = re.compile(r"^indicator--[0-9a-f-]{36}$")

Scope = Literal["actionable", "all"]


def _items(session: Session, scope: Scope = "all") -> list[dict[str, Any]]:
    """API indicators with the timestamps that STIX needs, sorted by date added."""
    stmt = select(Indicator).options(selectinload(Indicator.observations), selectinload(Indicator.decisions))
    now = datetime.now(UTC)
    out = []
    for ind in session.scalars(stmt.order_by(Indicator.created_at, Indicator.id)):
        item = indicator_summary(ind, now)
        if scope == "actionable" and item["state"] not in stix.ACTIONABLE:
            continue
        seen = [as_utc(o.first_seen) for o in ind.observations if o.first_seen]
        changes = [as_utc(o.created_at) for o in ind.observations] + [as_utc(d.at) for d in ind.decisions]
        item["created_at"] = iso(ind.created_at)
        item["modified_at"] = iso(max((c for c in changes if c), default=as_utc(ind.created_at)))
        item["valid_from"] = iso(min((s for s in seen if s), default=as_utc(ind.created_at)))
        out.append(item)
    return out


def _download(body: str, filename: str, media_type: str) -> Response:
    return Response(body, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


def _stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%d")


@router.get("/api/export/indicators.stix.json")
def export_stix(session: Session = Depends(db), scope: Scope = "all") -> Response:
    """STIX 2.1 bundle. ``confidence`` carries the ONYX score; ``x_onyx_*`` fields carry the rest."""
    body = json.dumps(stix.bundle(_items(session, scope)), indent=2)
    return _download(body, f"onyx-indicators-{_stamp()}.stix.json", STIX_MEDIA)


@router.get("/api/export/indicators.misp.json")
def export_misp(session: Session = Depends(db), scope: Scope = "all") -> Response:
    """A MISP event to import from a file. Only actionable indicators are flagged for detection."""
    body = json.dumps(stix.misp_event("indicator export", _items(session, scope)), indent=2)
    return _download(body, f"onyx-indicators-{_stamp()}.misp.json", "application/json")


def _rule_input(session: Session, scope: Scope) -> list[dict[str, Any]]:
    return [{"type": i["kind"], "value": i["value"]} for i in _items(session, scope)]


@router.get("/api/export/rules.sigma.yml")
def export_sigma(session: Session = Depends(db), scope: Scope = "actionable") -> Response:
    """Sigma rules, one YAML document per telemetry category. Default: valid and degrading only."""
    docs = rules.generate_sigma("indicator export", rules.sanitize_indicators(_rule_input(session, scope)))
    body = "---\n".join(d["text"] for d in docs) or "# No indicator in this scope can become a Sigma rule.\n"
    return _download(body, f"onyx-rules-{_stamp()}.sigma.yml", "application/yaml")


@router.get("/api/export/rules.yar")
def export_yara(session: Session = Depends(db), scope: Scope = "actionable") -> Response:
    """One YARA rule. Default: valid and degrading only."""
    text = rules.generate_yara("indicator export", rules.sanitize_indicators(_rule_input(session, scope)))
    return _download(
        text or "// No indicator in this scope can become a YARA rule.\n", f"onyx-rules-{_stamp()}.yar", "text/plain"
    )


# ── TAXII 2.1 (read-only) ───────────────────────────────────────────────────


def _taxii(
    request: Request, body: dict[str, Any], status: int = 200, headers: dict[str, str] | None = None
) -> Response:
    accept = request.headers.get("accept", "*/*").lower()
    if not any(a in accept for a in _ACCEPTED):
        return _taxii_error(406, "Not acceptable", f"This server answers with {TAXII}.")
    return JSONResponse(body, status_code=status, media_type=TAXII, headers=headers)


def _taxii_error(status: int, title: str, description: str) -> Response:
    return JSONResponse(
        {"title": title, "description": description, "http_status": str(status)}, status_code=status, media_type=TAXII
    )


def _root_url(request: Request) -> str:
    return str(request.url_for("taxii_api_root"))


COLLECTION: dict[str, Any] = {
    "id": COLLECTION_ID,
    "title": "ONYX scored indicators",
    "description": "Every indicator ONYX holds, as STIX 2.1 Indicator objects. confidence is the ONYX score; "
    "x_onyx_state says whether it still describes current activity.",
    "can_read": True,
    "can_write": False,
    "media_types": [STIX_MEDIA],
}


@router.get("/taxii2/", name="taxii_discovery")
def taxii_discovery(request: Request) -> Response:
    return _taxii(
        request,
        {
            "title": "ONYX CTI TAXII 2.1 server",
            "description": "Read-only. One API root with one collection of scored indicators.",
            "default": _root_url(request),
            "api_roots": [_root_url(request)],
        },
    )


@router.get(f"/taxii2/{API_ROOT}/", name="taxii_api_root")
def taxii_api_root(request: Request) -> Response:
    return _taxii(
        request, {"title": "ONYX CTI", "versions": [TAXII], "max_content_length": 0, "description": "Read-only."}
    )


@router.get(f"/taxii2/{API_ROOT}/collections/")
def taxii_collections(request: Request) -> Response:
    return _taxii(request, {"collections": [COLLECTION]})


def _collection_or_404(collection_id: str) -> None:
    if collection_id != COLLECTION_ID:
        raise HTTPException(404, "collection not found")


@router.get(f"/taxii2/{API_ROOT}/collections/{{collection_id}}/")
def taxii_collection(request: Request, collection_id: str) -> Response:
    _collection_or_404(collection_id)
    return _taxii(request, COLLECTION)


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return as_utc(datetime.fromisoformat(value.replace("Z", "+00:00")))
    except ValueError:
        raise HTTPException(400, "added_after must be an RFC 3339 timestamp") from None


def _filtered(
    session: Session, added_after: str | None, match_id: str | None, match_type: str | None
) -> list[tuple[str, dict[str, Any]]]:
    after = _parse_time(added_after)
    types = {t.strip() for t in match_type.split(",")} if match_type else None
    ids = {i.strip() for i in match_id.split(",")} if match_id else None
    if types is not None and "indicator" not in types:
        return []
    out = []
    for item in _items(session):
        obj = stix.indicator_object(item)
        if obj is None:
            continue
        added = stix.stix_time(item["created_at"]) or obj["created"]
        added_at = _parse_time(item["created_at"])
        if after and added_at and added_at <= after:
            continue
        if ids is not None and obj["id"] not in ids:
            continue
        out.append((added, obj))
    return out


def _page(rows: list[Any], limit: int, next_token: str | None) -> tuple[list[Any], bool, str | None]:
    try:
        start = int(next_token) if next_token else 0
    except ValueError:
        raise HTTPException(400, "next is not a value this server issued") from None
    start = max(0, start)
    chunk = rows[start : start + limit]
    more = start + limit < len(rows)
    return chunk, more, str(start + limit) if more else None


def _added_headers(rows: list[tuple[str, dict[str, Any]]]) -> dict[str, str]:
    if not rows:
        return {}
    return {"X-TAXII-Date-Added-First": rows[0][0], "X-TAXII-Date-Added-Last": rows[-1][0]}


@router.get(f"/taxii2/{API_ROOT}/collections/{{collection_id}}/objects/")
def taxii_objects(
    request: Request,
    collection_id: str,
    session: Session = Depends(db),
    added_after: str | None = Query(default=None, max_length=40),
    limit: int = Query(default=100, ge=1, le=500),
    next_token: str | None = Query(default=None, alias="next", max_length=12),
    match_id: str | None = Query(default=None, alias="match[id]", max_length=2000),
    match_type: str | None = Query(default=None, alias="match[type]", max_length=200),
) -> Response:
    _collection_or_404(collection_id)
    rows, more, nxt = _page(_filtered(session, added_after, match_id, match_type), limit, next_token)
    body: dict[str, Any] = {"more": more, "objects": [o for _, o in rows]}
    if nxt:
        body["next"] = nxt
    return _taxii(request, body, headers=_added_headers(rows))


@router.get(f"/taxii2/{API_ROOT}/collections/{{collection_id}}/objects/{{object_id}}/")
def taxii_object(request: Request, collection_id: str, object_id: str, session: Session = Depends(db)) -> Response:
    _collection_or_404(collection_id)
    if not _STIX_ID.match(object_id):
        raise HTTPException(404, "object not found")
    rows = _filtered(session, None, object_id, None)
    if not rows:
        raise HTTPException(404, "object not found")
    return _taxii(request, {"more": False, "objects": [o for _, o in rows]}, headers=_added_headers(rows))


@router.get(f"/taxii2/{API_ROOT}/collections/{{collection_id}}/manifest/")
def taxii_manifest(
    request: Request,
    collection_id: str,
    session: Session = Depends(db),
    added_after: str | None = Query(default=None, max_length=40),
    limit: int = Query(default=100, ge=1, le=500),
    next_token: str | None = Query(default=None, alias="next", max_length=12),
) -> Response:
    _collection_or_404(collection_id)
    rows, more, nxt = _page(_filtered(session, added_after, None, None), limit, next_token)
    body: dict[str, Any] = {
        "more": more,
        "objects": [
            {"id": o["id"], "date_added": added, "version": o["modified"], "media_type": STIX_MEDIA}
            for added, o in rows
        ],
    }
    if nxt:
        body["next"] = nxt
    return _taxii(request, body, headers=_added_headers(rows))
