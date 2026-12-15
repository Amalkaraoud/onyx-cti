"""FIRST EPSS API -> exploitation probability per CVE (batched, rate limited)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any
from urllib.parse import quote

from ..fetch import Fetcher, FetchResult
from ..provenance import EPSS
from ..validate import CVE_RE, RecordError, unit_float, utc_iso

MAX_PARAM = 1900  # the API documents a 2000-character limit on the cve parameter


def batches(cves: Iterable[str]) -> list[list[str]]:
    out: list[list[str]] = []
    cur: list[str] = []
    size = 0
    for cve in sorted(set(cves)):
        if not CVE_RE.match(cve):
            continue
        add = len(cve) + (1 if cur else 0)
        if cur and size + add > MAX_PARAM:
            out.append(cur)
            cur, size, add = [], 0, len(cve)
        cur.append(cve)
        size += add
    if cur:
        out.append(cur)
    return out


def parse_page(payload: Any) -> tuple[dict[str, dict[str, Any]], int]:
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise RecordError("not an EPSS response")
    rejected = 0
    out: dict[str, dict[str, Any]] = {}
    for row in payload["data"]:
        try:
            if not isinstance(row, dict):
                raise RecordError("row is not an object")
            cve = str(row.get("cve", "")).upper()
            if not CVE_RE.match(cve):
                raise RecordError("invalid CVE id")
            out[cve] = {
                "epss": unit_float(row.get("epss"), field="epss"),
                "percentile": unit_float(row.get("percentile"), field="percentile"),
                "date": utc_iso(row.get("date"), field="date"),
            }
        except RecordError:
            rejected += 1
    return out, rejected


def collect(
    fetcher: Fetcher, cves: Iterable[str]
) -> tuple[dict[str, dict[str, Any]], int, list[str], list[FetchResult]]:
    """Return (scores, rejected, digests, results). Raises FetchError if any batch fails."""
    scores: dict[str, dict[str, Any]] = {}
    rejected = 0
    digests: list[str] = []
    results: list[FetchResult] = []
    for batch in batches(cves):
        url = f"{EPSS.url}?cve={quote(','.join(batch), safe=',-')}&limit={len(batch)}"
        res = fetcher.get(url)
        page, bad = parse_page(res.json())
        scores.update(page)
        rejected += bad
        digests.append(res.sha256)
        results.append(res)
    return scores, rejected, digests, results
