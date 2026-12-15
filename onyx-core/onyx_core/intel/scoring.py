"""Explainable indicator scoring, algorithm 3.0.0 (standard library only).

This module turns a set of *observations* of one indicator into a score that an
analyst can audit. Its parameters (half-lives, source grades, corroboration
curve, weights) live in :mod:`onyx_core.intel.model`; it does not import the full
platform's original engines.

How evidence is handled:

1. **Observation time, not publication time.** Freshness is computed from the
   most recent time a source says it *observed* the indicator. A feed that merely
   republishes an old indicator does not make it fresh again. Publication dates
   are used only when no source gives an observation time, and the result is then
   flagged as weaker evidence.
2. **Independent corroboration.** Sources are grouped into *lineages*: a source
   that declares an upstream (an aggregator re-exporting abuse.ch, for example)
   belongs to the upstream's lineage. Ten copies of one report count as one
   confirmation.
3. **Contradictions.** A lineage whose latest verdict is benign, false positive
   or retracted stops supporting the indicator and lowers the score.
4. **Uncertainty.** Each score carries a heuristic uncertainty band and the
   reasons for it. The band is not a statistical confidence interval and the
   score is not a calibrated probability.
5. **Reproducibility.** Every result includes the algorithm version and a digest
   of its exact inputs, so the same inputs always give the same score.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any

from onyx_core.intel import model

ALGORITHM_VERSION = "3.0.0"

SUPPORTING = "malicious"
CONTRADICTING = ("benign", "false_positive", "retracted")
VERDICTS = (SUPPORTING, *CONTRADICTING)

# Maximum multiplicative reduction when every lineage contradicts the indicator.
CONTRADICTION_MAX_PENALTY = 0.60


def _utc(value: datetime | str | None) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, str):
        text = value.strip().replace("Z", "+00:00")
        try:
            value = datetime.fromisoformat(text)
        except ValueError as exc:
            raise ValueError(f"invalid timestamp {value!r}") from exc
    if value.tzinfo is None:
        # Naive timestamps are interpreted as UTC, never as local time.
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _iso(value: datetime | None) -> str | None:
    return value.strftime("%Y-%m-%dT%H:%M:%SZ") if value else None


@dataclass(frozen=True)
class Observation:
    """One source's statement about one indicator.

    ``first_seen`` / ``last_seen`` are when the source says it observed the
    indicator. ``published`` is when the source published the record. ``upstream``
    names the original source when this source is a copy or an aggregator.
    """

    source: str
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    published: datetime | None = None
    upstream: str | None = None
    verdict: str = SUPPORTING
    reference: str | None = None
    grade: str | None = None

    @staticmethod
    def build(**kwargs: Any) -> Observation:
        verdict = str(kwargs.get("verdict") or SUPPORTING).lower()
        if verdict not in VERDICTS:
            raise ValueError(f"verdict must be one of {VERDICTS}")
        source = str(kwargs.get("source") or "").strip().lower()
        if not source:
            raise ValueError("observation needs a source")
        upstream = kwargs.get("upstream")
        return Observation(
            source=source[:80],
            first_seen=_utc(kwargs.get("first_seen")),
            last_seen=_utc(kwargs.get("last_seen")),
            published=_utc(kwargs.get("published")),
            upstream=str(upstream).strip().lower()[:80] if upstream else None,
            verdict=verdict,
            reference=(str(kwargs["reference"])[:300] if kwargs.get("reference") else None),
            grade=(model.source_grade(source, kwargs["grade"]) if kwargs.get("grade") else None),
        )

    @property
    def lineage(self) -> str:
        return self.upstream or self.source

    @property
    def observed_at(self) -> datetime | None:
        return self.last_seen or self.first_seen

    @property
    def known_at(self) -> datetime | None:
        """When this statement became available to a consumer."""
        return self.published or self.first_seen or self.last_seen


@dataclass(frozen=True)
class AnalystDecision:
    score: int  # 0-100
    note: str = ""
    author: str = "analyst"
    at: datetime | None = None

    def __post_init__(self) -> None:
        if not 0 <= int(self.score) <= 100:
            raise ValueError("analyst score must be between 0 and 100")


@dataclass
class Factor:
    name: str
    value: float
    weight: float
    contribution: float
    explanation: str


@dataclass
class ScoreResult:
    indicator_type: str
    composite: float
    band: tuple[float, float]
    state: str
    freshness: float
    time_basis: str
    reference_time: str | None
    hours_since_reference: float | None
    independent_lineages: list[str]
    copies_ignored: list[str]
    contradicting_lineages: list[str]
    source_reliability: float
    best_source: str | None
    contradiction_multiplier: float
    factors: list[Factor]
    uncertainty_reasons: list[str]
    summary: str
    algorithm_version: str = ALGORITHM_VERSION
    inputs_digest: str = ""
    evaluated_at: str = ""
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["band"] = [round(self.band[0], 4), round(self.band[1], 4)]
        return out


def _digest(payload: dict[str, Any]) -> str:
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return "sha256:" + hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _latest_per_lineage(obs: Sequence[Observation]) -> dict[str, Observation]:
    """Latest statement of each lineage decides whether it supports or contradicts."""
    latest: dict[str, Observation] = {}
    for o in obs:
        cur = latest.get(o.lineage)
        stamp = o.known_at or datetime.min.replace(tzinfo=UTC)
        cur_stamp = (cur.known_at if cur else None) or datetime.min.replace(tzinfo=UTC)
        if cur is None or stamp >= cur_stamp:
            latest[o.lineage] = o
    return latest


def score_indicator(
    indicator_type: str,
    observations: Iterable[Observation | dict[str, Any]],
    *,
    now: datetime | str | None = None,
    half_life_hours: float | None = None,
    context_relevance: float | None = None,
    context_reason: str = "",
    analyst: AnalystDecision | None = None,
    weights: model.Weights | None = None,
) -> ScoreResult:
    """Score one indicator from its observations. Pure and deterministic."""
    when = _utc(now) or datetime.now(UTC)
    obs = [o if isinstance(o, Observation) else Observation.build(**o) for o in observations]
    if not obs:
        raise ValueError("at least one observation is required")
    # Statements published after the evaluation time are not yet known.
    obs = [o for o in obs if (o.known_at is None or o.known_at <= when)]
    if not obs:
        raise ValueError("no observation is known at the evaluation time")
    if indicator_type not in model.HALF_LIFE_HOURS:
        raise ValueError(f"unsupported indicator type {indicator_type!r}")
    w = weights or model.Weights()
    warnings: list[str] = []
    uncertainty: list[str] = []

    latest = _latest_per_lineage(obs)
    supporting = sorted(k for k, o in latest.items() if o.verdict == SUPPORTING)
    contradicting = sorted(k for k, o in latest.items() if o.verdict != SUPPORTING)
    copies = sorted({o.source for o in obs if o.upstream and o.upstream != o.source})

    support_obs = [o for o in obs if o.lineage in supporting and o.verdict == SUPPORTING]

    # ── Reference time: observation first, publication only as a fallback ──
    observed = [o.observed_at for o in support_obs if o.observed_at]
    if observed:
        ref, basis = max(observed), "observed"
    else:
        # Earliest publication per lineage, then the latest of those: a copy that
        # republishes later cannot move the date forward within its lineage.
        firsts: dict[str, datetime] = {}
        for o in support_obs:
            if o.published and (o.lineage not in firsts or o.published < firsts[o.lineage]):
                firsts[o.lineage] = o.published
        if firsts:
            ref, basis = max(firsts.values()), "published"
            uncertainty.append(
                "No source reports when it observed the indicator; "
                "freshness uses the original publication date."
            )
        else:
            ref, basis = None, "unknown"
            uncertainty.append("No timestamp at all: freshness is set to 0.")

    if ref is not None and ref > when:
        warnings.append(
            "An observation timestamp is in the future (clock skew); elapsed time treated as 0."
        )
    hours = None if ref is None else max(0.0, (when - ref).total_seconds() / 3600.0)
    if supporting and hours is not None:
        freshness = model.freshness(indicator_type, hours, half_life_hours)
    else:
        freshness = 0.0
    state = model.freshness_state(freshness) if supporting else "contested"

    # ── Source reliability: the best original source among supporting lineages ──
    def rel(lineage: str) -> float:
        return model.reliability(lineage, _lineage_grade(obs, lineage))

    best_source, src = None, 0.0
    for lineage in supporting:
        r = rel(lineage)
        if r > src:
            best_source, src = lineage, r
    best_grade = (
        model.source_grade(best_source, _lineage_grade(obs, best_source)) if best_source else None
    )
    unjudged = bool(supporting) and best_grade == model.DEFAULT_GRADE
    if unjudged:
        uncertainty.append(f"The reliability of source '{best_source}' cannot be judged (grade F).")

    n_ind = len(supporting)
    corroboration = model.corroboration(n_ind)
    if n_ind == 1:
        uncertainty.append("Only one independent source supports this indicator.")

    ctx = (
        model.CONTEXT_PRIOR
        if context_relevance is None
        else max(0.0, min(1.0, float(context_relevance)))
    )
    if context_relevance is None:
        context_reason = (
            context_reason or "No organisational context supplied; neutral prior applied."
        )

    ana = None if analyst is None else int(analyst.score) / 100.0
    eff = model.effective_weights(w, analyst_present=ana is not None)

    # ── Contradictions ──
    total_rel = sum(rel(k) for k in supporting + contradicting) or 1.0
    contra_rel = sum(rel(k) for k in contradicting)
    ratio = contra_rel / total_rel
    multiplier = 1.0 - CONTRADICTION_MAX_PENALTY * ratio
    if contradicting:
        uncertainty.append(f"{len(contradicting)} source(s) now dispute this indicator.")

    parts = [
        (
            "source",
            src,
            f"Best original source: {best_source or 'none'}"
            + (f" (grade {best_grade}, reliability {src:.2f})." if best_grade else "."),
        ),
        (
            "corroboration",
            corroboration,
            f"{n_ind} independent lineage(s)"
            + (f"; {len(copies)} copy/copies ignored" if copies else "")
            + ".",
        ),
        (
            "freshness",
            freshness,
            (
                "Last observed"
                if basis == "observed"
                else "Published"
                if basis == "published"
                else "No date"
            )
            + (f" {hours / 24:.1f} days ago." if hours is not None else "."),
        ),
        ("context", ctx, context_reason or "Context relevance supplied by the caller."),
        (
            "analyst",
            ana if ana is not None else 0.0,
            (
                f"Analyst decision {analyst.score}/100 by {analyst.author}."
                if analyst
                else "No analyst decision; weight redistributed."
            ),
        ),
    ]
    raw = sum(eff[k] * v for k, v, _ in parts)
    composite = max(0.0, min(1.0, raw * multiplier))
    if not supporting:
        composite = 0.0
    factors = [
        Factor(k, round(v, 4), round(eff[k], 4), round(eff[k] * v * multiplier, 4), text)
        for k, v, text in parts
    ]

    # ── Heuristic uncertainty band ──
    half = 0.05
    half += 0.10 if n_ind <= 1 else 0.0
    half += {"observed": 0.0, "published": 0.08, "unknown": 0.15}[basis]
    half += 0.05 if unjudged else 0.0
    half += 0.15 * ratio
    half = min(0.35, half)
    if ana is not None:
        half = max(0.03, half - 0.05)
    band = (max(0.0, composite - half), min(1.0, composite + half))

    inputs = {
        "type": indicator_type,
        "now": _iso(when),
        "half_life_hours": half_life_hours,
        "context": ctx,
        "analyst": None if analyst is None else analyst.score,
        "weights": asdict(w),
        "observations": sorted(
            [
                {
                    "source": o.source,
                    "upstream": o.upstream,
                    "verdict": o.verdict,
                    "first_seen": _iso(o.first_seen),
                    "last_seen": _iso(o.last_seen),
                    "published": _iso(o.published),
                    "grade": o.grade,
                }
                for o in obs
            ],
            key=lambda d: json.dumps(d, sort_keys=True),
        ),
        "algorithm_version": ALGORITHM_VERSION,
    }

    level = "high" if composite >= 0.70 else "moderate" if composite >= 0.45 else "low"
    summary = (
        f"{level.capitalize()} confidence ({composite:.2f}, band {band[0]:.2f}-{band[1]:.2f}): "
        f"{n_ind} independent source(s), freshness {freshness:.2f} ({state})"
        + (f", disputed by {len(contradicting)}" if contradicting else "")
        + ". Heuristic score, not a probability."
    )

    return ScoreResult(
        indicator_type=indicator_type,
        composite=round(composite, 4),
        band=band,
        state=state,
        freshness=round(freshness, 4),
        time_basis=basis,
        reference_time=_iso(ref),
        hours_since_reference=None if hours is None else round(hours, 2),
        independent_lineages=supporting,
        copies_ignored=copies,
        contradicting_lineages=contradicting,
        source_reliability=round(src, 4),
        best_source=best_source,
        contradiction_multiplier=round(multiplier, 4),
        factors=factors,
        uncertainty_reasons=uncertainty,
        summary=summary,
        inputs_digest=_digest(inputs),
        evaluated_at=_iso(when) or "",
        warnings=warnings,
    )


def _lineage_grade(obs: Sequence[Observation], lineage: str | None) -> str | None:
    """A grade stated by the lineage's own original source, if any."""
    for o in obs:
        if o.source == lineage and o.grade:
            return o.grade
    return None


