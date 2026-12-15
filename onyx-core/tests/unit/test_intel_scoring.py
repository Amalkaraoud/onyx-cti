"""Version 2 scoring: lineage, observation time, contradictions, reproducibility."""

from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from onyx_core.intel.scoring import (
    ALGORITHM_VERSION,
    AnalystDecision,
    Observation,
    explain_change,
    naive_corroboration_count,
    score_indicator,
)
from onyx_core.services.confidence_composite import ConfidenceWeights

NOW = "2026-12-15T00:00:00Z"


def o(**kw):
    return Observation.build(**kw)


def test_copies_do_not_count_as_corroboration():
    original = o(source="abuse_ch_feodo", last_seen="2026-12-14T00:00:00Z")
    copies = [
        o(source=f"mirror_{i}", upstream="abuse_ch_feodo", published="2026-12-14T06:00:00Z")
        for i in range(9)
    ]
    alone = score_indicator("ipv4", [original], now=NOW)
    with_copies = score_indicator("ipv4", [original, *copies], now=NOW)
    assert naive_corroboration_count([original, *copies]) == 10
    assert with_copies.independent_lineages == ["abuse_ch_feodo"]
    assert len(with_copies.copies_ignored) == 9
    assert with_copies.composite == pytest.approx(alone.composite)


def test_independent_source_raises_score():
    a = o(source="abuse_ch_feodo", last_seen="2026-12-14T00:00:00Z")
    b = o(source="otx_alienvault", last_seen="2026-12-14T00:00:00Z")
    assert (
        score_indicator("ipv4", [a, b], now=NOW).composite
        > score_indicator("ipv4", [a], now=NOW).composite
    )


def test_republication_does_not_refresh():
    old = o(
        source="abuse_ch_urlhaus",
        first_seen="2026-10-01T00:00:00Z",
        last_seen="2026-10-02T00:00:00Z",
    )
    repub = o(source="aggregator", upstream="abuse_ch_urlhaus", published="2026-12-14T00:00:00Z")
    before = score_indicator("url", [old], now=NOW)
    after = score_indicator("url", [old, repub], now=NOW)
    assert after.reference_time == "2026-10-02T00:00:00Z"
    assert after.freshness == before.freshness
    assert after.state == "obsolete"


def test_publication_fallback_uses_earliest_in_lineage_and_flags_it():
    a = o(source="cisa_advisory", published="2026-12-01T00:00:00Z")
    copy = o(source="newsletter", upstream="cisa_advisory", published="2026-12-14T00:00:00Z")
    r = score_indicator("domain", [a, copy], now=NOW)
    assert r.time_basis == "published"
    assert r.reference_time == "2026-12-01T00:00:00Z"
    assert any("publication" in u for u in r.uncertainty_reasons)


def test_no_timestamp_means_zero_freshness():
    r = score_indicator("domain", [o(source="cisa_advisory")], now=NOW)
    assert r.time_basis == "unknown" and r.freshness == 0.0


def test_contradiction_lowers_score_and_widens_band():
    a = o(source="abuse_ch_feodo", last_seen="2026-12-14T00:00:00Z")
    b = o(source="otx_alienvault", last_seen="2026-12-14T00:00:00Z")
    fp = o(source="otx_alienvault", verdict="false_positive", published="2026-12-14T12:00:00Z")
    base = score_indicator("ipv4", [a, b], now=NOW)
    disputed = score_indicator("ipv4", [a, b, fp], now=NOW)
    assert disputed.contradicting_lineages == ["otx_alienvault"]
    assert disputed.composite < base.composite
    assert (disputed.band[1] - disputed.band[0]) > (base.band[1] - base.band[0])
    assert any("Disputed" in r for r in explain_change(base, disputed))


def test_all_lineages_retracted_gives_zero():
    a = o(
        source="abuse_ch_feodo", last_seen="2026-12-10T00:00:00Z", published="2026-12-10T00:00:00Z"
    )
    r = o(source="abuse_ch_feodo", verdict="retracted", published="2026-12-12T00:00:00Z")
    res = score_indicator("ipv4", [a, r], now=NOW)
    assert res.composite == 0.0 and res.state == "contested"


