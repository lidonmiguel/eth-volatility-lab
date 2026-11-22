"""Explicit independent-reconstruction preview; never original-evidence acceptance."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from artifacts import (ArtifactError, Evidence, PROTOCOL_ID, REPORT_FIELDS, TABLES,
    digest_table, file_sha, report_digest, validate_evidence)

SCORE_FIELDS = {"metrics", "differences", "bootstrap", "intervals", "extreme_threshold_rv"}


def report_changes(expected, actual, path=""):
    """Check structure/settings exactly; tolerate only numeric score/threshold leaves."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or set(expected) != set(actual):
            return [dict(path=path, accepted=False, reason="Object keys differ")]
        return [change for key in expected for change in report_changes(expected[key], actual[key], f"{path}/{key}")]
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(expected) != len(actual):
            return [dict(path=path, accepted=False, reason="List lengths differ")]
        return [change for index, (left, right) in enumerate(zip(expected, actual, strict=True))
            for change in report_changes(left, right, f"{path}/{index}")]
    if expected == actual:
        return []
    score = path.split("/")[1] in SCORE_FIELDS
    numeric = isinstance(expected, float) and isinstance(actual, (int, float)) and not isinstance(actual, bool)
    accepted = bool(score and numeric and np.isclose(expected, actual, atol=1e-12, rtol=0))
    return [dict(path=path, expected=expected, actual=actual, accepted=accepted,
        absolute_difference=abs(actual-expected) if numeric else None)]


def checked_report_reference(root):
    root = Path(root)
    reference = json.loads((root / "ci/report-reference.json").read_text())
    evidence = json.loads((root / "dashboard/evidence.json").read_text())
    for stage in REPORT_FIELDS:
        if report_digest(reference["stages"][stage], stage) != evidence[stage]["report"]:
            raise ValueError("Supplemental report projection is not the original canonical reference: " + stage)
    return reference, evidence


def _load_reconstructed_preview(root):
    """Display checked reconstruction, with a mandatory caller-supplied warning.

    This does not establish per-cell equivalence with original prediction tables.
    Exact canonical failures remain in the run record and normal loader.
    """
    root = Path(root)
    reference, evidence = checked_report_reference(root)
    result = json.loads((root / "reports/numerical-ci/result.json").read_text())
    if result.get("status") not in {"numerical_discrepancy", "reproduced", "numerically_reproduced"} or result.get("archives_verified") != 74 or result.get("archives_expected") != 74:
        raise ArtifactError("Preview requires a completed, 74-archive verified numerical run.", root=root)
    protocol_path = root / f"protocols/{PROTOCOL_ID}/protocol.json"
    models_path = protocol_path.parent / "models.json"
    if file_sha(protocol_path) != evidence["protocol_sha256"] or file_sha(models_path) != evidence["models_sha256"]:
        raise ArtifactError("Preview frozen protocol/model hash mismatch.", root=root)
    protocol, models = json.loads(protocol_path.read_text()), json.loads(models_path.read_text())
    reports, tables = {}, {}
    for stage, run in [("final", "m5-final"), ("development", "m4-validation-reviewed")]:
        directory = root / "reports" / run
        reports[stage] = json.loads((directory / "report.json").read_text())
        projection = {key: reports[stage][key] for key in REPORT_FIELDS[stage]}
        changes = report_changes(reference["stages"][stage], projection)
        if any(not change["accepted"] for change in changes):
            raise ArtifactError("Preview report differs outside the existing numeric tolerance: " + stage, root=root)
        tables[stage] = {name: pd.read_parquet(directory / (name + ".parquet")) for name in TABLES[stage]}
        for name in ["report", *TABLES[stage]]:
            actual = report_digest(reports[stage], stage) if name == "report" else digest_table(tables[stage][name])
            recorded = [row for row in result["canonical_checks"] if row["stage"] == stage and row["item"] == name]
            if len(recorded) != 1 or recorded[0].get("actual") != actual:
                raise ArtifactError("Preview artifacts changed after the verified reconstruction.", root=root)
    daily, interval, mae_interval = validate_evidence(reports["final"], protocol, tables["final"], models)
    return Evidence(reports["final"], protocol, models, tables["final"], reports["development"],
        tables["development"], daily, interval, mae_interval, "m5-final", "m4-validation-reviewed")


def load_reconstructed_preview(root):
    try:
        return _load_reconstructed_preview(root)
    except (OSError, KeyError, ValueError, AssertionError) as cause:
        error = ArtifactError("Independent reconstruction preview is unavailable: " + str(cause), root=root)
        error.command = ('gh workflow run numerical-reproduction.yml --repo lidonmiguel/eth-volatility-lab '
            '--ref main -f checkout_sha="$(git rev-parse HEAD)"\n'
            '# See docs/ci/numerical-reproduction.md for local reconstruction and preview commands.')
        raise error from cause