def naive_corroboration_count(observations: Iterable[Observation]) -> int:
    """What a feed aggregator that ignores lineage would count (for comparison)."""
    return len({o.source for o in observations if o.verdict == SUPPORTING})


def explain_change(before: ScoreResult, after: ScoreResult) -> list[str]:
    """Plain-language reasons why a score moved between two evaluations."""
    reasons: list[str] = []
    delta = after.composite - before.composite
    new_lineages = sorted(set(after.independent_lineages) - set(before.independent_lineages))
    lost = sorted(set(before.independent_lineages) - set(after.independent_lineages))
    new_copies = sorted(set(after.copies_ignored) - set(before.copies_ignored))
    new_contra = sorted(set(after.contradicting_lineages) - set(before.contradicting_lineages))
    if new_lineages:
        reasons.append("Independent confirmation from " + ", ".join(new_lineages) + ".")
    if new_copies:
        reasons.append(
            "Republished by " + ", ".join(new_copies) + " (same lineage: no new confirmation)."
        )
    if new_contra:
        reasons.append("Disputed by " + ", ".join(new_contra) + ".")
    if lost and not new_contra:
        reasons.append("No longer supported by " + ", ".join(lost) + ".")
    if before.reference_time != after.reference_time and after.time_basis == "observed":
        reasons.append(f"New observation on {after.reference_time}.")
    if after.state != before.state:
        reasons.append(f"Freshness state changed from {before.state} to {after.state}.")
    decayed = delta < -1e-4 and not new_contra and not lost
    if (decayed or (not reasons and abs(delta) > 1e-4)) and after.state == before.state:
        reasons.append("Time elapsed since the last observation (decay).")
    return reasons
