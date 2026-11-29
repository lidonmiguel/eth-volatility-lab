"""Read-only 2026 presentation, registered evidence and offline UI contracts."""

import json
from pathlib import Path
import shutil
import socket
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "dashboard"))
from holdout import (HOLDOUT_RUN, REGISTRATION_ID, REGISTRATION_URL, HoldoutArtifactError,
    holdout_key, load_holdout, paths)


@pytest.fixture(scope="module")
def holdout():
    if not (ROOT / "reports" / HOLDOUT_RUN / "report.json").is_file():
        pytest.skip("Accepted registered 2026 local outputs required; see docs/reproduction.md.")
    return load_holdout()


@pytest.fixture
def isolated(tmp_path, holdout):
    for path in paths(ROOT, HOLDOUT_RUN):
        target = tmp_path / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    return tmp_path


def test_scores_match_registered_daily_losses(holdout):
    ledger = ROOT / "reports" / HOLDOUT_RUN / "paired_daily_losses.parquet"
    if not ledger.is_file():
        pytest.skip("Registered 2026 daily-loss ledger is local only; it is not among the published dashboard files.")
    daily = pd.read_parquet(ledger)
    assert pd.DatetimeIndex(daily.target_date).equals(pd.date_range("2026-01-01", "2026-10-31", tz="UTC"))
    assert daily.scored.all()
    for model in ["har", "persistence", "ewma"]:
        score = holdout.metrics().loc[model]
        np.testing.assert_allclose([score.full_qlike, score.full_mae_pp],
            [daily[model + "_qlike"].mean(), daily[model + "_mae_pp"].mean()], rtol=0, atol=1e-12)


def test_registered_intervals_and_conclusions(holdout):
    for model in ["har", "persistence", "ewma"]:
        score = holdout.metrics().loc[model]
        assert score.full_n == score.supported_n == 304
    interval = holdout.interval()
    assert interval["full_mean"] == pytest.approx(-.13554191958527675)
    assert interval["ci_low"] == pytest.approx(-.243093723687649)
    assert interval["ci_high"] == pytest.approx(-.046097896778386)
    assert holdout.report["primary"]["meaningful_qlike_improvement_supported"]
    assert holdout.metrics().loc["persistence", "full_mae_pp"] < holdout.metrics().loc["har", "full_mae_pp"]
    assert holdout.interval("ewma")["ci_low"] < 0 < holdout.interval("ewma")["ci_high"]
    ten = holdout.interval(scenario="exclude_10")
    assert (ten["common_n"], ten["covered_n"]) == (294, 292)
    assert ten["ci_low"] < 0 < ten["ci_high"]


def test_accepted_cached_replay_is_numerically_identical(holdout):
    if not (ROOT / "reports/holdout-2026-registered-replay/report.json").is_file():
        pytest.skip("Accepted cached real replay not present.")
    replay = load_holdout(run="holdout-2026-registered-replay")
    for key in holdout.tables:
        pd.testing.assert_frame_equal(holdout.tables[key], replay.tables[key], check_exact=True)


def test_missing_artifact_invalidates_cache_and_has_registered_replay_command(isolated):
    before = holdout_key(isolated)
    (isolated / "reports" / HOLDOUT_RUN / "sample_metrics.parquet").unlink()
    assert holdout_key(isolated) != before
    with pytest.raises(HoldoutArtifactError, match="Missing saved holdout artifact") as failure:
        load_holdout(isolated)
    command = failure.value.command
    assert "scripts/evaluate_2026_holdout.py --mode real" in command
    assert f"protocols/{REGISTRATION_ID}/receipt.json" in command
    assert "--offline" in command and "ETH_VOLATILITY_HOLDOUT_RUN" in command
    assert "prepare" not in command and "--stage freeze" not in command


@pytest.mark.parametrize("kind", ["report", "table", "receipt", "config", "broken_parquet"])
def test_changed_saved_evidence_is_rejected(isolated, kind):
    directory = isolated / "reports" / HOLDOUT_RUN
    snapshot = isolated / "protocols" / REGISTRATION_ID
    if kind == "report":
        path = directory / "report.json"
        value = json.loads(path.read_text())
        value["primary"]["full_difference"] = -9
        path.write_text(json.dumps(value))
    elif kind == "table":
        path = directory / "influence_intervals.parquet"
        frame = pd.read_parquet(path)
        frame.loc[0, "ci_high"] = -9
        frame.to_parquet(path, index=False)
    elif kind == "receipt":
        (snapshot / "receipt.json").write_text('{}')
    elif kind == "config":
        (snapshot / "files/configs/next-evaluation.toml").write_text('ewma_decay = 0.94\n')
    else:
        (directory / "sample_metrics.parquet").write_bytes(b'not a parquet file')
    with pytest.raises(HoldoutArtifactError, match="integrity/metric contract"):
        load_holdout(isolated)


def test_run_path_cannot_escape_local_reports():
    with pytest.raises(ValueError, match="simple local"):
        load_holdout(run="../../secrets")


