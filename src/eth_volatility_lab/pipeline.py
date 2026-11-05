"""M1 command-line runner: real development archives and persistence only."""

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time

import numpy as np
import pandas as pd

from .acquisition import Downloader, archives_for, read_archive, sha256_file, write_json
from .baselines import persistence
from .config import load_config
from .evaluation import coverage_gates, join_outcomes, metrics
from .quality import check_bars, realized_variance
from .schemas import BAR_FIELDS, DAILY_FIELDS, PREDICTION_FIELDS, save_table


def code_fingerprint(root):
    files = sorted([*root.joinpath("src").rglob("*.py"), root / "pyproject.toml", root / "uv.lock"])
    hashes = {str(path.relative_to(root)).replace("\\", "/"): sha256_file(path) for path in files}
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(), hashes


def verify_pilot(root, config_hash, code_hash):
    marker_path = root / "reports" / "pilot-passed.json"
    if not marker_path.exists():
        raise ValueError("Run and pass the pilot before development expansion.")
    marker = json.loads(marker_path.read_text(encoding="utf-8"))
    report = (root / marker["report"]).resolve()
    if not report.is_relative_to((root / "reports").resolve()):
        raise ValueError("Pilot report must be inside the project reports directory.")
    if marker["config_sha256"] != config_hash or marker["code_sha256"] != code_hash:
        raise ValueError("Configuration/code changed since pilot acceptance; rerun the pilot.")
    if sha256_file(report) != marker["report_sha256"]:
        raise ValueError("Pilot report integrity check failed.")
    accepted = json.loads(report.read_text(encoding="utf-8"))
    if accepted["mode"] != "pilot" or accepted["status"] != "passed":
        raise ValueError("Pilot report has not passed its quality gates.")


