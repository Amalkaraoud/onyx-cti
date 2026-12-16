"""Optional IP geolocation from a GeoLite2 database that the operator downloaded.

ONYX ships no database. Without ``ONYX_GEOIP_DB`` the route answers 503.
Geolocation is context for an analyst: it says where an address is registered
or routed, not who used it, and it does not change any confidence score.
"""

from __future__ import annotations

import ipaddress
import os
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/geo", tags=["geo"])

ATTRIBUTION = "This product includes GeoLite2 data created by MaxMind, available from https://www.maxmind.com"


@lru_cache(maxsize=1)
def _open(path: str) -> Any:
    import geoip2.database

    return geoip2.database.Reader(path)


def get_reader() -> Any:
    path = os.environ.get("ONYX_GEOIP_DB", "").strip()
    if not path:
        raise HTTPException(503, "geolocation is not enabled on this server: see docs/geolocation.md")
    try:
        return _open(path)
    except Exception as exc:  # missing package or unreadable file: the path is not echoed
        raise HTTPException(503, "the geolocation database could not be opened") from exc


@router.get("/{address}")
def locate(address: str) -> dict[str, Any]:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError as exc:
        raise HTTPException(422, "not an IP address") from exc
    if not ip.is_global:
        raise HTTPException(422, "only public addresses can be located")
    reader = get_reader()
    try:
        record = reader.city(str(ip))
    except Exception as exc:
        if type(exc).__name__ == "AddressNotFoundError":
            raise HTTPException(404, "the address is not in the database") from exc
        raise HTTPException(503, "the geolocation lookup failed") from exc
    return {
        "ip": str(ip),
        "country": record.country.iso_code,
        "city": record.city.name,
        "latitude": record.location.latitude,
        "longitude": record.location.longitude,
        "accuracy_radius_km": record.location.accuracy_radius,
        "attribution": ATTRIBUTION,
    }
