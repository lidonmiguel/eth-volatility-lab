"""Run pinned M4/M5 reconstruction and produce an explicit, bounded evidence report."""

import argparse
import collections
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
from artifacts import REPORT_FIELDS, TABLES, digest_table, load_evidence, report_digest
from correlations import VARIABLES, load_correlations, strongest

OUTPUT = ROOT / "reports/numerical-ci"
SHARE = OUTPUT / "share"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, default=str, allow_nan=False) + "\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def execute(command, name):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with (OUTPUT / (name + ".log")).open("w", encoding="utf-8") as log:
        process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in process.stdout:
            log.write(line)
            print(line, end="", flush=True)
        return process.wait()


def prepare(cache):
    review = json.loads((ROOT / "ci/terms-review.json").read_text())
    response = requests.get(review["download_url"], timeout=(10, 60))
    response.raise_for_status()
    if hashlib.sha256(response.content).hexdigest() != review["sha256"]:
        raise ValueError("Current terms differ from the reviewed bytes; no market request is authorized.")
    entry = dict(url=review["download_url"], sha256=review["sha256"], retrieved_at=pd.Timestamp.now(tz="UTC").isoformat())
    for folder in [cache, cache / "final-2025"]:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "TERMS_AND_CONDITIONS.md").write_bytes(response.content)
        write(folder / "manifest.json", {"terms": entry})
    SHARE.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "ci/DATA_NOTICE.md", SHARE / "NOTICE.md")
    return review


def compare():
    """Enumerate every existing canonical check; never refresh an expected digest."""
    reference = json.loads((ROOT / "dashboard/evidence.json").read_text())
    checks = []
    for stage, run in [("development", "m4-validation-reviewed"), ("final", "m5-final")]:
        directory = ROOT / "reports" / run
        for name in ["report", *TABLES[stage]]:
            try:
                actual = report_digest(json.loads((directory / "report.json").read_text()), stage) if name == "report" else digest_table(pd.read_parquet(directory / (name + ".parquet")))
                checks.append(dict(stage=stage, item=name, expected=reference[stage][name], actual=actual,
                    matched=actual == reference[stage][name], policy="Exact existing canonical digest; no tolerance relaxation"))
            except Exception as error:
                checks.append(dict(stage=stage, item=name, matched=False, error_type=type(error).__name__))
    return checks


def aggregate_diagnostics():
    """Existing 1e-12 score-contract tolerance is diagnostic, not digest acceptance."""
    reference = json.loads((ROOT / "ci/aggregate-reference.json").read_text())
    differences = []
    for stage, run in [("development", "m4-validation-reviewed"), ("final", "m5-final")]:
        report_path = ROOT / "reports" / run / "report.json"
        if not report_path.exists():
            continue
        report = json.loads(report_path.read_text())
        for kind, expected_rows in reference["stages"][stage].items():
            actual_rows = report["bootstrap" if kind == "intervals" and stage == "development" else kind]
            for expected in expected_rows:
                keys = [key for key in ["period", "model", "comparison", "block_days", "loss_difference"] if key in expected]
                selected = [row for row in actual_rows if all(row.get(key) == expected[key] for key in keys)]
                if len(selected) != 1:
                    differences.append(dict(stage=stage, kind=kind, selector={key:expected[key] for key in keys}, error="Missing or nonunique row"))
                    continue
                for key, value in expected.items():
                    observed = selected[0].get(key)
                    if isinstance(value, (float, int)) and not isinstance(value, bool) and observed != value:
                        differences.append(dict(stage=stage, kind=kind, selector={k:expected[k] for k in keys}, field=key,
                            expected=value, actual=observed, absolute_difference=abs(observed-value) if observed is not None else None,
                            within_existing_score_atol=bool(observed is not None and np.isclose(value, observed, atol=1e-12, rtol=0))))
    return differences


