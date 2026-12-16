#!/usr/bin/env python3
"""Download GeoLite2-City with *your own* MaxMind account. The database is never committed.

    export MAXMIND_ACCOUNT_ID=... MAXMIND_LICENSE_KEY=...   # free GeoLite account
    python scripts/download_geolite2.py                     # writes geoip/GeoLite2-City.mmdb
    export ONYX_GEOIP_DB=geoip/GeoLite2-City.mmdb

By downloading you accept MaxMind's GeoLite2 End User License Agreement
(https://www.maxmind.com/en/geolite2/eula). It requires, among other things,
attribution and deleting an old copy within 30 days of a new release: re-run
this script to replace it.
"""

from __future__ import annotations

import base64
import hashlib
import io
import os
import sys
import tarfile
import urllib.request
from pathlib import Path

URL = "https://download.maxmind.com/geoip/databases/GeoLite2-City/download?suffix="
MEMBER = "GeoLite2-City.mmdb"


class _DropAuthOnRedirect(urllib.request.HTTPRedirectHandler):
    """MaxMind redirects to a storage host, which must not receive the account credentials."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise ValueError("refusing a redirect that is not https")
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            new.headers.pop("Authorization", None)
        return new


def fetch(suffix: str, account: str, key: str) -> bytes:
    token = base64.b64encode(f"{account}:{key}".encode()).decode()
    request = urllib.request.Request(
        URL + suffix, headers={"Authorization": f"Basic {token}"}
    )
    with urllib.request.build_opener(_DropAuthOnRedirect).open(
        request, timeout=120
    ) as response:
        return response.read()


def extract(archive: bytes, checksum: str, destination: Path) -> None:
    """Verify the archive, then write only the database file (no path from the archive is used)."""
    if hashlib.sha256(archive).hexdigest() != checksum.split()[0].lower():
        raise ValueError("checksum mismatch: nothing was written")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        member = next(
            (m for m in tar.getmembers() if m.isfile() and Path(m.name).name == MEMBER),
            None,
        )
        if member is None:
            raise ValueError(f"{MEMBER} is not in the archive")
        source = tar.extractfile(member)
        assert source is not None
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_suffix(".part")
        temporary.write_bytes(source.read())
        temporary.replace(destination)


def main() -> int:
    account, key = (
        os.environ.get("MAXMIND_ACCOUNT_ID", ""),
        os.environ.get("MAXMIND_LICENSE_KEY", ""),
    )
    if not account or not key:
        print(
            "Set MAXMIND_ACCOUNT_ID and MAXMIND_LICENSE_KEY (never put them in a file you commit)."
        )
        return 2
    destination = Path("geoip") / MEMBER
    extract(
        fetch("tar.gz", account, key),
        fetch("tar.gz.sha256", account, key).decode(),
        destination,
    )
    print(
        f"written {destination}. This product includes GeoLite2 data created by MaxMind, https://www.maxmind.com"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
