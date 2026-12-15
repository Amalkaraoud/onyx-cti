"""Parameters and building blocks of the public scoring model (algorithm 3.0.0).

Standard library only, so the same file runs on the server and in the browser.

This module is self-contained on purpose. The public edition must not depend on
the full platform's original engines (``onyx_core.services.decay_engine`` and
``onyx_core.services.confidence_composite``), so it defines its own, smaller set
of parameters, each with the reason it was chosen. The full platform keeps using
the original engines.

Every value here is a documented modelling choice, not a measured or calibrated
quantity. ``docs/methodology.md`` explains each one.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# ── Freshness ────────────────────────────────────────────────────────────────
#
# freshness(t) = 2 ** (-t / half_life), i.e. the value halves every half-life.
# One half-life per indicator family. Network infrastructure changes hands fast;
# file identities and vulnerabilities do not.

HALF_LIFE_HOURS: dict[str, float] = {
    # Addresses are reassigned, cleaned or abandoned within days; block lists of
    # command-and-control servers remove offline entries quickly.
    "ipv4": 72.0,
    "ipv6": 72.0,
    # Paths on a host rotate at least as fast as the host itself.
    "url": 72.0,
    # A registered domain usually lives for weeks, until it is suspended or expires.
    "domain": 14 * 24.0,
    # Addresses used for phishing are burned within weeks.
    "email": 30 * 24.0,
    # A TLS client fingerprint follows a software build, which changes in months.
    "ja3": 90 * 24.0,
    # A file hash names the same bytes forever; relevance fades slowly.
    "sha256": 365 * 24.0,
    "sha1": 365 * 24.0,
    "md5": 365 * 24.0,
    # Old vulnerabilities keep being exploited for years.
    "cve": 365 * 24.0,
}

# A file or a vulnerability does not stop existing: freshness never drops below
# this floor, so old records stay findable for retrospective searches.
PERSISTENT_TYPES = frozenset({"sha256", "sha1", "md5", "cve"})
PERSISTENT_FLOOR = 0.25

# Bounds for a caller-supplied half-life (one hour to one year).
MIN_HALF_LIFE_HOURS = 1.0
MAX_HALF_LIFE_HOURS = 365 * 24.0


def freshness(indicator_type: str, hours: float, half_life_hours: float | None = None) -> float:
    """Freshness in [0, 1] after ``hours`` without a new observation.

    Negative elapsed time (clock skew) counts as zero. Non-finite input and
    unknown types are rejected.
    """
    if indicator_type not in HALF_LIFE_HOURS:
        raise ValueError(f"unsupported indicator type {indicator_type!r}")
    if not math.isfinite(hours):
        raise ValueError("elapsed time must be a finite number")
    half = HALF_LIFE_HOURS[indicator_type] if half_life_hours is None else float(half_life_hours)
    if not math.isfinite(half) or not MIN_HALF_LIFE_HOURS <= half <= MAX_HALF_LIFE_HOURS:
        raise ValueError("half-life must be between 1 hour and 1 year")
    value = math.pow(2.0, -max(0.0, hours) / half)
    if indicator_type in PERSISTENT_TYPES:
        value = max(PERSISTENT_FLOOR, value)
    return value


# States are defined by how many half-lives have passed, so they mean the same
# thing for every indicator family:
#   valid      less than half a half-life       (freshness above 2**-0.5 = 0.707)
#   degrading  less than 1.5 half-lives          (above 2**-1.5 = 0.354)
#   stale      less than 4 half-lives            (above 2**-4   = 0.0625)
#   obsolete   beyond that
STATE_THRESHOLDS: tuple[tuple[str, float], ...] = (
    ("valid", 2.0**-0.5),
    ("degrading", 2.0**-1.5),
    ("stale", 2.0**-4),
)


def freshness_state(value: float) -> str:
    for name, above in STATE_THRESHOLDS:
        if value > above:
            return name
    return "obsolete"


# ── Source reliability ───────────────────────────────────────────────────────
#
# Reliability follows the six source grades of the Admiralty (NATO) system,
# which analysts already use: A completely reliable ... F cannot be judged.
# ONYX does not rate commercial vendors; it only grades the sources that the
# public edition actually uses. Any other source is graded F unless the caller
# states a grade on the observation.

GRADE_RELIABILITY: dict[str, float] = {
    "A": 0.90,  # completely reliable: authoritative publisher of the data
    "B": 0.75,  # usually reliable: established curated feed
    "C": 0.60,  # fairly reliable
    "D": 0.45,  # not usually reliable
    "E": 0.30,  # unreliable
    "F": 0.20,  # reliability cannot be judged
}
DEFAULT_GRADE = "F"

SOURCE_GRADES: dict[str, str] = {
    # Open sources of the public dataset.
    "mitre_attack": "A",
    "cisa_kev": "A",
    "abuse_ch_feodo": "B",
    # Fictional sources of the synthetic Signal Lab scenarios. These names are
    # invented and refer to no real organisation.
    "demo-national-cert": "A",
    "demo-sector-isac": "B",
    "demo-sandbox-lab": "B",
    "demo-honeypot-net": "C",
    "demo-vendor-review": "B",
    "demo-community-list": "C",
    "demo-aggregator-1": "E",
    "demo-aggregator-2": "E",
    "demo-aggregator-3": "E",
    "demo-aggregator-4": "E",
}


def source_grade(source: str, grade: str | None = None) -> str:
    """The grade stated on the observation, else the registry, else F."""
    if grade is not None:
        g = str(grade).strip().upper()
        if g not in GRADE_RELIABILITY:
            raise ValueError("grade must be one of A, B, C, D, E, F")
        return g
    return SOURCE_GRADES.get(source.strip().lower(), DEFAULT_GRADE)


def reliability(source: str, grade: str | None = None) -> float:
    return GRADE_RELIABILITY[source_grade(source, grade)]


# ── Corroboration ────────────────────────────────────────────────────────────
#
# Each additional independent lineage halves the remaining doubt:
#   1 lineage 0.50, 2 lineages 0.75, 3 lineages 0.875, 4 lineages 0.9375.
# Copies never reach this function: they are merged into their lineage first.


def corroboration(independent_lineages: int) -> float:
    if independent_lineages <= 0:
        return 0.0
    return 1.0 - 0.5**independent_lineages


# ── Context ──────────────────────────────────────────────────────────────────
#
# Without information about the organisation, relevance is neither high nor low.
CONTEXT_PRIOR = 0.50


# ── Weights ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Weights:
    """Weights of the five factors; they must sum to 1.

    Independent corroboration weighs as much as freshness because counting
    lineages, not mentions, is what this model is for. Context weighs less
    because the public edition has no organisation to compare against.
    """

    source: float = 0.30
    corroboration: float = 0.25
    freshness: float = 0.25
    context: float = 0.10
    analyst: float = 0.10

    def __post_init__(self) -> None:
        values = (self.source, self.corroboration, self.freshness, self.context, self.analyst)
        if any(not math.isfinite(v) or v < 0 for v in values):
            raise ValueError("weights must be finite and non-negative")
        if abs(sum(values) - 1.0) > 1e-6:
            raise ValueError(f"weights must sum to 1.0, got {sum(values):.4f}")
        if self.analyst >= 1.0:
            raise ValueError("analyst weight must be below 1.0")


def effective_weights(weights: Weights, analyst_present: bool) -> dict[str, float]:
    """Weights actually applied; without an analyst decision its weight is
    shared among the other factors in proportion to their own weights."""
    base = {
        "source": weights.source,
        "corroboration": weights.corroboration,
        "freshness": weights.freshness,
        "context": weights.context,
        "analyst": weights.analyst,
    }
    if analyst_present:
        return base
    rest = 1.0 - weights.analyst
    return {k: (0.0 if k == "analyst" else v / rest) for k, v in base.items()}
