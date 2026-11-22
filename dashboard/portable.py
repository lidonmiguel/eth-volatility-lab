"""Provenance-bound, key-aligned numerical verification of original saved cells."""

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

PROJECT = Path(__file__).resolve().parents[1]
EXECUTION_FIELDS = {"executed_at", "fit_seconds", "prediction_seconds"}
VARIANCE_FIELDS = {"rv", "rv_1d", "rv_7d", "rv_30d", "rv_lag_1d", "rv_lag_6d",
    "raw_variance_forecast", "variance_forecast"}


class VerificationError(ValueError):
    pass


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def reference_root():
    return Path(os.environ.get("ETH_VOLATILITY_ORIGINAL_ROOT", PROJECT / ".cache/original-reference"))


def manifest(root):
    value = json.loads((PROJECT / "ci/original-reference.json").read_text())
    pinned = {value["reference_evidence_sha256"], value.get("reference_evidence_git_blob_sha256")}
    if sha(Path(root) / "dashboard/evidence.json") not in pinned:
        raise VerificationError("Original reference is not bound to this saved evidence manifest.")
    evidence = json.loads((Path(root) / "dashboard/evidence.json").read_text())
    for entry in value["files"].values():
        known = evidence[entry["stage"]].get(entry["name"])
        if known is not None and known != entry["canonical_sha256"]:
            raise VerificationError("Original canonical hash conflicts with saved reference evidence.")
    return value


def original_file(relative, entry, directory=None):
    path = (Path(directory) if directory is not None else reference_root()) / relative
    if not path.is_file() or sha(path) != entry["sha256"]:
        raise VerificationError("Original artifact absent or byte checksum mismatch: " + relative)
    return path


def tolerance(column):
    if column == "decay":
        return 0.0, 0.0
    if column in VARIANCE_FIELDS or column.endswith(("_forecast", "_raw_forecast")):
        return 1e-18, 1e-12
    return 1e-12, 0.0


def schema(path):
    return [dict(name=f.name, type=str(f.type), nullable=f.nullable) for f in pq.read_schema(path)]


def key_values(frame, index, keys):
    return {key: str(frame.iloc[index][key]) for key in keys}


def compare_frames(original, actual, keys):
    """Reject structure/nonfinite changes before computing any cell differences."""
    if list(original) != list(actual) or {c:str(original[c].dtype) for c in original} != {c:str(actual[c].dtype) for c in actual}:
        raise VerificationError("Column order/names or pandas dtypes differ.")
    if len(original) != len(actual) or original[keys].isna().any().any() or actual[keys].isna().any().any():
        raise VerificationError("Row count or null keys differ.")
    if original.duplicated(keys).any() or actual.duplicated(keys).any():
        raise VerificationError("Duplicate explicit date/model keys.")
    left = original.sort_values(keys).reset_index(drop=True)
    right = actual.sort_values(keys).reset_index(drop=True)
    if not left[keys].equals(right[keys]):
        raise VerificationError("Explicit key sets differ.")
    for column in left:
        a, b = left[column], right[column]
        if not a.isna().equals(b.isna()):
            raise VerificationError("Missing-value pattern differs: " + column)
        if pd.api.types.is_numeric_dtype(a) and not pd.api.types.is_bool_dtype(a):
            if pd.api.types.is_integer_dtype(a) and not a.equals(b):
                raise VerificationError("Integer count/setting differs: " + column)
            av, bv = a.to_numpy(dtype=float), b.to_numpy(dtype=float)
            if not np.array_equal(np.isposinf(av), np.isposinf(bv)) or not np.array_equal(np.isneginf(av), np.isneginf(bv)):
                raise VerificationError("Infinity pattern differs: " + column)
            if np.isinf(av).any() or np.isinf(bv).any():
                raise VerificationError("Infinite numeric values are invalid, including in the original: " + column)
        elif column not in EXECUTION_FIELDS and not a.equals(b):
            raise VerificationError("Nonnumeric value/eligibility/timing differs: " + column)
    forecast_pairs = [("raw_variance_forecast", "variance_forecast")]
    forecast_pairs += [(name + "_raw_forecast", name + "_forecast") for name in ["persistence", "ewma", "har", "tree"]]
    for raw, clipped in forecast_pairs:
        if clipped in left:
            for frame in [left, right]:
                finite = frame[clipped].notna()
                if frame.loc[finite, clipped].lt(1e-12).any():
                    raise VerificationError("Variance positivity/floor failed: " + clipped)
            if raw in left and not left[raw].lt(1e-12).equals(right[raw].lt(1e-12)):
                raise VerificationError("Per-date clipping classification differs: " + raw)
    columns = {}
    for column in left:
        if column in EXECUTION_FIELDS or not pd.api.types.is_numeric_dtype(left[column]) or pd.api.types.is_bool_dtype(left[column]):
            continue
        av, bv = left[column].to_numpy(dtype=float), right[column].to_numpy(dtype=float)
        finite = np.isfinite(av) & np.isfinite(bv)
        delta = np.abs(bv[finite] - av[finite])
        atol, rtol = (0.0, 0.0) if pd.api.types.is_integer_dtype(left[column]) else tolerance(column)
        allowed = atol + rtol * np.abs(av[finite])
        zero = av[finite] == 0
        ratios = np.divide(delta, np.abs(av[finite]), out=np.zeros_like(delta), where=~zero)
        unbounded = bool((zero & (delta != 0)).any())
        positions = np.flatnonzero(finite)
        top = [i for i in np.argsort(-delta, kind="stable") if delta[i] > 0][:3]
        ranking = np.where(zero & (delta != 0), np.inf, ratios)
        relative_top = [i for i in np.argsort(-ranking, kind="stable") if ranking[i] > 0][:3]
        columns[column] = dict(finite_n=int(finite.sum()), nan_n=int(np.isnan(av).sum()), positive_infinity_n=0,
            negative_infinity_n=0, changed_n=int((delta != 0).sum()), violation_n=int((delta > allowed).sum()),
            max_absolute_difference=float(delta.max(initial=0)),
            max_relative_difference="infinity" if unbounded else float(ratios.max(initial=0)),
            zero_reference_n=int(zero.sum()), max_absolute_at_zero=float(delta[zero].max(initial=0)), atol=atol, rtol=rtol,
            largest_absolute=[dict(keys=key_values(left, positions[i], keys), original=float(av[positions[i]]),
                reconstructed=float(bv[positions[i]]), absolute_difference=float(delta[i])) for i in top],
            largest_relative=[dict(keys=key_values(left, positions[i], keys),
                relative_difference="infinity" if np.isinf(ranking[i]) else float(ratios[i])) for i in relative_top])
    return dict(rows=len(left), keys=keys, structure_match=True, missing_patterns_match=True,
        ignored_execution_fields=sorted(set(left) & EXECUTION_FIELDS), columns=columns,
        numerical_agreement=all(row["violation_n"] == 0 for row in columns.values()))