def plot_forecasts(scored, destination, mode, root):
    os.environ["MPLCONFIGDIR"] = str(root / ".cache" / "matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    mask = scored["common_scored"]
    figure, axis = plt.subplots(figsize=(12, 4.5), layout="constrained")
    axis.plot(scored["target_date"], (100 * np.sqrt(scored["rv"])).where(mask),
              label="Observed daily volatility", linewidth=1.0)
    axis.plot(scored["target_date"], scored["volatility_forecast_percent"].where(mask),
              label="Persistence forecast", linewidth=0.9, alpha=0.8)
    qualifier = "Pilot: pipeline check, not model-performance evidence" if mode == "pilot" else "Development validation: persistence benchmark only"
    axis.set(title=f"Binance ETH/USDT | {qualifier}", xlabel="Target UTC date",
             ylabel="Daily volatility (%)")
    axis.legend(loc="upper right")
    axis.grid(alpha=0.2)
    figure.savefig(destination, dpi=150)
    plt.close(figure)


def report_markdown(report, daily, scored):
    lines = ["# M1 data quality and persistence report", "", report["interpretation"], "",
             f"Status: **{report['status']}**. Mode: `{report['mode']}`. Run: `{report['run_id']}`.", "",
             "Market: Binance spot ETH/USDT, five-minute UTC candles. No 2025 archive is requested or scored.", "",
             "## Data provenance and coverage", "",
             f"Verified archives: {report['archive_count']}; retained grid slots including anchor: {report['quality']['expected_slots_with_anchor']}.",
             f"Missing slots: {report['quality']['missing_slots_with_anchor']}; invalid observed slots: {report['quality']['invalid_observed_slots']}.",
             f"Exact duplicate rows collapsed: {report['quality']['exact_duplicate_rows']}; conflicting duplicate slots: {report['quality']['conflicting_duplicate_slots']}.", "",
             "| Year | Calendar days | Valid RV days | Valid fraction | Gate |", "| --- | --- | --- | --- | --- |"]
    for row in report["gates"]["annual_data"]:
        lines.append(f"| {row['year']} | {row['calendar_days']} | {row['valid_days']} | {row['valid_fraction']:.4%} | {row['passed']} |")
    lines += ["", "| Evaluation year | Calendar days | Common scored days | Common fraction | Gate |",
              "| --- | --- | --- | --- | --- |"]
    for row in report["gates"]["evaluation_common"]:
        lines.append(f"| {row['year']} | {row['calendar_days']} | {row['common_scored_days']} | {row['common_fraction']:.4%} | {row['passed']} |")
    lines += ["", "## Invalid days (including warm-up)", "",
              "| UTC date | Observed bars | Valid returns | Reasons |", "| --- | --- | --- | --- |"]
    for row in daily.loc[~daily["valid_day"]].itertuples():
        lines.append(f"| {row.date.date()} | {row.observed_bars} | {row.valid_returns} | {row.reasons} |")
    if daily["valid_day"].all():
        lines.append("| None | | | |")
    lines += ["", "No price/return imputation, zero filling, or cross-exchange repair was performed.",
              "See daily_quality.parquet, excluded_dates.parquet, bar_issues.parquet and inputs.json for complete ledgers."]
    if report["status"] == "passed":
        lines += ["", "## Evaluation", "",
                  f"Requested target dates: {report['configuration']['period']['evaluation_start']} to {report['configuration']['period']['evaluation_end']} inclusive.",
                  "QLIKE = log(h) + y/h on variance in squared decimal-return units; lower is better and scores may be negative.",
                  "MAE = mean(abs(100*sqrt(y) - 100*sqrt(h))), in daily-volatility percentage points.", "",
                  "| Eligibility | Dates scored | Mean QLIKE | Volatility MAE (percentage points) | Floor count |",
                  "| --- | --- | --- | --- | --- |"]
        for name in ("persistence_only", "common_30_day"):
            row = report["metrics"][name]
            lines.append(f"| {name} | {row['n']} | {row['mean_qlike']:.10f} | {row['mae_volatility_percentage_points']:.10f} | {row['forecast_floor_count']} |")
        lines += ["", "![Daily forecast versus outcome](forecast_vs_observed.png)"]
    else:
        lines += ["", "Quality gates failed. Metrics and the empirical forecast plot were not released."]
    lines += ["", "## Reproducibility and limitations", "",
              f"Configuration SHA-256: `{report['config_sha256']}`.",
              f"Code fingerprint: `{report['code_sha256']}`.",
              "Input hashes, dependency versions and exclusions are saved with this run. Raw archives are checksum-verified, but historical revisions/receipt times are not recoverable.",
              "Cutoff is logical midnight after the preceding day; no historical publication time is fabricated.",
              "This is only persistence. No model comparison, improvement claim, bootstrap comparison interval, or final-test conclusion is available.",
              "Data source: Binance Vision; dataset terms snapshot/hash is recorded in inputs.json. Local research outputs are not a public redistribution permission.", ""]
    return "\n".join(lines)


def run(root, config_path, mode, run_id, offline=False):
    started = time.monotonic()
    config = load_config(config_path, mode)
    config_hash = sha256_file(config_path)
    code_hash, code_hashes = code_fingerprint(root)
    if mode == "development":
        verify_pilot(root, config_hash, code_hash)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", run_id):
        raise ValueError("Run ID must contain only letters, digits, underscores and hyphens.")
    output = root / "reports" / run_id
    if output.exists():
        raise FileExistsError(f"Run directory already exists; choose a fresh run ID: {output}")
    output.mkdir(parents=True)
    executed_at = pd.Timestamp.now(tz="UTC")
    downloader = Downloader(root / "data" / "raw" / "binance" / "spot" / "ETHUSDT" / "5m", config, offline)
    terms = downloader.snapshot_terms()
    archives = archives_for(config.period)
    frames, inputs = [], []
    for number, archive in enumerate(archives, 1):
        print(f"[{number}/{len(archives)}] Verifying {archive.filename}", flush=True)
        path, entry = downloader.fetch(archive)
        inputs.append(entry)
        frames.append(read_archive(path, archive, entry["sha256"]))
    write_json(output / "inputs.json", {"terms": terms, "archives": inputs,
                                       "policy": "No imputation or repairs; original verified archives only."})
    raw = pd.concat(frames, ignore_index=True)
    del frames
    first = pd.Timestamp(config.period.warmup_start, tz="UTC")
    stop = pd.Timestamp(config.period.end, tz="UTC") + pd.Timedelta(days=1)
    bars, issues, quality = check_bars(raw, first, stop)
    del raw
    daily = realized_variance(bars, first, stop)
    processed = root / "data" / "processed" / run_id
    save_table(bars.reset_index(), processed / "bars.parquet", BAR_FIELDS)
    save_table(daily, processed / "daily.parquet", DAILY_FIELDS)
    save_table(issues, output / "bar_issues.parquet")
    save_table(daily, output / "daily_quality.parquet", DAILY_FIELDS)
    predictions = persistence(daily, config.period.evaluation_start, config.period.evaluation_end,
                              config.forecast_floor, executed_at)
    predictions["run_id"] = run_id
    predictions["config_sha256"] = config_hash
    predictions["dataset_sha256"] = hashlib.sha256(json.dumps([entry["sha256"] for entry in inputs]).encode()).hexdigest()
    save_table(predictions, output / "predictions.parquet", PREDICTION_FIELDS)
    scored = join_outcomes(predictions, daily)
    gates = coverage_gates(daily, scored, config)
    excluded = scored.loc[~scored["common_scored"], ["target_date", "status", "common_origin_eligible", "valid_day", "reasons"]].copy()
    excluded["common_exclusion"] = np.where(~excluded["valid_day"], "invalid_target_day",
        np.where(~excluded["common_origin_eligible"], "incomplete_preceding_30_calendar_days", "invalid_origin"))
    save_table(excluded, output / "excluded_dates.parquet")
    interpretation = ("Pilot metrics are pipeline checks, not evidence of model performance."
                      if mode == "pilot" else "Development validation of the persistence benchmark only; no evidence of improvement over other methods.")
    report = {
        "schema_version": 1, "run_id": run_id, "mode": mode, "status": "passed" if gates["passed"] else "quality_failed",
        "interpretation": interpretation, "configuration": config.snapshot(), "config_sha256": config_hash,
        "code_sha256": code_hash, "code_files": code_hashes, "archive_count": len(inputs), "quality": quality,
        "gates": gates, "acquisition": downloader.counts, "executed_at": executed_at.isoformat(),
        "python": platform.python_version(), "platform": platform.platform(),
        "dependencies": {name: version(name) for name in ("numpy", "pandas", "requests", "pyarrow", "matplotlib")},
        "processed_directory": str(processed.relative_to(root)),
    }
    git_result = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True)
    report["base_git_commit"] = git_result.stdout.strip() if git_result.returncode == 0 else None
    if gates["passed"]:
        report["metrics"] = metrics(scored)
        save_table(scored, output / "scored_predictions.parquet")
        plot_forecasts(scored, output / "forecast_vs_observed.png", mode, root)
    report["elapsed_seconds"] = time.monotonic() - started
    report["raw_zip_bytes"] = sum(entry["bytes"] for entry in inputs)
    report["processed_bytes"] = sum(path.stat().st_size for path in processed.iterdir())
    write_json(output / "report.json", report)
    (output / "report.md").write_text(report_markdown(report, daily, scored), encoding="utf-8")
    if gates["passed"] and mode == "pilot":
        write_json(root / "reports" / "pilot-passed.json", {
            "report": str((output / "report.json").relative_to(root)), "report_sha256": sha256_file(output / "report.json"),
            "config_sha256": config_hash, "code_sha256": code_hash,
        })
    print(json.dumps({"report": str(output / "report.md"), "status": report["status"],
                      "quality": quality, "gates": gates, "metrics": report.get("metrics"),
                      "acquisition": downloader.counts, "elapsed_seconds": report["elapsed_seconds"]}, indent=2), flush=True)
    return 0 if gates["passed"] else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["pilot", "development"], required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/m1.toml"))
    parser.add_argument("--run-id", default=datetime.now(timezone.utc).strftime("m1-%Y%m%dT%H%M%S%fZ"))
    parser.add_argument("--offline", action="store_true", help="Require locally verified archives; make no network requests.")
    args = parser.parse_args(argv)
    try:
        return run(Path.cwd(), args.config.resolve(), args.mode, args.run_id, args.offline)
    except Exception as error:
        print(f"M1 failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
