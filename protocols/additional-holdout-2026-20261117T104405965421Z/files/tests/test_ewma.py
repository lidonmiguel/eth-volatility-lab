"""Hand-calculated daily EWMA initialization, causal updates and gap reset."""

import numpy as np
import pandas as pd
import pytest

from eth_volatility_lab.baselines import ewma, persistence
from eth_volatility_lab.comparison import select_training_decay


def test_initial_mean_and_first_recursive_updates(daily_calendar):
    result = ewma(daily_calendar, "2019-12-31", "2020-01-02", 0.9)
    initial = np.mean(np.arange(1, 31) / 10000)
    expected_jan1 = 0.9 * initial + 0.1 * 31 / 10000
    expected_jan2 = 0.9 * expected_jan1 + 0.1 * 32 / 10000
    assert result["raw_variance_forecast"].tolist() == pytest.approx([initial, expected_jan1, expected_jan2])
    assert result["logical_cutoff"].equals(result["target_date"])
    assert result["max_source_bar_end"].le(result["logical_cutoff"]).all()


def test_constant_variance_is_preserved(daily_calendar):
    daily_calendar["rv"] = 0.0004
    result = ewma(daily_calendar, "2020-01-01", "2020-02-29", 0.99)
    np.testing.assert_allclose(result["variance_forecast"], 0.0004)
    np.testing.assert_allclose(result["volatility_forecast_percent"], 2.0)


def test_zero_decay_matches_persistence_after_initial_update(daily_calendar):
    smoothed = ewma(daily_calendar, "2020-01-01", "2020-01-05", 0)
    original = persistence(daily_calendar, "2020-01-01", "2020-01-05")
    np.testing.assert_allclose(smoothed["variance_forecast"], original["variance_forecast"])


def test_invalid_day_clears_state_and_requires_30_calendar_days(daily_calendar):
    bad = daily_calendar["date"].eq(pd.Timestamp("2020-01-01", tz="UTC"))
    daily_calendar.loc[bad, ["rv", "valid_day"]] = [np.nan, False]
    result = ewma(daily_calendar, "2020-01-01", "2020-02-02", 0.9).set_index("target_date")
    assert result.loc["2020-01-01", "origin_eligible"]
    assert not result.loc["2020-01-02":"2020-01-31", "origin_eligible"].any()
    expected = daily_calendar.loc[daily_calendar["date"].between(
        pd.Timestamp("2020-01-02", tz="UTC"), pd.Timestamp("2020-01-31", tz="UTC")), "rv"].mean()
    assert result.loc["2020-02-01", "raw_variance_forecast"] == pytest.approx(expected)
    assert result.loc["2020-01-02":"2020-01-31", "variance_forecast"].isna().all()
    with pytest.raises(ValueError, match="complete daily calendar"):
        ewma(daily_calendar.loc[~bad], "2020-01-01", "2020-02-02", 0.9)


def test_current_and_future_outcomes_do_not_change_issued_forecast(daily_calendar):
    reference = ewma(daily_calendar, "2020-01-01", "2020-01-05", 0.94)
    changed = daily_calendar.copy()
    changed.loc[changed["date"].ge(pd.Timestamp("2020-01-03", tz="UTC")), "rv"] *= 100
    mutated = ewma(changed, "2020-01-01", "2020-01-05", 0.94)
    np.testing.assert_allclose(reference["variance_forecast"].iloc[:3], mutated["variance_forecast"].iloc[:3])
    assert mutated["variance_forecast"].iloc[3] != reference["variance_forecast"].iloc[3]


def test_real_zero_variance_is_not_a_missing_day(daily_calendar):
    daily_calendar["rv"] = 0.0
    result = ewma(daily_calendar, "2020-01-01", "2020-01-05", 0.8)
    assert result["origin_eligible"].all()
    assert result["raw_variance_forecast"].eq(0).all()
    assert result["variance_forecast"].eq(1e-12).all()


@pytest.mark.parametrize("decay", [-0.1, 1.0, np.nan, np.inf])
def test_invalid_decay_rejected(daily_calendar, decay):
    with pytest.raises(ValueError, match="decay"):
        ewma(daily_calendar, "2020-01-01", "2020-01-05", decay)


def test_training_selection_cannot_use_validation_outcomes():
    dates = pd.date_range("2019-12-01", "2024-12-31", tz="UTC")
    daily = pd.DataFrame({"date": dates, "rv": 0.0001 * (2 + np.sin(np.arange(len(dates)) / 10)),
                          "valid_day": True, "reasons": ""})
    candidates = [0.80, 0.90, 0.94, 0.97, 0.99]
    selected, table = select_training_decay(daily, candidates, "2021-01-01", "2022-12-31", 1e-12)
    changed = daily.copy()
    changed.loc[changed["date"].ge(pd.Timestamp("2023-01-01", tz="UTC")), "rv"] *= 1e12
    repeated, repeated_table = select_training_decay(changed, candidates, "2021-01-01", "2022-12-31", 1e-12)
    assert selected == repeated
    pd.testing.assert_frame_equal(table, repeated_table)
    with pytest.raises(ValueError, match="training subperiod"):
        select_training_decay(daily, candidates, "2023-01-01", "2024-12-31", 1e-12)
