"""Offline M3: freeze variance-level HAR, then audit/compare monthly forecasts."""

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
from .comparison import calendar_blocks, pair_forecasts, paired_block_bootstrap
from .evaluation import normalized_qlike, score_arrays
from .har import COMPONENTS, fit_har, har_features, training_rows, walk_forward_har
from .m2 import markdown_table, save_frame, verified_source
from .pipeline import code_fingerprint
from .schemas import PREDICTION_FIELDS, save_table


def load_config(path):
    with path.open("rb") as handle:
        config = tomllib.load(handle)
    expected = {"schema_version": 1, "target_scale": "variance_levels", "estimator": "ordinary_least_squares",
        "windows_calendar_days": [1, 7, 30], "fit_intercept": True, "training_start": "2020-01-01",
        "initial_training_end": "2022-12-31", "validation_start": "2023-01-01", "validation_end": "2024-12-31",
        "refit_frequency": "monthly_expanding", "minimum_training_rows": 60, "maximum_standardized_condition": 1e8,
        "forecast_floor": 1e-12, "bootstrap_seed": 42, "bootstrap_replicates": 2000,
        "bootstrap_block_days": [7, 14, 30], "practical_qlike_reduction": 0.01}
    if config != expected:
        raise ValueError("M3 must preserve its fixed level-OLS/monthly/calendar contract and cannot access 2025.")
    return config


def verified_m2_selection(root, path, source):
    if sha256_file(path) != path.with_suffix(".sha256").read_text(encoding="utf-8").strip():
        raise ValueError("Frozen M2 selection integrity check failed.")
    selection = json.loads(path.read_text(encoding="utf-8"))
    if selection["source"] != source or selection["selection_target_end"] != "2022-12-31":
        raise ValueError("M3 needs the frozen training-only M2 decay from the same input snapshot.")
    if selection["config_sha256"] != sha256_file(root / "configs/m2.toml"):
        raise ValueError("M2 configuration changed; do not silently reinterpret its decay freeze.")
    for name in ("baselines.py", "comparison.py", "evaluation.py"):
        relative = "src/eth_volatility_lab/" + name
        if selection["code_files"][relative] != sha256_file(root / relative):
            raise ValueError(f"Frozen baseline/scoring/bootstrap code changed: {name}")
    decay = float(selection["selected_decay"])
    if decay not in selection["config"]["decay_candidates"]:
        raise ValueError("M2 decay is outside its original candidate set.")
    return selection


