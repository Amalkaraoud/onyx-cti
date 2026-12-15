from __future__ import annotations

import json

import pytest
from conftest import load

from onyx_pipeline.sources import attack, epss, feodo, kev
from onyx_pipeline.validate import RecordError


def test_attack_parses_active_objects_only():
    data, rejected = attack.parse(json.loads(load("attack_mini.json")))
    assert set(data["techniques"]) == {"T1566", "T1566.001", "T1059.001"}
    assert data["techniques"]["T1566.001"]["subtechnique"] is True
    assert data["techniques"]["T1059.001"]["url"] is None  # unsafe scheme dropped
    names = [g["name"] for g in data["groups"]]
    assert names == ["Group A", "Group B"]  # revoked group gone, control char removed
    a, b = data["groups"]
    assert a["techniques"] == ["T1059.001", "T1566"]  # duplicates merged
    assert b["techniques"] == ["T1566.001"]  # revoked relationship and deprecated target ignored
    assert a["aliases"] == ["Alias A1"]
    assert a["description"] == "Group A uses lures. See the report. bold"
    assert [t["shortname"] for t in data["tactics"]] == ["initial-access", "execution"]
    assert data["copyright"].startswith("Copyright")
    assert rejected == 2  # technique without ATT&CK id + non-object


@pytest.mark.parametrize("payload", [[], {"type": "x"}, {"type": "bundle", "objects": []},
                                     {"type": "bundle", "objects": [{"type": "identity"}]}])
def test_attack_rejects_unusable_bundles(payload):
    with pytest.raises(RecordError):
        attack.parse(payload)


def test_kev_validates_and_deduplicates():
    data, rejected = kev.parse(json.loads(load("kev_mini.json")))
    rows = {v["cve"]: v for v in data["vulnerabilities"]}
    assert set(rows) == {"CVE-2021-44228", "CVE-2023-4966"}
    log4j = rows["CVE-2021-44228"]
    assert log4j["date_added"] == "2021-12-10T00:00:00Z"  # earliest listing kept
    assert log4j["ransomware_use"] is True
    assert log4j["cwes"] == ["CWE-20", "CWE-917"]
    assert rejected == 2
    assert data["meta"]["catalog_version"] == "2026.12.11"
    assert data["vulnerabilities"][0]["cve"] == "CVE-2023-4966"  # newest first


def test_kev_rejects_wrong_shape():
    with pytest.raises(RecordError):
        kev.parse({"vulnerabilities": "x"})
    with pytest.raises(RecordError):
        kev.parse({"vulnerabilities": [{"cveID": "nope"}]})


def test_epss_batches_respect_parameter_limit():
    cves = [f"CVE-2024-{i:05d}" for i in range(500)] + ["bogus", "CVE-2024-00001"]
    out = epss.batches(cves)
    assert sum(len(b) for b in out) == 500
    assert all(len(",".join(b)) <= epss.MAX_PARAM for b in out)
    assert epss.batches([]) == []


def test_epss_page_parsing_rejects_out_of_range():
    rows, rejected = epss.parse_page(json.loads(load("epss_page.json")))
    assert rows["CVE-2021-44228"]["epss"] == 0.94458
    assert "CVE-2020-0001" not in rows and rejected == 1
    with pytest.raises(RecordError):
        epss.parse_page({"data": None})
    rows, rejected = epss.parse_page({"data": ["x", {"cve": "nope"}]})
    assert rows == {} and rejected == 2


def test_feodo_merges_ports_and_validates():
    rows, rejected = feodo.parse(json.loads(load("feodo_mini.json")))
    by_ip = {r["value"]: r for r in rows}
    assert set(by_ip) == {"192.0.2.10", "198.51.100.23", "203.0.113.5"}
    one = by_ip["192.0.2.10"]
    assert one["ports"] == [443, 8080] and one["status"] == "online"
    assert one["first_seen"] == "2026-11-20T08:00:00Z" and one["last_online"] == "2026-12-14T00:00:00Z"
    assert one["country"] == "NL" and one["as_number"] == 64500
    other = by_ip["198.51.100.23"]
    assert other["country"] is None and other["as_number"] is None and other["as_name"] is None
    assert by_ip["203.0.113.5"]["ports"] == []
    assert rejected == 2


def test_feodo_rejects_wrong_shape():
    with pytest.raises(RecordError):
        feodo.parse({"ip": 1})
