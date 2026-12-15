"""Assemble the public dataset: fetch, validate, score, and write with a manifest."""

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypeVar

from onyx_core.intel import ALGORITHM_VERSION
from onyx_core.intel import convergence as conv
from onyx_core.intel.scoring import score_indicator

from . import SCHEMA_VERSION, scenarios
from .fetch import Fetcher, FetchError, FetchResult
from .provenance import ATTACK, EPSS, FEODO, KEV, SourceInfo, SourceRun
from .sources import attack, epss, feodo, kev
from .validate import RecordError

log = logging.getLogger("onyx_pipeline")

T = TypeVar("T")

FEODO_SOURCE_NAME = "abuse_ch_feodo"  # graded B in onyx_core.intel.model.SOURCE_GRADES


def _iso(dt: datetime) -> str:
    return dt.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def dumps(obj: Any) -> bytes:
    """Deterministic JSON: same input, same bytes, same digest."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


@dataclass
class BuildResult:
    out_dir: Path
    manifest: dict[str, Any]
    runs: list[SourceRun] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(r.status == "ok" for r in self.runs if r.source.id in ("mitre-attack", "cisa-kev"))


def _convergence(groups: list[dict[str, Any]], top: int = 5) -> dict[str, Any]:
    profiles = {g["id"]: set(g["techniques"]) for g in groups if g["techniques"]}
    weights = conv.idf_weights(profiles)
    nearest: dict[str, list[dict[str, Any]]] = {}
    ids = sorted(profiles)
    for a in ids:
        sims = [conv.compare(a, b, profiles, weights) for b in ids if b != a]
        sims.sort(key=lambda s: (-s.weighted, s.b))
        nearest[a] = [
            {
                "id": s.b,
                "weighted": s.weighted,
                "jaccard": s.jaccard,
                "shared": len(s.shared),
                "distinctive": s.distinctive_shared[:8],
                "warnings": s.warnings,
            }
            for s in sims[:top]
        ]
    return {
        "caveat": conv.CAVEAT,
        "min_profile_size": conv.MIN_PROFILE_SIZE,
        "groups": len(profiles),
        "idf": {k: round(v, 4) for k, v in sorted(weights.items())},
        "nearest": nearest,
    }


def _score_feodo(records: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    out = []
    for rec in records:
        obs = {
            "source": FEODO_SOURCE_NAME,
            "first_seen": rec["first_seen"],
            "last_seen": rec["last_online"],
            "verdict": "malicious",
            "reference": f"https://feodotracker.abuse.ch/browse/host/{rec['value']}/",
        }
        try:
            result = score_indicator(rec["type"], [obs], now=now)
        except ValueError:
            continue  # first seen after the evaluation time: not yet known
        out.append({**rec, "observations": [obs], "score": result.to_dict()})
    out.sort(key=lambda r: (-r["score"]["composite"], r["value"]))
    return out


def _note_stale(run: SourceRun, results: list[FetchResult], fetcher: Fetcher) -> None:
    """Flag copies served from the cache because a live download failed."""
    if fetcher.offline:
        return
    stale = sorted(r.retrieved_at for r in results if r.from_cache)
    if stale:
        run.warnings.append(f"Live download failed; the last good copy (retrieved {stale[0]}) was used instead.")


def build(
    out_dir: Path,
    fetcher: Fetcher,
    *,
    now: datetime | None = None,
    sources: frozenset[str] = frozenset({"mitre-attack", "cisa-kev", "first-epss", "feodotracker"}),
) -> BuildResult:
    now = (now or datetime.now(UTC)).astimezone(UTC).replace(microsecond=0)
    out_dir.mkdir(parents=True, exist_ok=True)
    runs: list[SourceRun] = []
    files: dict[str, Any] = {}

    def run_source(info: SourceInfo, fn: Callable[[SourceRun], T | None]) -> T | None:
        run = SourceRun(info)
        runs.append(run)
        if info.id not in sources:
            run.status, run.detail = "skipped", "not selected for this build"
            return None
        try:
            return fn(run)
        except (FetchError, RecordError) as exc:
            run.status, run.detail = "unavailable", str(exc)[:300]
            log.warning("%s unavailable: %s", info.id, exc)
            return None

    # ── MITRE ATT&CK ──
    def do_attack(run: SourceRun) -> dict[str, Any]:
        res = fetcher.get(ATTACK.url)
        data, rejected = attack.parse(res.json())
        _note_stale(run, [res], fetcher)
        run.status, run.retrieved_at, run.raw_sha256, run.raw_bytes = "ok", res.retrieved_at, res.sha256, len(res.body)
        run.records, run.rejected = len(data["groups"]) + len(data["techniques"]), rejected
        run.detail = f"ATT&CK matrix modified {data['matrix_modified'] or 'unknown'}"
        return data

    attack_data = run_source(ATTACK, do_attack)
    if attack_data:
        files["attack.json"] = attack_data
        files["convergence.json"] = _convergence(attack_data["groups"])

    # ── CISA KEV ──
    def do_kev(run: SourceRun) -> dict[str, Any]:
        res = fetcher.get(KEV.url)
        data, rejected = kev.parse(res.json())
        _note_stale(run, [res], fetcher)
        run.status, run.retrieved_at, run.raw_sha256, run.raw_bytes = "ok", res.retrieved_at, res.sha256, len(res.body)
        run.records, run.rejected = len(data["vulnerabilities"]), rejected
        run.detail = f"catalog {data['meta']['catalog_version']}"
        return data

    kev_data = run_source(KEV, do_kev)

    # ── FIRST EPSS (enriches KEV) ──
    def do_epss(run: SourceRun) -> dict[str, dict[str, Any]] | None:
        if not kev_data:
            run.status, run.detail = "skipped", "needs the KEV list"
            return None
        scores, rejected, digests, results = epss.collect(fetcher, [v["cve"] for v in kev_data["vulnerabilities"]])
        _note_stale(run, results, fetcher)
        # The oldest copy used, so a stale batch never looks fresher than it is.
        oldest = min((r.retrieved_at for r in results), default=None)
        run.status, run.retrieved_at = "ok", oldest or _iso(datetime.now(UTC))
        run.raw_sha256 = hashlib.sha256("".join(digests).encode()).hexdigest()
        run.records, run.rejected = len(scores), rejected
        return scores

    epss_scores = run_source(EPSS, do_epss) or {}
    if kev_data:
        for v in kev_data["vulnerabilities"]:
            e = epss_scores.get(v["cve"])
            v["epss"] = e["epss"] if e else None
            v["epss_percentile"] = e["percentile"] if e else None
            v["epss_date"] = e["date"] if e else None
        files["cves.json"] = kev_data

    # ── abuse.ch Feodo Tracker ──
    def do_feodo(run: SourceRun) -> list[dict[str, Any]]:
        res = fetcher.get(FEODO.url)
        records, rejected = feodo.parse(res.json())
        _note_stale(run, [res], fetcher)
        run.status, run.retrieved_at, run.raw_sha256, run.raw_bytes = "ok", res.retrieved_at, res.sha256, len(res.body)
        run.records, run.rejected = len(records), rejected
        return records

    feodo_records = run_source(FEODO, do_feodo)
    files["indicators.json"] = {
        "evaluated_at": _iso(now),
        "available": feodo_records is not None,
        "indicators": _score_feodo(feodo_records or [], now),
    }

    files["scenarios.json"] = {"synthetic": True, "scenarios": scenarios.build(now)}

    manifest_files = {}
    for name, payload in files.items():
        body = dumps(payload)
        (out_dir / name).write_bytes(body)
        manifest_files[name] = {"sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "algorithm_version": ALGORITHM_VERSION,
        "generated_at": _iso(now),
        "edition": "public",
        "notice": (
            "Public edition. Indicators, vulnerabilities and groups come from the open "
            "sources listed here, under their own terms. Lab scenarios are synthetic and "
            "labelled as such. Scores are heuristic confidence estimates, not probabilities."
        ),
        "sources": [r.to_dict() for r in runs],
        "files": manifest_files,
    }
    (out_dir / "manifest.json").write_bytes(dumps(manifest))
    return BuildResult(out_dir, manifest, runs)
