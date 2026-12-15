from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from onyx_pipeline.validate import RecordError, prose, text, unit_float, utc_iso


def test_text_strips_controls_and_bidi_overrides():
    assert text("ab\u0000c\u202e d \u0007") == "abc d"


def test_text_required_and_type_checks():
    with pytest.raises(RecordError):
        text(None, required=True)
    with pytest.raises(RecordError):
        text("   ", required=True)
    with pytest.raises(RecordError):
        text(42)
    assert text(None) == ""


@given(st.text(max_size=300), st.integers(min_value=2, max_value=120))
def test_text_is_bounded_and_clean(value, limit):
    out = text(value, limit)
    assert len(out) <= limit
    assert not any(ord(c) < 9 or 13 < ord(c) < 32 for c in out)


def test_prose_removes_citations_links_and_markup():
    raw = "Uses lures.(Citation: X 2020) See [report](https://e.org/r). <script>x</script>done"
    assert prose(raw) == "Uses lures. See report. xdone"
    long = "word " * 400
    assert prose(long, 50).endswith("…") and len(prose(long, 50)) <= 51


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("2026-12-01", "2026-12-01T00:00:00Z"),
        ("2026-12-01 10:30:00", "2026-12-01T10:30:00Z"),
        ("2026-12-01 10:30:00 UTC", "2026-12-01T10:30:00Z"),
        ("2026-12-01T10:30:00.123Z", "2026-12-01T10:30:00Z"),
        ("2026-12-01T11:30:00+01:00", "2026-12-01T10:30:00Z"),
        (None, None),
        ("", None),
    ],
)
def test_utc_iso_formats(raw, expected):
    assert utc_iso(raw) == expected


@pytest.mark.parametrize("raw", ["yesterday", "1800-01-01", 20260101, "x" * 50])
def test_utc_iso_rejects_bad_values(raw):
    with pytest.raises(RecordError):
        utc_iso(raw)


def test_utc_iso_required():
    with pytest.raises(RecordError):
        utc_iso(None, required=True)


@given(
    st.datetimes(
        min_value=__import__("datetime").datetime(1991, 1, 1), max_value=__import__("datetime").datetime(2099, 1, 1)
    )
)
def test_utc_iso_round_trip(dt):
    s = dt.replace(microsecond=0).isoformat()
    assert utc_iso(s) == s + "Z"


def test_unit_float():
    assert unit_float("0.123456789", field="x") == 0.12346
    for bad in ("1.5", "-0.1", "nan?", None):
        with pytest.raises(RecordError):
            unit_float(bad, field="x")
