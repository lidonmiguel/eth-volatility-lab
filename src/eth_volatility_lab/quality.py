"""Conservative quality checks on a full UTC calendar grid, without filling prices."""

import numpy as np
import pandas as pd

from .schemas import NUMERIC_COLUMNS

BAR_DURATION = pd.Timedelta(minutes=5)


def check_bars(raw: pd.DataFrame, start, end):
    """Return regular bars, rejected/source issue rows, and count diagnostics."""
    frame = raw.copy()
    frame["reason"] = ""

    def flag(mask, reason):
        frame.loc[mask, "reason"] += reason + ";"

    timestamp_ok = frame["open_time"].notna()
    flag(~timestamp_ok, "invalid_timestamp")
    aligned = timestamp_ok & frame["open_time"].eq(frame["open_time"].dt.floor("5min"))
    flag(timestamp_ok & ~aligned, "off_grid_timestamp")
    if "in_archive_range" in frame:
        flag(~frame["in_archive_range"], "outside_archive_range")
    close_delta = pd.to_timedelta(frame.get("timestamp_unit", pd.Series("ms", index=frame.index)).map({"ms": 1_000_000, "us": 1_000}), unit="ns")
    flag(frame["close_time"].ne(frame["open_time"] + BAR_DURATION - close_delta), "invalid_close_time")
    numeric = frame[NUMERIC_COLUMNS].to_numpy(dtype=float)
    flag(~np.isfinite(numeric).all(axis=1), "nonfinite_value")
    flag(frame[["open", "high", "low", "close"]].le(0).any(axis=1), "nonpositive_price")
    price_order = (frame["low"].le(frame["open"]) & frame["open"].le(frame["high"])
                   & frame["low"].le(frame["close"]) & frame["close"].le(frame["high"]))
    flag(~price_order, "invalid_ohlc_order")
    volumes = ["base_volume", "quote_volume", "taker_base_volume", "taker_quote_volume"]
    flag(frame[volumes].lt(0).any(axis=1), "negative_volume")
    flag(frame["trade_count"].lt(0) | frame["trade_count"].mod(1).ne(0), "invalid_trade_count")

    counts = {"raw_rows": len(frame), "source_ordered": bool(frame["open_time"].is_monotonic_increasing)}
    comparable = ["open_time", "close_time", *NUMERIC_COLUMNS]
    exact = frame.duplicated(subset=comparable, keep="first")
    counts["exact_duplicate_rows"] = int(exact.sum())
    exact_issues = frame.loc[exact].copy()
    exact_issues["reason"] += "exact_duplicate_collapsed;"
    frame = frame.loc[~exact].copy()
    conflicts = frame["open_time"].notna() & frame.duplicated("open_time", keep=False)
    frame.loc[conflicts, "reason"] += "conflicting_duplicate;"
    counts["conflicting_duplicate_rows"] = int(conflicts.sum())
    counts["conflicting_duplicate_slots"] = int(frame.loc[conflicts, "open_time"].nunique())

    first = pd.Timestamp(start) - BAR_DURATION
    stop = pd.Timestamp(end)
    in_window = frame["open_time"].ge(first) & frame["open_time"].lt(stop)
    counts["unused_anchor_day_rows"] = int((~in_window & frame["reason"].eq("")).sum())
    counts["invalid_source_rows"] = int(frame["reason"].ne("").sum())
    issues = pd.concat([exact_issues, frame.loc[frame["reason"].ne("")]], ignore_index=True)
    counts["issue_rows"] = len(issues)

    # Conflicting values remain in the issue ledger; the regular slot is unusable.
    regular = frame.loc[in_window & aligned.reindex(frame.index, fill_value=False)].copy()
    regular = regular.drop_duplicates("open_time", keep="first").set_index("open_time").sort_index()
    regular["observed"] = True
    regular["bar_valid"] = regular["reason"].eq("")
    grid = pd.date_range(first, stop, freq="5min", inclusive="left", tz="UTC")
    regular = regular.reindex(grid)
    regular.index.name = "open_time"
    regular["observed"] = regular["observed"].eq(True)
    regular["bar_valid"] = regular["bar_valid"].eq(True)
    regular["reason"] = regular["reason"].fillna("missing_bar;")
    regular["bar_end"] = regular.index + BAR_DURATION
    adjacent = regular["bar_valid"] & regular["bar_valid"].shift(1, fill_value=False)
    regular["log_return"] = np.nan
    previous = regular["close"].shift(1)
    regular.loc[adjacent, "log_return"] = np.log(regular.loc[adjacent, "close"]) - np.log(previous.loc[adjacent])
    counts["expected_slots_with_anchor"] = len(regular)
    counts["missing_slots_with_anchor"] = int((~regular["observed"]).sum())
    counts["invalid_observed_slots"] = int((regular["observed"] & ~regular["bar_valid"]).sum())
    counts["zero_volume_slots"] = int((regular["bar_valid"] & regular["base_volume"].eq(0)).sum())
    return regular, issues, counts


def realized_variance(bars, start, end):
    """Require 288 valid adjacent returns; incomplete dates have null targets."""
    selected = bars.loc[(bars.index >= start) & (bars.index < end)].copy()
    selected["date"] = selected.index.floor("D")
    selected["squared_return"] = selected["log_return"].pow(2)
    grouped = selected.groupby("date", sort=True)
    daily = grouped.agg(
        observed_bars=("observed", "sum"), valid_bars=("bar_valid", "sum"),
        valid_returns=("log_return", "count"), rv=("squared_return", "sum"),
        daily_log_return=("log_return", "sum"), base_volume=("base_volume", "sum"),
        quote_volume=("quote_volume", "sum"),
    )
    calendar = pd.date_range(start, end, freq="D", inclusive="left", tz="UTC")
    daily = daily.reindex(calendar)
    daily.index.name = "date"
    daily["expected_bars"] = 288
    daily["valid_day"] = daily["valid_bars"].eq(288) & daily["valid_returns"].eq(288)
    daily["reasons"] = ""
    daily.loc[daily["observed_bars"].lt(288), "reasons"] += "missing_bars;"
    daily.loc[daily["valid_bars"].lt(daily["observed_bars"]), "reasons"] += "invalid_bars;"
    daily.loc[daily["valid_returns"].lt(288), "reasons"] += "incomplete_adjacent_returns;"
    daily.loc[~daily["valid_day"], ["rv", "daily_log_return", "base_volume", "quote_volume"]] = np.nan
    daily["volatility_percent"] = 100 * np.sqrt(daily["rv"])
    return daily.reset_index()
