"""Parameters of the public scoring model (algorithm 3.0.0)."""

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from onyx_core.intel import model


@pytest.mark.parametrize("kind", sorted(model.HALF_LIFE_HOURS))
def test_freshness_halves_every_half_life(kind):
    half = model.HALF_LIFE_HOURS[kind]
    assert model.freshness(kind, 0) == 1.0
    expected = max(0.5, model.PERSISTENT_FLOOR) if kind in model.PERSISTENT_TYPES else 0.5
    assert math.isclose(model.freshness(kind, half), expected)


def test_persistent_types_keep_a_floor_and_others_do_not():
    assert model.freshness("sha256", 10 * 365 * 24) == model.PERSISTENT_FLOOR
    assert model.freshness("cve", 10 * 365 * 24) == model.PERSISTENT_FLOOR
    assert model.freshness("ipv4", 1000) < 0.001


def test_clock_skew_counts_as_zero_and_bad_input_is_refused():
    assert model.freshness("ipv4", -5) == 1.0
    with pytest.raises(ValueError):
        model.freshness("ipv4", float("nan"))
    with pytest.raises(ValueError):
        model.freshness("printer", 1)
    with pytest.raises(ValueError):
        model.freshness("ipv4", 1, half_life_hours=0.5)
    with pytest.raises(ValueError):
        model.freshness("ipv4", 1, half_life_hours=float("inf"))


def test_custom_half_life_overrides_the_family_default():
    assert math.isclose(model.freshness("ipv4", 24, half_life_hours=24), 0.5)


@given(
    st.sampled_from(sorted(model.HALF_LIFE_HOURS)),
    st.floats(min_value=-1e6, max_value=1e7, allow_nan=False),
    st.floats(min_value=0, max_value=1e6, allow_nan=False),
    st.one_of(st.none(), st.floats(min_value=1, max_value=8760, allow_nan=False)),
)
def test_freshness_is_bounded_and_never_rises_with_time(kind, hours, more, half_life):
    value = model.freshness(kind, hours, half_life)
    assert 0.0 <= value <= 1.0
    assert model.freshness(kind, hours + more, half_life) <= value
    if kind in model.PERSISTENT_TYPES:
        assert value >= model.PERSISTENT_FLOOR


def test_states_follow_elapsed_half_lives():
    def state_after(half_lives):
        return model.freshness_state(model.freshness("ipv4", half_lives * 72))

    assert state_after(0.4) == "valid"
    assert state_after(1.0) == "degrading"
    assert state_after(3.0) == "stale"
    assert state_after(5.0) == "obsolete"


def test_grades_registry_and_explicit_grade():
    assert model.source_grade("cisa_kev") == "A"
    assert model.source_grade("ABUSE_CH_FEODO ") == "B"
    assert model.source_grade("someone-else") == "F"
    assert model.source_grade("someone-else", "c") == "C"
    assert model.reliability("someone-else") == model.GRADE_RELIABILITY["F"]
    with pytest.raises(ValueError):
        model.source_grade("x", "Z")


def test_grades_are_ordered():
    values = [model.GRADE_RELIABILITY[g] for g in "ABCDEF"]
    assert values == sorted(values, reverse=True)


def test_fictional_demo_sources_are_marked_as_such():
    demo = [
        k for k in model.SOURCE_GRADES if k not in {"mitre_attack", "cisa_kev", "abuse_ch_feodo"}
    ]
    assert demo and all(k.startswith("demo-") for k in demo)


def test_corroboration_halves_remaining_doubt():
    assert model.corroboration(0) == 0.0
    assert model.corroboration(-3) == 0.0
    assert [model.corroboration(n) for n in (1, 2, 3)] == [0.5, 0.75, 0.875]


def test_weights_validation_and_redistribution():
    w = model.Weights()
    eff = model.effective_weights(w, analyst_present=False)
    assert eff["analyst"] == 0.0 and math.isclose(sum(eff.values()), 1.0)
    assert model.effective_weights(w, analyst_present=True)["analyst"] == w.analyst
    with pytest.raises(ValueError):
        model.Weights(0.5, 0.5, 0.5, 0.0, 0.0)
    with pytest.raises(ValueError):
        model.Weights(-0.1, 0.5, 0.3, 0.2, 0.1)
    with pytest.raises(ValueError):
        model.Weights(0.0, 0.0, 0.0, 0.0, 1.0)
