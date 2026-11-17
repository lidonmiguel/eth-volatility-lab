"""Training-only complete cases, calendar alignment, saved evidence and offline UI."""

import importlib.util
import json
from pathlib import Path
import socket
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
import artifacts
from correlations import (CORRELATION_RUN, LABELS, VARIABLES, CorrelationArtifactError, correlation_key,
    exclusion_tables, load_correlations, strongest)
from eth_volatility_lab.acquisition import sha256_file, write_json

spec = importlib.util.spec_from_file_location("build_training_correlations", ROOT / "scripts/build_training_correlations.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def save_test_evidence(root, sample, ledger):
    directory = root / "reports/synthetic-test-only"
    directory.mkdir(parents=True)
    sample.to_parquet(directory / "sample.parquet", index=False)
    ledger.to_parquet(directory / "eligibility.parquet", index=False)
    report = dict(schema_version=1, scope="training_only", target_start="2020-01-01", target_end="2022-12-31",
        variables=VARIABLES, calendar_n=len(ledger), included_n=len(sample), excluded_n=int((~ledger["included"]).sum()),
        first_included_target=str(sample["target_date"].min().date()), last_included_target=str(sample["target_date"].max().date()),
        invalid_target_n=int((~ledger["valid_day"]).sum()), incomplete_origin_n=int((~ledger["origin_eligible"]).sum()),
        source=dict(source_run="synthetic-test-only", daily_sha256="0" * 64),
        matrices={method: frame.to_numpy().tolist() for method, frame in builder.matrices(sample).items()},
        files_sha256={name: sha256_file(directory / name) for name in ["sample.parquet", "eligibility.parquet"]})
    write_json(directory / "report.json", report)
    (directory / "report.sha256").write_text(sha256_file(directory / "report.json") + "\n", encoding="utf-8")
    return directory


def test_known_har_components_and_next_day_target(daily_calendar):
    daily_calendar["rv"] = np.arange(1, len(daily_calendar) + 1, dtype=float)
    sample, ledger = builder.training_sample(daily_calendar)
    row = sample.set_index("target_date").loc["2020-01-01"]
    assert row[VARIABLES].to_numpy(dtype=float) == pytest.approx([31, 28, 16.5, 32])
    assert row["feature_date"] == pd.Timestamp("2019-12-31", tz="UTC")
    assert row["logical_cutoff"] == pd.Timestamp("2020-01-01", tz="UTC")
    assert row["label_end"] == pd.Timestamp("2020-01-02", tz="UTC")
    assert len(ledger) == 1096 and len(sample) == 60
    assert sample["target_date"].max() == pd.Timestamp("2020-02-29", tz="UTC")


@pytest.mark.parametrize("absent_row", [False, True])
def test_calendar_gap_excludes_target_and_following_thirty_days(daily_calendar, absent_row):
    gap = daily_calendar["date"].eq(pd.Timestamp("2020-01-01", tz="UTC"))
    if absent_row:
        daily_calendar = daily_calendar.loc[~gap]
    else:
        daily_calendar.loc[gap, ["rv", "valid_day"]] = [np.nan, False]
    sample, ledger = builder.training_sample(daily_calendar)
    indexed = ledger.set_index("target_date")
    assert not indexed.loc["2020-01-01":"2020-01-31", "included"].any()
    assert indexed.loc["2020-02-01", "included"]
    assert len(sample) == 29
    assert indexed.loc["2020-01-01", "exclusion_reason"] == "invalid_target_day"
    assert indexed.loc["2020-01-02", "exclusion_reason"] == "incomplete_prior_30_calendar_days"


def test_post_training_observations_cannot_change_correlations(daily_calendar):
    future = pd.DataFrame({"date": pd.date_range("2023-01-01", "2026-01-01", tz="UTC"), "rv": 1e6, "valid_day": True})
    original, ledger = builder.training_sample(daily_calendar)
    changed, changed_ledger = builder.training_sample(pd.concat([daily_calendar, future], ignore_index=True))
    pd.testing.assert_frame_equal(original, changed, check_exact=True)
    pd.testing.assert_frame_equal(ledger, changed_ledger, check_exact=True)
    for method in ["pearson", "spearman"]:
        pd.testing.assert_frame_equal(builder.matrices(original)[method], builder.matrices(changed)[method], check_exact=True)


def test_target_day_variance_cannot_enter_its_own_features(daily_calendar):
    before, _ = builder.training_sample(daily_calendar)
    daily_calendar.loc[daily_calendar["date"].eq(pd.Timestamp("2020-01-10", tz="UTC")), "rv"] = 123.
    after, _ = builder.training_sample(daily_calendar)
    left, right = (frame.set_index("target_date").loc["2020-01-10"] for frame in [before, after])
    pd.testing.assert_series_equal(left[VARIABLES[:3]], right[VARIABLES[:3]], check_exact=True)
    assert right["next_day_rv"] == 123. and left["next_day_rv"] != 123.


def test_same_complete_rows_and_average_ranks_for_ties():
    sample = pd.DataFrame(dict(zip(VARIABLES, [[1, 1, 3, 4], [4, 3, 2, 1], [1, 2, 2, 4], [0, 0, 1, 2]], strict=True)))
    results = builder.matrices(sample)
    ranks = np.array([[1.5, 4, 1, 1.5], [1.5, 3, 2.5, 1.5], [3, 2, 2.5, 3], [4, 1, 4, 4]])
    np.testing.assert_allclose(results["spearman"], np.corrcoef(ranks, rowvar=False), atol=1e-14)
    np.testing.assert_allclose(results["pearson"], np.corrcoef(sample, rowvar=False), atol=1e-14)
    sample.loc[0, "rv_7d"] = np.nan
    with pytest.raises(ValueError, match="identical complete rows"):
        builder.matrices(sample)


def test_saved_matrices_counts_and_shared_calendar_agree(tmp_path, daily_calendar):
    sample, ledger = builder.training_sample(daily_calendar)
    save_test_evidence(tmp_path, sample, ledger)
    result = load_correlations(tmp_path, "synthetic-test-only")
    assert result.report["included_n"] == len(sample)
    assert len(correlation_key(tmp_path, "synthetic-test-only")) == 4
    assert result.report["excluded_n"] == 1096 - len(sample)
    for method in ["pearson", "spearman"]:
        pd.testing.assert_frame_equal(result.matrix(method), builder.matrices(sample)[method])
    pair = strongest(result.matrix("pearson"))["predictor_pair"]
    assert pair[0] in VARIABLES[:3] and pair[1] in VARIABLES[:3]


@pytest.mark.parametrize("defect", ["date", "matrix", "sample"])
def test_misalignment_matrix_changes_or_damaged_sample_stop_display(tmp_path, daily_calendar, defect):
    sample, ledger = builder.training_sample(daily_calendar)
    directory = save_test_evidence(tmp_path, sample, ledger)
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    if defect == "date":
        sample.loc[0, "feature_date"] += pd.Timedelta(days=1)
        sample.to_parquet(directory / "sample.parquet", index=False)
        report["files_sha256"]["sample.parquet"] = sha256_file(directory / "sample.parquet")
    elif defect == "matrix":
        report["matrices"]["pearson"][0][1] = -0.987
    else:
        with (directory / "sample.parquet").open("ab") as handle:
            handle.write(b"changed-test-only")
    write_json(directory / "report.json", report)
    (directory / "report.sha256").write_text(sha256_file(directory / "report.json") + "\n", encoding="utf-8")
    with pytest.raises(CorrelationArtifactError, match={"date": "alignment", "matrix": "same|common sample", "sample": "SHA-256"}[defect]):
        load_correlations(tmp_path, "synthetic-test-only")


def test_missing_artifact_has_external_generation_command(tmp_path):
    with pytest.raises(CorrelationArtifactError, match="Missing saved correlation artifact") as failure:
        load_correlations(tmp_path)
    assert "scripts/build_training_correlations.py" in failure.value.command
    assert "ETH_VOLATILITY_CORRELATION_RUN" in failure.value.command


def test_exclusion_tables_count_overlapping_reasons_once():
    ledger = pd.DataFrame({"target_date": pd.date_range("2020-12-30", periods=4, tz="UTC"),
        "valid_day": [False, True, False, True], "origin_eligible": [True, False, False, True],
        "included": [False, False, False, True]})
    categories, annual = exclusion_tables(ledger)
    assert categories["Dates"].tolist() == [1, 1, 1]
    assert categories["Dates"].sum() == (~ledger["included"]).sum() == 3
    assert annual["Excluded"].tolist() == [2, 1]
    assert annual["Invalid targets"].tolist() == [1, 1]


def test_report_exclusion_counts_are_checked_against_saved_flags(tmp_path, daily_calendar):
    sample, ledger = builder.training_sample(daily_calendar)
    directory = save_test_evidence(tmp_path, sample, ledger)
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    report["invalid_target_n"] += 1
    write_json(directory / "report.json", report)
    (directory / "report.sha256").write_text(sha256_file(directory / "report.json") + "\n", encoding="utf-8")
    with pytest.raises(CorrelationArtifactError, match="exclusion counts"):
        load_correlations(tmp_path, "synthetic-test-only")


def test_existing_training_exclusions_match_independent_daily_quality_windows():
    daily_path = ROOT / "data/processed/m1-development/daily.parquet"
    if not daily_path.exists() or not (ROOT / f"reports/{CORRELATION_RUN}/report.json").exists():
        pytest.skip("Accepted saved training quality and correlation artifacts are required.")
    data = load_correlations()
    daily = pd.read_parquet(daily_path, filters=[("date", "<=", pd.Timestamp("2022-12-31", tz="UTC"))])
    daily = daily.set_index("date").reindex(pd.date_range("2019-12-01", "2022-12-31", tz="UTC"))
    valid = daily["valid_day"].eq(True)
    prior_complete = valid.astype(int).rolling(30, min_periods=30).sum().shift(1).eq(30)
    targets = pd.DatetimeIndex(data.eligibility["target_date"])
    np.testing.assert_array_equal(data.eligibility["origin_eligible"], prior_complete.reindex(targets))
    np.testing.assert_array_equal(data.eligibility["valid_day"], valid.reindex(targets))
    categories, annual = exclusion_tables(data.eligibility)
    assert categories["Dates"].tolist() == [9, 341, 6]
    assert annual["Included"].tolist() == [217, 181, 342]
    assert annual["Excluded"].tolist() == [149, 184, 23]
    assert annual["Invalid targets"].tolist() == [8, 7, 0]
    invalid = daily.loc[~valid]
    assert len(invalid) == 15
    assert invalid["valid_returns"].lt(288).all()
    assert invalid["observed_bars"].lt(288).sum() == 14
    assert invalid["valid_bars"].lt(invalid["observed_bars"]).sum() == 7
    issues = pd.read_parquet(ROOT / "reports/m1-development/bar_issues.parquet",
        filters=[("open_time", "<", pd.Timestamp("2023-01-01", tz="UTC"))])
    assert len(issues) == 7 and issues["reason"].eq("invalid_close_time;").all()
    excluded_2022 = data.eligibility.loc[data.eligibility["target_date"].dt.year.eq(2022) & ~data.eligibility["included"], "target_date"]
    assert pd.DatetimeIndex(excluded_2022).equals(pd.date_range("2022-01-01", "2022-01-23", tz="UTC"))
    assert invalid.index.max() == pd.Timestamp("2021-12-24", tz="UTC")


def forbid_external_network(monkeypatch):
    original_connect, original_resolve = socket.socket.connect, socket.getaddrinfo
    def connect(self, address):
        if not isinstance(address, tuple) or address[0] not in {"127.0.0.1", "::1", "localhost"}:
            raise AssertionError("External network is forbidden in the training correlation view.")
        return original_connect(self, address)
    def resolve(host, *args, **kwargs):
        if host not in {None, "127.0.0.1", "::1", "localhost"}:
            raise AssertionError("External DNS is forbidden in the training correlation view.")
        return original_resolve(host, *args, **kwargs)
    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket, "getaddrinfo", resolve)


