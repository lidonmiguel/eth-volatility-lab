"""Synthetic candles are confined to tests and never used as empirical fallback."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


def pytest_configure(config):
    """Allow a fresh checkout to use the configured project-local scratch path."""
    if config.option.basetemp:
        Path(config.option.basetemp).resolve().parent.mkdir(parents=True, exist_ok=True)


@pytest.fixture
def candles():
    def factory(start="2020-01-01", days=2, anchor=True, unit="ms"):
        first = pd.Timestamp(start, tz="UTC") - pd.Timedelta(minutes=5)
        index = pd.date_range(first, periods=days * 288 + 1, freq="5min", tz="UTC")
        frame = pd.DataFrame({"open_time": index, "close_time": index + pd.Timedelta(minutes=5) - pd.Timedelta(1, unit=unit)})
        for column in ("open", "high", "low", "close"):
            frame[column] = 100.0
        frame["base_volume"] = 2.0
        frame["quote_volume"] = 200.0
        frame["trade_count"] = 3.0
        frame["taker_base_volume"] = 1.0
        frame["taker_quote_volume"] = 100.0
        frame["raw_open_time"] = (index.as_unit(unit).asi8).astype(str)
        frame["timestamp_unit"] = unit
        frame["source_file"] = "synthetic-test-only.csv"
        frame["source_sha256"] = "0" * 64
        frame["source_row"] = np.arange(len(frame)) + 1
        frame["in_archive_range"] = True
        return frame if anchor else frame.iloc[1:].copy()
    return factory


@pytest.fixture
def daily_calendar():
    dates = pd.date_range("2019-12-01", "2020-02-29", tz="UTC")
    return pd.DataFrame({"date": dates, "rv": np.arange(1, len(dates) + 1, dtype=float) / 10000,
                         "valid_day": True, "reasons": ""})
