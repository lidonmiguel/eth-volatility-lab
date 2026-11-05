"""Offline M2: training-only exploration/decay freeze, then paired validation."""

import argparse
import json
import os
from pathlib import Path
import re
import sys
import tomllib

import numpy as np
import pandas as pd

from .acquisition import sha256_file, write_json
from .baselines import ewma, persistence
from .comparison import comparison_summary, pair_forecasts, paired_block_bootstrap, select_training_decay
from .exploration import describe_training
from .pipeline import code_fingerprint
from .schemas import PREDICTION_FIELDS, save_table


def load_m2_config(path):
    with path.open("rb") as handle:
        config = tomllib.load(handle)
    dates = {"training_start": "2020-01-01", "training_end": "2022-12-31",
             "selection_start": "2021-01-01", "selection_end": "2022-12-31",
             "validation_start": "2023-01-01", "validation_end": "2024-12-31"}
    if any(config.get(name) != value for name, value in dates.items()):
        raise ValueError("M2 dates must preserve training-only selection and the sealed 2025 period.")
    if config.get("decay_candidates") != [0.80, 0.90, 0.94, 0.97, 0.99] or config.get("warmup_days") != 30:
        raise ValueError("M2 requires the documented five daily decays and 30-day initialization/reset.")
    if (config.get("bootstrap_seed"), config.get("bootstrap_replicates"), config.get("bootstrap_block_days")) != (42, 2000, [7, 14, 30]):
        raise ValueError("M2 bootstrap settings are frozen at seed 42, 2000 replicates and 7/14/30 days.")
    if config.get("forecast_floor") != 1e-12 or config.get("tie_tolerance") != 1e-10 or config.get("practical_qlike_reduction") != 0.01:
        raise ValueError("M2 must preserve the documented floor, tie tolerance and complexity margin.")
    return config


def verified_source(root, source_run):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", source_run):
        raise ValueError("Invalid source run ID.")
    directory = root / "reports" / source_run
    report_path = directory / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("mode") != "development" or report.get("status") != "passed" or report.get("archive_count") != 62:
        raise ValueError("M2 requires an accepted full M1 development snapshot.")
    if str(report["configuration"]["period"]["end"]) != "2024-12-31":
        raise ValueError("M1 source must end in 2024; 2025 cannot be used.")
    inputs_path = directory / "inputs.json"
    inputs = json.loads(inputs_path.read_text(encoding="utf-8"))
    raw_root = root / "data/raw/binance/spot/ETHUSDT/5m"
    for entry in inputs["archives"]:
        filename = entry["url"].rsplit("/", 1)[-1]
        if "2025" in filename or not filename.startswith("ETHUSDT-5m-") or "/" in filename or "\\" in filename:
            raise ValueError("Unexpected or final-test source archive.")
        if entry["status"] != "verified" or sha256_file(raw_root / filename) != entry["sha256"]:
            raise ValueError(f"M1 input hash verification failed: {filename}")
    processed = (root / report["processed_directory"]).resolve()
    if not processed.is_relative_to((root / "data/processed").resolve()):
        raise ValueError("Processed inputs must be inside project data/processed.")
    snapshot = {"source_run": source_run, "m1_report_sha256": sha256_file(report_path),
                "inputs_sha256": sha256_file(inputs_path), "daily_sha256": sha256_file(processed / "daily.parquet"),
                "bars_sha256": sha256_file(processed / "bars.parquet"), "archive_count": 62}
    return processed, snapshot, report


def save_frame(frame, path):
    save_table(frame, path.with_suffix(".parquet"))
    frame.to_csv(path.with_suffix(".csv"), index=False, float_format="%.12g")


def markdown_table(frame):
    def render(value):
        if isinstance(value, (float, np.floating)):
            return f"{value:.8g}"
        return str(value)
    lines = ["| " + " | ".join(frame.columns) + " |", "| " + " | ".join(["---"] * len(frame.columns)) + " |"]
    lines += ["| " + " | ".join(render(value) for value in row) + " |" for row in frame.itertuples(index=False, name=None)]
    return "\n".join(lines)