def training_correlations(rebuild, cache):
    """Reconstruct only 2019 warm-up/2020-2022 targets; no historical M1 claim."""
    from eth_volatility_lab.quality import check_bars, realized_variance
    builder = module("ci_correlation_builder", "scripts/build_training_correlations.py")
    frames = []
    for archive, entry in rebuild.source_entries(ROOT / "configs/source-checksums.json"):
        if archive.timestamp_unit == "ms" and archive.start < pd.Timestamp("2023-01-01", tz="UTC"):
            path = cache / archive.filename
            if digest(path) != entry["sha256"]:
                raise ValueError("Training source checksum mismatch.")
            frames.append(rebuild.read_archive(path, archive, entry["sha256"]))
    bars, issues, _ = check_bars(pd.concat(frames, ignore_index=True), pd.Timestamp("2019-12-01", tz="UTC"), pd.Timestamp("2023-01-01", tz="UTC"))
    daily = realized_variance(bars, pd.Timestamp("2019-12-01", tz="UTC"), pd.Timestamp("2023-01-01", tz="UTC"))
    processed = ROOT / "data/processed/m1-development"
    processed.mkdir(parents=True)
    daily.to_parquet(processed / "daily.parquet", index=False)
    issue_path = ROOT / "reports/m1-development/bar_issues.parquet"
    issue_path.parent.mkdir(parents=True)
    issues.to_parquet(issue_path, index=False)
    sample, ledger = builder.training_sample(daily)
    matrices = builder.matrices(sample)
    expected = json.loads((ROOT / "ci/correlation-reference.json").read_text())
    for key, value in [("calendar_n", len(ledger)), ("included_n", len(sample)), ("excluded_n", int((~ledger.included).sum()))]:
        if expected[key] != value:
            raise ValueError("Training correlation eligibility differs: " + key)
    for method, matrix in matrices.items():
        np.testing.assert_allclose(matrix, expected["matrices"][method], atol=1e-12, rtol=1e-12)
    output = ROOT / "reports/har-training-correlations"
    output.mkdir(parents=True)
    sample.to_parquet(output / "sample.parquet", index=False)
    ledger.to_parquet(output / "eligibility.parquet", index=False)
    report = dict(schema_version=1, scope="training_only", target_start="2020-01-01", target_end="2022-12-31",
        variables=VARIABLES, calendar_n=len(ledger), included_n=len(sample), excluded_n=int((~ledger.included).sum()),
        first_included_target=str(sample.target_date.min().date()), last_included_target=str(sample.target_date.max().date()),
        invalid_target_n=int((~ledger.valid_day).sum()), incomplete_origin_n=int((~ledger.origin_eligible).sum()),
        source=dict(source_run="numerical-ci-training-reconstruction", daily_sha256=digest(processed / "daily.parquet"),
            note="New reconstruction from pinned archives, not original M1 metadata"),
        matrices={key: frame.to_numpy().tolist() for key, frame in matrices.items()},
        strongest={key: strongest(frame) for key, frame in matrices.items()},
        files_sha256={name: digest(output / name) for name in ["sample.parquet", "eligibility.parquet"]})
    write(output / "report.json", report)
    (output / "report.sha256").write_text(digest(output / "report.json") + "\n")
    load_correlations(ROOT)
    return dict(included_n=len(sample), excluded_n=report["excluded_n"], matrices_match_existing_tolerance=True)


def run(cache):
    from fetch_originals import fetch
    from portable import reference_root
    original_reference = fetch(reference_root())
    review = prepare(cache)
    requested = os.environ["REQUESTED_CHECKOUT_SHA"]
    checked = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if checked != requested or len(requested) != 40:
        raise ValueError("An exact checkout SHA is required.")
    result = dict(checked_out_sha=checked, workflow_sha=os.environ.get("GITHUB_SHA"),
        run_url=f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}",
        environment=dict(python=platform.python_version(), platform=platform.platform(), image_version=os.environ.get("ImageVersion"),
            packages={name:importlib.metadata.version(name) for name in ["numpy", "pandas", "pyarrow", "scikit-learn", "pytest", "streamlit", "altair"]}),
        terms_sha256=review["sha256"], original_reference=original_reference, status="started")
    write(OUTPUT / "result.json", result)
    command = [sys.executable, "ci/rebuild_capture.py", "--cache-root", str(cache)]
    result["reconstruction_exit"] = execute(command, "reconstruction")
    rebuild = module("ci_dashboard_rebuild", "scripts/rebuild_dashboard_artifacts.py")
    archives = rebuild.source_entries(ROOT / "configs/source-checksums.json")
    result["archives_verified"] = sum(path.is_file() and digest(path) == entry["sha256"]
        for archive, entry in archives
        for path in [(cache / "final-2025" if archive.timestamp_unit == "us" else cache) / archive.filename])
    result["archives_expected"] = len(archives)
    result["canonical_checks"] = compare()
    result["aggregate_differences"] = aggregate_diagnostics()
    from reconstructed import checked_report_reference, report_changes
    reference, _ = checked_report_reference(ROOT)
    result["complete_report_changes"] = {}
    for stage, run_id in [("development", "m4-validation-reviewed"), ("final", "m5-final")]:
        path = ROOT / "reports" / run_id / "report.json"
        if path.exists():
            report = json.loads(path.read_text())
            projection = {key: report[key] for key in REPORT_FIELDS[stage]}
            result["complete_report_changes"][stage] = report_changes(reference["stages"][stage], projection)
    result["canonical_all_match"] = all(row["matched"] for row in result["canonical_checks"])
    from portable import reference_root
    if reference_root().is_dir():
        from compare_originals import compare_all
        result["original_cell_comparison"] = compare_all(ROOT, reference_root())
    else:
        original_manifest = json.loads((ROOT / "ci/original-reference.json").read_text())
        result["original_cell_comparison"] = dict(status="blocked_originals_not_staged",
            reason="Original derived files exist locally but their transfer to the runner is not authorized; no cell-level Linux agreement is asserted.",
            missing_files=[*original_manifest["files"],
                *[entry["canonical_path"] for entry in original_manifest["files"].values()],
                *[entry["path"] for entry in original_manifest["reports"].values()]])
    if result["archives_verified"] == len(archives):
        result["correlations"] = training_correlations(rebuild, cache)
    cells = result["original_cell_comparison"]
    if result["reconstruction_exit"] == 0 and cells.get("numerical_agreement") and result["archives_verified"] == len(archives):
        load_evidence(ROOT)
        result["byte_identity"] = cells["byte_identity"]
        result["status"] = "numerically_reproduced"
    else:
        result["status"] = "numerical_discrepancy"
    write(OUTPUT / "result.json", result)
    print("NUMERICAL_RESULT_JSON=" + json.dumps(result, separators=(",", ":")))
    return 0 if result["status"] == "numerically_reproduced" else 1


