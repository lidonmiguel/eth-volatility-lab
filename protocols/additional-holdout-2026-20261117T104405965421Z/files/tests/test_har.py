"""Calendar HAR features, OLS scale, monthly label cutoffs and leakage checks."""

import numpy as np
import pandas as pd
import pytest

from eth_volatility_lab.har import COMPONENTS, fit_har, har_features, positive_forecast, training_rows, walk_forward_har
from eth_volatility_lab.baselines import persistence
from eth_volatility_lab.comparison import calendar_blocks


@pytest.fixture
def har_daily():
    dates = pd.date_range("2019-12-01", "2020-06-30", tz="UTC")
    rng = np.random.default_rng(29)
    return pd.DataFrame({"date": dates, "rv": np.exp(rng.normal(-7, 0.5, len(dates))),
                         "valid_day": True, "reasons": ""})


def test_known_calendar_components(daily_calendar):
    daily_calendar["rv"] = np.arange(1, len(daily_calendar) + 1, dtype=float)
    features = har_features(daily_calendar).set_index("target_date")
    row = features.loc["2020-01-01"]
    assert row[COMPONENTS].to_numpy(dtype=float) == pytest.approx([31, 28, 16.5])
    assert row["feature_date"] == pd.Timestamp("2019-12-31", tz="UTC")
    assert row["max_source_bar_end"] == pd.Timestamp("2020-01-01", tz="UTC")


@pytest.mark.parametrize("remove_row", [False, True])
def test_missing_day_breaks_calendar_windows_without_compression(daily_calendar, remove_row):
    missing = daily_calendar["date"].eq(pd.Timestamp("2020-01-01", tz="UTC"))
    if remove_row:
        changed = daily_calendar.loc[~missing]
    else:
        changed = daily_calendar.copy()
        changed.loc[missing, ["rv", "valid_day"]] = [np.nan, False]
    features = har_features(changed).set_index("target_date")
    assert features.loc["2020-01-01", "origin_eligible"]
    assert not features.loc["2020-01-02":"2020-01-31", "origin_eligible"].any()
    assert features.loc["2020-02-01", "origin_eligible"]
    assert pd.isna(features.loc["2020-01-02", "rv_1d"])
    assert pd.isna(features.loc["2020-01-08", "rv_30d"])
    assert np.isfinite(features.loc["2020-01-09", "rv_7d"])


def test_leap_day_target_and_feature_alignment(har_daily):
    feature = har_features(har_daily).set_index("target_date").loc["2020-02-29"]
    expected = har_daily.loc[har_daily["date"].eq(pd.Timestamp("2020-02-28", tz="UTC")), "rv"].iloc[0]
    assert feature["rv_1d"] == expected
    assert feature["feature_date"] == pd.Timestamp("2020-02-28", tz="UTC")


def test_training_boundary_uses_only_completed_targets(har_daily):
    rows = training_rows(har_daily, "2020-03-01")
    assert len(rows) == 60
    assert rows["target_date"].min() == pd.Timestamp("2020-01-01", tz="UTC")
    assert rows["target_date"].max() == pd.Timestamp("2020-02-29", tz="UTC")
    assert rows["label_end"].max() == pd.Timestamp("2020-03-01", tz="UTC")
    assert rows["feature_date"].max() == pd.Timestamp("2020-02-28", tz="UTC")
    assert rows["max_source_bar_end"].le(rows["target_date"]).all()


def test_known_ols_in_variance_levels_and_no_log_retransformation():
    rng = np.random.default_rng(8)
    x = rng.uniform(0.001, 0.01, size=(100, 3))
    coefficients = np.array([0.01, 0.2, 0.1, -0.3])
    y = np.column_stack([np.ones(len(x)), x]) @ coefficients
    rows = pd.DataFrame(x, columns=COMPONENTS).assign(rv=y)
    fitted = fit_har(rows)
    np.testing.assert_allclose(fitted.coefficients, coefficients, atol=1e-12)
    np.testing.assert_allclose(fitted.predict_raw(x), y, atol=1e-12)
    assert fitted.rank == 4
    assert fitted.standardized_condition < fitted.raw_condition
    assert fitted.predict_raw(np.array([[0, 0, 1.0]]))[0] < 0
    assert positive_forecast(fitted.predict_raw(np.array([[0, 0, 1.0]])))[0] == 1e-12


