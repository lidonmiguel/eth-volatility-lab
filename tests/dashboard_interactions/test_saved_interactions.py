"""Interactive dashboard controls read only pinned saved artifacts and never move the frozen headline.

Kept outside the top-level tests/*.py set, which the 2026 registration freezes byte for byte.
"""

from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "dashboard"))
from artifacts import load_evidence, window, window_summary


@pytest.fixture(scope="module")
def evidence():
    if not (ROOT / "reports/m5-final/report.json").exists():
        pytest.skip("Original saved M4/M5 artifacts are required for interaction tests; see docs/reproduction.md.")
    return load_evidence()


def app_test(monkeypatch):
    module = pytest.importorskip("streamlit.testing.v1")
    monkeypatch.setenv("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
    return module.AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=20)


def test_ewma_series_comes_from_the_pinned_loss_ledger(evidence):
    ledger = evidence.final["paired_daily_losses"]
    np.testing.assert_allclose(evidence.daily["ewma"], 100 * np.sqrt(ledger["ewma_forecast"]), rtol=0, atol=0)
    np.testing.assert_allclose(evidence.daily["ewma_absolute_error_pp"], ledger["ewma_mae_pp"], rtol=0, atol=0)
    np.testing.assert_allclose(evidence.daily["ewma_qlike"], ledger["ewma_qlike"], rtol=0, atol=0)


def test_block_sensitivities_are_saved_intervals_and_seven_days_stays_primary(evidence):
    assert evidence.block_interval(7) == evidence.interval
    intervals = evidence.final["paired_block_intervals"]
    for block in [14, 30]:
        saved = intervals.loc[intervals["comparison"].eq("har_minus_persistence") & intervals["block_days"].eq(block)
            & intervals["loss_difference"].eq("delta_qlike")].iloc[0]
        shown = evidence.block_interval(block)
        assert (shown["ci_low"], shown["ci_high"]) == (saved["ci_low"], saved["ci_high"])
    with pytest.raises(ValueError, match="7, 14 and 30"):
        evidence.block_interval(21)


def test_period_comparison_uses_saved_common_sample_means(evidence):
    periods = evidence.period_comparison("persistence").set_index("Period")
    assert periods.loc["Full year", "QLIKE difference"] == pytest.approx(evidence.interval["full_mean"], abs=1e-12)
    assert periods.loc["Full year", "MAE difference (pp)"] == pytest.approx(evidence.mae_interval["full_mean"], abs=1e-12)
    assert periods.loc["Q3", "Dates"] == 92 and periods.loc["Q3", "MAE difference (pp)"] > 0
    assert periods["Dates"].tolist() == [365, 90, 91, 92, 92]
    assert {"Tree QLIKE", "Tree MAE (pp)"} <= set(evidence.period_comparison("tree").columns)
    with pytest.raises(ValueError, match="Unknown"):
        evidence.period_comparison("garch")


def test_window_summary_is_descriptive_means_of_saved_daily_errors(evidence):
    selected = window(evidence.daily, *[d.date() for d in evidence.daily["target_date"].iloc[[0, -1]]])
    summary = window_summary(selected)
    assert summary["har"]["mae_pp"] == pytest.approx(evidence.metrics().loc["har", "mae_volatility_pp"], abs=1e-12)
    assert summary["persistence"]["qlike"] == pytest.approx(evidence.metrics().loc["persistence", "mean_qlike"], abs=1e-12)


def test_controls_change_views_but_never_the_frozen_headline(monkeypatch, evidence):
    app = app_test(monkeypatch).run()
    assert not app.exception
    headline = {item.label: item.value for item in app.metric}
    app.radio(key="final_block").set_value(30).run()
    captions = " ".join(item.value for item in app.caption)
    assert f"{evidence.block_interval(30)['ci_low']:+.6f}" in captions and "saved sensitivity" in captions
    app.radio(key="final_comparator").set_value("tree").run()
    assert "Tree QLIKE" in app.dataframe[0].value.columns
    assert "descriptive" in " ".join(item.value for item in app.caption)
    assert {item.label: item.value for item in app.metric} == headline
    app.radio(key="view").set_value("explorer").run()
    app.toggle(key="show_ewma").set_value(True).run()
    assert not app.exception and len(app.get("vega_lite_chart")) == 1
    assert "EWMA (secondary)" in app.dataframe[0].value["Model"].tolist()


def test_holdout_block_sensitivity_keeps_registered_seven_day_result(monkeypatch):
    if not (ROOT / "reports/holdout-2026-registered/report.json").is_file():
        pytest.skip("Accepted registered 2026 local outputs required; see docs/reproduction.md.")
    from holdout import load_holdout
    holdout = load_holdout()
    app = app_test(monkeypatch)
    app.query_params["view"] = "holdout"
    app.run()
    before = {item.label: item.value for item in app.metric}
    app.radio(key="holdout_block").set_value(14).run()
    assert not app.exception
    assert f"{holdout.interval(block_days=14)['ci_low']:+.6f}" in " ".join(item.value for item in app.caption)
    assert {item.label: item.value for item in app.metric} == before
