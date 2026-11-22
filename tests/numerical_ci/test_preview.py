"""Preview checks must not change original strict evidence acceptance."""

import hashlib
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "dashboard"))
from artifacts import ArtifactError, load_evidence
from reconstructed import checked_report_reference, load_reconstructed_preview, report_changes


def test_supplemental_report_projections_are_original_canonical_values():
    checked_report_reference(ROOT)


def test_only_score_roundoff_is_tolerated_and_missing_rows_are_rejected():
    reference = dict(metrics=[dict(mean_qlike=1.0)], config=dict(decay=0.8))
    actual = dict(metrics=[dict(mean_qlike=1.0 + 1e-13)], config=dict(decay=0.8))
    assert all(row["accepted"] for row in report_changes(reference, actual))
    actual["config"]["decay"] += 1e-13
    assert any(not row["accepted"] and row["path"] == "/config/decay" for row in report_changes(reference, actual))
    actual["config"]["decay"] = 0.8
    actual["metrics"] = []
    assert not report_changes(reference, actual)[0]["accepted"]


def test_preview_missing_artifacts_give_external_workflow_command(tmp_path):
    with pytest.raises(ArtifactError, match="preview is unavailable") as error:
        load_reconstructed_preview(tmp_path)
    assert "gh workflow run numerical-reproduction.yml" in error.value.command


def test_real_preview_does_not_refresh_or_bypass_original_evidence():
    path = ROOT / "reports/numerical-ci/result.json"
    if not path.exists():
        pytest.skip("Completed Numerical Reproduction CI artifacts required for explicit preview check.")
    original = (ROOT / "dashboard/evidence.json").read_bytes()
    data = load_reconstructed_preview(ROOT)
    assert len(data.daily) == 365
    assert (ROOT / "dashboard/evidence.json").read_bytes() == original
    result = json.loads(path.read_text())
    if not result["canonical_all_match"]:
        with pytest.raises(ArtifactError, match="differs from the accepted numerical evidence"):
            load_evidence(ROOT, require_canonical=True)
        verified = load_evidence(ROOT)
        assert len(verified.daily) == 365
