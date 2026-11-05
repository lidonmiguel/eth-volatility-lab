"""Checksum-verified, resumable acquisition of development-only Binance archives."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
from pathlib import Path
import re
import time
import zipfile

import pandas as pd
import requests

from .schemas import NUMERIC_COLUMNS, SOURCE_COLUMNS, normalize_timestamps

BASE_URL = "https://data.binance.vision/data/spot"
TERMS_URL = "https://raw.githubusercontent.com/binance/binance-public-data/master/TERMS_AND_CONDITIONS.md"


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, default=str, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


@dataclass(frozen=True)
class Archive:
    period: str
    kind: str

    def __post_init__(self):
        if self.kind not in {"daily", "monthly"}:
            raise ValueError("Invalid archive frequency.")
        expected_format = "%Y-%m-%d" if self.kind == "daily" else "%Y-%m"
        parsed = datetime.strptime(self.period, expected_format).date()
        if parsed.strftime(expected_format) != self.period or not date(2019, 11, 30) <= parsed < date(2025, 1, 1):
            raise ValueError("M1 archive requests cannot access the 2025 test period.")

    @property
    def filename(self):
        return f"ETHUSDT-5m-{self.period}.zip"

    @property
    def url(self):
        return f"{BASE_URL}/{self.kind}/klines/ETHUSDT/5m/{self.filename}"

    @property
    def start(self):
        return pd.Timestamp(self.period, tz="UTC")

    @property
    def end(self):
        return self.start + (pd.Timedelta(days=1) if self.kind == "daily" else pd.offsets.MonthBegin(1))

    @property
    def timestamp_unit(self):
        return "ms"


def archives_for(period):
    anchor_day = period.warmup_start - timedelta(days=1)
    result = [Archive(anchor_day.isoformat(), "daily")]
    for month in pd.date_range(period.warmup_start, period.end, freq="MS"):
        result.append(Archive(month.strftime("%Y-%m"), "monthly"))
    return result


def parse_checksum(text, filename):
    match = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?([^\r\n]+)\s*", text.strip())
    if not match or match[2] != filename:
        raise ValueError(f"Malformed checksum or unexpected filename: {filename}")
    return match[1].lower()


class Downloader:
    def __init__(self, root: Path, config, offline=False, session=None):
        self.root = root
        self.config = config
        self.offline = offline
        self.session = session or requests.Session()
        self.last_request = None
        self.root.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.root / "manifest.json"
        self.manifest = json.loads(self.manifest_path.read_text(encoding="utf-8")) if self.manifest_path.exists() else {}
        self.counts = {"network_requests": 0, "cache_hits": 0}

    def _download(self, url, path):
        if self.offline:
            raise FileNotFoundError(f"Verified cache unavailable in offline mode: {path.name}")
        temporary = path.with_suffix(path.suffix + ".part")
        for attempt in range(self.config.maximum_attempts):
            if self.last_request is not None:
                time.sleep(max(0, self.config.request_interval_seconds - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            self.counts["network_requests"] += 1
            retry_delay = min(2 ** attempt, 30)
            try:
                with self.session.get(url, stream=True, timeout=(
                    self.config.connect_timeout_seconds, self.config.read_timeout_seconds
                )) as response:
                    if response.status_code in {403, 418, 451}:
                        raise PermissionError(f"Source access denied ({response.status_code}): {url}")
                    if response.status_code == 429 or response.status_code >= 500:
                        retry_after = response.headers.get("Retry-After", "0")
                        try:
                            delay = float(retry_after)
                        except ValueError:
                            delay = (parsedate_to_datetime(retry_after) - datetime.now(timezone.utc)).total_seconds()
                        retry_delay = max(retry_delay, delay)
                        raise requests.ConnectionError(f"Transient HTTP {response.status_code}: {url}")
                    response.raise_for_status()
                    with temporary.open("wb") as handle:
                        for chunk in response.iter_content(1024 * 1024):
                            handle.write(chunk)
                temporary.replace(path)
                return
            except (requests.ConnectionError, requests.Timeout):
                if attempt + 1 == self.config.maximum_attempts:
                    raise
                time.sleep(retry_delay)
            finally:
                temporary.unlink(missing_ok=True)

    def snapshot_terms(self):
        path = self.root / "TERMS_AND_CONDITIONS.md"
        entry = self.manifest.get("terms")
        if not entry or not path.exists() or sha256_file(path) != entry["sha256"]:
            self._download(TERMS_URL, path)
            entry = {"url": TERMS_URL, "sha256": sha256_file(path), "retrieved_at": datetime.now(timezone.utc).isoformat()}
            self.manifest["terms"] = entry
            write_json(self.manifest_path, self.manifest)
        return entry

    def fetch(self, archive):
        path = self.root / archive.filename
        checksum_path = self.root / (archive.filename + ".CHECKSUM")
        entry = self.manifest.get(archive.filename)
        cached = False
        try:
            expected = parse_checksum(checksum_path.read_text(encoding="utf-8"), archive.filename)
            cached = bool(entry and entry.get("status") == "verified" and path.exists()
                          and entry["sha256"] == expected == sha256_file(path))
        except (FileNotFoundError, ValueError, KeyError):
            pass
        if cached:
            self.counts["cache_hits"] += 1
            return path, entry
        try:
            self._download(archive.url + ".CHECKSUM", checksum_path)
            expected = parse_checksum(checksum_path.read_text(encoding="utf-8"), archive.filename)
            if not path.exists() or sha256_file(path) != expected:
                self._download(archive.url, path)
            actual = sha256_file(path)
            if actual != expected:
                raise ValueError(f"Checksum mismatch: {archive.filename}")
            with zipfile.ZipFile(path) as handle:
                if handle.testzip() is not None:
                    raise ValueError(f"ZIP integrity check failed: {archive.filename}")
            entry = {
                "status": "verified", "url": archive.url, "checksum_url": archive.url + ".CHECKSUM",
                "sha256": actual, "published_sha256": expected, "bytes": path.stat().st_size,
                "retrieved_at": datetime.now(timezone.utc).isoformat(), "timestamp_unit": archive.timestamp_unit,
                "exchange": "binance", "symbol": "ETHUSDT", "interval": "5m", "schema_version": 1,
                "coverage_start": archive.start.isoformat(), "coverage_end_exclusive": archive.end.isoformat(),
            }
            self.manifest[archive.filename] = entry
            write_json(self.manifest_path, self.manifest)
            return path, entry
        except Exception as error:
            self.manifest[archive.filename] = {"status": "failed", "url": archive.url, "error": str(error)}
            write_json(self.manifest_path, self.manifest)
            raise


def read_archive(path, archive, source_hash):
    """Parse only a verified archive; preserve row-level provenance and raw units."""
    with zipfile.ZipFile(path) as handle:
        expected_member = archive.filename.replace(".zip", ".csv")
        if handle.namelist() != [expected_member]:
            raise ValueError(f"Unexpected ZIP members: {path.name}")
        with handle.open(expected_member) as member:
            raw = pd.read_csv(member, header=None, dtype=str, keep_default_na=False)
    if raw.shape[1] != len(SOURCE_COLUMNS):
        raise ValueError(f"Expected twelve candle fields: {path.name}")
    raw.columns = SOURCE_COLUMNS
    unit = archive.timestamp_unit
    raw["raw_open_time"] = raw["open_time"]
    raw["open_time"] = normalize_timestamps(raw["open_time"], unit)
    raw["close_time"] = normalize_timestamps(raw["close_time"], unit)
    for column in NUMERIC_COLUMNS:
        raw[column] = pd.to_numeric(raw[column], errors="coerce")
    raw["source_file"] = path.name
    raw["source_sha256"] = source_hash
    raw["timestamp_unit"] = unit
    raw["source_row"] = range(1, len(raw) + 1)
    raw["in_archive_range"] = raw["open_time"].ge(archive.start) & raw["open_time"].lt(archive.end)
    return raw
