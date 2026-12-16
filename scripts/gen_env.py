#!/usr/bin/env python3
"""Create .env from .env.example with fresh random secrets (standard library only).

    python scripts/gen_env.py           # create .env if it does not exist
    python scripts/gen_env.py --force   # overwrite (the database password changes)

POSTGRES_PASSWORD and ONYX_JWT_SECRET are generated. The administrator fields stay
empty: set them yourself before the first start if you want an account.
"""

from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GENERATED = {"POSTGRES_PASSWORD", "ONYX_JWT_SECRET"}


def render(template: str) -> str:
    lines = []
    for line in template.splitlines():
        key, sep, _ = line.partition("=")
        if sep and key.strip() in GENERATED:
            line = f"{key.strip()}={secrets.token_urlsafe(48)}"
        lines.append(line)
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    target = ROOT / ".env"
    if target.exists() and "--force" not in argv:
        print(".env already exists; use --force to replace it.")
        return 0
    text = render((ROOT / ".env.example").read_text(encoding="utf-8"))
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(f"Wrote {target.name} with generated secrets.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