def test_future_statements_are_ignored_and_future_timestamps_warn():
    future_pub = o(
        source="otx_alienvault", last_seen="2026-12-20T00:00:00Z", published="2026-12-20T00:00:00Z"
    )
    a = o(source="abuse_ch_feodo", last_seen="2026-12-14T00:00:00Z")
    r = score_indicator("ipv4", [a, future_pub], now=NOW)
    assert r.independent_lineages == ["abuse_ch_feodo"]
    skew = o(
        source="abuse_ch_feodo", last_seen="2026-12-16T00:00:00Z", published="2026-12-14T23:00:00Z"
    )
    r2 = score_indicator("ipv4", [skew], now=NOW)
    assert r2.freshness == 1.0 and r2.warnings


def test_analyst_decision_is_weighted_and_narrows_band():
    a = o(source="unknown_feed", last_seen="2026-12-14T00:00:00Z")
    plain = score_indicator("url", [a], now=NOW)
    high = score_indicator("url", [a], now=NOW, analyst=AnalystDecision(95, "confirmed in sandbox"))
    low = score_indicator("url", [a], now=NOW, analyst=AnalystDecision(5))
    assert high.composite > plain.composite > low.composite
    assert (high.band[1] - high.band[0]) < (plain.band[1] - plain.band[0])
    assert any("not in the reliability table" in u for u in plain.uncertainty_reasons)
    with pytest.raises(ValueError):
        AnalystDecision(101)


def test_contributions_sum_to_composite_and_weights_sum_to_one():
    a = o(source="cisa_advisory", last_seen="2026-12-13T00:00:00Z")
    r = score_indicator(
        "domain", [a], now=NOW, context_relevance=0.9, context_reason="Targets our sector"
    )
    assert sum(f.contribution for f in r.factors) == pytest.approx(r.composite, abs=2e-3)
    assert sum(f.weight for f in r.factors) == pytest.approx(1.0, abs=1e-3)
    assert r.algorithm_version == ALGORITHM_VERSION
    assert "not a probability" in r.summary


def test_reproducible_digest():
    obs = [{"source": "abuse_ch_feodo", "last_seen": "2026-12-14T00:00:00Z"}]
    r1 = score_indicator("ipv4", obs, now=NOW)
    r2 = score_indicator("ipv4", list(reversed(obs)), now=NOW)
    r3 = score_indicator("ipv4", obs, now="2026-12-16T00:00:00Z")
    assert r1.inputs_digest == r2.inputs_digest and r1.composite == r2.composite
    assert r1.inputs_digest != r3.inputs_digest


def test_validation_errors():
    with pytest.raises(ValueError):
        score_indicator("ipv4", [], now=NOW)
    with pytest.raises(ValueError):
        Observation.build(source="", last_seen=NOW)
    with pytest.raises(ValueError):
        Observation.build(source="x", verdict="maybe")
    with pytest.raises(ValueError):
        Observation.build(source="x", last_seen="not-a-date")
    with pytest.raises(ValueError):
        score_indicator("ipv4", [o(source="x", published="2027-01-01T00:00:00Z")], now=NOW)


def test_naive_datetimes_are_utc_and_custom_weights():
    naive = datetime(2026, 12, 14)
    r = score_indicator(
        "ipv4",
        [Observation.build(source="spamhaus", last_seen=naive)],
        now=datetime(2026, 12, 15),
        weights=ConfidenceWeights(0.2, 0.2, 0.4, 0.1, 0.1),
    )
    assert r.reference_time == "2026-12-14T00:00:00Z"
    assert r.to_dict()["band"][0] <= r.composite


@settings(max_examples=150, deadline=None)
@given(
    hours=st.floats(min_value=0, max_value=24 * 800, allow_nan=False),
    n=st.integers(min_value=1, max_value=8),
    copies=st.integers(min_value=0, max_value=6),
    t=st.sampled_from(["ipv4", "domain", "url", "sha256", "ja3", "cve"]),
)
def test_properties(hours, n, copies, t):
    now = datetime(2026, 12, 15, tzinfo=UTC)
    seen = now - timedelta(hours=hours)
    sources = [
        "abuse_ch_feodo",
        "otx_alienvault",
        "spamhaus",
        "circl_misp",
        "virustotal",
        "abuseipdb",
        "openphish",
        "cisa_advisory",
    ][:n]
    obs = [o(source=s, last_seen=seen) for s in sources]
    obs += [o(source=f"copy{i}", upstream=sources[0], published=seen) for i in range(copies)]
    r = score_indicator(t, obs, now=now)
    assert 0.0 <= r.band[0] <= r.composite <= r.band[1] <= 1.0
    assert len(r.independent_lineages) == n
    # More elapsed time can never increase the score.
    later = score_indicator(t, obs, now=now + timedelta(days=30))
    assert later.composite <= r.composite + 1e-9
