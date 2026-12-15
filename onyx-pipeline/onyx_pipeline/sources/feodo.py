"""abuse.ch Feodo Tracker IP blocklist (JSON) -> indicator observations."""

from __future__ import annotations

from typing import Any

from onyx_core.intel.indicators import IndicatorError, canonicalize

from ..validate import RecordError, text, utc_iso

MAX_ROWS = 50_000


def parse(payload: Any) -> tuple[list[dict[str, Any]], int]:
    """One record per IP; several ports for the same IP are merged, never duplicated."""
    if not isinstance(payload, list):
        raise RecordError("Feodo blocklist must be a JSON array")
    if len(payload) > MAX_ROWS:
        raise RecordError("blocklist is unreasonably large")
    rejected = 0
    merged: dict[str, dict[str, Any]] = {}
    for row in payload:
        try:
            if not isinstance(row, dict):
                raise RecordError("row is not an object")
            raw_ip = text(row.get("ip_address"), 64, required=True, field="ip_address")
            try:
                ind = canonicalize("ipv6" if ":" in raw_ip else "ipv4", raw_ip)
            except IndicatorError as exc:
                raise RecordError(str(exc)) from exc
            port = row.get("port")
            port = port if isinstance(port, int) and 0 < port < 65536 else None
            status = text(row.get("status"), 20).lower()
            first_seen = utc_iso(row.get("first_seen"), field="first_seen", required=True)
            last_online = utc_iso(row.get("last_online"), field="last_online")
            rec = merged.setdefault(
                ind.value,
                {
                    "type": ind.type,
                    "value": ind.value,
                    "ports": [],
                    "malware": [],
                    "status": "offline",
                    "country": None,
                    "as_number": None,
                    "as_name": None,
                    "first_seen": first_seen,
                    "last_online": last_online,
                },
            )
            if port and port not in rec["ports"]:
                rec["ports"].append(port)
            mal = text(row.get("malware"), 60)
            if mal and mal not in rec["malware"]:
                rec["malware"].append(mal)
            if status == "online":
                rec["status"] = "online"
            country = text(row.get("country"), 2).upper()
            rec["country"] = rec["country"] or (country if len(country) == 2 and country.isalpha() else None)
            asn = row.get("as_number")
            rec["as_number"] = rec["as_number"] or (asn if isinstance(asn, int) and asn > 0 else None)
            rec["as_name"] = rec["as_name"] or (text(row.get("as_name"), 120) or None)
            rec["first_seen"] = min(rec["first_seen"], first_seen)
            if last_online and (rec["last_online"] is None or last_online > rec["last_online"]):
                rec["last_online"] = last_online
        except RecordError:
            rejected += 1
    for rec in merged.values():
        rec["ports"].sort()
        rec["malware"].sort()
    return sorted(merged.values(), key=lambda r: r["value"]), rejected