def run_training(root, config, config_path, output, source_run):
    processed, snapshot, _ = verified_source(root, source_run)
    cutoff = pd.Timestamp(config["training_end"], tz="UTC")
    daily = pd.read_parquet(processed / "daily.parquet", filters=[("date", "<=", cutoff)])
    bars = pd.read_parquet(processed / "bars.parquet", columns=["open_time", "log_return", "base_volume", "bar_valid"],
        filters=[("open_time", ">=", pd.Timestamp(config["training_start"], tz="UTC")),
                 ("open_time", "<", cutoff + pd.Timedelta(days=1))])
    description = describe_training(daily, bars, output, root)
    decay, candidates = select_training_decay(daily, config["decay_candidates"], config["selection_start"],
        config["selection_end"], config["forecast_floor"], config["tie_tolerance"])
    save_frame(candidates, output / "decay_candidates")
    benchmark = persistence(daily, config["selection_start"], config["selection_end"], config["forecast_floor"])
    chosen = ewma(daily, config["selection_start"], config["selection_end"], decay, config["forecast_floor"])
    internal = pair_forecasts(daily, benchmark, chosen)
    save_frame(internal, output / "training_selection_dates")
    fingerprint, files = code_fingerprint(root)
    selection = {"schema_version": 1, "selected_decay": decay, "config": config,
                 "config_sha256": sha256_file(config_path), "code_sha256": fingerprint, "code_files": files,
                 "source": snapshot, "frozen_at_actual_utc": pd.Timestamp.now(tz="UTC").isoformat(),
                 "selection_target_start": config["selection_start"], "selection_target_end": config["selection_end"],
                 "selection_calendar_days": len(internal), "selection_common_days": int(internal["scored"].sum()),
                 "selection_excluded_days": int((~internal["scored"]).sum()), "training_description": description,
                 "candidates": candidates.to_dict(orient="records"),
                 "policy": "Train-only 2021-2022 chronological tuning; no 2023-2024 outcomes used to select decay or features."}
    write_json(output / "selection.json", selection)
    (output / "selection.sha256").write_text(sha256_file(output / "selection.json") + "\n", encoding="utf-8")
    lines = ["# M2 training exploration and decay freeze", "", selection["policy"], "",
             f"Training coverage: {description['valid_days']}/{description['calendar_days']} valid days; {description['excluded_days']} excluded.",
             f"Selected daily EWMA decay: **{decay}**. Internal chronological selection dates: {config['selection_start']} to {config['selection_end']}.",
             f"Common selection dates: {selection['selection_common_days']}; excluded: {selection['selection_excluded_days']}.", "",
             "## Candidate scores (training subperiod only)", "", markdown_table(candidates), "",
             "QLIKE here remains the M1 log(h)+y/h formulation; MAE is in daily-volatility percentage points.",
             "Actual freeze time is recorded, not fabricated as a historical 2022 publication time.", "",
             "## Descriptive tables and plots", "",
             "Tables include all complete training days, with calendar-lag pair counts and excluded-date ledgers. Zero RV/volume is counted before log plots omit nonpositive values.",
             "Day-of-week and UTC-hour associations are descriptive and potentially regime/missingness-confounded, not predictive features or causal effects. No features are added to EWMA.", ""]
    for name in ["training_summary", "training_weekday", "training_utc_hour", "training_extreme_volatility", "training_volume_association"]:
        lines += [f"### {name.replace('_', ' ')}", "", markdown_table(pd.read_parquet(output / f"{name}.parquet")), ""]
    for name in ["training_history", "training_distributions", "training_autocorrelation", "training_seasonality", "training_associations"]:
        lines += [f"![{name.replace('_', ' ')}]({name}.png)", ""]
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"selected_decay": decay, "selection_common_days": selection["selection_common_days"],
                      "training": description, "selection_file": str(output / "selection.json"),
                      "candidates": selection["candidates"]}, indent=2))


def load_frozen_selection(path, root, config_path, source_snapshot):
    expected = path.with_suffix(".sha256").read_text(encoding="utf-8").strip()
    if sha256_file(path) != expected:
        raise ValueError("Frozen selection integrity check failed.")
    selection = json.loads(path.read_text(encoding="utf-8"))
    if selection["config_sha256"] != sha256_file(config_path) or selection["code_sha256"] != code_fingerprint(root)[0]:
        raise ValueError("Code/configuration changed since freezing; repeat the training stage.")
    if selection["source"] != source_snapshot:
        raise ValueError("Input snapshot changed since the training-only selection.")
    if selection["selection_target_end"] != "2022-12-31":
        raise ValueError("Decay was not frozen using training-only targets.")
    return selection


