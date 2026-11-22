"""Actual saved-reference integration: numerical acceptance preserves hard failures."""

import json
from pathlib import Path
import shutil
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "dashboard"))
from artifacts import ArtifactError, PROTOCOL_ID, TABLES, artifact_key, load_evidence
from portable import reference_root


@pytest.fixture
def copied_evidence(tmp_path):
    if not reference_root().is_dir() or not (ROOT / "reports/m5-final/report.json").exists():
        pytest.skip("Authenticated original copies and reconstructed reports required for active-verifier integration.")
    names = ["dashboard/evidence.json", f"protocols/{PROTOCOL_ID}/protocol.json", f"protocols/{PROTOCOL_ID}/models.json"]
    for stage, run in [("final", "m5-final"), ("development", "m4-validation-reviewed")]:
        names += [f"reports/{run}/report.json", *[f"reports/{run}/{name}.parquet" for name in TABLES[stage]]]
    for name in names:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    return tmp_path


def test_numeric_acceptance_and_canonical_identity_are_separate(copied_evidence):
    root = copied_evidence
    path = root / "reports/m5-final/report.json"
    report = json.loads(path.read_text())
    report["metrics"][0]["mean_qlike"] += 5e-14
    path.write_text(json.dumps(report))
    ledger_path = root / "reports/m5-final/paired_daily_losses.parquet"
    forecast_path = root / "reports/m5-final/har_predictions.parquet"
    ledger, forecast = pd.read_parquet(ledger_path), pd.read_parquet(forecast_path)
    changed = float(ledger.loc[0, "har_forecast"]) + 1e-20
    ledger.loc[0, "har_forecast"] = changed
    forecast.loc[0, "variance_forecast"] = changed
    ledger.to_parquet(ledger_path, index=False)
    forecast.to_parquet(forecast_path, index=False)
    assert len(load_evidence(root).daily) == 365
    with pytest.raises(ArtifactError, match="Canonical identity required"):
        load_evidence(root, require_canonical=True)


def test_material_prediction_change_remains_a_hard_failure(copied_evidence):
    path = copied_evidence / "reports/m5-final/har_predictions.parquet"
    frame = pd.read_parquet(path)
    frame.loc[0, "variance_forecast"] *= 1.01
    frame.to_parquet(path, index=False)
    with pytest.raises(ArtifactError, match="differs from the accepted numerical evidence"):
        load_evidence(copied_evidence)


def test_requested_but_missing_provenance_is_not_accepted(copied_evidence, monkeypatch, tmp_path):
    before = artifact_key(copied_evidence)
    originals = tmp_path / "empty-reference"
    originals.mkdir()
    monkeypatch.setenv("ETH_VOLATILITY_ORIGINAL_ROOT", str(originals))
    assert artifact_key(copied_evidence) != before
    with pytest.raises(ArtifactError, match="Original artifact absent"):
        load_evidence(copied_evidence)
