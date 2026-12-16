from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["database"] == "ok" and body["algorithm_version"]


def test_security_headers(client: TestClient) -> None:
    r = client.get("/api/meta")
    assert r.headers["content-security-policy"].startswith("default-src 'none'")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store"
    assert "server" not in {k.lower() for k in r.headers if k.lower() == "x-powered-by"}


def test_meta_lists_sources_and_counts(client: TestClient) -> None:
    body = client.get("/api/meta").json()
    assert body["counts"]["groups"] > 100
    assert body["counts"]["vulnerabilities"] > 1000
    assert body["counts"]["synthetic_indicators"] == body["counts"]["indicators"] > 10
    ids = {s["id"] for s in body["dataset"]["sources"]}
    assert {"mitre-attack", "cisa-kev"} <= ids
    assert all(s["license"] and s["attribution"] for s in body["dataset"]["sources"])


def test_indicators_are_scored_live_and_labelled(client: TestClient) -> None:
    body = client.get("/api/indicators").json()
    assert body["total"] >= 14
    scores = [i["score"] for i in body["items"]]
    assert scores == sorted(scores, reverse=True)
    assert all(i["synthetic"] for i in body["items"])
    by_title = {i["title"]: i for i in body["items"]}
    copies = by_title["Four mentions, one origin: aggregators copying one list"]
    assert copies["independent_lineages"] == 1 and copies["copies_ignored"] == 3
    assert by_title["Not seen for three weeks: obsolete"]["state"] == "obsolete"
    assert by_title["Three independent sightings this week"]["independent_lineages"] == 3


def test_indicator_filters_and_detail(client: TestClient) -> None:
    items = client.get("/api/indicators", params={"kind": "domain"}).json()["items"]
    assert items and all(i["kind"] == "domain" for i in items)
    assert all(
        i["state"] == "obsolete" for i in client.get("/api/indicators", params={"state": "obsolete"}).json()["items"]
    )
    hit = client.get("/api/indicators", params={"q": "update-check"}).json()["items"]
    assert len(hit) == 1
    assert hit[0]["display"] == "update-check[.]example"
    detail = client.get(f"/api/indicators/{hit[0]['id']}").json()
    assert detail["explanation"]["contradicting_lineages"]
    assert detail["explanation"]["factors"]
    assert client.get("/api/indicators/999999").status_code == 404


def test_vulnerabilities(client: TestClient) -> None:
    body = client.get("/api/vulnerabilities", params={"limit": 5}).json()
    assert body["total"] > 1000 and len(body["items"]) == 5
    dates = [v["date_added"] for v in body["items"]]
    assert dates == sorted(dates, reverse=True)
    rw = client.get("/api/vulnerabilities", params={"ransomware": True, "limit": 200}).json()
    assert rw["items"] and all(v["ransomware_use"] for v in rw["items"])
    cve = body["items"][0]["cve"]
    assert client.get(f"/api/vulnerabilities/{cve.lower()}").json()["cve"] == cve
    assert client.get("/api/vulnerabilities/CVE-1999-0000").status_code == 404
    assert client.get("/api/vulnerabilities", params={"limit": 1000}).status_code == 422


def test_groups_and_similarity(client: TestClient) -> None:
    body = client.get("/api/groups", params={"q": "G0007"}).json()
    assert body["total"] == 1
    g = client.get("/api/groups/g0007").json()
    assert g["technique_ids"] and len(g["nearest"]) == 5
    assert "not attribution" in g["caveat"]
    w = [n["weighted"] for n in g["nearest"]]
    assert w == sorted(w, reverse=True)
    assert client.get("/api/groups/G9999").status_code == 404


def test_what_if_score_is_stateless(client: TestClient) -> None:
    before = client.get("/api/meta").json()["counts"]["indicators"]
    r = client.post(
        "/api/score",
        json={
            "kind": "ipv4",
            "observations": [
                {"source": "demo-national-cert", "last_seen": "2026-12-01T00:00:00Z"},
                {"source": "demo-aggregator-1", "upstream": "demo-national-cert", "published": "2026-12-02T00:00:00Z"},
            ],
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["copies_ignored"] == ["demo-aggregator-1"]
    assert client.get("/api/meta").json()["counts"]["indicators"] == before


def test_what_if_validation(client: TestClient) -> None:
    assert client.post("/api/score", json={"kind": "ipv4", "observations": []}).status_code == 422
    assert (
        client.post(
            "/api/score", json={"kind": "nope", "observations": [{"source": "a1", "published": "2026-01-01"}]}
        ).status_code
        == 422
    )
    no_time = client.post("/api/score", json={"kind": "ipv4", "observations": [{"source": "abc"}]})
    assert no_time.status_code == 422
    future = client.post(
        "/api/score", json={"kind": "ipv4", "observations": [{"source": "abc", "last_seen": "2999-01-01T00:00:00Z"}]}
    )
    assert future.status_code == 422
    extra = client.post(
        "/api/score", json={"kind": "ipv4", "observations": [{"source": "abc", "published": "2026-01-01", "x": 1}]}
    )
    assert extra.status_code == 422


def test_body_size_limit(client: TestClient) -> None:
    r = client.post(
        "/api/score", content=b"{" + b" " * (70 * 1024) + b"}", headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 413


def test_cors_allowlist(client: TestClient) -> None:
    ok = client.options(
        "/api/indicators", headers={"Origin": "https://example.github.io", "Access-Control-Request-Method": "GET"}
    )
    assert ok.headers.get("access-control-allow-origin") == "https://example.github.io"
    bad = client.get("/api/indicators", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in bad.headers


def test_unknown_route_and_root(client: TestClient) -> None:
    assert client.get("/nope").status_code == 404
    assert client.get("/").json()["docs"] == "/api/docs"


def test_database_outage_returns_503(client: TestClient) -> None:
    from sqlalchemy.exc import OperationalError

    from onyx_api.deps import db

    class Down:
        def __getattr__(self, _: str) -> object:
            raise OperationalError("SELECT 1", {}, ConnectionError("compute suspended"))

    client.app.dependency_overrides[db] = lambda: Down()  # type: ignore[attr-defined]
    try:
        r = client.get("/api/indicators")
        assert r.status_code == 503
        assert r.headers["retry-after"] == "30"
        assert r.json() == {"detail": "database temporarily unavailable"}
        assert "compute suspended" not in r.text
        health = client.get("/api/health").json()
        assert health["database"] == "unavailable" and health["status"] == "degraded"
    finally:
        client.app.dependency_overrides.clear()  # type: ignore[attr-defined]