def compare_table(root, relative, actual_path=None, directory=None, actual_frame=None):
    meta = manifest(root)
    entry = meta["files"][relative]
    source = original_file(relative, entry, directory)
    canonical = (Path(directory) if directory is not None else reference_root()) / entry["canonical_path"]
    if not canonical.is_file() or sha(canonical) != entry["canonical_sha256"]:
        raise VerificationError("Original serialization provenance failed: " + relative)
    actual_path = Path(actual_path) if actual_path is not None else Path(root) / relative
    if schema(source) != entry["arrow_schema"] or schema(actual_path) != entry["arrow_schema"]:
        raise VerificationError("Arrow schema, field order, timestamp unit/timezone or nullability differs: " + relative)
    original = pd.read_parquet(source)
    actual = pd.read_parquet(actual_path) if actual_frame is None else actual_frame
    result = compare_frames(original, actual, entry["keys"])
    if len(original) != entry["rows"]:
        raise VerificationError("Original row count differs from pinned inventory.")
    from artifacts import digest_table
    result.update(original_sha256=entry["sha256"], reconstructed_sha256=sha(actual_path),
        byte_identity=entry["sha256"] == sha(actual_path),
        original_serialization_digest_on_current_platform=digest_table(original),
        saved_original_serialization_digest=entry["canonical_sha256"],
        reconstructed_serialization_digest=digest_table(actual))
    return result


def verify_table(root, relative, frame=None, actual_path=None):
    # Validate the exact frame returned by the caller, plus the current file schema.
    result = compare_table(root, relative, actual_path=actual_path, actual_frame=frame)
    if not result["numerical_agreement"]:
        raise VerificationError("Prediction/metric cell outside documented tolerance: " + relative)
    return result


def verify_report(root, stage, report):
    meta = manifest(root)
    entry = meta["reports"][stage]
    source = original_file(entry["path"], entry)
    from artifacts import REPORT_FIELDS, report_digest
    from reconstructed import report_changes
    original = json.loads(source.read_text())
    if report_digest(original, stage) != entry["canonical_sha256"]:
        raise VerificationError("Original report canonical provenance mismatch.")
    left = {key:original[key] for key in REPORT_FIELDS[stage]}
    right = {key:report[key] for key in REPORT_FIELDS[stage]}
    changes = report_changes(left, right)
    if any(not row["accepted"] for row in changes):
        raise VerificationError("Report structure, settings or numeric score tolerance failed.")
    return changes
