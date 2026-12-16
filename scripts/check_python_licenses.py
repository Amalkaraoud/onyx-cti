"""Licence gate for the pinned Python runtime of the API (api/requirements.lock).

Run it in an environment where that lock file is installed:

    python -m pip install -r api/requirements.lock
    python scripts/check_python_licenses.py api/requirements.lock

Every pinned package must be installed at the pinned version and carry a
licence from the allow-list. psycopg is LGPL-3.0: it is used unmodified as a
separately installed library, which the LGPL allows in an Apache-2.0 project,
so it is accepted by name only. Standard library only.
"""

from __future__ import annotations

import argparse
import importlib.metadata as md
import re
import sys
from pathlib import Path

ALLOWED = {
    "MIT",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "Apache-2.0",
    "ISC",
    "PSF-2.0",
    "Python-2.0",
    "MPL-2.0",
}
CLASSIFIERS = {
    "MIT License": "MIT",
    "BSD License": "BSD-3-Clause",
    "Apache Software License": "Apache-2.0",
    "ISC License (ISCL)": "ISC",
    "Python Software Foundation License": "PSF-2.0",
    "Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0",
    "GNU Lesser General Public License v3 (LGPLv3)": "LGPL-3.0-only",
}
# Accepted by name, with the reason recorded in docs/licensing.md.
EXCEPTIONS = {"psycopg": "LGPL-3.0-only", "psycopg-binary": "LGPL-3.0-only"}


def canonical(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def pinned(lock: Path) -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in lock.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        match = re.match(r"^([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?==([^\s;\\]+)", line)
        if match:
            pins[canonical(match.group(1))] = match.group(2)
    return pins


def licence_of(dist: md.Distribution) -> str:
    meta = dist.metadata
    expression = meta.get("License-Expression")
    if expression:
        return expression.strip()
    found = [
        CLASSIFIERS.get(c.split("::")[-1].strip(), c.split("::")[-1].strip())
        for c in (meta.get_all("Classifier") or [])
        if c.startswith("License ::")
    ]
    if found:
        return " OR ".join(sorted(set(found)))
    first = (meta.get("License") or "").strip().splitlines()
    return first[0] if first else "UNKNOWN"


def allowed(expression: str) -> bool:
    expression = expression.replace("(", "").replace(")", "").strip()
    if " OR " in expression:
        return any(allowed(part) for part in expression.split(" OR "))
    if " AND " in expression:
        return all(allowed(part) for part in expression.split(" AND "))
    return expression in ALLOWED or expression == "MIT License"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lock", type=Path, help="pinned requirements file")
    args = parser.parse_args(argv)
    problems = 0
    for name, version in sorted(pinned(args.lock).items()):
        try:
            dist = md.distribution(name)
        except md.PackageNotFoundError:
            print(f"missing: {name}=={version} is not installed")
            problems += 1
            continue
        licence = licence_of(dist)
        if dist.version != version:
            print(f"version: {name} is {dist.version}, the lock pins {version}")
            problems += 1
        if EXCEPTIONS.get(name) == licence:
            print(f"ok (exception): {name}=={version} {licence}")
        elif allowed(licence):
            print(f"ok: {name}=={version} {licence}")
        else:
            print(f"refused: {name}=={version} {licence}")
            problems += 1
    print(f"{problems} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
