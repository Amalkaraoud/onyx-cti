"""HTTP retrieval with an allowlist, size cap, retries, rate limit and cache.

Everything downloaded here is untrusted. This module only moves bytes; the
source adapters validate them.
"""

from __future__ import annotations

import hashlib
import json
import random
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from http.client import HTTPMessage
from pathlib import Path
from typing import IO, Any
from urllib.parse import urlsplit

from .provenance import ALLOWED_HOSTS

USER_AGENT = "onyx-cti-pipeline/1.0 (+https://github.com/Amalkaraoud/onyx-cti-community)"
RETRYABLE_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})


class FetchError(RuntimeError):
    """The source could not be retrieved; the caller marks it unavailable."""


def short_url(url: str, limit: int = 120) -> str:
    """URL without its query string, for messages that end up in the manifest."""
    parts = urlsplit(url)
    base = f"{parts.scheme}://{parts.hostname or ''}{parts.path}"
    return (base + ("?…" if parts.query else ""))[:limit]


@dataclass(frozen=True)
class FetchResult:
    url: str
    body: bytes
    retrieved_at: str
    sha256: str
    from_cache: bool = False

    def json(self) -> object:
        try:
            return json.loads(self.body)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise FetchError(f"{short_url(self.url)}: response is not valid JSON") from exc


class _UnexpectedStatus(Exception):
    def __init__(self, status: int) -> None:
        super().__init__(status)
        self.status = status


Opener = Callable[[urllib.request.Request, float], Any]


class _RedirectRefused(Exception):
    """A server redirected to a URL that the allowlist does not permit."""


def _url_allowed(url: str, allowed_hosts: frozenset[str]) -> bool:
    parts = urlsplit(url)
    return (
        parts.scheme == "https"
        and (parts.hostname or "").lower() in allowed_hosts
        and not (parts.username or parts.password)
    )


