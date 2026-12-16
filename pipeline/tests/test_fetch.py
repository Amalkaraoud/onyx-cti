from __future__ import annotations

import urllib.error

import pytest
from conftest import FakeNet, FakeResponse

from onyx_pipeline.fetch import Fetcher, FetchError, short_url

URL = "https://raw.githubusercontent.com/x/y.json"


def make(net, **kw):
    sleeps: list[float] = []
    kw.setdefault("min_interval", 0)
    f = Fetcher(opener=net, sleep=sleeps.append, **kw)
    return f, sleeps


@pytest.mark.parametrize(
    "url,msg",
    [
        ("http://raw.githubusercontent.com/a", "non-HTTPS"),
        ("https://evil.example/a", "allowlist"),
        ("https://user:pw@raw.githubusercontent.com/a", "credentials"),
        ("file:///etc/passwd", "non-HTTPS"),
    ],
)
def test_refuses_urls_outside_policy(url, msg):
    f, _ = make(FakeNet({}))
    with pytest.raises(FetchError, match=msg):
        f.get(url)


def test_retries_transient_errors_then_succeeds():
    attempts = {"n": 0}

    def flaky(req):
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise urllib.error.HTTPError(req.full_url, 503, "busy", None, None)
        return FakeResponse(b'{"ok": true}')

    net = FakeNet({"/x/y.json": flaky})
    f, sleeps = make(net, retries=4, backoff=1.0)
    res = f.get(URL)
    assert res.json() == {"ok": True}
    assert attempts["n"] == 3
    assert len(sleeps) == 2 and sleeps[1] > sleeps[0]  # exponential backoff


def test_network_errors_are_retried_and_reported():
    def down(req):
        raise urllib.error.URLError("unreachable")

    f, sleeps = make(FakeNet({"/x/y.json": down}), retries=2)
    with pytest.raises(FetchError, match="gave up after 3 attempts"):
        f.get(URL)
    assert len(sleeps) == 2


def test_client_errors_fail_fast():
    net = FakeNet({})
    f, sleeps = make(net, retries=5)
    with pytest.raises(FetchError, match="HTTP 404"):
        f.get(URL)
    assert len(net.calls) == 1 and not sleeps


def test_unexpected_status_is_retried():
    calls = {"n": 0}

    def odd(req):
        calls["n"] += 1
        return FakeResponse(b"{}", status=500 if calls["n"] == 1 else 200)

    f, _ = make(FakeNet({"/x/y.json": odd}), retries=1)
    assert f.get(URL).json() == {}


def test_size_cap_on_declared_and_actual_length():
    big = FakeNet({"/x/y.json": lambda r: FakeResponse(b"x" * 10, headers={"Content-Length": "999"})})
    f, _ = make(big, max_bytes=5)
    with pytest.raises(FetchError, match="too large"):
        f.get(URL)
    undeclared = FakeNet({"/x/y.json": lambda r: FakeResponse(b"x" * 10)})
    f, _ = make(undeclared, max_bytes=5)
    with pytest.raises(FetchError, match="exceeds"):
        f.get(URL)


def test_invalid_json_is_a_fetch_error():
    f, _ = make(FakeNet({"/x/y.json": b"<html>"}))
    with pytest.raises(FetchError, match="not valid JSON"):
        f.get(URL).json()


def test_cache_and_offline_mode(tmp_path):
    net = FakeNet({"/x/y.json": b'{"v": 1}'})
    f, _ = make(net, cache_dir=tmp_path)
    first = f.get(URL)
    off, _ = make(FakeNet({}), cache_dir=tmp_path, offline=True)
    again = off.get(URL)
    assert again.from_cache and again.body == first.body and again.sha256 == first.sha256
    assert again.retrieved_at == first.retrieved_at
    empty, _ = make(FakeNet({}), cache_dir=tmp_path / "none", offline=True)
    with pytest.raises(FetchError, match="offline"):
        empty.get(URL)


