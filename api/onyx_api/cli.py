"""Command line: run the server, load data, create accounts.

onyx-api serve                 # reads PORT, DATABASE_URL, ONYX_* from the environment
onyx-api load-snapshot DIR     # replace groups and vulnerabilities
onyx-api seed-synthetic        # add the synthetic indicators that are missing
onyx-api create-user NAME --role analyst   # password read from ONYX_NEW_PASSWORD or a prompt
"""

from __future__ import annotations

import argparse
import getpass
import logging
import os
import sys
from pathlib import Path

from .config import ConfigError, Settings
from .db import make_engine, session_factory
from .models import Base, User
from .security import hash_password

DEFAULT_SNAPSHOT = Path(os.environ.get("ONYX_SNAPSHOT_DIR", "/app/data/snapshot"))


def _sessions(settings: Settings):  # type: ignore[no-untyped-def]
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)
    return session_factory(engine)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="onyx-api")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("serve")
    p_snap = sub.add_parser("load-snapshot")
    p_snap.add_argument("directory", type=Path)
    sub.add_parser("seed-synthetic")
    p_user = sub.add_parser("create-user")
    p_user.add_argument("username")
    p_user.add_argument("--role", choices=["admin", "analyst"], default="analyst")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

    try:
        settings = Settings.from_env()
    except ConfigError as exc:
        print(f"configuration error: {exc}", file=sys.stderr)
        return 2

    if args.cmd == "serve":
        import uvicorn

        from .app import create_app

        port = int(os.environ.get("PORT", "8000"))
        app = create_app(settings, snapshot_dir=DEFAULT_SNAPSHOT)
        uvicorn.run(
            app,
            # Containers listen on all interfaces behind the platform proxy.
            host=os.environ.get("ONYX_HOST", "0.0.0.0"),  # noqa: S104  # nosec B104
            port=port,
            proxy_headers=False,
            server_header=False,
            access_log=False,
        )
        return 0

    sessions = _sessions(settings)
    with sessions() as s:
        if args.cmd == "load-snapshot":
            from .seed import load_snapshot

            print(load_snapshot(s, args.directory))
        elif args.cmd == "seed-synthetic":
            from .seed import seed_synthetic

            print({"added": seed_synthetic(s)})
        elif args.cmd == "create-user":
            password = os.environ.get("ONYX_NEW_PASSWORD") or getpass.getpass("Password (12+ characters): ")
            if len(password) < 12:
                print("password must be at least 12 characters", file=sys.stderr)
                return 2
            if s.query(User).filter_by(username=args.username).first():
                print("username taken", file=sys.stderr)
                return 1
            s.add(User(username=args.username, password_hash=hash_password(password), role=args.role))
            s.commit()
            print(f"created {args.role} {args.username}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