class _AllowlistRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only if its target passes the same checks as the original URL.

    Without this, urllib would follow a redirect to any host or to plain HTTP,
    which would defeat the allowlist.
    """

    def __init__(self, allowed_hosts: frozenset[str]) -> None:
        super().__init__()
        self.allowed_hosts = allowed_hosts

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> urllib.request.Request | None:
        if not _url_allowed(newurl, self.allowed_hosts):
            raise _RedirectRefused(short_url(newurl))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def make_default_opener(allowed_hosts: frozenset[str]) -> Opener:
    """urllib opener whose redirects are re-checked against the allowlist."""
    opener = urllib.request.build_opener(_AllowlistRedirectHandler(allowed_hosts))

    def _open(req: urllib.request.Request, timeout: float) -> Any:  # pragma: no cover - network
        # The URL was checked by Fetcher._check_url: HTTPS only, allowlisted host, no credentials.
        return opener.open(req, timeout=timeout)

    return _open


class Fetcher:
    def __init__(
        self,
        *,
        cache_dir: Path | None = None,
        offline: bool = False,
        stale_ok: bool = False,
        max_bytes: int = 80 * 1024 * 1024,
        timeout: float = 30.0,
        retries: int = 4,
        backoff: float = 1.5,
        min_interval: float = 1.0,
        allowed_hosts: frozenset[str] = ALLOWED_HOSTS,
        opener: Opener | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.cache_dir = cache_dir
        self.offline = offline
        self.stale_ok = stale_ok
        self.max_bytes = max_bytes
        self.timeout = timeout
        self.retries = retries
        self.backoff = backoff
        self.min_interval = min_interval
        self.allowed_hosts = allowed_hosts
        self._open = opener or make_default_opener(allowed_hosts)
        self._sleep = sleep
        self._clock = clock
        self._last_call: dict[str, float] = {}

    # -- helpers ---------------------------------------------------------
    def _check_url(self, url: str) -> str:
        parts = urlsplit(url)
        if parts.scheme != "https":
            raise FetchError(f"refusing non-HTTPS URL: {url}")
        host = (parts.hostname or "").lower()
        if host not in self.allowed_hosts:
            raise FetchError(f"host not on the allowlist: {host or url}")
        if parts.username or parts.password:
            raise FetchError("credentials in URLs are not allowed")
        return host

    def _cache_path(self, url: str) -> Path | None:
        if not self.cache_dir:
            return None
        return self.cache_dir / (hashlib.sha256(url.encode()).hexdigest()[:32] + ".bin")

    def _throttle(self, host: str) -> None:
        last = self._last_call.get(host)
        if last is not None:
            wait = self.min_interval - (self._clock() - last)
            if wait > 0:
                self._sleep(wait)
        self._last_call[host] = self._clock()

    def _read_capped(self, resp: Any) -> bytes:
        declared = resp.headers.get("Content-Length") if hasattr(resp, "headers") else None
        if declared and declared.isdigit() and int(declared) > self.max_bytes:
            raise FetchError(f"response too large ({declared} bytes)")
        body: bytes = resp.read(self.max_bytes + 1)
        if len(body) > self.max_bytes:
            raise FetchError(f"response exceeds {self.max_bytes} bytes")
        return body

    # -- public ----------------------------------------------------------
    def _from_cache(self, url: str, cache: Path | None) -> FetchResult | None:
        if not (cache and cache.exists()):
            return None
        body = cache.read_bytes()
        meta = cache.with_suffix(".json")
        when = json.loads(meta.read_text())["retrieved_at"] if meta.exists() else None
        return FetchResult(url, body, when or "unknown", hashlib.sha256(body).hexdigest(), True)

    def get(self, url: str) -> FetchResult:
        host = self._check_url(url)
        cache = self._cache_path(url)
        if self.offline:
            cached = self._from_cache(url, cache)
            if cached:
                return cached
            raise FetchError(f"offline and no cached copy of {short_url(url)}")
        try:
            return self._get_online(url, host, cache)
        except FetchError:
            # With stale_ok, the last good copy is served instead. Its retrieved_at
            # stays the original download time, so the published freshness is honest.
            cached = self._from_cache(url, cache) if self.stale_ok else None
            if cached:
                return cached
            raise

    def _get_online(self, url: str, host: str, cache: Path | None) -> FetchResult:

        attempt = 0
        last_error = "unknown error"
        while attempt <= self.retries:
            self._throttle(host)
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})  # noqa: S310
            try:
                with self._open(req, self.timeout) as resp:
                    status = getattr(resp, "status", 200)
                    if status != 200:
                        raise _UnexpectedStatus(status)
                    body = self._read_capped(resp)
                break
            except _UnexpectedStatus as exc:
                last_error = f"HTTP {exc.status}"
                if exc.status not in RETRYABLE_STATUS:
                    raise FetchError(f"{short_url(url)}: {last_error}") from exc
            except _RedirectRefused as exc:
                raise FetchError(f"{short_url(url)}: redirect to a URL outside the allowlist refused ({exc})") from exc
            except urllib.error.HTTPError as exc:
                last_error = f"HTTP {exc.code}"
                if exc.code not in RETRYABLE_STATUS:
                    raise FetchError(f"{short_url(url)}: {last_error}") from exc
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
                last_error = f"{type(exc).__name__}: {exc}"
            attempt += 1
            if attempt <= self.retries:
                # Exponential backoff with jitter so CI retries do not stampede.
                self._sleep(self.backoff * (2 ** (attempt - 1)) * (0.75 + random.random() / 2))  # noqa: S311 - jitter, not security
        else:
            raise FetchError(f"{short_url(url)}: gave up after {self.retries + 1} attempts ({last_error})")

        when = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        digest = hashlib.sha256(body).hexdigest()
        if cache:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_bytes(body)
            cache.with_suffix(".json").write_text(json.dumps({"url": url, "retrieved_at": when, "sha256": digest}))
        return FetchResult(url, body, when, digest)

    def seed_cache(self, url: str, body: bytes, retrieved_at: str) -> None:
        """Store a copy obtained another way (for example a file already on disk)."""
        cache = self._cache_path(url)
        if not cache:
            raise FetchError("no cache directory configured")
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(body)
        cache.with_suffix(".json").write_text(
            json.dumps({"url": url, "retrieved_at": retrieved_at, "sha256": hashlib.sha256(body).hexdigest()})
        )
