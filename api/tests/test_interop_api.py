"""Export endpoints and the read-only TAXII 2.1 server, against the seeded demo data."""

from __future__ import annotations

import json

import yaml
from fastapi.testclient import TestClient

from onyx_api.routers.interop import COLLECTION_ID, TAXII

ROOT = "/taxii2/onyx"
OBJECTS = f"{ROOT}/collections/{COLLECTION_ID}/objects/"
H = {"Accept": TAXII}


def test_stix_export_matches_the_indicator_list(client: TestClient) -> None:
    r = client.get("/api/export/indicators.stix.json")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/stix+json")
    assert "attachment" in r.headers["content-disposition"]
    bundle = r.json()
    ind = [o for o in bundle["objects"] if o["type"] == "indicator"]
    listed = client.get("/api/indicators", params={"limit": 100}).json()
    exportable = [i for i in listed["items"] if i["kind"] not in ("ja3", "cve")]
    assert len(ind) == len(exportable) > 0
    scores = {i["value"]: i["score"] for i in listed["items"]}
    for o in ind:
        value = o["pattern"].split("'")[-2]
        assert o["confidence"] == scores[value] == o["x_onyx_score"]
        assert o["x_onyx_synthetic"] is True
        assert o["created"] <= o["modified"]


def test_scope_actionable_keeps_valid_and_degrading(client: TestClient) -> None:
    ind = [
        o
        for o in client.get("/api/export/indicators.stix.json?scope=actionable").json()["objects"]
        if o["type"] == "indicator"
    ]
    assert ind and {o["x_onyx_state"] for o in ind} <= {"valid", "degrading"}
    assert client.get("/api/export/indicators.stix.json?scope=bogus").status_code == 422


def test_misp_export(client: TestClient) -> None:
    r = client.get("/api/export/indicators.misp.json")
    assert r.status_code == 200
    attrs = json.loads(r.text)["Event"]["Attribute"]
    assert {"ip-dst", "domain", "url", "sha256", "email-src"} <= {a["type"] for a in attrs}


def test_sigma_export_parses_and_uses_demo_addresses(client: TestClient) -> None:
    r = client.get("/api/export/rules.sigma.yml")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/yaml")
    docs = list(yaml.safe_load_all(r.text))
    assert len(docs) >= 2 and all(d["detection"]["condition"] == "selection" for d in docs)
    text = r.text
    assert "198.51.100.23" in text  # valid in the demo
    assert "192.0.2.144" not in text  # obsolete in the demo: not in the default scope


def test_yara_export(client: TestClient) -> None:
    r = client.get("/api/export/rules.yar")
    assert r.status_code == 200 and r.text.count("rule ONYX_") == 1
    assert client.get("/api/export/rules.yar?scope=all").text.count("$s") >= r.text.count("$s")


def test_taxii_discovery_root_and_collections(client: TestClient) -> None:
    d = client.get("/taxii2/", headers=H)
    assert d.status_code == 200 and d.headers["content-type"] == TAXII
    assert d.json()["api_roots"][0].endswith("/taxii2/onyx/")
    root = client.get(f"{ROOT}/", headers=H).json()
    assert root["versions"] == [TAXII]
    cols = client.get(f"{ROOT}/collections/", headers=H).json()["collections"]
    assert cols[0]["id"] == COLLECTION_ID and cols[0]["can_read"] and not cols[0]["can_write"]
    assert client.get(f"{ROOT}/collections/{COLLECTION_ID}/", headers=H).json()["title"]
    assert client.get(f"{ROOT}/collections/nope/", headers=H).status_code == 404


def test_taxii_objects_paging_and_filters(client: TestClient) -> None:
    full = client.get(OBJECTS, headers=H).json()
    total = len(full["objects"])
    assert total > 3 and full["more"] is False
    first = client.get(OBJECTS, params={"limit": 2}, headers=H)
    body = first.json()
    assert len(body["objects"]) == 2 and body["more"] is True and body["next"] == "2"
    assert first.headers["X-TAXII-Date-Added-First"] <= first.headers["X-TAXII-Date-Added-Last"]
    rest = client.get(OBJECTS, params={"limit": 500, "next": body["next"]}, headers=H).json()
    assert len(rest["objects"]) == total - 2
    one = full["objects"][0]["id"]
    assert [o["id"] for o in client.get(OBJECTS, params={"match[id]": one}, headers=H).json()["objects"]] == [one]
    assert client.get(OBJECTS, params={"match[type]": "malware"}, headers=H).json()["objects"] == []
    later = client.get(OBJECTS, params={"added_after": "2999-01-01T00:00:00Z"}, headers=H).json()
    assert later == {"more": False, "objects": []}
    assert client.get(OBJECTS, params={"added_after": "yesterday"}, headers=H).status_code == 400
    assert client.get(OBJECTS, params={"next": "x"}, headers=H).status_code == 400


def test_taxii_single_object_and_manifest(client: TestClient) -> None:
    obj = client.get(OBJECTS, headers=H).json()["objects"][0]
    got = client.get(f"{OBJECTS}{obj['id']}/", headers=H).json()["objects"]
    assert got == [obj]
    assert client.get(f"{OBJECTS}indicator--00000000-0000-0000-0000-000000000000/", headers=H).status_code == 404
    assert client.get(f"{OBJECTS}../../etc/", headers=H).status_code == 404
    manifest = client.get(f"{ROOT}/collections/{COLLECTION_ID}/manifest/", headers=H).json()["objects"]
    assert manifest[0]["id"] == obj["id"] and manifest[0]["version"] == obj["modified"]


def test_taxii_refuses_other_media_types(client: TestClient) -> None:
    r = client.get("/taxii2/", headers={"Accept": "text/html"})
    assert r.status_code == 406 and r.json()["http_status"] == "406"
    assert client.get("/taxii2/").status_code == 200  # no Accept header means */*


def test_exports_do_not_accept_writes(client: TestClient) -> None:
    assert client.post(OBJECTS, json={"objects": []}).status_code == 405
