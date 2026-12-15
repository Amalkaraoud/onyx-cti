"""CISA KEV catalog JSON -> validated vulnerability records."""

from __future__ import annotations

import re
from typing import Any

from ..validate import CVE_RE, RecordError, prose, text, utc_iso

_CWE = re.compile(r"^CWE-\d{1,5}$|^NVD-CWE-(noinfo|Other)$")


def parse(payload: Any) -> tuple[dict[str, Any], int]:
    if not isinstance(payload, dict) or not isinstance(payload.get("vulnerabilities"), list):
        raise RecordError("not a KEV catalog")
    rejected = 0
    seen: dict[str, dict[str, Any]] = {}
    for item in payload["vulnerabilities"]:
        try:
            if not isinstance(item, dict):
                raise RecordError("entry is not an object")
            cve = text(item.get("cveID"), 20, required=True, field="cveID").upper()
            if not CVE_RE.match(cve):
                raise RecordError(f"invalid CVE id {cve!r}")
            ransomware = text(item.get("knownRansomwareCampaignUse"), 20).lower()
            record = {
                "cve": cve,
                "vendor": text(item.get("vendorProject"), 80),
                "product": text(item.get("product"), 120),
                "name": text(item.get("vulnerabilityName"), 200),
                "date_added": utc_iso(item.get("dateAdded"), field="dateAdded", required=True),
                "due_date": utc_iso(item.get("dueDate"), field="dueDate"),
                "description": prose(item.get("shortDescription"), 500),
                "required_action": prose(item.get("requiredAction"), 300),
                "ransomware_use": ransomware == "known",
                "cwes": sorted({c for c in (item.get("cwes") or []) if isinstance(c, str) and _CWE.match(c)}),
            }
            # Duplicate ids: keep the earliest listing date, never two rows.
            prev = seen.get(cve)
            if prev is None or record["date_added"] < prev["date_added"]:
                seen[cve] = record
        except RecordError:
            rejected += 1
    if not seen:
        raise RecordError("catalog has no valid entries")
    meta = {
        "catalog_version": text(payload.get("catalogVersion"), 30),
        "date_released": utc_iso(payload.get("dateReleased"), field="dateReleased"),
    }
    return {
        "meta": meta,
        "vulnerabilities": sorted(seen.values(), key=lambda r: r["date_added"], reverse=True),
    }, rejected