def plot_validation(paired, output, root, decay):
    os.environ["MPLCONFIGDIR"] = str(root / ".cache/matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figure, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True, layout="constrained")
    mask = paired["scored"]
    axes[0].plot(paired["target_date"], (100 * np.sqrt(paired["rv"])).where(mask), linewidth=0.9, label="Observed")
    for model in ["persistence", "ewma"]:
        axes[0].plot(paired["target_date"], (100 * np.sqrt(paired[f"{model}_forecast"])).where(mask), linewidth=0.8, label=model.upper() if model == "ewma" else "Persistence", alpha=0.8)
    axes[0].set_ylabel("Daily volatility (%)")
    axes[0].legend()
    axes[1].plot(paired["target_date"], paired["delta_qlike"], linewidth=0.8)
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set(ylabel="QLIKE: EWMA minus persistence", xlabel="Target UTC date; excluded dates remain gaps")
    figure.suptitle(f"2023-2024 development evidence | frozen daily EWMA decay {decay}")
    figure.savefig(output / "validation_forecasts_and_losses.png", dpi=150)
    plt.close(figure)


def run_validation(root, config, config_path, output, source_run, selection_path):
    processed, snapshot, m1_report = verified_source(root, source_run)
    # Verify the train-only freeze before loading any validation target values.
    selection = load_frozen_selection(selection_path, root, config_path, snapshot)
    decay = selection["selected_decay"]
    daily = pd.read_parquet(processed / "daily.parquet")
    if daily["date"].max() >= pd.Timestamp("2025-01-01", tz="UTC"):
        raise ValueError("M2 may not read 2025 outcomes.")
    executed = pd.Timestamp.now(tz="UTC")
    benchmark = persistence(daily, config["validation_start"], config["validation_end"], config["forecast_floor"], executed)
    smoothed = ewma(daily, config["validation_start"], config["validation_end"], decay, config["forecast_floor"], executed)
    for model, forecasts in [("persistence", benchmark), ("ewma", smoothed)]:
        save_table(forecasts, output / f"{model}_predictions.parquet", PREDICTION_FIELDS)
    paired = pair_forecasts(daily, benchmark, smoothed)
    summary = comparison_summary(paired)
    historical = m1_report["metrics"]["common_30_day"]
    overall = summary.iloc[0]
    if int(overall["n"]) != historical["n"] or not np.isclose(overall["persistence_qlike"], historical["mean_qlike"], rtol=0, atol=1e-12):
        raise ValueError("Recomputed persistence does not reproduce the M1 common-sample contract.")
    positive = paired.loc[paired["scored"] & paired["rv"].gt(0)]
    constant_error, paired_error = [], 0.0
    for model in ("persistence", "ewma"):
        constant_error.append(float(np.max(np.abs(positive[f"{model}_qlike"] - positive[f"{model}_normalized_qlike"]
                                                    - np.log(positive["rv"]) - 1))))
    paired_error = float(np.max(np.abs(positive["delta_qlike"] -
        (positive["ewma_normalized_qlike"] - positive["persistence_normalized_qlike"]))))
    primary_rank = np.argsort([positive["persistence_qlike"].mean(), positive["ewma_qlike"].mean()])
    normalized_rank = np.argsort([positive["persistence_normalized_qlike"].mean(), positive["ewma_normalized_qlike"].mean()])
    if not np.array_equal(primary_rank, normalized_rank) or paired_error > 1e-12:
        raise ValueError("QLIKE formulations failed paired-difference/ranking equivalence.")
    audit = {"positive_target_n": len(positive), "rankings_agree": True,
             "max_target_constant_error": max(constant_error), "max_paired_difference_error": paired_error,
             "primary_formula": "log(h) + y/h", "diagnostic_formula": "y/h - log(y/h) - 1",
             "identity": "primary = diagnostic + log(y) + 1"}
    write_json(output / "qlike_contract_audit.json", audit)
    save_frame(paired, output / "paired_daily_losses")
    save_frame(summary, output / "comparison_metrics")
    excluded = paired.loc[~paired["scored"], ["target_date", "valid_target", "common_origin_eligible", "exclusion"]]
    save_frame(excluded, output / "excluded_dates")
    intervals = []
    for length in config["bootstrap_block_days"]:
        interval, draws, blocks, covered = paired_block_bootstrap(paired, length, config["bootstrap_replicates"], config["bootstrap_seed"])
        intervals.append(interval)
        save_frame(draws, output / f"bootstrap_draws_{length}d")
        save_frame(blocks, output / f"bootstrap_blocks_{length}d")
        save_frame(covered, output / f"bootstrap_covered_dates_{length}d")
    intervals = pd.concat(intervals, ignore_index=True)
    save_frame(intervals, output / "paired_block_intervals")
    primary = intervals.loc[intervals["loss_difference"].eq("delta_qlike") & intervals["block_days"].eq(7)].iloc[0]
    supported = bool(overall["delta_qlike"] < -config["practical_qlike_reduction"] and
                     primary["covered_mean"] < -config["practical_qlike_reduction"] and primary["ci_high"] < 0)
    result = {"interpretation": "Development validation evidence, not final-test results.", "source": snapshot,
              "selection_file_sha256": sha256_file(selection_path), "selected_decay": decay,
              "freeze_actual_utc": selection["frozen_at_actual_utc"], "evaluation_start": config["validation_start"],
              "evaluation_end": config["validation_end"], "metrics": summary.to_dict(orient="records"),
              "excluded_dates": excluded["target_date"].dt.strftime("%Y-%m-%d").tolist(),
              "bootstrap": intervals.to_dict(orient="records"), "difference_sign": "EWMA minus persistence; negative favors EWMA",
              "m1_persistence_reproduced": True, "practical_reduction_required": config["practical_qlike_reduction"],
              "qlike_contract_audit": audit,
              "primary_rule_supports_ewma": supported, "config_sha256": sha256_file(config_path),
              "code_sha256": code_fingerprint(root)[0], "executed_at_actual_utc": executed.isoformat(),
              "floor_counts_common": {name: int(frame.loc[frame["target_date"].isin(paired.loc[paired["scored"], "target_date"]),
                   "raw_variance_forecast"].lt(config["forecast_floor"]).sum()) for name, frame in [("persistence", benchmark), ("ewma", smoothed)]}}
    write_json(output / "report.json", result)
    plot_validation(paired, output, root, decay)
    lines = ["# M2 paired development validation", "", result["interpretation"],
             f"Daily EWMA decay {decay} was frozen on 2021-2022 targets before this evaluation.", "",
             "## Scores on identical common dates", "", markdown_table(summary), "",
             "Primary QLIKE remains log(h)+y/h. Normalized QLIKE is secondary, strictly-positive-target only, and is named separately.",
             "Differences are EWMA minus persistence; negative favors EWMA. MAE is in daily-volatility percentage points.",
             f"Excluded dates: {len(excluded)} of {len(paired)}; full date ledger is excluded_dates.csv.", "",
             "## Paired block uncertainty", "", markdown_table(intervals), "",
             "Fixed primary length 7 days, sensitivity lengths 14/30, 2000 replicates, seed 42; blocks never cross a missing-date gap.",
             "Covered dates/point estimates and candidate block starts are saved for every length. Intervals are percentile 95% intervals for paired mean losses, not individual-day prediction intervals.",
             f"Predeclared 0.01 QLIKE reduction and primary uncertainty rule support EWMA: **{supported}**.", "",
             "![Development forecasts and paired losses](validation_forecasts_and_losses.png)", "",
             "Historical archive revisions, complete-case selection, weak-stationarity assumptions and finite-sample dependence limit interpretation. This is not a 2025 final-test claim.", ""]
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(result, indent=2, default=str))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=["training", "validation"])
    parser.add_argument("--source-run", default="m1-development")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/m2.toml"))
    parser.add_argument("--selection", type=Path)
    args = parser.parse_args(argv)
    try:
        root = Path.cwd()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", args.run_id):
            raise ValueError("Invalid run ID.")
        output = root / "reports" / args.run_id
        if output.exists():
            raise FileExistsError("Choose a fresh run ID; existing artifacts are preserved.")
        config_path = args.config.resolve()
        config = load_m2_config(config_path)
        if args.stage == "validation" and args.selection is None:
            raise ValueError("Validation requires a previously frozen --selection file.")
        output.mkdir(parents=True)
        if args.stage == "training":
            run_training(root, config, config_path, output, args.source_run)
        else:
            run_validation(root, config, config_path, output, args.source_run, args.selection.resolve())
        return 0
    except Exception as error:
        print(f"M2 failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