def test_nonfinite_predictions_are_failures_not_floor_values():
    with pytest.raises(ValueError, match="finite"):
        positive_forecast([np.nan])
    np.testing.assert_array_equal(positive_forecast([-1.0, 0.0, 0.0004]), [1e-12, 1e-12, 0.0004])


def test_constant_rank_deficient_fit_fails_explicitly():
    frame = pd.DataFrame({name: np.ones(70) for name in COMPONENTS}).assign(rv=0.01)
    with pytest.raises(ValueError, match="constant"):
        fit_har(frame)


def test_monthly_refits_freeze_coefficients_within_month(har_daily):
    forecasts, fits, audit = walk_forward_har(har_daily, "2020-03-01", "2020-05-31")
    assert fits["training_rows"].tolist() == [60, 91, 121]
    assert fits["status"].eq("fitted").all()
    assert (audit["label_end"] <= audit["fit_origin"]).all()
    assert (audit["max_source_bar_end"] <= audit["target_date"]).all()
    assert forecasts.groupby(forecasts["target_date"].dt.month)["fit_id"].nunique().eq(1).all()
    assert forecasts["max_source_bar_end"].le(forecasts["logical_cutoff"]).all()


def test_current_and_future_mutations_leave_earlier_forecasts_unchanged(har_daily):
    original, fits, _ = walk_forward_har(har_daily, "2020-03-01", "2020-05-31")
    changed = har_daily.copy()
    changed.loc[changed["date"].ge(pd.Timestamp("2020-04-10", tz="UTC")), "rv"] *= 50
    mutated, changed_fits, _ = walk_forward_har(changed, "2020-03-01", "2020-05-31")
    prior = original["target_date"].le(pd.Timestamp("2020-04-10", tz="UTC"))
    np.testing.assert_allclose(original.loc[prior, "raw_variance_forecast"], mutated.loc[prior, "raw_variance_forecast"], atol=0, rtol=0)
    fitted_columns = [name for name in fits.columns if name not in {"forecast_floor_count", "raw_prediction_min"}]
    pd.testing.assert_frame_equal(fits.iloc[:2][fitted_columns], changed_fits.iloc[:2][fitted_columns])
    assert not np.allclose(original.loc[~prior, "raw_variance_forecast"], mutated.loc[~prior, "raw_variance_forecast"])


def test_fit_failure_is_logged_not_silently_excluded(har_daily):
    _, fits, _ = walk_forward_har(har_daily, "2020-03-01", "2020-05-31", minimum_rows=1000)
    assert fits["status"].tolist() == ["failed"]
    assert "at least 1000" in fits["error"].iloc[0]


def test_operational_persistence_does_not_need_30_days(daily_calendar):
    daily_calendar.loc[daily_calendar["date"].eq(pd.Timestamp("2020-01-01", tz="UTC")), ["rv", "valid_day"]] = [np.nan, False]
    original = persistence(daily_calendar, "2020-01-03", "2020-01-03")
    features = har_features(daily_calendar).set_index("target_date")
    assert original["origin_eligible"].iloc[0]
    assert not original["common_origin_eligible"].iloc[0]
    assert not features.loc["2020-01-03", "origin_eligible"]


def test_bootstrap_blocks_match_real_calendar_and_reject_duplicates():
    dates = pd.date_range("2023-01-01", "2024-12-31", tz="UTC")
    dates = dates[~dates.isin(pd.date_range("2023-03-24", "2023-04-23", tz="UTC"))]
    for length, expected in [(7, 688), (14, 674), (30, 642)]:
        _, blocks = calendar_blocks(dates, length)
        assert len(blocks) == expected
        for block in blocks:
            assert np.diff(dates[block].asi8).tolist() == [pd.Timedelta(days=1).value] * (length - 1)
    with pytest.raises(ValueError):
        calendar_blocks(dates.append(dates[:1]), 7)


def test_2025_evaluation_is_rejected(har_daily):
    with pytest.raises(ValueError, match="2025"):
        walk_forward_har(har_daily, "2024-12-01", "2025-01-01")
