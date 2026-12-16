"""STIX 2.1 and MISP builders, ported from the prototype's export tests."""

from __future__ import annotations

from onyx_api.interop import stix

ITEMS = [
    {"kind": "ipv4", "value": "198.51.100.4", "score": 80, "state": "valid", "tags": ["c2"], "title": "C2"},
    {"kind": "domain", "value": "evil.example.com", "score": 30, "state": "stale"},
    {"kind": "sha256", "value": "a" * 64, "score": 101, "state": "valid"},  # out-of-range score: no confidence
    {"kind": "domain", "value": "evil.example.com", "score": 30, "state": "stale"},  # duplicate value
    {"kind": "url", "value": "http://x/'; DROP", "state": "valid"},  # would break the pattern
    {"kind": "ja3", "value": "0" * 32, "state": "valid"},  # no STIX pattern
]


def test_bundle_is_stix_shaped_idempotent_and_safe() -> None:
    b = stix.bundle(ITEMS)
    assert b["type"] == "bundle" and b["id"].startswith("bundle--")
    types = [o["type"] for o in b["objects"]]
    assert types[:2] == ["marking-definition", "identity"] and types.count("indicator") == 4
    ind = [o for o in b["objects"] if o["type"] == "indicator"]
    o = ind[0]
    assert o["pattern"] == "[ipv4-addr:value = '198.51.100.4']" and o["spec_version"] == "2.1"
    assert o["object_marking_refs"] == [stix.TLP_WHITE["id"]] and o["confidence"] == 80
    assert o["created_by_ref"] == stix.IDENTITY["id"] and o["indicator_types"] == ["malicious-activity"]
    assert o["x_onyx_state"] == "valid" and o["labels"] == ["c2"] and o["name"] == "C2"
    assert ind[1]["indicator_types"] == ["anomalous-activity"]
    assert "confidence" not in ind[2]
    assert ind[1]["id"] == ind[3]["id"]  # same value, same id
    again = stix.bundle(ITEMS)
    assert [x["id"] for x in again["objects"]] == [x["id"] for x in b["objects"]]
    assert again["id"] != b["id"]


def test_timestamps_are_stix_format() -> None:
    assert stix.stix_time("2026-12-16T01:02:03.456789Z") == "2026-12-16T01:02:03.456Z"
    assert stix.stix_time("2026-12-16T01:02:03Z") == "2026-12-16T01:02:03.000Z"
    assert stix.stix_time(None) is None
    o = stix.indicator_object(
        {
            "kind": "ipv4",
            "value": "192.0.2.1",
            "created_at": "2026-12-01T00:00:00Z",
            "modified_at": "2026-11-01T00:00:00Z",
            "valid_from": "2026-10-01T00:00:00Z",
        }
    )
    assert o is not None and o["modified"] == o["created"] == "2026-12-01T00:00:00.000Z"
    assert o["valid_from"] == "2026-10-01T00:00:00.000Z"


def test_misp_event() -> None:
    ev = stix.misp_event("APT X", ITEMS)
    attrs = ev["Event"]["Attribute"]
    assert [a["type"] for a in attrs] == ["ip-dst", "domain", "sha256", "url"]  # MISP keeps the url
    assert [a["to_ids"] for a in attrs] == [True, False, True, True]
    assert ev["Event"]["Tag"] == [{"name": "tlp:white"}] and ev["Event"]["info"] == "ONYX CTI - APT X"
