"""Behavioral similarity between threat actors, with frequency weighting.

Plain Jaccard treats every ATT&CK technique alike. Techniques that nearly every
group uses (PowerShell, spearphishing attachment, ingress tool transfer) then
dominate the overlap and make unrelated groups look alike. Weighting each
technique by its inverse document frequency across the compared groups (IDF,
as in information retrieval) gives more weight to rare, distinctive techniques.

Similarity is never evidence of attribution: two groups can share techniques
because they buy the same tooling, because one copies the other's public
tradecraft, or simply because one is better documented. Every result carries
that caveat, and a coverage warning when either profile is small.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

MIN_PROFILE_SIZE = 10

CAVEAT = (
    "Behavioral similarity is not attribution. Shared techniques can come from shared "
    "tooling, imitation of public tradecraft or uneven documentation."
)


def parent(technique: str) -> str:
    return technique.split(".", 1)[0]


def normalise(techniques: Iterable[str], level: str = "technique") -> set[str]:
    ids = {str(t).strip().upper() for t in techniques if str(t).strip()}
    return {parent(t) for t in ids} if level == "parent" else ids


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def idf_weights(profiles: Mapping[str, set[str]]) -> dict[str, float]:
    """Smoothed IDF: w(t) = ln((N + 1) / (df(t) + 1)) + 1, always > 0."""
    n = len(profiles)
    df: dict[str, int] = {}
    for techniques in profiles.values():
        for t in techniques:
            df[t] = df.get(t, 0) + 1
    return {t: math.log((n + 1) / (c + 1)) + 1.0 for t, c in df.items()}


def weighted_jaccard(a: set[str], b: set[str], weights: Mapping[str, float]) -> float:
    union = a | b
    if not a or not b or not union:
        return 0.0
    num = sum(weights.get(t, 1.0) for t in a & b)
    den = sum(weights.get(t, 1.0) for t in union)
    return num / den if den else 0.0


@dataclass
class Similarity:
    a: str
    b: str
    jaccard: float
    weighted: float
    shared: list[str]
    distinctive_shared: list[str]
    only_a: int
    only_b: int
    warnings: list[str] = field(default_factory=list)
    caveat: str = CAVEAT


def compare(
    a: str,
    b: str,
    profiles: Mapping[str, set[str]],
    weights: Mapping[str, float] | None = None,
) -> Similarity:
    if a not in profiles or b not in profiles:
        raise KeyError("unknown actor")
    weights = weights if weights is not None else idf_weights(profiles)
    sa, sb = profiles[a], profiles[b]
    shared = sorted(sa & sb)
    # "Distinctive" = shared techniques used by at most a quarter of the groups
    # (and never fewer than the two groups being compared).
    n = len(profiles)
    cut = math.log((n + 1) / (max(2, n // 4) + 1)) + 1.0
    distinctive = sorted(
        (t for t in shared if weights.get(t, 1.0) >= cut), key=lambda t: -weights.get(t, 1.0)
    )
    warnings = []
    for name, s in ((a, sa), (b, sb)):
        if len(s) < MIN_PROFILE_SIZE:
            warnings.append(
                f"{name} has only {len(s)} documented techniques; similarity is unreliable."
            )
    return Similarity(
        a=a,
        b=b,
        jaccard=round(jaccard(sa, sb), 4),
        weighted=round(weighted_jaccard(sa, sb, weights), 4),
        shared=shared,
        distinctive_shared=distinctive,
        only_a=len(sa - sb),
        only_b=len(sb - sa),
        warnings=warnings,
    )


def matrix(profiles: Mapping[str, set[str]], weighted: bool = True) -> dict[str, dict[str, float]]:
    weights = idf_weights(profiles)
    names = sorted(profiles)
    out: dict[str, dict[str, float]] = {}
    for x in names:
        out[x] = {}
        for y in names:
            if weighted:
                out[x][y] = round(weighted_jaccard(profiles[x], profiles[y], weights), 4)
            else:
                out[x][y] = round(jaccard(profiles[x], profiles[y]), 4)
    return out


def nearest(actor: str, profiles: Mapping[str, set[str]], top: int = 5) -> list[Similarity]:
    weights = idf_weights(profiles)
    results = [compare(actor, other, profiles, weights) for other in profiles if other != actor]
    results.sort(key=lambda s: (-s.weighted, -s.jaccard, s.b))
    return results[:top]
