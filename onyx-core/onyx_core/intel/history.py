"""Score history: why a score went up or down over time (standard library only).

The timeline replays the observations in the order a consumer would have
received them and re-scores the indicator at every event and at regular
intervals in between. Each point records the reasons for the change, so an
analyst can see which source raised the score, when a republication changed
nothing, when a contradiction arrived and when the indicator went stale.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from onyx_core.intel.scoring import Observation, ScoreResult, _utc, explain_change, score_indicator

MAX_POINTS = 400


@dataclass
class TimelinePoint:
    at: str
    composite: float
    band: tuple[float, float]
    freshness: float
    state: str
    independent: int
    event: str | None
    reasons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "at": self.at,
            "composite": self.composite,
            "band": [round(self.band[0], 4), round(self.band[1], 4)],
            "freshness": self.freshness,
            "state": self.state,
            "independent": self.independent,
            "event": self.event,
            "reasons": self.reasons,
        }


def score_timeline(
    indicator_type: str,
    observations: Iterable[Observation | dict[str, Any]],
    *,
    end: datetime | str | None = None,
    step_hours: float = 24.0,
    **score_kwargs: Any,
) -> list[TimelinePoint]:
    obs = [o if isinstance(o, Observation) else Observation.build(**o) for o in observations]
    known = sorted({o.known_at for o in obs if o.known_at})
    if not known:
        raise ValueError("observations need at least one timestamp to build a timeline")
    stop = _utc(end) or datetime.now(UTC)
    if step_hours <= 0:
        raise ValueError("step_hours must be positive")
    events = {t: [o for o in obs if o.known_at == t] for t in known}

    times = set(known)
    t = known[0]
    step = timedelta(hours=step_hours)
    while t <= stop and len(times) < MAX_POINTS:
        times.add(t)
        t += step
    times.add(stop)
    ordered = sorted(x for x in times if x <= stop)[:MAX_POINTS]

    points: list[TimelinePoint] = []
    previous: ScoreResult | None = None
    for at in ordered:
        try:
            current = score_indicator(indicator_type, obs, now=at, **score_kwargs)
        except ValueError:
            continue
        reasons = explain_change(previous, current) if previous else ["First report."]
        evs = events.get(at)
        label = None
        if evs:
            label = "; ".join(
                f"{o.source}" + (f" (via {o.upstream})" if o.upstream else "") + f": {o.verdict}"
                for o in evs
            )
        points.append(
            TimelinePoint(
                at=current.evaluated_at,
                composite=current.composite,
                band=current.band,
                freshness=current.freshness,
                state=current.state,
                independent=len(current.independent_lineages),
                event=label,
                reasons=reasons,
            )
        )
        previous = current
    return points
