"""QLIKE contract equivalence and paired dependence-preserving resampling."""

import numpy as np
import pandas as pd
import pytest

from eth_volatility_lab.baselines import ewma, persistence
from eth_volatility_lab.comparison import calendar_blocks, pair_forecasts, paired_block_bootstrap
from eth_volatility_lab.evaluation import normalized_qlike, score_arrays
from eth_volatility_lab.exploration import calendar_autocorrelations, training_only
from eth_volatility_lab.m2 import load_m2_config


def test_qlike_constants_rankings_and_paired_differences():
    y = np.array([1e-6, 0.0001, 0.001, 0.02])
    forecasts = [y.copy(), 2 * y, np.array([0.0003, 0.002, 0.003, 0.004])]
    omitted, normalized = [], []
    for h in forecasts:
        old, _ = score_arrays(y, h)
        diagnostic = normalized_qlike(y, h)
        np.testing.assert_allclose(old - diagnostic, np.log(y) + 1, rtol=1e-12, atol=1e-12)
        omitted.append(old)
        normalized.append(diagnostic)
    assert np.any(omitted[0] < 0)
    np.testing.assert_array_equal(np.argsort(np.mean(omitted, axis=1)), np.argsort(np.mean(normalized, axis=1)))
    np.testing.assert_allclose(omitted[1] - omitted[2], normalized[1] - normalized[2], atol=1e-12)


def test_normalized_score_does_not_floor_zero_observation():
    with pytest.raises(ValueError, match="strictly positive"):
        normalized_qlike([0], [1e-12])
    assert np.isfinite(score_arrays([0], [1e-12])[0]).all()


def test_identical_date_eligibility_and_no_selective_model_drops(daily_calendar):
    p = persistence(daily_calendar, "2020-01-01", "2020-02-29")
    e = ewma(daily_calendar, "2020-01-01", "2020-02-29", 0.9)
    paired = pair_forecasts(daily_calendar, p, e)
    assert paired["scored"].sum() == 60
    e.loc[0, "origin_eligible"] = False
    with pytest.raises(ValueError, match="otherwise common"):
        pair_forecasts(daily_calendar, p, e)


def test_issue_time_contract_rejects_future_bar_end(daily_calendar):
    p = persistence(daily_calendar, "2020-01-01", "2020-01-03")
    e = ewma(daily_calendar, "2020-01-01", "2020-01-03", 0.9)
    e.loc[0, "max_source_bar_end"] += pd.Timedelta(minutes=5)
    with pytest.raises(ValueError, match="Future information"):
        pair_forecasts(daily_calendar, p, e)


def test_bootstrap_never_crosses_calendar_gap_and_is_seeded():
    dates = pd.date_range("2020-01-01", periods=100, tz="UTC").delete(range(35, 42))
    starts, indices = calendar_blocks(dates, 7)
    assert len(starts) == len(dates) - 12
    assert all(dates[row[-1]] - dates[row[0]] == pd.Timedelta(days=6) for row in indices)
    paired = pd.DataFrame({"target_date": dates, "scored": True,
                           "delta_qlike": np.arange(len(dates)) / 1000,
                           "delta_mae_pp": 2 * np.arange(len(dates)) / 1000})
    first = paired_block_bootstrap(paired, 7, 100, 42)
    repeated = paired_block_bootstrap(paired, 7, 100, 42)
    pd.testing.assert_frame_equal(first[0], repeated[0])
    pd.testing.assert_frame_equal(first[1], repeated[1])
    np.testing.assert_allclose(first[1]["delta_mae_pp"], 2 * first[1]["delta_qlike"])
    assert first[0]["covered_n"].eq(len(dates)).all()


def test_constant_paired_difference_has_degenerate_interval():
    dates = pd.date_range("2020-01-01", periods=60, tz="UTC")
    paired = pd.DataFrame({"target_date": dates, "scored": True, "delta_qlike": -0.25, "delta_mae_pp": 0.5})
    summary, _, _, _ = paired_block_bootstrap(paired, 7, 100, 42)
    assert summary["ci_low"].tolist() == pytest.approx([-0.25, 0.5])
    assert summary["ci_high"].tolist() == pytest.approx([-0.25, 0.5])


def test_short_runs_are_disclosed_not_bridged():
    dates = pd.date_range("2020-01-01", periods=60, tz="UTC").append(pd.date_range("2020-04-01", periods=3, tz="UTC"))
    paired = pd.DataFrame({"target_date": dates, "scored": True, "delta_qlike": 0.1, "delta_mae_pp": 0.2})
    summary, _, _, covered = paired_block_bootstrap(paired, 7, 100, 42)
    assert summary["common_n"].eq(63).all()
    assert summary["covered_n"].eq(60).all()
    assert len(covered) == 60


def test_autocorrelation_preserves_calendar_and_training_filter():
    dates = pd.date_range("2020-01-01", "2024-12-31", tz="UTC")
    x = np.sin(np.arange(len(dates)) / 5)
    frame = pd.DataFrame({"date": dates, "daily_log_return": x, "rv": x + 2,
                          "base_volume": 100 * (x + 2), "valid_day": True})
    bad = frame["date"].eq(pd.Timestamp("2020-06-01", tz="UTC"))
    frame.loc[bad, "valid_day"] = False
    training = training_only(frame)
    assert len(training) == 1096
    acf = calendar_autocorrelations(frame, 1)
    assert acf["n_pairs"].eq(1093).all()
    frame.loc[frame["date"].ge(pd.Timestamp("2023-01-01", tz="UTC")), "rv"] = 1e12
    pd.testing.assert_frame_equal(acf, calendar_autocorrelations(frame, 1))


def test_configuration_rejects_2025(tmp_path):
    from pathlib import Path
    text = (Path(__file__).resolve().parents[1] / "configs/m2.toml").read_text()
    bad = tmp_path / "bad.toml"
    bad.write_text(text.replace('validation_end = "2024-12-31"', 'validation_end = "2025-12-31"'))
    with pytest.raises(ValueError, match="sealed 2025"):
        load_m2_config(bad)
