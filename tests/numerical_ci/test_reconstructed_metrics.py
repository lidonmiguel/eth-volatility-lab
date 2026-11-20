"""Tolerance checks remain separate from exact canonical evidence acceptance."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("stage,run", [("development", "m4-validation-reviewed"), ("final", "m5-final")])
def test_reconstructed_aggregates_with_existing_tolerance(stage, run):
    path = ROOT / "reports" / run / "report.json"
    if not path.exists():
        pytest.skip("Reconstructed M4/M5 reports are optional; run Numerical Reproduction CI.")
    reference = json.loads((ROOT / "ci/aggregate-reference.json").read_text())["stages"][stage]
    actual = json.loads(path.read_text())
    for kind, expected_rows in reference.items():
        rows = actual["bootstrap" if stage == "development" and kind == "intervals" else kind]
        for expected in expected_rows:
            keys = [key for key in ["period", "model", "comparison", "block_days", "loss_difference"] if key in expected]
            matches = [row for row in rows if all(row.get(key) == expected[key] for key in keys)]
            assert len(matches) == 1
            for key, value in expected.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    np.testing.assert_allclose(matches[0][key], value, atol=1e-12, rtol=0, err_msg=f"{stage}/{kind}/{keys}/{key}")
                else:
                    assert matches[0][key] == value


def test_reconstructed_final_daily_scores_and_timing():
    path = ROOT / "reports/m5-final/paired_daily_losses.parquet"
    if not path.exists():
        pytest.skip("Reconstructed final daily table is optional; run Numerical Reproduction CI.")
    daily = pd.read_parquet(path)
    assert pd.DatetimeIndex(daily.target_date).equals(pd.date_range("2025-01-01", "2025-12-31", tz="UTC"))
    for model in ["har", "persistence"]:
        forecast = daily[f"{model}_forecast"]
        assert np.isfinite(forecast).all() and forecast.gt(0).all()
        np.testing.assert_allclose(daily[f"{model}_qlike"], np.log(forecast) + daily.rv / forecast, atol=1e-12, rtol=0)
        np.testing.assert_allclose(daily[f"{model}_mae_pp"], 100 * abs(np.sqrt(forecast) - np.sqrt(daily.rv)), atol=1e-12, rtol=0)


def test_reconstructed_final_internal_date_unit_contract():
    """Internal consistency is not acceptance against original canonical hashes."""
    directory = ROOT / "reports/m5-final"
    if not (directory / "report.json").exists():
        pytest.skip("Reconstructed final evidence is optional; run Numerical Reproduction CI.")
    import sys
    sys.path.insert(0, str(ROOT / "dashboard"))
    from artifacts import PROTOCOL_ID, TABLES, validate_evidence
    report = json.loads((directory / "report.json").read_text())
    protocol = json.loads((ROOT / f"protocols/{PROTOCOL_ID}/protocol.json").read_text())
    models = json.loads((ROOT / f"protocols/{PROTOCOL_ID}/models.json").read_text())
    tables = {name: pd.read_parquet(directory / (name + ".parquet")) for name in TABLES["final"]}
    daily, interval, mae_interval = validate_evidence(report, protocol, tables, models)
    assert len(daily) == 365 and interval["common_n"] == 365 and mae_interval["common_n"] == 365