def finalize():
    path = OUTPUT / "result.json"
    result = json.loads(path.read_text()) if path.exists() else {"status": "incomplete", "reason": "Reconstruction did not produce a result"}
    xml = OUTPUT / "tests.xml"
    if xml.exists():
        tree = ET.parse(xml)
        suites = list(tree.getroot().iter("testsuite"))
        counts = {key:sum(int(suite.get(key, 0)) for suite in suites) for key in ["tests", "failures", "errors", "skipped"]}
        counts["passed"] = counts["tests"] - counts["failures"] - counts["errors"] - counts["skipped"]
        reasons = collections.Counter(item.get("message", "") for item in tree.getroot().iter("skipped"))
        result["tests"] = dict(counts=counts, skip_reasons=dict(reasons))
        result["tests"]["failure_reasons"] = dict(collections.Counter(
            (item.tag + ": " + item.get("message", "")[:200])
            for case in tree.getroot().iter("testcase") for item in case
            if item.tag in {"failure", "error"}))
    else:
        result["tests"] = dict(counts=None, reason="Tests unavailable because prerequisite reconstruction failed")
    capture = OUTPUT / "capture.json"
    result["browser"] = json.loads(capture.read_text()) if capture.exists() else {"status":"not_captured"}
    SHARE.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "ci/DATA_NOTICE.md", SHARE / "NOTICE.md")
    write(SHARE / "summary.json", result)
    (SHARE / "run.log").write_text("Numerical Reproduction CI\n" + "Status: " + result["status"] + "\nRaw archives/tables and unsanitized logs are excluded.\n")
    allowed = {"NOTICE.md", "summary.json", "run.log", "manifest.json", "screenshots/final-evaluation.png", "screenshots/forecast-explorer.png", "screenshots/correlations.png"}
    files = [path for path in SHARE.rglob("*") if path.is_file()]
    if any(path.is_symlink() for path in SHARE.rglob("*")) or any(path.relative_to(SHARE).as_posix() not in allowed for path in files):
        raise ValueError("Unapproved artifact path; upload stopped.")
    write(SHARE / "manifest.json", {"files":{path.relative_to(SHARE).as_posix():digest(path) for path in files}})
    print("NUMERICAL_SUMMARY_JSON=" + json.dumps(result, separators=(",", ":")))
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as handle:
        handle.write("## Numerical reproduction\n\n```json\n" + json.dumps(result, indent=2) + "\n```\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["run", "finalize"])
    parser.add_argument("--cache-root", type=Path)
    args = parser.parse_args()
    try:
        if args.stage == "finalize":
            finalize()
        else:
            raise SystemExit(run(args.cache_root.resolve()))
    except Exception as error:
        print(f"Numerical CI stopped: {type(error).__name__}: {error}")
        raise SystemExit(1)