def freeze(root, config, config_path, output, source_run, selection_path):
    processed, source, _ = verified_source(root, source_run)
    m2 = verified_m2_selection(root, selection_path, source)
    daily = pd.read_parquet(processed / "daily.parquet", filters=[("date", "<=", pd.Timestamp("2022-12-31", tz="UTC"))])
    rows = training_rows(daily, "2023-01-01", config["training_start"])
    fitted = fit_har(rows, config["minimum_training_rows"], config["maximum_standardized_condition"])
    save_frame(rows, output / "initial_training_rows")
    record = {"config": config, "config_sha256": sha256_file(config_path), "code_sha256": code_fingerprint(root)[0],
        "source": source, "m2_selection_sha256": sha256_file(selection_path), "frozen_ewma_decay": m2["selected_decay"],
        "frozen_at_actual_utc": pd.Timestamp.now(tz="UTC").isoformat(),
        "training_rows": len(rows), "first_training_target": str(rows["target_date"].min().date()),
        "last_training_target": str(rows["target_date"].max().date()), "rank": fitted.rank,
        "raw_condition": fitted.raw_condition, "standardized_condition": fitted.standardized_condition,
        "initial_coefficients": dict(zip(["intercept", *COMPONENTS], fitted.coefficients.tolist())),
        "policy": "Fixed intercept + 1/7/30-calendar-day level OLS; no model/hyperparameter selection on validation."}
    write_json(output / "specification.json", record)
    (output / "specification.sha256").write_text(sha256_file(output / "specification.json") + "\n", encoding="utf-8")
    (output / "report.md").write_text("# M3 training-only specification freeze\n\n" + record["policy"] +
        "\n\nSource: verified M1 development snapshot; M2 decay is reused, not retuned.\n\n" +
        markdown_table(pd.DataFrame([record]).drop(columns=["source", "config", "initial_coefficients"])) +
        "\n\nNo log target or retransformation. Predictor centering/scaling is fitted on historical training rows only; the response remains variance in levels.\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


def score_three(daily, forecasts):
    base = forecasts["persistence"]
    paired = pair_forecasts(daily, base, forecasts["ewma"])
    har = forecasts["har"]
    if not base["target_date"].equals(har["target_date"]) or not base["common_origin_eligible"].equals(har["common_origin_eligible"]):
        raise ValueError("HAR and baselines do not share the declared comparison calendar.")
    common = paired["common_origin_eligible"]
    if not har.loc[common, "status"].eq("predicted").all():
        raise ValueError("HAR fit/prediction failed on an otherwise common origin; do not drop the date.")
    if not har.loc[har["origin_eligible"], "max_source_bar_end"].le(har.loc[har["origin_eligible"], "logical_cutoff"]).all():
        raise ValueError("HAR predictors exceed the forecast information cutoff.")
    paired["har_forecast"] = har["variance_forecast"]
    paired["har_raw_forecast"] = har["raw_variance_forecast"]
    paired["har_fit_id"] = har["fit_id"]
    paired["har_qlike"], paired["har_mae_pp"], paired["har_normalized_qlike"] = np.nan, np.nan, np.nan
    scored = paired["scored"]
    qlike, mae = score_arrays(paired.loc[scored, "rv"], paired.loc[scored, "har_forecast"])
    paired.loc[scored, "har_qlike"], paired.loc[scored, "har_mae_pp"] = qlike, mae
    positive = scored & paired["rv"].gt(0)
    paired.loc[positive, "har_normalized_qlike"] = normalized_qlike(paired.loc[positive, "rv"], paired.loc[positive, "har_forecast"])
    return paired


def summaries(paired, forecasts):
    rows = []
    scored = paired.loc[paired["scored"]]
    groups = [("overall", scored), *[(str(year), group) for year, group in scored.groupby(scored["target_date"].dt.year)]]
    for period, group in groups:
        for model in ("persistence", "ewma", "har"):
            rows.append({"period": period, "model": model, "n": len(group),
                "mean_qlike": float(group[f"{model}_qlike"].mean()),
                "mean_normalized_qlike": float(group[f"{model}_normalized_qlike"].mean()),
                "mae_volatility_pp": float(group[f"{model}_mae_pp"].mean()),
                "forecast_floor_count": int(forecasts[model].set_index("target_date").loc[group["target_date"], "raw_variance_forecast"].lt(1e-12).sum())})
    differences = []
    for period, group in groups:
        for baseline in ("persistence", "ewma"):
            differences.append({"period": period, "comparison": f"har_minus_{baseline}", "n": len(group),
                "delta_qlike": float((group["har_qlike"] - group[f"{baseline}_qlike"]).mean()),
                "delta_mae_pp": float((group["har_mae_pp"] - group[f"{baseline}_mae_pp"]).mean())})
    return pd.DataFrame(rows), pd.DataFrame(differences)


def eligibility_audit(paired, forecasts):
    rows, ledgers = [], []
    for model, frame in forecasts.items():
        available = frame["status"].eq("predicted")
        own_scored = available & paired["valid_target"]
        if model == "persistence":
            own_requirement = "one preceding complete day"
        else:
            own_requirement = "30 preceding complete calendar days" + (" and a valid monthly fit" if model == "har" else " after EWMA state initialization/reset")
        rows.append({"model": model, "calendar_targets": len(frame), "operational_forecasts": int(available.sum()),
            "own_scored_dates": int(own_scored.sum()), "common_scored_dates": int(paired["scored"].sum()),
            "own_requirement": own_requirement})
        ledger = pd.DataFrame({"target_date": paired["target_date"], "model": model,
            "operational_eligible": available, "valid_target": paired["valid_target"], "own_scored": own_scored,
            "common_origin_eligible": frame["common_origin_eligible"], "common_scored": paired["scored"],
            "model_status": frame["status"], "common_exclusion": paired["exclusion"]})
        ledgers.append(ledger)
    return pd.DataFrame(rows), pd.concat(ledgers, ignore_index=True)


def plots(paired, fits, output, root):
    os.environ["MPLCONFIGDIR"] = str(root / ".cache/matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    figure, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True, layout="constrained")
    scored = paired["scored"]
    axes[0].plot(paired["target_date"], (100 * np.sqrt(paired["rv"])).where(scored), label="Observed", linewidth=0.9)
    for model in ["persistence", "ewma", "har"]:
        axes[0].plot(paired["target_date"], (100 * np.sqrt(paired[f"{model}_forecast"])).where(scored), label=model.upper() if model != "persistence" else "Persistence", linewidth=0.8)
    axes[0].set_ylabel("Daily volatility (%)")
    axes[0].legend(ncol=4)
    for baseline in ["persistence", "ewma"]:
        axes[1].plot(paired["target_date"], paired["har_qlike"] - paired[f"{baseline}_qlike"], label=f"HAR minus {baseline}", linewidth=0.8)
    axes[1].axhline(0, color="black", linewidth=0.7)
    axes[1].set(ylabel="Paired QLIKE difference", xlabel="Target UTC date; excluded dates remain gaps")
    axes[1].legend()
    axes[1].set_xlim(paired["target_date"].min(), paired["target_date"].max())
    figure.suptitle("M3: 2023-2024 development evidence, not final-test proof")
    figure.savefig(output / "har_forecasts_and_losses.png", dpi=150)
    plt.close(figure)
    figure, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    for name in ["rv_1d", "rv_7d", "rv_30d"]:
        axes[0].plot(fits["origin"], fits[f"coefficient_{name}"], marker="o", label=name)
    axes[0].set(xlabel="Monthly refit origin UTC", ylabel="Raw-scale slope coefficient", title="HAR coefficients")
    axes[0].legend()
    axes[1].plot(fits["origin"], fits["raw_condition"], label="Raw design")
    axes[1].plot(fits["origin"], fits["standardized_condition"], label="Training-scaled design")
    axes[1].set(yscale="log", xlabel="Monthly refit origin UTC", ylabel="2-norm condition number", title="Numerical conditioning")
    axes[1].legend()
    for axis in axes:
        locator = mdates.AutoDateLocator(minticks=3, maxticks=5)
        axis.xaxis.set_major_locator(locator)
        axis.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
        axis.set_xlim(fits["origin"].min(), fits["origin"].max())
    figure.savefig(output / "har_fit_diagnostics.png", dpi=150)
    plt.close(figure)
    largest = paired.loc[scored].nlargest(5, "har_qlike").sort_values("target_date")
    figure, axis = plt.subplots(figsize=(11, 4.5), layout="constrained")
    positions = np.arange(len(largest))
    axis.bar(positions - 0.3, 100 * np.sqrt(largest["rv"]), width=0.2, label="Observed")
    for number, model in enumerate(["persistence", "ewma", "har"]):
        axis.bar(positions - 0.1 + number * 0.2, 100 * np.sqrt(largest[f"{model}_forecast"]), width=0.2, label=model)
    axis.set_xticks(positions, largest["target_date"].dt.strftime("%Y-%m-%d"))
    axis.set(ylabel="Daily volatility (%)", title="Largest five HAR QLIKE losses; no error dates removed")
    axis.legend(ncol=4)
    figure.savefig(output / "har_largest_errors.png", dpi=150)
    plt.close(figure)


def evaluate(root, config, config_path, output, source_run, selection_path, specification_path, m2_validation_path):
    processed, source, _ = verified_source(root, source_run)
    m2 = verified_m2_selection(root, selection_path, source)
    if sha256_file(specification_path) != specification_path.with_suffix(".sha256").read_text(encoding="utf-8").strip():
        raise ValueError("HAR specification integrity check failed.")
    specification = json.loads(specification_path.read_text(encoding="utf-8"))
    if specification["source"] != source or specification["m2_selection_sha256"] != sha256_file(selection_path):
        raise ValueError("Inputs or M2 freeze changed after the HAR freeze.")
    if specification["config_sha256"] != sha256_file(config_path) or specification["code_sha256"] != code_fingerprint(root)[0]:
        raise ValueError("HAR code/config changed after freezing; repeat its training-only freeze.")
    daily = pd.read_parquet(processed / "daily.parquet", filters=[("date", "<=", pd.Timestamp("2024-12-31", tz="UTC"))])
    executed = pd.Timestamp.now(tz="UTC")
    har, fits, fit_rows = walk_forward_har(daily, config["validation_start"], config["validation_end"],
        config["training_start"], config["minimum_training_rows"], config["maximum_standardized_condition"], config["forecast_floor"], executed)
    save_frame(fits, output / "monthly_fits")
    save_frame(fit_rows, output / "fit_training_rows")
    if not fits["status"].eq("fitted").all() or len(fits) != 24:
        clean_fits = fits.astype(object).where(pd.notna(fits), None)
        write_json(output / "failure.json", {"status": "fit_failed", "fits": clean_fits.to_dict(orient="records")})
        raise ValueError("HAR fitting failed; diagnostics saved, no comparison sample was selectively reduced.")
    forecasts = {
        "persistence": persistence(daily, config["validation_start"], config["validation_end"], config["forecast_floor"], executed),
        "ewma": ewma(daily, config["validation_start"], config["validation_end"], m2["selected_decay"], config["forecast_floor"], executed),
        "har": har,
    }
    for model, frame in forecasts.items():
        save_table(frame, output / f"{model}_predictions.parquet", PREDICTION_FIELDS)
    save_frame(har_features(daily), output / "har_features")
    paired = score_three(daily, forecasts)
    summary, differences = summaries(paired, forecasts)
    eligibility, eligibility_dates = eligibility_audit(paired, forecasts)
    previous = json.loads(m2_validation_path.read_text(encoding="utf-8"))
    if previous["source"] != source or previous["selected_decay"] != m2["selected_decay"]:
        raise ValueError("The M2 comparison must use this same snapshot and frozen decay.")
    excluded_dates = paired.loc[~paired["scored"], "target_date"].dt.strftime("%Y-%m-%d").tolist()
    if previous["excluded_dates"] != excluded_dates:
        raise ValueError("The common comparison dates differ from M2; do not silently change the sample.")
    previous_overall = previous["metrics"][0]
    for model in ["persistence", "ewma"]:
        row = summary.loc[summary["period"].eq("overall") & summary["model"].eq(model)].iloc[0]
        if row["n"] != previous_overall["n"] or not np.isclose(row["mean_qlike"], previous_overall[f"{model}_qlike"], atol=1e-12, rtol=0):
            raise ValueError("Frozen M2 baseline scores/sample do not reproduce.")
        if not np.isclose(row["mae_volatility_pp"], previous_overall[f"{model}_mae_pp"], atol=1e-12, rtol=0):
            raise ValueError("Frozen M2 baseline volatility MAE does not reproduce.")
    save_frame(summary, output / "common_metrics")
    save_frame(differences, output / "paired_differences")
    save_frame(paired, output / "paired_daily_losses")
    save_frame(eligibility, output / "eligibility_summary")
    save_frame(eligibility_dates, output / "eligibility_dates")
    save_frame(paired.loc[~paired["scored"], ["target_date", "exclusion"]], output / "common_excluded_dates")
    largest = paired.loc[paired["scored"]].copy()
    largest["observed_volatility_percent"] = 100 * np.sqrt(largest["rv"])
    for model in ["persistence", "ewma", "har"]:
        largest[f"{model}_volatility_percent"] = 100 * np.sqrt(largest[f"{model}_forecast"])
    for column in ["har_qlike", "har_mae_pp"]:
        save_frame(largest.nlargest(10, column), output / f"largest_{column}_errors")
    intervals, block_audit = [], []
    for baseline in ["persistence", "ewma"]:
        temporary = paired.copy()
        temporary["delta_qlike"] = temporary["har_qlike"] - temporary[f"{baseline}_qlike"]
        temporary["delta_mae_pp"] = temporary["har_mae_pp"] - temporary[f"{baseline}_mae_pp"]
        for length in config["bootstrap_block_days"]:
            interval, draws, blocks, covered = paired_block_bootstrap(temporary, length, config["bootstrap_replicates"], config["bootstrap_seed"])
            interval["comparison"] = f"har_minus_{baseline}"
            intervals.append(interval)
            save_frame(draws, output / f"bootstrap_har_minus_{baseline}_{length}d_draws")
            if baseline == "persistence":
                valid_dates = pd.DatetimeIndex(paired.loc[paired["scored"], "target_date"])
                _, positions = calendar_blocks(valid_dates, length)
                no_bridges = all((np.diff(valid_dates[row].asi8) == pd.Timedelta(days=1).value).all() for row in positions)
                if not no_bridges:
                    raise ValueError("Bootstrap block bridges a missing calendar date.")
                block_audit.append({"block_days": length, "candidate_blocks": len(blocks), "covered_dates": len(covered), "no_gap_bridges": no_bridges})
                save_frame(blocks, output / f"bootstrap_{length}d_block_starts")
                save_frame(covered, output / f"bootstrap_{length}d_covered_dates")
    intervals = pd.concat(intervals, ignore_index=True)
    save_frame(intervals, output / "paired_block_intervals")
    floor_rows = []
    for floor in [1e-14, 1e-12, 1e-10]:
        mask = paired["scored"]
        qlike, mae = score_arrays(paired.loc[mask, "rv"], np.maximum(paired.loc[mask, "har_raw_forecast"], floor))
        floor_rows.append({"floor": floor, "har_qlike": float(qlike.mean()), "har_mae_pp": float(mae.mean()),
                           "clipped_n": int(paired.loc[mask, "har_raw_forecast"].lt(floor).sum())})
    save_frame(pd.DataFrame(floor_rows), output / "har_floor_sensitivity")
    nominal_rules = {}
    for baseline in ["persistence", "ewma"]:
        point = differences.loc[differences["period"].eq("overall") & differences["comparison"].eq(f"har_minus_{baseline}"), "delta_qlike"].iloc[0]
        primary = intervals.loc[intervals["comparison"].eq(f"har_minus_{baseline}") & intervals["loss_difference"].eq("delta_qlike") & intervals["block_days"].eq(7)].iloc[0]
        nominal_rules[baseline] = bool(point < -config["practical_qlike_reduction"] and
            primary["covered_mean"] < -config["practical_qlike_reduction"] and primary["ci_high"] < 0)
    result = {"interpretation": "Three-model development comparison; multiple comparisons add selection uncertainty, not final-test proof.",
        "source": source, "specification_sha256": sha256_file(specification_path), "config_sha256": sha256_file(config_path),
        "m2_validation_sha256": sha256_file(m2_validation_path),
        "nominal_qlike_rule_har_vs_baseline": nominal_rules,
        "development_qlike_incumbent": "har" if nominal_rules["persistence"] else "persistence",
        "selection_caution": "Pointwise unadjusted development intervals; multiple model comparisons and higher HAR overall MAE prevent a claim of general or final superiority.",
        "code_sha256": code_fingerprint(root)[0], "frozen_m2_decay": m2["selected_decay"],
        "metrics": summary.to_dict(orient="records"), "differences": differences.to_dict(orient="records"),
        "bootstrap": intervals.to_dict(orient="records"), "eligibility": eligibility.to_dict(orient="records"),
        "block_audit": block_audit, "m2_baselines_reproduced": True, "eligibility_correction_required": False,
        "fit_count": len(fits), "failed_fits": int(fits["status"].ne("fitted").sum()),
        "rank_min": int(fits["rank"].min()), "rank_max": int(fits["rank"].max()),
        "condition_min": float(fits["standardized_condition"].min()), "condition_max": float(fits["standardized_condition"].max()),
        "training_rows_first_fit": int(fits["training_rows"].iloc[0]), "training_rows_last_fit": int(fits["training_rows"].iloc[-1]),
        "floor_sensitivity": floor_rows, "common_excluded_dates": paired.loc[~paired["scored"], "target_date"].dt.strftime("%Y-%m-%d").tolist()}
    write_json(output / "report.json", result)
    plots(paired, fits, output, root)
    lines = ["# M3 HAR development comparison", "", result["interpretation"], "",
        "## Identical-date scores", "", markdown_table(summary), "", "## Paired differences (HAR minus baseline)", "", markdown_table(differences),
        "", "## Paired block intervals", "", markdown_table(intervals), "", "## Operational versus common eligibility", "", markdown_table(eligibility),
        "", "Persistence requires only the preceding day operationally. Thirty days are required by HAR/EWMA and imposed on the common comparison, not on persistence itself.",
        "", "## Numerical diagnostics", "", f"Monthly fits: {len(fits)}, failures: {result['failed_fits']}, minimum rank: {result['rank_min']}.",
        "No log target or retransformation; train-only predictor centering/scaling preserves level-OLS predictions. Full fit and training-row ledgers are saved.",
        "", "![Forecasts and losses](har_forecasts_and_losses.png)", "", "![Fit diagnostics](har_fit_diagnostics.png)",
        "", "![Largest errors](har_largest_errors.png)", "", "Do not interpret pointwise intervals from multiple model comparisons as final proof of superiority. 2025 is untouched.", ""]
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(result, indent=2, default=str))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=["freeze", "validation"])
    parser.add_argument("--source-run", default="m1-development")
    parser.add_argument("--m2-selection", type=Path, default=Path("reports/m2-training-final/selection.json"))
    parser.add_argument("--m2-validation", type=Path, default=Path("reports/m2-validation-final/report.json"))
    parser.add_argument("--specification", type=Path)
    parser.add_argument("--config", type=Path, default=Path("configs/m3.toml"))
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args(argv)
    try:
        root = Path.cwd()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", args.run_id):
            raise ValueError("Invalid run ID.")
        output = root / "reports" / args.run_id
        if output.exists():
            raise FileExistsError("Choose a fresh run ID; existing artifacts are preserved.")
        config_path = args.config.resolve()
        config = load_config(config_path)
        if args.stage == "validation" and args.specification is None:
            raise ValueError("Validation requires a frozen --specification file.")
        output.mkdir(parents=True)
        if args.stage == "freeze":
            freeze(root, config, config_path, output, args.source_run, args.m2_selection.resolve())
        else:
            evaluate(root, config, config_path, output, args.source_run, args.m2_selection.resolve(), args.specification.resolve(), args.m2_validation.resolve())
        return 0
    except Exception as error:
        print(f"M3 failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