@pytest.mark.parametrize("missing", [False, True])
def test_correlation_view_renders_offline_without_m5_artifacts(monkeypatch, tmp_path, daily_calendar, missing):
    testing = pytest.importorskip("streamlit.testing.v1")
    sample, ledger = builder.training_sample(daily_calendar)
    if not missing:
        save_test_evidence(tmp_path, sample, ledger)
    monkeypatch.setattr(artifacts, "ROOT", tmp_path)
    monkeypatch.setenv("ETH_VOLATILITY_CORRELATION_RUN", "synthetic-test-only")
    monkeypatch.setenv("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
    forbid_external_network(monkeypatch)
    app = testing.AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=20)
    app.query_params["view"] = "correlations"
    app.run()
    assert not app.exception
    if missing:
        assert "Missing saved correlation artifact" in app.error[0].value
        assert "scripts/build_training_correlations.py" in app.code[0].value
        assert not app.metric and not app.get("vega_lite_chart")
    else:
        assert not app.error and len(app.get("vega_lite_chart")) == 2
        assert app.metric[0].value == str(len(sample))
        assert app.metric[1].value == str(1096 - len(sample))
        assert LABELS["next_day_rv"] in app.dataframe[0].value.columns
        np.testing.assert_allclose(app.dataframe[0].value, builder.matrices(sample)["pearson"])
        np.testing.assert_allclose(app.dataframe[1].value, builder.matrices(sample)["spearman"])
        assert "incremental" not in " ".join(item.value for item in app.error)
        assert any("adds forecast value" in item.value for item in app.info)


