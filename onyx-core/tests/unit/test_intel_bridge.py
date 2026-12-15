import json

import pytest

from onyx_core.intel.bridge import MAX_OBSERVATIONS, handle

NOW = "2026-12-15T12:00:00Z"
OBS = [
    {
        "source": "abuse_ch_feodo",
        "first_seen": "2026-12-14T00:00:00Z",
        "last_seen": "2026-12-14T00:00:00Z",
    },
    {"source": "firehol", "upstream": "abuse_ch_feodo", "published": "2026-12-14T06:00:00Z"},
]


def call(**req):
    return json.loads(handle(json.dumps(req)))


def test_version():
    assert call(op="version")["result"]["algorithm_version"]


def test_score_matches_engine_and_counts_copies():
    r = call(op="score", type="ipv4", observations=OBS, now=NOW)
    assert r["ok"]
    res = r["result"]
    assert res["independent_lineages"] == ["abuse_ch_feodo"] and res["copies_ignored"] == [
        "firehol"
    ]
    assert res["naive_mentions"] == 2


def test_score_what_if_options():
    base = call(op="score", type="ipv4", observations=OBS, now=NOW)["result"]["composite"]
    hi = call(
        op="score",
        type="ipv4",
        observations=OBS,
        now=NOW,
        analyst=95,
        context=0.9,
        half_life_hours=168,
    )["result"]
    assert hi["composite"] > base


def test_timeline():
    r = call(op="timeline", type="ipv4", observations=OBS, end=NOW, step_hours=6)
    assert r["ok"] and len(r["result"]["points"]) >= 6


def test_compare():
    profiles = {"A": ["T1566.001", "T1059"], "B": ["T1566.002", "T1059"], "C": ["T1110"]}
    r = call(op="compare", a="A", b="B", profiles=profiles, level="parent")["result"]
    assert r["jaccard"] == 1.0 and "not attribution" in r["caveat"].lower()


@pytest.mark.parametrize(
    "req,msg",
    [
        ({"op": "nope"}, "unknown op"),
        ({"op": "score", "type": "exe", "observations": OBS}, "type must be"),
        ({"op": "score", "type": "ipv4", "observations": []}, "non-empty"),
        ({"op": "score", "type": "ipv4", "observations": ["x"]}, "object"),
        (
            {"op": "score", "type": "ipv4", "observations": OBS * (MAX_OBSERVATIONS // 2 + 1)},
            "at most",
        ),
        ({"op": "score", "type": "ipv4", "observations": OBS, "analyst": 101}, "0-100"),
        (
            {"op": "score", "type": "ipv4", "observations": OBS, "half_life_hours": 0.5},
            "half_life_hours",
        ),
        (
            {"op": "score", "type": "ipv4", "observations": OBS, "half_life_hours": "soon"},
            "half_life_hours",
        ),
        (
            {"op": "score", "type": "ipv4", "observations": [{"source": "a", "grade": "Z"}]},
            "grade",
        ),
        (
            {"op": "score", "type": "ipv4", "observations": [{"source": "a", "verdict": "maybe"}]},
            "verdict",
        ),
        ({"op": "timeline", "type": "ipv4", "observations": OBS, "step_hours": 0.1}, "step_hours"),
        ({"op": "compare", "a": "A", "b": "Z", "profiles": {"A": ["T1"]}}, "unknown group"),
        ({"op": "compare", "a": "A", "b": "A", "profiles": {"A": "T1"}}, "list"),
        ({"op": "compare", "a": "A", "b": "A", "profiles": {}}, "profiles"),
        ({"op": "compare", "a": "A", "b": "A", "profiles": {"A": ["T1"]}, "level": "x"}, "level"),
    ],
)
def test_errors_are_returned_not_raised(req, msg):
    r = call(**req)
    assert r["ok"] is False and msg in r["error"]


def test_malformed_json():
    assert json.loads(handle("[1"))["ok"] is False
    assert json.loads(handle("[1]"))["ok"] is False
