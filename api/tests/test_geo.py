import hashlib
import importlib.util
import io
import tarfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from onyx_api.routers import geo

spec = importlib.util.spec_from_file_location("dl", Path(__file__).parents[2] / "scripts" / "download_geolite2.py")
assert spec and spec.loader
dl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dl)


def test_disabled_without_a_database(client, monkeypatch):
    monkeypatch.delenv("ONYX_GEOIP_DB", raising=False)
    assert client.get("/api/geo/8.8.8.8").status_code == 503


@pytest.mark.parametrize("address", ["not-an-ip", "10.0.0.1", "127.0.0.1", "192.0.2.1"])
def test_only_public_addresses(client, address):
    assert client.get(f"/api/geo/{address}").status_code == 422


def test_lookup_carries_the_required_attribution(client, monkeypatch):
    record = SimpleNamespace(
        country=SimpleNamespace(iso_code="US"),
        city=SimpleNamespace(name=None),
        location=SimpleNamespace(latitude=1.0, longitude=2.0, accuracy_radius=1000),
    )
    monkeypatch.setattr(geo, "get_reader", lambda: SimpleNamespace(city=lambda _: record))
    body = client.get("/api/geo/8.8.8.8").json()
    assert body["country"] == "US"
    assert "MaxMind" in body["attribution"]


def _archive(name: str) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        info = tarfile.TarInfo(name)
        info.size = 4
        tar.addfile(info, io.BytesIO(b"data"))
    return buffer.getvalue()


def test_download_is_verified_and_cannot_escape_the_folder(tmp_path):
    archive = _archive("../../GeoLite2-City.mmdb")
    target = tmp_path / "geoip" / "GeoLite2-City.mmdb"
    with pytest.raises(ValueError, match="checksum"):
        dl.extract(archive, "0" * 64, target)
    assert not target.exists()
    dl.extract(archive, hashlib.sha256(archive).hexdigest() + "  file.tar.gz", target)
    assert target.read_bytes() == b"data"
