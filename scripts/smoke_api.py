#!/usr/bin/env python3
"""Check a running ONYX CTI API from the outside (standard library only).

    python scripts/smoke_api.py https://onyx-cti-api.onrender.com
    ONYX_SMOKE_USER=amal ONYX_SMOKE_PASSWORD=... python scripts/smoke_api.py URL --origin https://onyx-cti-web.onrender.com

Read checks need no account. With credentials it also signs in and reads /api/auth/me;
it writes nothing unless --write is given (then it adds one decision to a synthetic indicator).
Exit code 0 means every check passed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any

TIMEOUT = 90  # a free instance can take about a minute to wake up


def call(method: str, url: str, body: Any = None, headers: dict[str, str] | None = None) -> tuple[int, dict[str, str], Any]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # noqa: S310 - URL given by the operator
            raw = r.read()
            return r.status, {k.lower(): v for k, v in r.headers.items()}, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = raw[:200].decode(errors="replace")
        return e.code, {k.lower(): v for k, v in e.headers.items()}, payload


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("--origin", help="web origin that must be allowed by CORS")
    ap.add_argument("--write", action="store_true", help="also add one analyst decision (needs credentials)")
    a = ap.parse_args()
    base = a.base.rstrip("/")
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(f"{'PASS' if ok else 'FAIL'}  {name}{('  ' + detail) if detail else ''}")
        if not ok:
            failures.append(name)

    t0 = time.monotonic()
    status, headers, health = call("GET", f"{base}/api/health")
    check("health", status == 200 and health.get("database") == "ok", f"{time.monotonic() - t0:.1f}s, {health}")
    check("HSTS", "strict-transport-security" in headers or not base.startswith("https"), headers.get("strict-transport-security", ""))
    check("CSP", headers.get("content-security-policy", "").startswith("default-src 'none'"))
    check("nosniff", headers.get("x-content-type-options") == "nosniff")

    status, _, meta = call("GET", f"{base}/api/meta")
    counts = meta.get("counts", {}) if isinstance(meta, dict) else {}
    check("meta", status == 200 and counts.get("groups", 0) > 0 and counts.get("vulnerabilities", 0) > 0, str(counts))

    status, _, inds = call("GET", f"{base}/api/indicators?limit=5")
    check("indicators", status == 200 and inds.get("total", 0) > 0, f"total={inds.get('total') if isinstance(inds, dict) else '?'}")
    first = inds["items"][0] if status == 200 and inds.get("items") else None
    if first:
        status, _, detail = call("GET", f"{base}/api/indicators/{first['id']}")
        check("indicator explanation", status == 200 and bool(detail.get("explanation", {}).get("factors")))

    status, _, vulns = call("GET", f"{base}/api/vulnerabilities?limit=3")
    check("vulnerabilities", status == 200 and len(vulns.get("items", [])) == 3)
    status, _, group = call("GET", f"{base}/api/groups/G0007")
    check("group similarity", status == 200 and len(group.get("nearest", [])) > 0)

    status, _, score = call("POST", f"{base}/api/score", {"kind": "ipv4", "observations": [
        {"source": "demo-national-cert", "last_seen": "2026-12-01T00:00:00Z"},
        {"source": "demo-aggregator-1", "upstream": "demo-national-cert", "published": "2026-12-02T00:00:00Z"}]})
    check("what-if score", status == 200 and score.get("copies_ignored") == ["demo-aggregator-1"])

    status, h, bundle = call("GET", f"{base}/api/export/indicators.stix.json")
    stix_ok = status == 200 and isinstance(bundle, dict) and bundle.get("type") == "bundle"
    n_ind = sum(1 for o in bundle.get("objects", []) if o.get("type") == "indicator") if stix_ok else 0
    check("STIX 2.1 export", stix_ok and n_ind > 0, f"{n_ind} indicators")
    taxii = "application/taxii+json;version=2.1"
    status, h, disc = call("GET", f"{base}/taxii2/", headers={"Accept": taxii})
    check("TAXII 2.1 discovery", status == 200 and h.get("content-type") == taxii and bool(disc.get("api_roots")))

    status, _, _ = call("POST", f"{base}/api/indicators", {"kind": "ipv4", "value": "192.0.2.1", "observations": []})
    check("writes need a token", status in (401, 422), f"status={status}")
    status, _, _ = call("GET", f"{base}/api/audit")
    check("audit needs a token", status == 401)
    status, _, _ = call("POST", f"{base}/api/auth/token", {"username": "admin", "password": "admin"})
    check("no default admin/admin", status in (401, 429), f"status={status}")

    if a.origin:
        status, h, _ = call("GET", f"{base}/api/health", headers={"Origin": a.origin})
        check("CORS allows the web origin", h.get("access-control-allow-origin") == a.origin)
        status, h, _ = call("GET", f"{base}/api/health", headers={"Origin": "https://not-allowed.invalid"})
        check("CORS refuses other origins", "access-control-allow-origin" not in h)

    user, password = os.environ.get("ONYX_SMOKE_USER"), os.environ.get("ONYX_SMOKE_PASSWORD")
    if user and password:
        status, _, tok = call("POST", f"{base}/api/auth/token", {"username": user, "password": password})
        check("sign in", status == 200, f"status={status}")
        if status == 200:
            auth = {"Authorization": f"Bearer {tok['access_token']}"}
            status, _, me = call("GET", f"{base}/api/auth/me", headers=auth)
            check("me", status == 200 and me.get("username") == user)
            if a.write and first:
                status, _, after = call("POST", f"{base}/api/indicators/{first['id']}/decisions",
                                        {"score": 50, "note": "smoke test"}, headers=auth)
                check("analyst decision", status == 201 and after["decisions"][-1]["author"] == user)

    print(f"\n{len(failures)} failure(s)" if failures else "\nall checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
