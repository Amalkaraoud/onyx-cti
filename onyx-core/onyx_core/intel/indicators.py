"""Indicator detection, refanging and canonicalization (standard library only).

External feeds write the same indicator in many ways: ``hxxp://Evil[.]com/``,
``EVIL.COM.``, ``192.168.001.010``, an upper-case hash. Deduplication and
corroboration only work once every value has one canonical form, so every
observation goes through :func:`canonicalize` before it is scored.

Nothing here resolves, fetches or contacts an indicator: canonicalization is a
pure string transformation.
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit

SUPPORTED_TYPES = (
    "ipv4",
    "ipv6",
    "domain",
    "url",
    "sha256",
    "sha1",
    "md5",
    "email",
    "ja3",
    "cve",
)

_HEX = re.compile(r"^[0-9a-f]+$")
_CVE = re.compile(r"^CVE-\d{4}-\d{4,}$")
# RFC 1035 labels, IDNA allowed after punycode conversion.
_LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")
_EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}$")

_REFANG = (
    ("hxxps://", "https://"),
    ("hxxp://", "http://"),
    ("hXXps://", "https://"),
    ("hXXp://", "http://"),
    ("[.]", "."),
    ("(.)", "."),
    ("{.}", "."),
    ("[dot]", "."),
    ("(dot)", "."),
    ("[:]", ":"),
    ("[@]", "@"),
    ("[at]", "@"),
    ("(at)", "@"),
)


class IndicatorError(ValueError):
    """Raised when a value cannot be canonicalized as the requested type."""


@dataclass(frozen=True)
class Indicator:
    type: str
    value: str

    @property
    def key(self) -> str:
        """Stable identity used for deduplication: ``type:value``."""
        return f"{self.type}:{self.value}"


def refang(raw: str) -> str:
    """Undo common defanging conventions. Purely textual."""
    out = raw.strip()
    for a, b in _REFANG:
        out = out.replace(a, b)
    return out


def defang(value: str) -> str:
    """Make an indicator non-clickable for display (``http`` → ``hxxp``, ``.`` → ``[.]``)."""
    out = value.replace("http://", "hxxp://").replace("https://", "hxxps://")
    # Only the host part is defanged for URLs; it is enough to break auto-linking.
    return out.replace(".", "[.]")


def _domain(raw: str) -> str:
    host = raw.strip().rstrip(".").lower()
    if not host or len(host) > 253:
        raise IndicatorError("domain length out of range")
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise IndicatorError(f"invalid internationalized domain: {exc}") from exc
    labels = host.split(".")
    if len(labels) < 2 or not all(_LABEL.match(lab) for lab in labels):
        raise IndicatorError("not a valid domain name")
    if labels[-1].isdigit():
        raise IndicatorError("top-level label cannot be numeric")
    return host


def _ip(raw: str, version: int) -> str:
    value = raw.strip()
    # Strip a single port suffix from IPv4 ("1.2.3.4:443").
    if version == 4 and value.count(":") == 1:
        value = value.split(":", 1)[0]
    if version == 6 and value.startswith("[") and "]" in value:
        value = value[1 : value.index("]")]
    if version == 4:
        # ipaddress rejects leading zeros; strip them explicitly ("010" → "10").
        parts = value.split(".")
        if len(parts) == 4 and all(p.isdigit() for p in parts):
            value = ".".join(str(int(p)) for p in parts)
    try:
        addr = ipaddress.ip_address(value)
    except ValueError as exc:
        raise IndicatorError(str(exc)) from exc
    if addr.version != version:
        raise IndicatorError(f"expected IPv{version}")
    return addr.compressed


def _url(raw: str) -> str:
    parts = urlsplit(raw.strip())
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https", "ftp"):
        raise IndicatorError("URL scheme must be http, https or ftp")
    hostname = parts.hostname
    if not hostname:
        raise IndicatorError("URL has no host")
    try:
        host = _ip(hostname, 6 if ":" in hostname else 4)
        if ":" in host:
            host = f"[{host}]"
    except IndicatorError:
        host = _domain(hostname)
    port = parts.port
    default_port = {"http": 80, "https": 443, "ftp": 21}[scheme]
    netloc = host if port in (None, default_port) else f"{host}:{port}"
    path = parts.path or "/"
    # The fragment is never sent to a server and is dropped; the query is kept.
    return urlunsplit((scheme, netloc, path, parts.query, ""))


def _hash(raw: str, length: int) -> str:
    value = raw.strip().lower()
    if len(value) != length or not _HEX.match(value):
        raise IndicatorError(f"expected {length} hexadecimal characters")
    return value


def canonicalize(ioc_type: str, raw: str) -> Indicator:
    """Return the canonical :class:`Indicator` or raise :class:`IndicatorError`."""
    if not isinstance(raw, str) or not raw.strip():
        raise IndicatorError("empty value")
    if len(raw) > 4096:
        raise IndicatorError("value too long")
    t = ioc_type.lower().strip()
    value = refang(raw)
    if t == "ipv4":
        return Indicator(t, _ip(value, 4))
    if t == "ipv6":
        return Indicator(t, _ip(value, 6))
    if t == "domain":
        return Indicator(t, _domain(value))
    if t == "url":
        return Indicator(t, _url(value))
    if t == "sha256":
        return Indicator(t, _hash(value, 64))
    if t == "sha1":
        return Indicator(t, _hash(value, 40))
    if t in ("md5", "ja3"):
        return Indicator(t, _hash(value, 32))
    if t == "email":
        value = value.strip()
        if not _EMAIL.match(value):
            raise IndicatorError("not an email address")
        local, domain = value.rsplit("@", 1)
        return Indicator(t, f"{local}@{_domain(domain)}")
    if t == "cve":
        value = value.strip().upper()
        if not _CVE.match(value):
            raise IndicatorError("not a CVE identifier")
        return Indicator(t, value)
    raise IndicatorError(f"unsupported indicator type {ioc_type!r}")


def detect(raw: str) -> Indicator:
    """Guess the type of a free-text value and canonicalize it.

    Order matters: hashes and IPs are unambiguous, URLs need a scheme, and a bare
    host falls back to ``domain``.
    """
    value = refang(raw).strip()
    lowered = value.lower()
    if _HEX.match(lowered):
        by_len = {64: "sha256", 40: "sha1", 32: "md5"}
        if len(lowered) in by_len:
            return canonicalize(by_len[len(lowered)], lowered)
    if _CVE.match(value.upper()):
        return canonicalize("cve", value)
    for t in ("ipv4", "ipv6"):
        try:
            return canonicalize(t, value)
        except IndicatorError:
            pass
    if "://" in value:
        return canonicalize("url", value)
    if "@" in value:
        return canonicalize("email", value)
    return canonicalize("domain", value)


def tld_of(domain_or_url: str) -> str:
    """Return the last label with a leading dot (``evil.co.uk`` → ``.uk``)."""
    host = urlsplit(domain_or_url).hostname if "://" in domain_or_url else domain_or_url
    host = (host or "").rstrip(".").lower()
    return "." + host.rsplit(".", 1)[-1] if "." in host else "default"
