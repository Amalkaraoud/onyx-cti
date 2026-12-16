from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

from conftest import FakeNet

from onyx_pipeline import SCHEMA_VERSION
from onyx_pipeline.cli import main
from onyx_pipeline.dataset import build
from onyx_pipeline.fetch import Fetcher
from onyx_pipeline.provenance import ALLOWED_HOSTS, KEV, REGISTRY

NOW = datetime(2026, 12, 15, 12, tzinfo=UTC)


def fetcher(routes, **kw):
    return Fetcher(opener=FakeNet(routes), sleep=lambda s: None, min_interval=0, **kw)


def read(path):
    return json.loads(path.read_text())


def test_full_build_writes_consistent_files(tmp_path, routes):
    res = build(tmp_path, fetcher(routes), now=NOW)
    assert res.ok
    m = read(tmp_path / "manifest.json")
    assert m["schema_version"] == SCHEMA_VERSION and m["generated_at"] == "2026-12-15T12:00:00Z"
    status = {s["source"]["id"]: s["status"] for s in m["sources"]}
    assert status == {"mitre-attack": "ok", "cisa-kev": "ok", "first-epss": "ok", "feodotracker": "ok"}
    for name, meta in m["files"].items():
        body = (tmp_path / name).read_bytes()
        assert hashlib.sha256(body).hexdigest() == meta["sha256"]

    cves = {v["cve"]: v for v in read(tmp_path / "cves.json")["vulnerabilities"]}
    assert cves["CVE-2021-44228"]["epss"] == 0.94458

    ind = read(tmp_path / "indicators.json")
    assert ind["available"] is True
    values = [i["value"] for i in ind["indicators"]]
    assert "203.0.113.5" not in values  # first seen after the evaluation time
    top = ind["indicators"][0]
    assert top["value"] == "192.0.2.10" and top["score"]["independent_lineages"] == ["abuse_ch_feodo"]
    assert top["observations"][0]["reference"].startswith("https://feodotracker.abuse.ch/browse/host/")

    conv = read(tmp_path / "convergence.json")
    assert conv["nearest"]["G0001"][0]["id"] == "G0002" and conv["caveat"]

    sc = read(tmp_path / "scenarios.json")
    assert sc["synthetic"] is True and len(sc["scenarios"]) == 2


def test_build_is_deterministic(tmp_path, routes):
    a = build(tmp_path / "a", fetcher(routes), now=NOW)
    b = build(tmp_path / "b", fetcher(routes), now=NOW)
    files_a = {k: v["sha256"] for k, v in a.manifest["files"].items()}
    files_b = {k: v["sha256"] for k, v in b.manifest["files"].items()}
    assert files_a == files_b


def test_scenarios_show_the_promised_effects(tmp_path, routes):
    build(tmp_path, fetcher(routes), now=NOW)
    sc = {s["id"]: s for s in read(tmp_path / "scenarios.json")["scenarios"]}
    a, b = sc["same-start-divergent"]["indicators"]
    assert a["timeline"][0]["composite"] == b["timeline"][0]["composite"]
    assert a["final"]["composite"] - b["final"]["composite"] > 0.25
    assert b["final"]["contradicting_lineages"] == ["demo-vendor-review"]
    copies, indep = sc["copies-vs-independent"]["indicators"]
    assert copies["naive_mentions"] > indep["naive_mentions"]
    assert len(copies["final"]["independent_lineages"]) == 1
    assert len(copies["final"]["copies_ignored"]) == 4
    assert indep["final"]["composite"] > copies["final"]["composite"]
    for s in sc.values():
        for i in s["indicators"]:
            assert i["label"].startswith(("192.0.2.", "198.51.100.", "203.0.113."))  # RFC 5737 only


def test_unavailable_sources_are_reported_not_hidden(tmp_path, routes):
    del routes["/downloads/ipblocklist.json"]
    routes["/data/v1/epss"] = b"not json"
    res = build(tmp_path, fetcher(routes, retries=0), now=NOW)
    status = {r.source.id: r for r in res.runs}
    assert status["feodotracker"].status == "unavailable" and "404" in status["feodotracker"].detail
    assert status["first-epss"].status == "unavailable"
    assert res.ok  # ATT&CK and KEV are enough for a usable edition
    ind = read(tmp_path / "indicators.json")
    assert ind == {"available": False, "evaluated_at": "2026-12-15T12:00:00Z", "indicators": []}
    cve = read(tmp_path / "cves.json")["vulnerabilities"][0]
    assert cve["epss"] is None


def test_core_source_failure_is_not_ok(tmp_path, routes):
    del routes["/cisagov/kev-data/main/known_exploited_vulnerabilities.json"]
    res = build(tmp_path, fetcher(routes, retries=0), now=NOW)
    assert not res.ok
    epss_run = next(r for r in res.runs if r.source.id == "first-epss")
    assert epss_run.status == "skipped"
    assert not (tmp_path / "cves.json").exists()


def test_skipped_sources(tmp_path, routes):
    net = FakeNet(routes)
    res = build(tmp_path, Fetcher(opener=net, min_interval=0), now=NOW, sources=frozenset({"cisa-kev"}))
    assert {r.source.id: r.status for r in res.runs}["mitre-attack"] == "skipped"
    assert all("kev-data" in c for c in net.calls)


def test_registry_hosts_are_all_allowlisted():
    from urllib.parse import urlsplit

    for info in REGISTRY.values():
        assert urlsplit(info.url).hostname in ALLOWED_HOSTS
        assert info.republish and info.terms_checked_on and info.attribution


def test_cli_offline_build_from_seeded_files(tmp_path, capsys):
    fixtures = __import__("conftest").FIXTURES
    out = tmp_path / "out"
    code = main(
        [
            "build",
            "--out",
            str(out),
            "--cache",
            str(tmp_path / "cache"),
            "--offline",
            "--now",
            "2026-12-15T12:00:00Z",
            "--seed",
            f"mitre-attack={fixtures / 'attack_mini.json'}",
            "--seed",
            f"cisa-kev={fixtures / 'kev_mini.json'}",
            "--seed",
            f"feodotracker={fixtures / 'feodo_mini.json'}",
            "--strict",
        ]
    )
    assert code == 0
    text = capsys.readouterr().out
    assert "cisa-kev" in text and "first-epss     unavailable" in text
    assert (out / "manifest.json").exists()


def test_cli_strict_fails_without_core_sources(tmp_path):
    code = main(["build", "--out", str(tmp_path / "o"), "--cache", str(tmp_path / "c"), "--offline", "--strict"])
    assert code == 2


def test_cli_rejects_bad_arguments(tmp_path):
    import pytest

    with pytest.raises(SystemExit):
        main(["build", "--out", str(tmp_path), "--sources", "nope"])
    with pytest.raises(SystemExit):
        main(["build", "--out", str(tmp_path), "--seed", "nope=x"])
    assert KEV.id in REGISTRY
