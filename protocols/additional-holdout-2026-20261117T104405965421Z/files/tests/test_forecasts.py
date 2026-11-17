"""Calendar alignment, eligibility, leakage, and score units."""

import numpy as np
import pandas as pd
import pytest

from eth_volatility_lab.baselines import persistence
from eth_volatility_lab.evaluation import join_outcomes, metrics, score_arrays


def test_next_day_alignment_and_future_mutation(daily_calendar):
    forecast = persistence(daily_calendar, "2020-01-01", "2020-01-03")
    prior = daily_calendar.loc[daily_calendar["date"].eq(pd.Timestamp("2019-12-31", tz="UTC")), "rv"].iloc[0]
    assert forecast["raw_variance_forecast"].iloc[0] == prior
    changed = daily_calendar.copy()
    changed.loc[changed["date"].ge(pd.Timestamp("2020-01-01", tz="UTC")), "rv"] *= 100
    mutated = persistence(changed, "2020-01-01", "2020-01-03")
    assert mutated["variance_forecast"].iloc[0] == forecast["variance_forecast"].iloc[0]
    assert forecast["max_source_bar_end"].le(forecast["logical_cutoff"]).all()
    assert forecast["target_end"].sub(forecast["target_date"]).eq(pd.Timedelta(days=1)).all()


def test_calendar_gap_is_not_compressed(daily_calendar):
    changed = daily_calendar.copy()
    changed.loc[changed["date"].eq(pd.Timestamp("2020-01-01", tz="UTC")), ["rv", "valid_day"]] = [np.nan, False]
    forecasts = persistence(changed, "2020-01-01", "2020-02-02")
    lookup = forecasts.set_index("target_date")
    assert not lookup.loc["2020-01-02", "origin_eligible"]
    assert not lookup.loc["2020-01-31", "common_origin_eligible"]
    assert lookup.loc["2020-02-01", "common_origin_eligible"]
    with pytest.raises(ValueError, match="complete daily calendar"):
        persistence(changed.drop(index=31), "2020-01-01", "2020-01-03")


def test_forecast_floor_and_zero_outcome(daily_calendar):
    daily_calendar["rv"] = 0.0
    forecast = persistence(daily_calendar, "2020-01-01", "2020-01-01")
    assert forecast["variance_forecast"].iloc[0] == 1e-12
    scored = join_outcomes(forecast, daily_calendar)
    assert np.isfinite(scored["qlike"]).all()
    assert metrics(scored)["common_30_day"]["forecast_floor_count"] == 1


def test_score_units_and_known_qlike():
    qlike, mae = score_arrays([0.0004, 0], [0.0001, 0.0001])
    assert qlike.tolist() == pytest.approx([np.log(0.0001) + 4, np.log(0.0001)])
    assert mae.tolist() == pytest.approx([1, 1])


@pytest.mark.parametrize("y,h", [([-1], [1]), ([1], [0]), ([np.nan], [1]), ([], [])])
def test_invalid_metrics_fail(y, h):
    with pytest.raises(ValueError):
        score_arrays(y, h)


def test_actual_target_invalidity_cannot_remove_forecast(daily_calendar):
    forecasts = persistence(daily_calendar, "2020-01-01", "2020-01-03")
    daily_calendar.loc[daily_calendar["date"].eq(pd.Timestamp("2020-01-01", tz="UTC")), ["rv", "valid_day"]] = [np.nan, False]
    scored = join_outcomes(forecasts, daily_calendar)
    assert len(scored) == 3
    assert scored["origin_eligible"].all()
    assert not scored["persistence_scored"].iloc[0]
    assert np.isfinite(scored["variance_forecast"]).all()


def test_daily_weighted_aggregation_not_monthly_means(daily_calendar):
    forecasts = persistence(daily_calendar, "2020-01-01", "2020-02-29")
    scored = join_outcomes(forecasts, daily_calendar)
    summary = metrics(scored)
    assert summary["common_30_day"]["n"] == 60
    assert summary["common_30_day"]["mean_qlike"] == pytest.approx(scored["qlike"].mean())
    assert summary["by_year_common"][0]["n"] == 60