def test_seed_cache_requires_cache_dir(tmp_path):
    f, _ = make(FakeNet({}))
    with pytest.raises(FetchError):
        f.seed_cache(URL, b"{}", "2026-01-01T00:00:00Z")
    g, _ = make(FakeNet({}), cache_dir=tmp_path, offline=True)
    g.seed_cache(URL, b'{"a": 1}', "2026-01-01T00:00:00Z")
    assert g.get(URL).retrieved_at == "2026-01-01T00:00:00Z"


def test_rate_limit_waits_between_calls_to_one_host():
    clock = iter([0.0, 0.2, 1.2])
    sleeps: list[float] = []
    f = Fetcher(opener=FakeNet({"/x/y.json": b"{}"}), sleep=sleeps.append, clock=lambda: next(clock), min_interval=1.0)
    f.get(URL)
    f.get(URL)
    assert sleeps and abs(sleeps[0] - 0.8) < 1e-9


def test_short_url_drops_query():
    assert short_url("https://api.first.org/data/v1/epss?cve=CVE-1") == "https://api.first.org/data/v1/epss?…"


def test_unexpected_non_retryable_status_fails_fast():
    f, sleeps = make(FakeNet({"/x/y.json": lambda r: FakeResponse(b"{}", status=204)}), retries=3)
    with pytest.raises(FetchError, match="HTTP 204"):
        f.get(URL)
    assert not sleeps


def test_stale_copy_is_served_only_when_allowed(tmp_path):
    good, _ = make(FakeNet({"/x/y.json": b'{"v": 1}'}), cache_dir=tmp_path)
    first = good.get(URL)

    def down(req):
        raise urllib.error.URLError("unreachable")

    strict, _ = make(FakeNet({"/x/y.json": down}), cache_dir=tmp_path, retries=0)
    with pytest.raises(FetchError, match="gave up"):
        strict.get(URL)

    lenient, _ = make(FakeNet({"/x/y.json": down}), cache_dir=tmp_path, retries=0, stale_ok=True)
    stale = lenient.get(URL)
    assert stale.from_cache and stale.body == first.body
    assert stale.retrieved_at == first.retrieved_at  # the original date is kept

    nothing, _ = make(FakeNet({"/x/y.json": down}), cache_dir=tmp_path / "empty", retries=0, stale_ok=True)
    with pytest.raises(FetchError, match="gave up"):
        nothing.get(URL)


@pytest.mark.parametrize(
    "target,allowed",
    [
        ("https://raw.githubusercontent.com/moved.json", True),
        ("https://evil.example/payload.json", False),
        ("http://raw.githubusercontent.com/moved.json", False),
        ("https://user:pw@raw.githubusercontent.com/moved.json", False),
    ],
)
def test_redirects_are_checked_against_the_allowlist(target, allowed):
    import urllib.request
    from email.message import Message

    from onyx_pipeline.fetch import _AllowlistRedirectHandler, _RedirectRefused

    handler = _AllowlistRedirectHandler(frozenset({"raw.githubusercontent.com"}))
    req = urllib.request.Request(URL)
    if allowed:
        new = handler.redirect_request(req, None, 302, "Found", Message(), target)
        assert new is not None and new.full_url == target
    else:
        with pytest.raises(_RedirectRefused):
            handler.redirect_request(req, None, 302, "Found", Message(), target)


def test_refused_redirect_fails_fast_without_retrying():
    from onyx_pipeline.fetch import _RedirectRefused

    calls: list[str] = []

    def opener(req, timeout):
        calls.append(req.full_url)
        raise _RedirectRefused("https://evil.example/payload.json")

    f, sleeps = make(opener)
    with pytest.raises(FetchError, match="redirect to a URL outside the allowlist refused"):
        f.get(URL)
    assert calls == [URL] and sleeps == []


def test_default_opener_installs_the_allowlist_redirect_handler(monkeypatch):
    import urllib.request

    from onyx_pipeline import fetch

    seen = {}
    real = urllib.request.build_opener

    def spy(*handlers):
        seen["handlers"] = handlers
        return real(*handlers)

    monkeypatch.setattr(urllib.request, "build_opener", spy)
    fetch.make_default_opener(frozenset({"raw.githubusercontent.com"}))
    assert any(isinstance(h, fetch._AllowlistRedirectHandler) for h in seen["handlers"])