def test_real_artifact_matches_original_har_training_rows_and_ui(monkeypatch):
    path = ROOT / "reports/m3-freeze-reviewed/initial_training_rows.parquet"
    if not path.exists() or not (ROOT / f"reports/{CORRELATION_RUN}/report.json").exists():
        pytest.skip("Saved real training evidence is optional; run the documented correlation command.")
    data = load_correlations()
    old = pd.read_parquet(path)
    np.testing.assert_array_equal(data.sample["target_date"], old["target_date"])
    np.testing.assert_allclose(data.sample[VARIABLES], old[["rv_1d", "rv_7d", "rv_30d", "rv"]], rtol=0, atol=0)
    testing = pytest.importorskip("streamlit.testing.v1")
    monkeypatch.setenv("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
    monkeypatch.setenv("ETH_VOLATILITY_CORRELATION_RUN", CORRELATION_RUN)
    forbid_external_network(monkeypatch)
    app = testing.AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=20)
    app.query_params["view"] = "correlations"
    app.run()
    assert not app.exception and not app.error
    assert app.metric[0].value == str(data.report["included_n"])
    for method in ["pearson", "spearman"]:
        coefficient = strongest(data.matrix(method))["target_association"][2]
        assert any(f"{coefficient:+.6f}" in item.value for item in app.markdown)
    assert app.dataframe[2].value["Dates"].tolist() == [9, 341, 6]
    assert app.dataframe[3].value["Excluded"].tolist() == [149, 184, 23]
    assert any("prior history only" in value for value in app.dataframe[2].value["Exclusion category"])
    assert any("2022: 23 dates" in item.value for item in app.caption)
