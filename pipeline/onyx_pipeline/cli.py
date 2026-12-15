"""Command line: ``python -m onyx_pipeline build --out DIR``."""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path

from .dataset import build
from .fetch import Fetcher
from .provenance import REGISTRY


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="onyx-pipeline", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build the public dataset")
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--cache", type=Path, default=Path(".cache/onyx-pipeline"))
    b.add_argument("--offline", action="store_true", help="use cached copies only")
    b.add_argument(
        "--allow-stale",
        action="store_true",
        help="if a download fails, use the last cached copy (its original date is kept)",
    )
    b.add_argument("--now", help="evaluation time (ISO-8601, UTC); default: current time")
    b.add_argument("--sources", default=",".join(REGISTRY), help="comma-separated source ids")
    b.add_argument(
        "--seed",
        action="append",
        default=[],
        metavar="SOURCE_ID=FILE",
        help="use a file already downloaded for a source (stored in the cache)",
    )
    b.add_argument("--strict", action="store_true", help="fail if ATT&CK or KEV is unavailable")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    fetcher = Fetcher(cache_dir=args.cache, offline=args.offline, stale_ok=args.allow_stale)
    for item in args.seed:
        sid, _, path = item.partition("=")
        info = REGISTRY.get(sid)
        if not info or not path:
            p.error(f"--seed expects SOURCE_ID=FILE with a known source id, got {item!r}")
        f = Path(path)
        when = datetime.fromtimestamp(f.stat().st_mtime, UTC).replace(microsecond=0)
        fetcher.seed_cache(info.url, f.read_bytes(), when.isoformat().replace("+00:00", "Z"))

    now = datetime.fromisoformat(args.now) if args.now else None
    selected = frozenset(s.strip() for s in args.sources.split(",") if s.strip())
    unknown = selected - set(REGISTRY)
    if unknown:
        p.error(f"unknown source ids: {', '.join(sorted(unknown))}")
    result = build(args.out, fetcher, now=now, sources=selected)
    for run in result.runs:
        print(f"{run.source.id:14} {run.status:12} records={run.records:<6} rejected={run.rejected:<4} {run.detail}")
    if args.strict and not result.ok:
        return 2
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
