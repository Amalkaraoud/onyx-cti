"""Small, strict validators for untrusted feed content."""

from __future__ import annotations

import re
import unicodedata
from datetime import UTC, date, datetime
from typing import Any

_CONTROL = re.compile(r"[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2066-\u2069]")
_CITATION = re.compile(r"\(Citation:[^)]*\)")
_MD_LINK = re.compile(r"\[([^\]]{1,200})\]\((https?://[^)\s]{1,500})\)")
CVE_RE = re.compile(r"^CVE-\d{4}-\d{4,7}$")
ATTACK_TECHNIQUE_RE = re.compile(r"^T\d{4}(\.\d{3})?$")
ATTACK_GROUP_RE = re.compile(r"^G\d{4}$")


class RecordError(ValueError):
    """One record failed validation; it is counted and skipped, never guessed."""


def text(value: Any, max_len: int = 500, *, required: bool = False, field: str = "value") -> str:
    if value is None:
        if required:
            raise RecordError(f"{field} is missing")
        return ""
    if not isinstance(value, str):
        raise RecordError(f"{field} must be a string")
    cleaned = unicodedata.normalize("NFC", _CONTROL.sub("", value)).strip()
    if required and not cleaned:
        raise RecordError(f"{field} is empty")
    if len(cleaned) > max_len:
        cleaned = cleaned[: max_len - 1].rstrip() + "…"
    return cleaned


def prose(value: Any, max_len: int = 600) -> str:
    """Description text: drop ATT&CK citation markers and markdown links, keep the words."""
    raw = text(value, 20_000)
    raw = _CITATION.sub("", raw)
    raw = _MD_LINK.sub(r"\1", raw)
    raw = re.sub(r"<[^>]{0,200}>", "", raw)  # no markup reaches the page
    raw = re.sub(r"\s+", " ", raw).strip()
    if len(raw) > max_len:
        cut = raw[:max_len].rsplit(" ", 1)[0]
        raw = cut.rstrip(",;:") + "…"
    return raw


def utc_iso(value: Any, *, field: str = "date", required: bool = False) -> str | None:
    """Accept ISO dates, ISO datetimes and 'YYYY-MM-DD HH:MM:SS' (UTC). Return ISO-8601 Z."""
    if value in (None, ""):
        if required:
            raise RecordError(f"{field} is missing")
        return None
    if not isinstance(value, str) or len(value) > 40:
        raise RecordError(f"{field} must be a date string")
    s = value.strip().replace(" UTC", "")
    try:
        if len(s) == 10:
            d = date.fromisoformat(s)
            dt = datetime(d.year, d.month, d.day, tzinfo=UTC)
        else:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00").replace(" ", "T", 1))
            dt = dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
    except ValueError as exc:
        raise RecordError(f"{field} is not a valid date: {value!r}") from exc
    if not (1990 <= dt.year <= 2100):
        raise RecordError(f"{field} is out of range: {value!r}")
    return dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def unit_float(value: Any, *, field: str) -> float:
    try:
        f = float(value)
    except (TypeError, ValueError) as exc:
        raise RecordError(f"{field} is not a number") from exc
    if not (0.0 <= f <= 1.0):
        raise RecordError(f"{field} must be within [0, 1]")
    return round(f, 5)
