"""Request bodies. Every field is bounded: these come from the public internet."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Literal

from onyx_engine.model import HALF_LIFE_HOURS
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

IndicatorKind = Literal["ipv4", "ipv6", "url", "domain", "email", "ja3", "sha256", "sha1", "md5", "cve"]
if set(IndicatorKind.__args__) != set(HALF_LIFE_HOURS):  # type: ignore[attr-defined]
    raise RuntimeError("indicator kinds out of sync with the engine")

SOURCE_PATTERN = r"^[a-z0-9][a-z0-9._-]{1,63}$"
TAG_PATTERN = r"^[a-z0-9][a-z0-9:._-]{0,31}$"
FUTURE_TOLERANCE = timedelta(days=1)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def _utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    value = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
    if value > datetime.now(UTC) + FUTURE_TOLERANCE:
        raise ValueError("timestamps cannot be in the future")
    return value


class ObservationIn(Strict):
    source: str = Field(pattern=SOURCE_PATTERN, description="Who reported it, lower case")
    upstream: str | None = Field(default=None, pattern=SOURCE_PATTERN, description="The source this report copies")
    verdict: Literal["malicious", "benign", "false_positive", "retracted"] = "malicious"
    grade: Literal["A", "B", "C", "D", "E", "F"] | None = None
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    published: datetime | None = None
    reference: str | None = Field(default=None, max_length=512)

    _times = field_validator("first_seen", "last_seen", "published")(_utc)

    @model_validator(mode="after")
    def _has_time(self) -> ObservationIn:
        if not (self.first_seen or self.last_seen or self.published):
            raise ValueError("give at least one of first_seen, last_seen or published")
        if self.first_seen and self.last_seen and self.last_seen < self.first_seen:
            raise ValueError("last_seen is before first_seen")
        return self


class IndicatorIn(Strict):
    kind: IndicatorKind
    value: str = Field(min_length=1, max_length=2048)
    title: str = Field(default="", max_length=200)
    tags: list[str] = Field(default_factory=list, max_length=10)
    observations: list[ObservationIn] = Field(min_length=1, max_length=20)

    @field_validator("tags")
    @classmethod
    def _tags(cls, tags: list[str]) -> list[str]:
        import re

        out = sorted({t.strip().lower() for t in tags})
        for t in out:
            if not re.match(TAG_PATTERN, t):
                raise ValueError(f"invalid tag {t!r}")
        return out


class DecisionIn(Strict):
    score: int = Field(ge=0, le=100, description="Your confidence, 0-100")
    note: str = Field(default="", max_length=1000)


class LoginIn(Strict):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class UserIn(Strict):
    username: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]{2,63}$")
    password: str = Field(min_length=12, max_length=256)
    role: Literal["admin", "analyst"] = "analyst"


class ScoreIn(Strict):
    """A what-if score: nothing is stored."""

    kind: IndicatorKind
    observations: list[ObservationIn] = Field(min_length=1, max_length=50)
    analyst: int | None = Field(default=None, ge=0, le=100)
    half_life_hours: float | None = Field(default=None, ge=1, le=365 * 24)
