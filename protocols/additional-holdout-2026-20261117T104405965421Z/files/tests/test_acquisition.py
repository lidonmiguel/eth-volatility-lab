"""Synthetic network responses test integrity, caching, throttling, and access guards."""

import hashlib
import io
import json
from pathlib import Path
import zipfile

import pytest
import requests

from eth_volatility_lab.acquisition import Archive, Downloader, archives_for, parse_checksum, read_archive
from eth_volatility_lab.config import load_config
from eth_volatility_lab.pipeline import verify_pilot

ROOT = Path(__file__).resolve().parents[1]


class Response:
    def __init__(self, content=b"", status=200, headers=None):
        self.content, self.status_code, self.headers = content, status, headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def iter_content(self, _):
        yield self.content


class Session:
    def __init__(self, responses):
        self.responses, self.urls = iter(responses), []

    def get(self, url, **kwargs):
        self.urls.append(url)
        return next(self.responses)


def payload(archive):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as handle:
        handle.writestr(archive.filename.replace(".zip", ".csv"),
                        "1577836800000,100,101,99,100,2,1577837099999,200,3,1,100,0\n")
    content = buffer.getvalue()
    checksum = f"{hashlib.sha256(content).hexdigest()}  {archive.filename}\n".encode()
    return content, checksum


@pytest.fixture
def config():
    return load_config(ROOT / "configs/m1.toml", "pilot")


@pytest.fixture(autouse=True)
def no_wait_or_real_network(monkeypatch):
    monkeypatch.setattr("eth_volatility_lab.acquisition.time.sleep", lambda _: None)
    def forbidden(*args, **kwargs):
        raise AssertionError("Ordinary tests must not use the network.")
    monkeypatch.setattr(requests.Session, "get", forbidden)


def test_verified_download_then_offline_cache(tmp_path, config):
    archive = Archive("2020-01", "monthly")
    content, checksum = payload(archive)
    session = Session([Response(checksum), Response(content)])
    downloader = Downloader(tmp_path, config, session=session)
    path, entry = downloader.fetch(archive)
    assert entry["sha256"] == hashlib.sha256(content).hexdigest()
    assert len(session.urls) == 2
    cached = Downloader(tmp_path, config, offline=True)
    assert cached.fetch(archive)[0] == path
    assert cached.counts == {"network_requests": 0, "cache_hits": 1}
    frame = read_archive(path, archive, entry["sha256"])
    assert frame["open_time"].iloc[0].isoformat() == "2020-01-01T00:00:00+00:00"
    assert frame["in_archive_range"].all()


def test_checksum_mismatch_never_becomes_verified(tmp_path, config):
    archive = Archive("2020-01", "monthly")
    content, checksum = payload(archive)
    downloader = Downloader(tmp_path, config, session=Session([Response(checksum), Response(content + b"corruption")]))
    with pytest.raises(ValueError, match="Checksum mismatch"):
        downloader.fetch(archive)
    assert json.loads((tmp_path / "manifest.json").read_text())[archive.filename]["status"] == "failed"


def test_corrupt_cached_file_is_rejected_offline(tmp_path, config):
    archive = Archive("2020-01", "monthly")
    content, checksum = payload(archive)
    path, _ = Downloader(tmp_path, config, session=Session([Response(checksum), Response(content)])).fetch(archive)
    path.write_bytes(b"corruption")
    with pytest.raises(FileNotFoundError, match="offline"):
        Downloader(tmp_path, config, offline=True).fetch(archive)


@pytest.mark.parametrize("status,error", [(404, requests.HTTPError), (403, PermissionError), (451, PermissionError)])
def test_permanent_failures_are_not_retried(tmp_path, config, status, error):
    session = Session([Response(status=status)])
    with pytest.raises(error):
        Downloader(tmp_path, config, session=session).fetch(Archive("2020-01", "monthly"))
    assert len(session.urls) == 1


@pytest.mark.parametrize("status", [429, 500])
def test_transient_failures_are_retried(tmp_path, config, status):
    archive = Archive("2020-01", "monthly")
    content, checksum = payload(archive)
    session = Session([Response(status=status, headers={"Retry-After": "1"}), Response(checksum), Response(content)])
    Downloader(tmp_path, config, session=session).fetch(archive)
    assert len(session.urls) == 3


def test_retry_budget_is_bounded(tmp_path, config):
    session = Session([Response(status=500)] * 5)
    with pytest.raises(requests.ConnectionError):
        Downloader(tmp_path, config, session=session).fetch(Archive("2020-01", "monthly"))
    assert len(session.urls) == 5


def test_checksum_filename_is_required():
    with pytest.raises(ValueError):
        parse_checksum("0" * 64 + "  OTHER.zip", "ETHUSDT-5m-2020-01.zip")


@pytest.mark.parametrize("mode", ["pilot", "development"])
def test_acquisition_never_requests_2025(mode):
    config = load_config(ROOT / "configs/m1.toml", mode)
    archives = archives_for(config.period)
    assert archives[0].period == "2019-11-30"
    assert all(archive.start.year < 2025 for archive in archives)
    assert len(archives) == (4 if mode == "pilot" else 62)


def test_final_test_and_changed_market_are_rejected(tmp_path):
    with pytest.raises(ValueError):
        Archive("2025-01", "monthly")
    with pytest.raises(ValueError):
        load_config(ROOT / "configs/m1.toml", "final")
    bad = tmp_path / "bad.toml"
    bad.write_text((ROOT / "configs/m1.toml").read_text().replace('symbol = "ETHUSDT"', 'symbol = "BTCUSDT"'))
    with pytest.raises(ValueError, match="ETHUSDT"):
        load_config(bad, "pilot")
    bad.write_text((ROOT / "configs/m1.toml").read_text().replace('end = "2024-12-31"', 'end = "2025-12-31"'))
    with pytest.raises(ValueError, match="2025"):
        load_config(bad, "development")


def test_development_requires_successful_pilot(tmp_path):
    with pytest.raises(ValueError, match="pilot"):
        verify_pilot(tmp_path, "config", "code")
