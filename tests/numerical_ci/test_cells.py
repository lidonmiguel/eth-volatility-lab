"""Synthetic cell/provenance boundaries for portable original-data verification."""

from pathlib import Path
import hashlib
import json
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "dashboard"))
from portable import VerificationError, compare_frames, tolerance
import portable


def example():
    return pd.DataFrame(dict(target_date=pd.date_range("2024-01-01", periods=3, tz="UTC"),
        model=["har"]*3, variance_forecast=[1e-4, 2e-4, np.nan],
        origin_eligible=[True, True, False], status=["predicted", "predicted", "missing"],
        executed_at=pd.date_range("2024-02-01", periods=3, tz="UTC")))


def test_explicit_keys_align_reordered_rows_without_compressing_time():
    original = example()
    actual = original.iloc[[2, 0, 1]].copy()
    actual["executed_at"] += pd.Timedelta(days=1)
    assert compare_frames(original, actual, ["target_date", "model"])["numerical_agreement"]


@pytest.mark.parametrize("change", ["duplicate", "missing_row", "key", "flag", "nan", "infinity", "dtype", "columns", "time"])
def test_structural_changes_are_hard_failures_before_numeric_comparison(change):
    original, actual = example(), example()
    if change == "duplicate": actual.loc[1, "target_date"] = actual.loc[0, "target_date"]
    if change == "missing_row": actual = actual.iloc[:2]
    if change == "key": actual.loc[1, "target_date"] += pd.Timedelta(days=9)
    if change == "flag": actual.loc[0, "origin_eligible"] = False
    if change == "nan": actual.loc[0, "variance_forecast"] = np.nan
    if change == "infinity": actual.loc[0, "variance_forecast"] = np.inf
    if change == "dtype": actual["variance_forecast"] = actual.variance_forecast.astype("float32")
    if change == "columns": actual = actual[actual.columns[::-1]]
    if change == "time": actual["target_date"] = actual.target_date.dt.tz_convert("Europe/Madrid")
    with pytest.raises(VerificationError): compare_frames(original, actual, ["target_date", "model"])


def test_variance_scale_tolerance_rejects_material_error_despite_small_absolute_value():
    original, actual = example(), example()
    actual.loc[0, "variance_forecast"] += 5e-17
    result = compare_frames(original, actual, ["target_date", "model"])
    assert result["numerical_agreement"] and result["columns"]["variance_forecast"]["changed_n"] == 1
    actual.loc[0, "variance_forecast"] = 1e-4 + 1e-13
    assert not compare_frames(original, actual, ["target_date", "model"])["numerical_agreement"]
    assert tolerance("variance_forecast") == (1e-18, 1e-12)


def test_zero_reference_relative_error_is_explicit_and_integer_values_are_exact():
    original, actual = example(), example()
    original["score"], actual["score"] = 0.0, 1e-13
    result = compare_frames(original, actual, ["target_date", "model"])
    assert result["columns"]["score"]["max_relative_difference"] == "infinity"
    assert result["columns"]["score"]["largest_relative"][0]["relative_difference"] == "infinity"
    original["count"], actual["count"] = 2**54, 2**54+1
    with pytest.raises(VerificationError, match="Integer"):
        compare_frames(original, actual, ["target_date", "model"])


def test_infinities_are_invalid_even_if_they_match():
    frame = example()
    frame.loc[0, "variance_forecast"] = -np.inf
    with pytest.raises(VerificationError, match="Infinite"):
        compare_frames(frame, frame.copy(), ["target_date", "model"])


def test_original_checksum_and_evidence_binding_are_hard_requirements(monkeypatch, tmp_path):
    (tmp_path / "ci").mkdir()
    (tmp_path / "dashboard").mkdir()
    (tmp_path / "dashboard/evidence.json").write_text('{"final":{}}')
    meta = dict(reference_evidence_sha256="0"*64, files={})
    (tmp_path / "ci/original-reference.json").write_text(json.dumps(meta))
    monkeypatch.setattr(portable, "PROJECT", tmp_path)
    with pytest.raises(VerificationError, match="not bound"):
        portable.manifest(tmp_path)
    unix = b'{"final":{}}\n'
    windows = b'{"final":{}}\r\n'
    meta["reference_evidence_sha256"] = hashlib.sha256(windows).hexdigest()
    meta["reference_evidence_git_blob_sha256"] = hashlib.sha256(unix).hexdigest()
    (tmp_path / "ci/original-reference.json").write_text(json.dumps(meta))
    (tmp_path / "dashboard/evidence.json").write_bytes(unix)
    assert portable.manifest(tmp_path) == meta
    (tmp_path / "dashboard/evidence.json").write_bytes(b'{"final":{"changed":true}}\n')
    with pytest.raises(VerificationError, match="not bound"):
        portable.manifest(tmp_path)
    path = tmp_path / "original.parquet"
    path.write_bytes(b"synthetic original")
    entry = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    assert portable.original_file("original.parquet", entry, tmp_path) == path
    path.write_bytes(b"changed bytes")
    with pytest.raises(VerificationError, match="checksum mismatch"):
        portable.original_file("original.parquet", entry, tmp_path)


def test_frozen_ewma_decay_is_exact_not_tolerant():
    original, actual = example(), example()
    original["decay"], actual["decay"] = 0.8, 0.8 + 1e-15
    result = compare_frames(original, actual, ["target_date", "model"])
    assert not result["numerical_agreement"] and result["columns"]["decay"]["violation_n"] == 3


def test_tolerance_never_changes_floor_classification_or_allows_nonpositive_variance():
    original, actual = example(), example()
    original["raw_variance_forecast"] = original.variance_forecast
    actual["raw_variance_forecast"] = actual.variance_forecast
    original.loc[0, "raw_variance_forecast"] = np.nextafter(1e-12, np.inf)
    actual.loc[0, "raw_variance_forecast"] = np.nextafter(1e-12, -np.inf)
    original.loc[0, "variance_forecast"] = actual.loc[0, "variance_forecast"] = 1e-12
    with pytest.raises(VerificationError, match="clipping classification"):
        compare_frames(original, actual, ["target_date", "model"])
    actual = example()
    actual.loc[0, "variance_forecast"] = 0.0
    with pytest.raises(VerificationError, match="positivity/floor"):
        compare_frames(example(), actual, ["target_date", "model"])
