"""The technical pilot and full-year validation have distinct declared gates."""

from pathlib import Path

import pandas as pd

from eth_volatility_lab.baselines import persistence
from eth_volatility_lab.config import load_config
from eth_volatility_lab.evaluation import coverage_gates, join_outcomes

ROOT = Path(__file__).resolve().parents[1]


def test_pilot_keeps_gaps_but_requires_scored_examples(daily_calendar):
    config = load_config(ROOT / "configs/m1.toml", "pilot")
    forecasts = persistence(daily_calendar, config.period.evaluation_start, config.period.evaluation_end)
    scored = join_outcomes(forecasts, daily_calendar)
    scored.loc[2:, "common_scored"] = False
    gates = coverage_gates(daily_calendar, scored, config)
    assert gates["passed"]
    assert gates["evaluation_common"][0]["gate_kind"] == "pilot_technical_minimum"
    scored.loc[:, "common_scored"] = False
    assert not coverage_gates(daily_calendar, scored, config)["passed"]


def test_development_still_requires_90_percent_common_dates():
    config = load_config(ROOT / "configs/m1.toml", "development")
    dates = pd.date_range("2019-12-01", "2024-12-31", tz="UTC")
    daily = pd.DataFrame({"date": dates, "rv": 0.01, "valid_day": True, "reasons": ""})
    forecasts = persistence(daily, config.period.evaluation_start, config.period.evaluation_end)
    scored = join_outcomes(forecasts, daily)
    assert coverage_gates(daily, scored, config)["passed"]
    scored.loc[scored["target_date"].between(pd.Timestamp("2023-01-01", tz="UTC"), pd.Timestamp("2023-02-15", tz="UTC")), "common_scored"] = False
    gates = coverage_gates(daily, scored, config)
    assert not gates["passed"]
    assert gates["evaluation_common"][0]["required"] == 0.90
