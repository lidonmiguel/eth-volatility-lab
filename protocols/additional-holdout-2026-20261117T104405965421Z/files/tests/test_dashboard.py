"""Saved-evidence and UI contracts for the optional, offline portfolio viewer."""

from datetime import date
import hashlib
import json
from pathlib import Path
import shutil
import socket
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
from artifacts import (ArtifactError, DOCS, PROTOCOL_ID, TABLES, artifact_key, inspect_day,
    load_evidence, read_document, safe_run, window)


@pytest.fixture(scope="module")
def evidence():
    if not (ROOT / "reports/m5-final/report.json").exists():
        pytest.skip("Original saved M4/M5 artifacts are required for evidence tests; see docs/reproduction.md.")
    return load_evidence()


@pytest.fixture
def isolated_evidence(tmp_path, evidence):
    paths = ["dashboard/evidence.json", f"protocols/{PROTOCOL_ID}/protocol.json", f"protocols/{PROTOCOL_ID}/models.json"]
    for stage, run in [("final", "m5-final"), ("development", "m4-validation-reviewed")]:
        paths += [f"reports/{run}/report.json"]
        paths += [f"reports/{run}/{name}.parquet" for name in TABLES[stage]]
    for relative in paths:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    return tmp_path


def test_dashboard_metrics_and_intervals_are_saved_artifacts(evidence):
    source = pd.read_parquet(ROOT / "reports/m5-final/common_metrics.parquet")
    primary = evidence.metrics()
    for model in ["har", "persistence"]:
        row = source.loc[source["period"].eq("overall") & source["model"].eq(model)].iloc[0]
        assert primary.loc[model, "mean_qlike"] == row["mean_qlike"]
        assert primary.loc[model, "mae_volatility_pp"] == row["mae_volatility_pp"]
    assert evidence.interval["block_days"] == 7 and evidence.interval["common_n"] == 365
    assert evidence.interval["ci_high"] < -evidence.protocol["config"]["practical_qlike_reduction"]
    assert evidence.mae_interval["inference_role"] == "exploratory_unadjusted"


def test_utc_issue_target_and_volatility_error_units(evidence):
    day = inspect_day(evidence, date(2025, 1, 1))
    assert day["logical_cutoff"] == pd.Timestamp("2025-01-01", tz="UTC")
    assert day["feature_date"] == pd.Timestamp("2024-12-31", tz="UTC")
    assert day["target_end"] == pd.Timestamp("2025-01-02", tz="UTC")
    for model in ["har", "persistence"]:
        assert day[model + "_signed_error_pp"] == pytest.approx(day[model] - day["observed"])
        assert day[model + "_absolute_error_pp"] == pytest.approx(abs(day[model] - day["observed"]))
    assert evidence.daily["date_label"].iloc[-1] == "2025-12-31"


def test_range_filters_are_inclusive_and_do_not_mutate_headline(evidence):
    before = evidence.metrics().copy(deep=True)
    selected = window(evidence.daily, date(2025, 7, 1), date(2025, 9, 30))
    assert len(selected) == 92
    assert len(window(evidence.daily, date(2025, 1, 1), date(2025, 1, 1))) == 1
    assert selected["mae_disadvantage_pp"].mean() > 0
    pd.testing.assert_frame_equal(before, evidence.metrics())
    with pytest.raises(ValueError, match="Start date"):
        window(evidence.daily, date(2025, 2, 1), date(2025, 1, 1))


def test_saved_q3_and_extreme_diagnostics_are_not_new_quantile_choices(evidence):
    q3 = evidence.metrics("2025-Q3")
    assert q3.loc["har", "mae_volatility_pp"] > q3.loc["persistence", "mae_volatility_pp"]
    extreme = evidence.daily.loc[evidence.daily["extreme"]]
    assert len(extreme) == evidence.report["extreme_common_n"] == 11
    assert extreme["mae_disadvantage_pp"].mean() > 0
    assert evidence.models["initial_training_rv_p90"] == evidence.report["extreme_threshold_rv"]


def test_numerically_identical_offline_run_is_accepted(evidence):
    if not (ROOT / "reports/m5-final-replay/report.json").exists():
        pytest.skip("Saved offline replay is not present.")
    replay = load_evidence(final_run="m5-final-replay")
    pd.testing.assert_frame_equal(replay.daily, evidence.daily, check_exact=True)


