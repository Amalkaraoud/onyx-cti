"""A small in-memory sliding-window rate limiter.

It protects a single instance, which is what a free hosting tier runs. Several
instances would need a shared store; docs/limitations.md says so.
"""

from __future__ import annotations

import threading
import time
from collections import deque


class RateLimiter:
    def __init__(self, limit: int, window_seconds: float = 60.0, max_keys: int = 50_000) -> None:
        self.limit = limit
        self.window = window_seconds
        self.max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str, now: float | None = None) -> tuple[bool, int]:
        """Record one request; return (allowed, seconds until a slot frees up)."""
        t = time.monotonic() if now is None else now
        with self._lock:
            if len(self._hits) > self.max_keys:
                self._prune(t)
            q = self._hits.setdefault(key, deque())
            while q and t - q[0] >= self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False, max(1, int(self.window - (t - q[0])) + 1)
            q.append(t)
            return True, 0

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)

    def _prune(self, t: float) -> None:
        for key in [k for k, q in self._hits.items() if not q or t - q[-1] >= self.window]:
            del self._hits[key]
