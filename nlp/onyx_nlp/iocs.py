"""Rule-based extraction of indicators from report text. Standard library only.

This is deliberately *not* machine learning: an address or a hash has a fixed
shape, so a pattern plus a validity check is easier to test and to explain.
Only kinds that have a test are extracted.
"""

from __future__ import annotations

import ipaddress
import re

# "Defanged" spellings analysts use so that nobody clicks an indicator by accident.
_REFANG = (
    (re.compile(r"\[\.\]|\(\.\)|\[dot\]", re.IGNORECASE), "."),
    (re.compile(r"\[:\]"), ":"),
    (re.compile(r"\[://\]"), "://"),
    (re.compile(r"\bhxxp", re.IGNORECASE), "http"),
    (re.compile(r"\[at\]|\[@\]", re.IGNORECASE), "@"),
)

_PATTERNS = (
    ("url", re.compile(r"\bhttps?://[^\s\"'<>)\]]+", re.IGNORECASE)),
    ("sha256", re.compile(r"\b[a-f0-9]{64}\b", re.IGNORECASE)),
    ("sha1", re.compile(r"\b[a-f0-9]{40}\b", re.IGNORECASE)),
    ("md5", re.compile(r"\b[a-f0-9]{32}\b", re.IGNORECASE)),
    ("cve", re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.IGNORECASE)),
    ("attack_id", re.compile(r"\bT1\d{3}(?:\.\d{3})?\b")),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    ("ipv4", re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d]|\.\d)")),
    (
        "domain",
        re.compile(
            r"\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:com|net|org|info|biz|io|ru|cn|xyz|top|tn|fr|onion|example|test)\b",
            re.IGNORECASE,
        ),
    ),
)


def refang(text: str) -> str:
    for pattern, replacement in _REFANG:
        text = pattern.sub(replacement, text)
    return text


def extract(text: str) -> list[dict[str, str]]:
    """Return unique indicators in order of first appearance."""
    clean = refang(text)
    taken: list[tuple[int, int]] = []
    found: list[tuple[int, str, str]] = []
    for kind, pattern in _PATTERNS:  # order matters: a URL wins over the domain inside it
        for match in pattern.finditer(clean):
            start, end = match.span()
            if any(start < e and s < end for s, e in taken):
                continue
            value = match.group().rstrip(".,;:")
            if kind == "ipv4":
                try:
                    ipaddress.ip_address(value)
                except ValueError:
                    continue
            if kind in {"sha256", "sha1", "md5", "domain", "email"}:
                value = value.lower()
            if kind == "cve":
                value = value.upper()
            taken.append((start, end))
            found.append((start, kind, value))
    seen: set[tuple[str, str]] = set()
    out = []
    for _, kind, value in sorted(found):
        if (kind, value) not in seen:
            seen.add((kind, value))
            out.append({"kind": kind, "value": value})
    return out