def test_missing_artifact_has_exact_external_reproduction_command(isolated_evidence):
    target = isolated_evidence / "reports/m5-final/har_predictions.parquet"
    before = artifact_key(isolated_evidence)
    target.unlink()
    assert artifact_key(isolated_evidence) != before
    with pytest.raises(ArtifactError, match="Missing saved artifact") as failure:
        load_evidence(isolated_evidence)
    command = failure.value.command
    assert "scripts/rebuild_dashboard_artifacts.py" in command
    assert "--development-run" in command and "--final-run" in command
    assert "ETH_VOLATILITY_FINAL_RUN" in command
    assert "--stage freeze" not in command


def test_changed_evidence_is_rejected_without_substituting_results(isolated_evidence):
    path = isolated_evidence / "reports/m5-final/paired_daily_losses.parquet"
    table = pd.read_parquet(path)
    table.loc[0, "har_forecast"] *= 2
    table.to_parquet(path, index=False)
    with pytest.raises(ArtifactError, match="differs from the accepted numerical evidence"):
        load_evidence(isolated_evidence)


def test_changed_protocol_and_unsafe_paths_are_rejected(isolated_evidence):
    path = isolated_evidence / f"protocols/{PROTOCOL_ID}/protocol.json"
    value = json.loads(path.read_text())
    value["config"]["primary_candidate"] = "tree"
    path.write_text(json.dumps(value))
    with pytest.raises(ArtifactError, match="SHA-256"):
        load_evidence(isolated_evidence)
    with pytest.raises(ValueError, match="simple local"):
        safe_run("../../secrets")
    with pytest.raises(ValueError, match="Unknown repository"):
        read_document("../../.env")


def test_chart_dates_use_utc_and_tooltips_use_literal_target_dates(evidence):
    pytest.importorskip("altair")
    from charts import forecast_chart, interval_chart
    selected = window(evidence.daily, date(2025, 1, 1), date(2025, 1, 3))
    chart = forecast_chart(selected, date(2025, 1, 2)).to_dict()
    assert chart["layer"][0]["encoding"]["x"]["scale"]["type"] == "utc"
    assert chart["layer"][0]["encoding"]["tooltip"][0]["field"] == "date_label"
    interval = interval_chart(evidence.interval, .01).to_dict()
    assert interval["layer"][1]["encoding"]["x"]["scale"]["domain"][1] > 0


def app_test(monkeypatch):
    module = pytest.importorskip("streamlit.testing.v1")
    monkeypatch.setenv("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
    return module.AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=20)


def test_main_view_numbers_and_primary_interval_match_saved_values(monkeypatch, evidence):
    app = app_test(monkeypatch).run()
    assert not app.exception
    values = {item.label: item.value for item in app.metric}
    assert values["HAR · primary QLIKE"] == f"{evidence.metrics().loc['har', 'mean_qlike']:.6f}"
    assert values["Persistence · primary QLIKE"] == f"{evidence.metrics().loc['persistence', 'mean_qlike']:.6f}"
    assert values["Paired QLIKE difference"] == f"{evidence.interval['full_mean']:+.6f}"
    assert values["Paired dates"] == "365"
    assert values["HAR · MAE (pp)"] == f"{evidence.metrics().loc['har', 'mae_volatility_pp']:.6f}"
    assert len(app.get("vega_lite_chart")) == 1
    captions = " ".join(item.value for item in app.caption)
    assert f"{evidence.interval['ci_low']:+.6f}" in captions
    assert "0.01 QLIKE units" in captions


