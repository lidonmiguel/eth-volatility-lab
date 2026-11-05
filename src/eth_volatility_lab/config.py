"""Validated M1 configuration; final-test acquisition is deliberately unavailable."""

from dataclasses import asdict, dataclass
from calendar import monthrange
from datetime import date, timedelta
from pathlib import Path
import math
import tomllib


@dataclass(frozen=True)
class Period:
    start: date
    end: date
    evaluation_start: date
    evaluation_end: date

    def __post_init__(self):
        if not (self.start <= self.evaluation_start <= self.evaluation_end <= self.end):
            raise ValueError("Evaluation dates must be contained in the acquisition period.")
        if self.start != date(2020, 1, 1) or self.end > date(2024, 12, 31):
            raise ValueError("M1 only permits development dates starting 2020-01-01, ending before 2025.")
        if self.end.day != monthrange(self.end.year, self.end.month)[1]:
            raise ValueError("The acquisition period must end at a month boundary.")

    @property
    def warmup_start(self):
        return self.start - timedelta(days=31)


@dataclass(frozen=True)
class Config:
    period: Period
    mode: str
    schema_version: int = 1
    exchange: str = "binance"
    market_type: str = "spot"
    symbol: str = "ETHUSDT"
    interval: str = "5m"
    timezone: str = "UTC"
    forecast_floor: float = 1e-12
    minimum_valid_day_fraction: float = 0.95
    minimum_common_fraction: float = 0.90
    pilot_minimum_scored_days: int = 2
    request_interval_seconds: float = 1.0
    maximum_attempts: int = 5
    connect_timeout_seconds: int = 10
    read_timeout_seconds: int = 60

    def __post_init__(self):
        if (self.schema_version, self.exchange, self.market_type, self.symbol, self.interval, self.timezone) != (
            1, "binance", "spot", "ETHUSDT", "5m", "UTC"
        ):
            raise ValueError("M1 requires schema 1, Binance spot ETHUSDT, 5m, UTC.")
        if self.mode not in {"pilot", "development"}:
            raise ValueError("Only pilot and development modes are available; 2025 is sealed.")
        if self.mode == "development" and self.period != Period(
            date(2020, 1, 1), date(2024, 12, 31), date(2023, 1, 1), date(2024, 12, 31)
        ):
            raise ValueError("Development evaluation must preserve the documented 2023-2024 dates.")
        if not math.isfinite(self.forecast_floor) or self.forecast_floor <= 0:
            raise ValueError("The forecast floor must be finite and positive.")
        if any(not 0 < value <= 1 for value in (
            self.minimum_valid_day_fraction, self.minimum_common_fraction
        )):
            raise ValueError("Quality thresholds must be in (0, 1].")
        if self.request_interval_seconds < 1 or not 1 <= self.maximum_attempts <= 5:
            raise ValueError("Use at least one second between requests and at most five attempts.")
        if min(self.connect_timeout_seconds, self.read_timeout_seconds) <= 0:
            raise ValueError("Timeouts must be positive.")
        if self.pilot_minimum_scored_days < 2:
            raise ValueError("The technical pilot needs at least two scored dates.")

    def snapshot(self):
        return asdict(self)


def load_config(path: Path, mode: str) -> Config:
    with path.open("rb") as handle:
        raw = tomllib.load(handle)
    if mode not in {"pilot", "development"}:
        raise ValueError("M1 cannot acquire or score the 2025 final test.")
    period = Period(**{key: date.fromisoformat(value) for key, value in raw.pop(mode).items()})
    raw.pop("development" if mode == "pilot" else "pilot")
    return Config(period=period, mode=mode, **raw)
