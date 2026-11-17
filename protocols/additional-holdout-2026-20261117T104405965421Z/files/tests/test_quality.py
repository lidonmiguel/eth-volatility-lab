"""Known calendar/return examples and corrupt-candle behavior."""

import numpy as np
import pandas as pd
import pytest

from eth_volatility_lab.quality import check_bars, realized_variance
from eth_volatility_lab.schemas import normalize_timestamps, save_table, DAILY_FIELDS


def process(raw, start="2020-01-01", days=2):
    first = pd.Timestamp(start, tz="UTC")
    bars, issues, counts = check_bars(raw, first, first + pd.Timedelta(days=days))
    daily = realized_variance(bars, first, first + pd.Timedelta(days=days))
    return bars, daily, issues, counts


@pytest.mark.parametrize("unit", ["ms", "us"])
def test_explicit_units_agree_and_preserve_midnight(unit, candles):
    raw = candles(unit=unit)
    normalized = normalize_timestamps(raw["raw_open_time"], unit)
    pd.testing.assert_series_equal(normalized, raw["open_time"], check_names=False)
    _, daily, _, _ = process(raw)
    assert daily["valid_day"].all()
    assert daily["valid_returns"].tolist() == [288, 288]


def test_unknown_unit_is_rejected():
    with pytest.raises(ValueError, match="ms or us"):
        normalize_timestamps(pd.Series([1577836800]), "s")


def test_noninteger_timestamp_is_not_guessed():
    parsed = normalize_timestamps(pd.Series(["1577836800000.5", "not-a-time"]), "ms")
    assert parsed.isna().all()


def test_boundary_return_belongs_to_new_day(candles):
    raw = candles()
    new_day = raw["open_time"].ge(pd.Timestamp("2020-01-02", tz="UTC"))
    raw.loc[new_day, ["open", "high", "low", "close"]] = 110.0
    _, daily, _, _ = process(raw)
    assert daily["rv"].iloc[0] == 0
    assert daily["rv"].iloc[1] == pytest.approx(np.log(1.1) ** 2)
    assert daily["volatility_percent"].iloc[1] == pytest.approx(100 * np.log(1.1))
    assert daily["valid_returns"].tolist() == [288, 288]


def test_preceding_close_is_mandatory(candles):
    _, daily, _, counts = process(candles(anchor=False))
    assert counts["missing_slots_with_anchor"] == 1
    assert daily["valid_returns"].tolist() == [287, 288]
    assert np.isnan(daily["rv"].iloc[0])
    assert daily["rv"].iloc[1] == 0


@pytest.mark.parametrize("timestamp,counts", [
    ("2020-01-01 00:00", [286, 288]),
    ("2020-01-01 12:00", [286, 288]),
    ("2020-01-01 23:55", [287, 287]),
])
def test_missing_bar_never_becomes_zero(candles, timestamp, counts):
    raw = candles()
    raw = raw.loc[raw["open_time"].ne(pd.Timestamp(timestamp, tz="UTC"))]
    bars, daily, _, quality = process(raw)
    assert quality["missing_slots_with_anchor"] == 1
    assert daily["valid_returns"].tolist() == counts
    assert np.isnan(bars.loc[pd.Timestamp(timestamp, tz="UTC"), "log_return"])
    assert np.isnan(daily["rv"].iloc[0])


def test_exact_duplicate_is_logged_and_collapsed(candles):
    raw = candles()
    raw = pd.concat([raw, raw.iloc[[30]]], ignore_index=True)
    _, daily, issues, counts = process(raw)
    assert counts["exact_duplicate_rows"] == 1
    assert daily["valid_day"].all()
    assert issues["reason"].str.contains("exact_duplicate_collapsed").any()


def test_conflicting_duplicate_invalidates_slot(candles):
    raw = candles()
    changed = raw.iloc[[30]].copy()
    changed[["open", "high", "low", "close"]] = 101.0
    raw = pd.concat([raw, changed], ignore_index=True)
    _, daily, issues, counts = process(raw)
    assert counts["conflicting_duplicate_slots"] == 1
    assert counts["invalid_observed_slots"] == 1
    assert issues["reason"].str.contains("conflicting_duplicate").sum() == 2
    assert not daily["valid_day"].iloc[0]


@pytest.mark.parametrize("column,value,reason", [
    ("open", 0.0, "nonpositive_price"),
    ("close", np.inf, "nonfinite_value"),
    ("close", np.nan, "nonfinite_value"),
    ("high", 99.0, "invalid_ohlc_order"),
    ("base_volume", -1.0, "negative_volume"),
    ("trade_count", 1.5, "invalid_trade_count"),
])
def test_invalid_values_are_quarantined(candles, column, value, reason):
    raw = candles()
    raw.loc[12, column] = value
    _, daily, issues, _ = process(raw)
    assert issues["reason"].str.contains(reason).any()
    assert not daily["valid_day"].iloc[0]
    assert np.isnan(daily["rv"].iloc[0])


def test_off_grid_bar_and_partial_day_are_invalid(candles):
    raw = candles().iloc[:-2].copy()
    raw.loc[12, "open_time"] += pd.Timedelta(seconds=30)
    raw.loc[12, "close_time"] += pd.Timedelta(seconds=30)
    _, daily, issues, counts = process(raw)
    assert issues["reason"].str.contains("off_grid_timestamp").any()
    assert counts["missing_slots_with_anchor"] == 3
    assert not daily["valid_day"].any()


def test_wrong_close_time_invalidates_bar(candles):
    raw = candles()
    raw.loc[10, "close_time"] += pd.Timedelta(milliseconds=1)
    _, daily, issues, _ = process(raw)
    assert issues["reason"].str.contains("invalid_close_time").any()
    assert not daily["valid_day"].iloc[0]


def test_zero_volume_and_true_zero_rv_are_retained(candles):
    raw = candles()
    raw[["base_volume", "quote_volume", "taker_base_volume", "taker_quote_volume"]] = 0.0
    _, daily, _, counts = process(raw)
    assert daily["valid_day"].all()
    assert daily["rv"].eq(0).all()
    assert counts["zero_volume_slots"] == 577


def test_leap_day_has_288_returns(candles, tmp_path):
    _, daily, _, _ = process(candles(start="2020-02-28"), start="2020-02-28")
    assert daily["date"].dt.day.tolist() == [28, 29]
    assert daily["valid_returns"].eq(288).all()
    path = tmp_path / "daily.parquet"
    save_table(daily, path, DAILY_FIELDS)
    pd.testing.assert_frame_equal(pd.read_parquet(path), daily)