def test_date_controls_individual_day_and_diagnostic_presets(monkeypatch, evidence):
    app = app_test(monkeypatch).run()
    app.radio(key="view").set_value("explorer").run()
    assert not app.exception and len(app.get("vega_lite_chart")) == 1
    app.date_input(key="start").set_value(date(2025, 2, 1))
    app.date_input(key="end").set_value(date(2025, 2, 28)).run()
    assert len(app.selectbox(key="inspect").options) == 28
    app.selectbox(key="inspect").set_value(date(2025, 2, 3)).run()
    day = inspect_day(evidence, date(2025, 2, 3))
    assert app.metric[0].value == f"{day['observed']:.6f}"
    table = app.dataframe[0].value
    assert table.loc[table["Model"].eq("HAR"), "Absolute error (pp)"].iloc[0] == day["har_absolute_error_pp"]
    app.radio(key="case").set_value("q3").run()
    assert app.date_input(key="start").value == date(2025, 7, 1)
    assert app.date_input(key="end").value == date(2025, 9, 30)
    assert len(app.selectbox(key="inspect").options) == 92
    assert "0.735429 pp" in app.info[0].value and "0.720074 pp" in app.info[0].value
    app.radio(key="case").set_value("extreme").run()
    assert len(app.selectbox(key="inspect").options) == 11
    assert "4.606929 pp" in app.info[0].value and "4.352996 pp" in app.info[0].value
    app.radio(key="view").set_value("final").run()
    assert next(m.value for m in app.metric if m.label == "Paired dates") == "365"
    assert not app.exception


def test_invalid_date_range_and_empty_extreme_window_are_clear(monkeypatch, evidence):
    app = app_test(monkeypatch).run()
    app.radio(key="view").set_value("explorer").run()
    app.date_input(key="start").set_value(date(2025, 12, 31))
    app.date_input(key="end").set_value(date(2025, 1, 1)).run()
    assert "Start date must be" in app.warning[0].value and not app.exception
    app.radio(key="case").set_value("extreme").run()
    quiet = evidence.daily.loc[~evidence.daily["extreme"], "target_date"].iloc[0].date()
    app.date_input(key="start").set_value(quiet)
    app.date_input(key="end").set_value(quiet).run()
    assert any("No saved extreme" in item.value for item in app.info)
    assert not app.exception


def test_three_views_render_without_external_network_connections(monkeypatch, evidence):
    original_connect, original_resolve = socket.socket.connect, socket.getaddrinfo
    allowed = {None, "127.0.0.1", "::1", "localhost"}
    def local_connect(self, address):
        if not isinstance(address, tuple) or address[0] not in allowed:
            raise AssertionError("The dashboard attempted an external network connection.")
        return original_connect(self, address)
    def local_resolve(host, *args, **kwargs):
        if host not in allowed:
            raise AssertionError("The dashboard attempted external DNS resolution.")
        return original_resolve(host, *args, **kwargs)
    # Windows asyncio uses a loopback socket pair even in a completely offline test.
    monkeypatch.setattr(socket.socket, "connect", local_connect)
    monkeypatch.setattr(socket, "getaddrinfo", local_resolve)
    app = app_test(monkeypatch).run()
    assert not app.exception
    app.radio(key="view").set_value("explorer").run()
    assert not app.exception
    app.radio(key="view").set_value("methodology").run()
    assert not app.exception
    assert len(app.dataframe) == 2
    assert len(app.dataframe[0].value) == 4 and set(app.dataframe[0].value["Paired dates"]) == {700}
    assert "descriptive" in " ".join(item.label for item in app.expander)
    app.selectbox(key="document").set_value("reproduction").run()
    assert any("Reproducing M1" in item.value for item in app.markdown)


def test_missing_artifacts_render_error_and_command_not_fake_metrics(monkeypatch):
    monkeypatch.setenv("ETH_VOLATILITY_FINAL_RUN", "missing-dashboard-test-artifacts")
    app = app_test(monkeypatch).run()
    assert not app.exception and len(app.error) == 1
    assert "Missing saved artifact" in app.error[0].value
    assert "scripts/rebuild_dashboard_artifacts.py" in app.code[0].value
    assert "--development-run" in app.code[0].value and "--final-run" in app.code[0].value
    assert len(app.metric) == 0


def test_local_document_deep_link_opens_the_requested_repository_document(monkeypatch, evidence):
    app = app_test(monkeypatch)
    app.query_params["view"] = "methodology"
    app.query_params["doc"] = "reproduction"
    app.run()
    assert not app.exception
    assert app.radio(key="view").value == "methodology"
    assert app.selectbox(key="document").value == "reproduction"
    assert any("Reproducing M1" in item.value for item in app.markdown)
