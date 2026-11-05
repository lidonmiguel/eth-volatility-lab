"""Synthetic checks for fixed-budget tree features, scaling and chronological fits."""

import numpy as np
import pandas as pd
import pytest

from eth_volatility_lab.har import positive_forecast, training_rows
from eth_volatility_lab.tree import FEATURES, FIXED, candidate_grid, fit_tree, tree_features, walk_forward_tree


@pytest.fixture
def tree_daily():
    dates = pd.date_range("2019-12-01", "2020-06-30", tz="UTC")
    rng = np.random.default_rng(39)
    return pd.DataFrame(dict(date=dates, rv=np.exp(rng.normal(-7, .5, len(dates))), valid_day=True,
        daily_log_return=rng.normal(0, .02, len(dates)), base_volume=rng.uniform(100, 2000, len(dates))))


def test_known_tree_features_use_prior_calendar_days(tree_daily):
    tree_daily["rv"] = np.arange(1, len(tree_daily) + 1, dtype=float)
    tree_daily["base_volume"] = tree_daily["rv"] * 10
    tree_daily["daily_log_return"] = tree_daily["rv"] / 100
    row = tree_features(tree_daily).set_index("target_date").loc["2020-01-01"]
    np.testing.assert_allclose(row[FEATURES].to_numpy(dtype=float),
        [31, 30, 25, 28, 16.5, .31, np.log1p(310), np.log1p(280)])
    assert row["max_source_bar_end"] == pd.Timestamp("2020-01-01", tz="UTC")


@pytest.mark.parametrize("remove", [False, True])
def test_tree_windows_never_compress_missing_calendar_days(tree_daily, remove):
    missing = tree_daily["date"].eq(pd.Timestamp("2020-01-01", tz="UTC"))
    if remove:
        tree_daily = tree_daily.loc[~missing]
    else:
        tree_daily.loc[missing, "valid_day"] = False
        tree_daily.loc[missing, "rv"] = np.nan
    features = tree_features(tree_daily).set_index("target_date")
    assert features.loc["2020-01-01", "origin_eligible"]
    assert not features.loc["2020-01-02":"2020-01-31", "origin_eligible"].any()
    assert features.loc["2020-02-01", "origin_eligible"]
    assert pd.isna(features.loc["2020-01-02", "log1p_base_volume"])
    assert pd.isna(features.loc["2020-01-08", "rv_lag_6d"])


@pytest.mark.parametrize("column,value", [("base_volume", -1), ("base_volume", np.nan), ("daily_log_return", np.inf)])
def test_missing_invalid_predictors_are_not_native_imputed_or_silently_dropped(tree_daily, column, value):
    tree_daily.loc[40, column] = value
    with pytest.raises(ValueError):
        tree_features(tree_daily)


def test_fixed_grid_and_estimator_prevent_random_validation():
    grid = candidate_grid()
    assert len(grid) == len({tuple(sorted(row.items())) for row in grid}) == 12
    assert set(row["max_leaf_nodes"] for row in grid) == {3, 7, 15}
    assert set(row["max_iter"] for row in grid) == {100, 200}
    assert set(row["l2_regularization"] for row in grid) == {0, 1}
    assert FIXED["early_stopping"] is False
    assert FIXED["random_state"] == 42
    assert FIXED["loss"] == "squared_error"


def test_target_scaling_is_train_only_linear_and_exactly_inverted(tree_daily):
    rows = training_rows(tree_daily, "2020-03-01", features=tree_features(tree_daily))
    fit = fit_tree(rows, candidate_grid()[0])
    assert fit.target_scale == rows["rv"].mean()
    assert len(rows) == 60
    x = rows[FEATURES].to_numpy()
    np.testing.assert_allclose(fit.predict_raw(x), fit.estimator.predict(x) * rows["rv"].mean())
    assert not fit.estimator.do_early_stopping_
    assert fit.estimator.n_iter_ == 100
    with pytest.raises(ValueError, match="finite"):
        fit.predict_raw(np.full((1, 8), np.nan))


def test_valid_zero_target_and_floor_without_log_retransformation(tree_daily):
    tree_daily["rv"] = 0.0
    rows = training_rows(tree_daily, "2020-03-01", features=tree_features(tree_daily))
    fit = fit_tree(rows, candidate_grid()[0])
    assert fit.target_scale == 1e-12
    raw = fit.predict_raw(rows[FEATURES].to_numpy())
    np.testing.assert_allclose(raw, 0.0, atol=0)
    np.testing.assert_array_equal(positive_forecast(raw), np.full(len(rows), 1e-12))


def test_monthly_fit_boundaries_and_scale_use_completed_labels(tree_daily):
    forecast, fits, audit = walk_forward_tree(tree_daily, "2020-03-01", "2020-05-31", candidate_grid()[0])
    assert fits["training_rows"].tolist() == [60, 91, 121]
    assert (audit["label_end"] <= audit["fit_origin"]).all()
    assert (audit["max_source_bar_end"] <= audit["target_date"]).all()
    assert forecast.groupby(forecast["target_date"].dt.month)["fit_id"].nunique().eq(1).all()
    assert fits["training_last_target"].iloc[0] == pd.Timestamp("2020-02-29", tz="UTC")
    for _, fit in fits.iterrows():
        historical = audit.loc[audit["fit_id"].eq(fit["fit_id"])]
        assert fit["target_scale"] == historical["rv"].mean()


def test_future_rv_return_volume_and_quality_cannot_change_earlier_forecasts(tree_daily):
    original, fits, _ = walk_forward_tree(tree_daily, "2020-03-01", "2020-05-31", candidate_grid()[0])
    changed = tree_daily.copy()
    future = changed["date"].ge(pd.Timestamp("2020-04-10", tz="UTC"))
    changed.loc[future, "rv"] *= 30
    changed.loc[future, "base_volume"] *= 10
    changed.loc[future, "daily_log_return"] += .5
    changed.loc[changed["date"].eq(pd.Timestamp("2020-04-15", tz="UTC")), "valid_day"] = False
    mutated, other_fits, _ = walk_forward_tree(changed, "2020-03-01", "2020-05-31", candidate_grid()[0])
    past = original["target_date"].le(pd.Timestamp("2020-04-10", tz="UTC"))
    np.testing.assert_allclose(original.loc[past, "raw_variance_forecast"], mutated.loc[past, "raw_variance_forecast"], atol=0, rtol=0)
    columns = [c for c in fits if c not in {"fit_seconds", "prediction_seconds", "forecast_floor_count", "raw_prediction_min"}]
    pd.testing.assert_frame_equal(fits.iloc[:2][columns], other_fits.iloc[:2][columns])
    assert not np.isclose(fits.iloc[-1]["target_scale"], other_fits.iloc[-1]["target_scale"])


def test_training_failure_and_final_test_guard(tree_daily):
    with pytest.raises(ValueError, match="2025"):
        walk_forward_tree(tree_daily, "2024-12-01", "2025-01-01", candidate_grid()[0])
    with pytest.raises(ValueError, match="twelve"):
        fit_tree(pd.DataFrame(), dict(max_leaf_nodes=31, max_iter=500, l2_regularization=1))
    short = tree_daily.loc[tree_daily["date"].le(pd.Timestamp("2020-01-31", tz="UTC"))]
    forecast, fits, _ = walk_forward_tree(short, "2020-01-01", "2020-01-31", candidate_grid()[0])
    assert fits["status"].tolist() == ["failed"]
    assert not forecast["status"].eq("predicted").any()