def app_test(monkeypatch):
    module = pytest.importorskip("streamlit.testing.v1")
    monkeypatch.setenv("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
    return module.AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=20)


def no_external_network(monkeypatch):
    connect, resolve = socket.socket.connect, socket.getaddrinfo
    allowed = {None, "127.0.0.1", "::1", "localhost"}
    def local_connect(self, address):
        if not isinstance(address, tuple) or address[0] not in allowed:
            raise AssertionError("Dashboard attempted an external network connection.")
        return connect(self, address)
    def local_resolve(host, *args, **kwargs):
        if host not in allowed:
            raise AssertionError("Dashboard attempted external DNS resolution.")
        return resolve(host, *args, **kwargs)
    monkeypatch.setattr(socket.socket, "connect", local_connect)
    monkeypatch.setattr(socket, "getaddrinfo", local_resolve)


def test_both_evaluation_views_render_offline_with_exact_values(monkeypatch, holdout):
    if not (ROOT / "reports/m5-final/report.json").is_file():
        pytest.skip("Original M5 dashboard artifacts required for the two-view check.")
    no_external_network(monkeypatch)
    app = app_test(monkeypatch).run()
    assert not app.exception
    assert next(m.value for m in app.metric if m.label == "Paired dates") == "365"
    before = {m.label: m.value for m in app.metric}
    app.radio(key="view").set_value("holdout").run()
    assert not app.exception
    values = {m.label: m.value for m in app.metric}
    assert values["Paired dates"] == "304"
    assert values["HAR · primary QLIKE"] == f"{holdout.metrics().loc['har', 'full_qlike']:.6f}"
    assert values["Persistence · primary QLIKE"] == f"{holdout.metrics().loc['persistence', 'full_qlike']:.6f}"
    assert values["Paired QLIKE difference"] == f"{holdout.interval()['full_mean']:+.6f}"
    for model, label in [("har", "HAR"), ("persistence", "Persistence")]:
        assert values[label + " · MAE (pp)"] == f"{holdout.metrics().loc[model, 'full_mae_pp']:.6f}"
    captions = " ".join(item.value for item in app.caption)
    assert f"{holdout.interval()['ci_low']:+.6f}" in captions
    assert f"{holdout.interval()['ci_high']:+.6f}" in captions
    markdown = " ".join(item.value for item in app.markdown)
    secondary = holdout.interval("ewma")
    assert f"{secondary['full_mean']:+.6f}" in markdown and f"{secondary['ci_high']:+.6f}" in markdown
    assert "inconclusive" in markdown and REGISTRATION_URL in markdown
    assert "doc=2026-results" in markdown and "doc=reproduction" in markdown
    assert any("ten most influential" in item.value and "includes zero" in item.value for item in app.warning)
    table = app.dataframe[1].value
    for i, count in enumerate([5, 10]):
        row = holdout.interval(scenario=f"exclude_{count}")
        assert table.iloc[i]["Full dates"] == row["common_n"]
        assert table.iloc[i]["Supported dates"] == row["covered_n"]
        assert table.iloc[i]["95% upper"] == row["ci_high"]
    assert len(app.get("vega_lite_chart")) == 1
    app.radio(key="view").set_value("final").run()
    assert not app.exception and {m.label: m.value for m in app.metric} == before


def test_holdout_deep_link_is_independent_of_m5_reports(monkeypatch, holdout):
    no_external_network(monkeypatch)
    monkeypatch.setenv("ETH_VOLATILITY_FINAL_RUN", "missing-m5-for-independent-holdout")
    app = app_test(monkeypatch)
    app.query_params["view"] = "holdout"
    app.run()
    assert not app.exception and not app.error
    assert next(m.value for m in app.metric if m.label == "Paired dates") == "304"


def test_missing_holdout_renders_only_error_and_reproduction_command(monkeypatch):
    no_external_network(monkeypatch)
    monkeypatch.setenv("ETH_VOLATILITY_HOLDOUT_RUN", "missing-holdout-dashboard-test")
    app = app_test(monkeypatch)
    app.query_params["view"] = "holdout"
    app.run()
    assert not app.exception and len(app.error) == 1 and not app.metric
    assert "Missing saved holdout artifact" in app.error[0].value
    assert "scripts/evaluate_2026_holdout.py --mode real" in app.code[0].value
    assert "ETH_VOLATILITY_HOLDOUT_RUN" in app.code[0].value


def test_m5_and_registered_package_remain_valid():
    sys.path.insert(0, str(ROOT / "scripts"))
    from holdout_registration import verify_m5, verify_package
    assert verify_m5(ROOT)[0]["code_sha256"] == "e9209686d4b4aefaf35a3ac5ba9a71e85b608cef8e719782eea6b9fe2b34abf8"
    if (ROOT / ".cache/holdout-registration/registration.json").is_file():
        record = verify_package(ROOT, ROOT / ".cache/holdout-registration/registration.json")
        assert not record["review_only"]
