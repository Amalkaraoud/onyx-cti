from fastapi.testclient import TestClient

from onyx_api.app import create_app

from .conftest import ADMIN_PASSWORD, SNAPSHOT, auth, make_settings, token

NEW_IND = {
    "kind": "domain",
    "value": "Payroll-Update[.]example",
    "title": "Reported by the finance team",
    "tags": ["Phishing", "finance"],
    "observations": [
        {
            "source": "internal-mail-gateway",
            "grade": "B",
            "first_seen": "2026-12-10T08:00:00Z",
            "last_seen": "2026-12-14T08:00:00Z",
        }
    ],
}


def test_writes_need_a_token(client: TestClient) -> None:
    assert client.post("/api/indicators", json=NEW_IND).status_code == 401
    assert client.post("/api/indicators/1/decisions", json={"score": 10}).status_code == 401
    assert client.get("/api/audit").status_code == 401
    bad = client.post("/api/indicators", json=NEW_IND, headers=auth("not.a.token"))
    assert bad.status_code == 401


def test_login_failure_is_generic_and_audited(client: TestClient) -> None:
    r1 = client.post("/api/auth/token", json={"username": "admin", "password": "wrong"})
    r2 = client.post("/api/auth/token", json={"username": "nobody", "password": "wrong"})
    assert r1.status_code == r2.status_code == 401
    assert r1.json() == r2.json()
    log = client.get("/api/audit", headers=auth(token(client))).json()["items"]
    assert any(e["action"] == "auth.failure" and e["actor"] == "nobody" for e in log)
    assert all(e["client"] in {"unknown"} or "/" in e["client"] for e in log if e["actor"] != "system")


def test_login_rate_limit() -> None:
    app = create_app(make_settings(), snapshot_dir=SNAPSHOT)
    with TestClient(app) as c:
        codes = [
            c.post("/api/auth/token", json={"username": "admin", "password": "wrong"}).status_code for _ in range(6)
        ]
        assert codes[:5] == [401] * 5 and codes[5] == 429


def test_analyst_flow_and_audit(client: TestClient) -> None:
    admin_t = token(client)
    assert client.get("/api/auth/me", headers=auth(admin_t)).json() == {"username": "admin", "role": "admin"}
    r = client.post(
        "/api/users",
        json={"username": "ana", "password": "analyst-password-1", "role": "analyst"},
        headers=auth(admin_t),
    )
    assert r.status_code == 201
    assert (
        client.post(
            "/api/users", json={"username": "ana", "password": "analyst-password-1"}, headers=auth(admin_t)
        ).status_code
        == 409
    )
    ana = token(client, "ana", "analyst-password-1")

    created = client.post("/api/indicators", json=NEW_IND, headers=auth(ana))
    assert created.status_code == 201, created.text
    ind = created.json()
    assert ind["value"] == "payroll-update.example"
    assert ind["tags"] == ["finance", "phishing"] and ind["synthetic"] is False
    assert client.post("/api/indicators", json=NEW_IND, headers=auth(ana)).status_code == 409

    obs = client.post(
        f"/api/indicators/{ind['id']}/observations",
        json={"source": "demo-sector-isac", "last_seen": "2026-12-14T10:00:00Z"},
        headers=auth(ana),
    )
    assert obs.status_code == 201 and obs.json()["independent_lineages"] == 2

    dec = client.post(
        f"/api/indicators/{ind['id']}/decisions", json={"score": 90, "note": "confirmed"}, headers=auth(ana)
    )
    assert dec.status_code == 201
    assert dec.json()["decisions"][-1]["author"] == "ana"
    assert any(f["name"] == "analyst" for f in dec.json()["explanation"]["factors"])

    assert client.get("/api/audit", headers=auth(ana)).status_code == 403
    actions = [e["action"] for e in client.get("/api/audit", headers=auth(admin_t)).json()["items"]]
    for a in ("indicator.create", "observation.add", "decision.add", "user.create", "auth.success"):
        assert a in actions


def test_invalid_indicator_value(client: TestClient) -> None:
    t = token(client)
    bad = {**NEW_IND, "kind": "ipv4", "value": "999.1.1.1"}
    assert client.post("/api/indicators", json=bad, headers=auth(t)).status_code == 422
    badtag = {**NEW_IND, "tags": ["<script>"]}
    assert client.post("/api/indicators", json=badtag, headers=auth(t)).status_code == 422


def test_disable_user_takes_effect_immediately(client: TestClient) -> None:
    admin_t = token(client)
    client.post("/api/users", json={"username": "bob", "password": "bob-password-123"}, headers=auth(admin_t))
    bob = token(client, "bob", "bob-password-123")
    assert client.post("/api/users/bob/disable", headers=auth(admin_t)).status_code == 200
    assert client.get("/api/auth/me", headers=auth(bob)).status_code == 401
    assert client.post("/api/users/admin/disable", headers=auth(admin_t)).status_code == 400


def test_read_only_instance() -> None:
    app = create_app(make_settings(read_only=True), snapshot_dir=SNAPSHOT)
    with TestClient(app) as c:
        t = token(c)
        assert c.post("/api/indicators", json=NEW_IND, headers=auth(t)).status_code == 403
        assert c.get("/api/health").json()["read_only"] is True


def test_no_admin_without_environment() -> None:
    app = create_app(make_settings(admin_username=None, admin_password=None), snapshot_dir=SNAPSHOT)
    with TestClient(app) as c:
        r = c.post("/api/auth/token", json={"username": "admin", "password": ADMIN_PASSWORD})
        assert r.status_code == 401


def test_global_rate_limit() -> None:
    app = create_app(make_settings(rate_limit_per_minute=10), snapshot_dir=SNAPSHOT)
    with TestClient(app) as c:
        codes = [c.get("/api/meta").status_code for _ in range(12)]
        assert codes.count(429) == 2
        assert c.get("/api/health").status_code == 200
