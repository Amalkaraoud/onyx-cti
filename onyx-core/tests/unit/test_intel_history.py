import pytest

from onyx_core.intel.history import MAX_POINTS, score_timeline

OBS = [
    {
        "source": "abuse_ch_feodo",
        "first_seen": "2026-12-01T00:00:00Z",
        "last_seen": "2026-12-01T00:00:00Z",
        "published": "2026-12-01T00:00:00Z",
    },
    {"source": "mirror", "upstream": "abuse_ch_feodo", "published": "2026-12-03T00:00:00Z"},
    {
        "source": "otx_alienvault",
        "first_seen": "2026-12-05T00:00:00Z",
        "published": "2026-12-05T00:00:00Z",
    },
    {"source": "otx_alienvault", "verdict": "false_positive", "published": "2026-12-08T00:00:00Z"},
]


def test_timeline_explains_each_event():
    pts = score_timeline(
        "ipv4",
        OBS,
        end="2026-12-10T00:00:00Z",
        step_hours=24,
        decay_profile={"host_type": "dedicated_criminal"},
    )
    by_time = {p.at: p for p in pts}
    assert by_time["2026-12-01T00:00:00Z"].reasons == ["First report."]
    assert any("Republished by mirror" in r for r in by_time["2026-12-03T00:00:00Z"].reasons)
    assert any(
        "Independent confirmation from otx_alienvault" in r
        for r in by_time["2026-12-05T00:00:00Z"].reasons
    )
    assert by_time["2026-12-05T00:00:00Z"].composite > by_time["2026-12-04T00:00:00Z"].composite
    assert any("Disputed by otx_alienvault" in r for r in by_time["2026-12-08T00:00:00Z"].reasons)
    assert by_time["2026-12-08T00:00:00Z"].composite < by_time["2026-12-07T00:00:00Z"].composite
    assert pts[-1].to_dict()["at"] == "2026-12-10T00:00:00Z"


def test_timeline_bounds_and_errors():
    pts = score_timeline("ipv4", OBS[:1], end="2028-12-01T00:00:00Z", step_hours=1)
    assert len(pts) <= MAX_POINTS
    with pytest.raises(ValueError):
        score_timeline("ipv4", [{"source": "x"}], end="2026-12-10T00:00:00Z")
    with pytest.raises(ValueError):
        score_timeline("ipv4", OBS, step_hours=0)
