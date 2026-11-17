"""Offline M4: train-only twelve-setting selection and frozen four-model validation."""

import argparse
from itertools import combinations
import json
import os
from pathlib import Path
import re
import sys
from time import perf_counter
import tomllib

import numpy as np
import pandas as pd
import sklearn

from .acquisition import sha256_file, write_json
from .baselines import ewma, persistence
from .comparison import calendar_blocks, paired_block_bootstrap
from .evaluation import normalized_qlike, score_arrays
from .har import walk_forward_har
from .m2 import markdown_table, save_frame, verified_source
from .m3 import eligibility_audit, score_three, verified_m2_selection
from .pipeline import code_fingerprint
from .schemas import PREDICTION_FIELDS, save_table
from .tree import FEATURES, FIXED, candidate_grid, tree_features, walk_forward_tree

MODELS = ["persistence", "ewma", "har", "tree"]
PAIRS = [(right, left) for left, right in combinations(MODELS, 2)]


def load_config(path):
    with path.open("rb") as handle:
        config = tomllib.load(handle)
    expected = dict(schema_version=1, estimator="HistGradientBoostingRegressor",
        target_scale="variance_divided_by_training_mean", features=FEATURES,
        training_start="2020-01-01", selection_start="2021-01-01", selection_end="2022-12-31",
        validation_start="2023-01-01", validation_end="2024-12-31", refit_frequency="monthly_expanding",
        max_leaf_nodes=[3, 7, 15], l2_regularization=[0, 1], max_iter=[100, 200], learning_rate=0.05,
        min_samples_leaf=30, random_state=42, early_stopping=False, max_bins=255, threads=1,
        minimum_training_rows=60, forecast_floor=1e-12, tie_tolerance=1e-10, practical_qlike_reduction=0.01,
        bootstrap_seed=42, bootstrap_replicates=2000, bootstrap_block_days=[7, 14, 30])
    if config != expected:
        raise ValueError("M4 requires the fixed features, twelve-setting budget, train-only selection and sealed 2025.")
    return config


def checked_json(path):
    if sha256_file(path) != path.with_suffix(".sha256").read_text(encoding="utf-8").strip():
        raise ValueError(f"Artifact checksum failed: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def freeze_json(path, record):
    write_json(path, record)
    path.with_suffix(".sha256").write_text(sha256_file(path) + "\n", encoding="utf-8")


def choose_candidate(table, tolerance=1e-10):
    if len(table) != 12 or table["candidate_id"].nunique() != 12 or table["n"].nunique() != 1:
        raise ValueError("Selection needs all twelve candidates on identical dates.")
    if not np.isfinite(table["mean_qlike"]).all():
        raise ValueError("Every candidate must have finite losses; no selective candidate removal.")
    ties = table.loc[table["mean_qlike"].le(table["mean_qlike"].min() + tolerance)]
    return ties.sort_values(["max_leaf_nodes", "max_iter", "l2_regularization"], ascending=[True, True, False]).iloc[0]


def add_tree_scores(daily, forecasts):
    paired = score_three(daily, forecasts)
    tree = forecasts["tree"]
    if not tree["target_date"].equals(paired["target_date"]) or not tree["common_origin_eligible"].equals(paired["common_origin_eligible"]):
        raise ValueError("Tree and established models must share the same origin calendar.")
    common = paired["common_origin_eligible"]
    if not tree.loc[common, "status"].eq("predicted").all():
        raise ValueError("Tree failure on a common origin cannot be removed from scoring.")
    if not tree.loc[common, "max_source_bar_end"].le(tree.loc[common, "logical_cutoff"]).all():
        raise ValueError("Future tree predictor detected.")
    paired["tree_forecast"], paired["tree_raw_forecast"] = tree["variance_forecast"], tree["raw_variance_forecast"]
    mask = paired["scored"]
    paired["tree_qlike"], paired["tree_mae_pp"], paired["tree_normalized_qlike"] = np.nan, np.nan, np.nan
    qlike, mae = score_arrays(paired.loc[mask, "rv"], paired.loc[mask, "tree_forecast"])
    paired.loc[mask, "tree_qlike"], paired.loc[mask, "tree_mae_pp"] = qlike, mae
    positive = mask & paired["rv"].gt(0)
    paired.loc[positive, "tree_normalized_qlike"] = normalized_qlike(paired.loc[positive, "rv"], paired.loc[positive, "tree_forecast"])
    for model in MODELS:
        np.testing.assert_allclose(paired.loc[positive, "tree_qlike"] - paired.loc[positive, f"{model}_qlike"],
            paired.loc[positive, "tree_normalized_qlike"] - paired.loc[positive, f"{model}_normalized_qlike"], atol=1e-12, rtol=1e-12)
    return paired


def metric_tables(paired):
    valid = paired.loc[paired["scored"]]
    groups = [("overall", valid), *[(str(year), group) for year, group in valid.groupby(valid["target_date"].dt.year)]]
    metrics, differences = [], []
    for period, group in groups:
        for model in MODELS:
            metrics.append(dict(period=period, model=model, n=len(group),
                mean_qlike=float(group[f"{model}_qlike"].mean()), mae_volatility_pp=float(group[f"{model}_mae_pp"].mean()),
                mean_normalized_qlike=float(group[f"{model}_normalized_qlike"].mean())))
        for candidate, baseline in PAIRS:
            differences.append(dict(period=period, comparison=f"{candidate}_minus_{baseline}", n=len(group),
                delta_qlike=float((group[f"{candidate}_qlike"] - group[f"{baseline}_qlike"]).mean()),
                delta_mae_pp=float((group[f"{candidate}_mae_pp"] - group[f"{baseline}_mae_pp"]).mean())))
    return pd.DataFrame(metrics), pd.DataFrame(differences)


def select_development_candidate(differences, intervals):
    incumbent, decisions = "persistence", []
    for candidate in MODELS[1:]:
        comparison = f"{candidate}_minus_{incumbent}"
        row = differences.loc[differences["period"].eq("overall") & differences["comparison"].eq(comparison)].iloc[0]
        primary = intervals.loc[intervals["comparison"].eq(comparison) & intervals["block_days"].eq(7)
            & intervals["loss_difference"].eq("delta_qlike")]
        passed = False
        if len(primary):
            interval = primary.iloc[0]
            passed = bool(row["delta_qlike"] < -0.01 and interval["covered_mean"] < -0.01 and interval["ci_high"] < 0)
        decisions.append(dict(candidate=candidate, incumbent_before=incumbent, comparison=comparison, replace=passed))
        if passed:
            incumbent = candidate
    return incumbent, decisions


def diagnostics(paired, output):
    """Descriptive validation-only influence checks; no observation is excluded from headline scores."""
    valid = paired.loc[paired["scored"]].copy()
    valid["observed_volatility_percent"] = 100 * np.sqrt(valid["rv"])
    distribution = []
    groups = [("overall", valid), *[(str(year), group) for year, group in valid.groupby(valid["target_date"].dt.year)]]
    for model in MODELS:
        valid[f"{model}_signed_error_pp"] = 100 * np.sqrt(valid[f"{model}_forecast"]) - valid["observed_volatility_percent"]
    for period, group in groups:
        for model in MODELS:
            error = 100 * np.sqrt(group[f"{model}_forecast"]) - group["observed_volatility_percent"]
            variance_error = group[f"{model}_forecast"] - group["rv"]
            distribution.append(dict(period=period, model=model, n=len(group), bias_volatility_pp=float(error.mean()),
                median_signed_error_pp=float(error.median()), bias_variance=float(variance_error.mean()),
                overprediction_fraction=float(error.gt(0).mean()), mae_pp=float(error.abs().mean()),
                signed_error_p05=float(error.quantile(.05)), signed_error_p95=float(error.quantile(.95)),
                absolute_error_p50=float(error.abs().median()), absolute_error_p90=float(error.abs().quantile(.9)),
                absolute_error_p99=float(error.abs().quantile(.99))))
    save_frame(pd.DataFrame(distribution), output / "error_distribution")
    influence, sensitivity = [], []
    for baseline in ["persistence", "ewma"]:
        delta = valid["har_qlike"] - valid[f"{baseline}_qlike"]
        delta_mae = valid["har_mae_pp"] - valid[f"{baseline}_mae_pp"]
        ledger = valid[["target_date", "rv", "observed_volatility_percent", "har_forecast", f"{baseline}_forecast"]].copy()
        ledger["comparison"] = f"har_minus_{baseline}"
        ledger["delta_qlike"], ledger["delta_mae_pp"] = delta, delta_mae
        ledger["contribution_to_mean_qlike"] = delta / len(valid)
        ledger["contribution_to_mean_mae_pp"] = delta_mae / len(valid)
        ledger["absolute_qlike_influence_rank"] = delta.abs().rank(method="first", ascending=False).astype(int)
        ledger["absolute_mae_influence_rank"] = delta_mae.abs().rank(method="first", ascending=False).astype(int)
        ledger["leave_one_out_qlike_mean"] = (delta.sum() - delta) / (len(valid) - 1)
        influence.append(ledger)
        for ranking, values in [("absolute_paired_qlike", delta.abs()), ("absolute_paired_mae", delta_mae.abs())]:
            for count in [1, 5, 10]:
                influential = values.nlargest(count).index
                retained = ~valid.index.isin(influential)
                sensitivity.append(dict(comparison=f"har_minus_{baseline}", ranking=ranking, hypothetical_omitted=count,
                    n=len(valid) - count, delta_qlike=float(delta.loc[retained].mean()), delta_mae_pp=float(delta_mae.loc[retained].mean()),
                    dates=";".join(valid.loc[influential, "target_date"].dt.strftime("%Y-%m-%d")),
                    purpose="Descriptive influence only; all dates retained in headline metrics, bootstrap and selection."))
    save_frame(pd.concat(influence, ignore_index=True), output / "har_date_contributions")
    save_frame(pd.DataFrame(sensitivity), output / "har_influence_sensitivity")
    save_frame(valid, output / "scored_error_ledger")
    return pd.DataFrame(distribution), pd.DataFrame(sensitivity)


def plots(paired, output, root):
    os.environ["MPLCONFIGDIR"] = str(root / ".cache/matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    colors = dict(persistence="tab:orange", ewma="tab:green", har="tab:red", tree="tab:purple")
    figure, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True, layout="constrained")
    mask = paired["scored"]
    axes[0].plot(paired["target_date"], (100 * np.sqrt(paired["rv"])).where(mask), label="Observed", linewidth=.9)
    for model in MODELS:
        axes[0].plot(paired["target_date"], (100 * np.sqrt(paired[f"{model}_forecast"])).where(mask), label=model, color=colors[model], linewidth=.7)
    axes[0].set_ylabel("Daily volatility (%)")
    axes[0].legend(ncol=5)
    for model in MODELS[1:]:
        axes[1].plot(paired["target_date"], (paired[f"{model}_qlike"] - paired["persistence_qlike"]).cumsum(), label=f"{model} minus persistence", color=colors[model])
    axes[1].set(ylabel="Cumulative paired QLIKE difference", xlabel="Target UTC date; missing dates remain gaps",
                xlim=(paired["target_date"].min(), paired["target_date"].max()))
    axes[1].legend()
    figure.suptitle("M4: four-model development validation; 2025 remains sealed")
    figure.savefig(output / "four_model_forecasts.png", dpi=150)
    plt.close(figure)
    valid = paired.loc[mask]
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.5), layout="constrained")
    for model in MODELS:
        errors = 100 * (np.sqrt(valid[f"{model}_forecast"]) - np.sqrt(valid["rv"]))
        ordered = np.sort(errors)
        axes[0].plot(ordered, np.arange(1, len(ordered) + 1) / len(ordered), label=model, color=colors[model])
    axes[0].axvline(0, color="black", linewidth=.7)
    axes[0].set(xlabel="Forecast minus observed daily volatility (pp)", ylabel="Empirical cumulative fraction", title="Signed error distributions")
    axes[0].legend()
    annotated = set()
    for baseline in ["persistence", "ewma"]:
        delta = paired["har_qlike"] - paired[f"{baseline}_qlike"]
        axes[1].plot(paired["target_date"], delta.cumsum(), label=f"HAR minus {baseline}")
        top = delta.abs().nlargest(2).index
        for index in top:
            if index not in annotated:
                axes[1].annotate(paired.loc[index, "target_date"].strftime("%Y-%m-%d"),
                    (paired.loc[index, "target_date"], delta.cumsum().loc[index]), fontsize=8,
                    xytext=(-15, 25), textcoords="offset points", ha="right",
                    arrowprops=dict(arrowstyle="-", linewidth=.6))
                annotated.add(index)
    axes[1].set(ylabel="Cumulative paired QLIKE difference", xlabel="UTC target date; missing dates remain gaps",
        title="Influential dates; no score exclusions", xlim=(paired["target_date"].min(), paired["target_date"].max()))
    locator = mdates.AutoDateLocator(minticks=3, maxticks=5)
    axes[1].xaxis.set_major_locator(locator)
    axes[1].xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    axes[1].legend()
    figure.savefig(output / "metric_disagreement.png", dpi=150)
    plt.close(figure)


def train(root, config, config_path, output, args):
    processed, source, _ = verified_source(root, args.source_run)
    m2 = verified_m2_selection(root, args.m2_selection.resolve(), source)
    m3_spec = checked_json(args.m3_specification.resolve())
    if m3_spec["source"] != source or m3_spec["config_sha256"] != sha256_file(root / "configs/m3.toml"):
        raise ValueError("M3 frozen training specification must match the same source/configuration.")
    daily = pd.read_parquet(processed / "daily.parquet", filters=[("date", "<=", pd.Timestamp("2022-12-31", tz="UTC"))])
    features = tree_features(daily)
    save_frame(features, output / "training_features")
    targets = daily.set_index("date")
    candidate_scores, folds = [], []
    reference_dates = None
    before = perf_counter()
    for number, parameters in enumerate(candidate_grid(), 1):
        candidate_id = f"candidate-{number:02d}"
        directory = output / candidate_id
        directory.mkdir()
        forecast, fits, audits = walk_forward_tree(daily, "2021-01-01", "2022-12-31", parameters)
        save_frame(fits, directory / "monthly_fits")
        if len(fits) != 24 or not fits["status"].eq("fitted").all():
            write_json(output / "failure.json", dict(candidate_id=candidate_id, message="Candidate fit failed; selection aborted, not dropped."))
            raise ValueError("Candidate fit failed; diagnostics preserved and budget not expanded.")
        save_table(forecast, directory / "predictions.parquet", PREDICTION_FIELDS)
        save_frame(audits, directory / "fit_training_rows")
        scored = forecast["origin_eligible"] & forecast["target_date"].map(targets["valid_day"])
        dates = pd.DatetimeIndex(forecast.loc[scored, "target_date"])
        if reference_dates is not None and not dates.equals(reference_dates):
            raise ValueError("Training candidates differ in scored dates.")
        reference_dates = dates
        losses = forecast[["target_date", "fit_id", "origin_eligible"]].copy()
        losses["valid_target"] = forecast["target_date"].map(targets["valid_day"])
        losses["scored"] = scored
        losses["qlike"], losses["mae_pp"] = np.nan, np.nan
        qlike, mae = score_arrays(targets.loc[dates, "rv"], forecast.loc[scored, "variance_forecast"])
        losses.loc[scored, "qlike"], losses.loc[scored, "mae_pp"] = qlike, mae
        save_frame(losses, directory / "daily_losses")
        candidate_scores.append(dict(candidate_id=candidate_id, **parameters, n=len(dates), mean_qlike=float(qlike.mean()),
            mae_volatility_pp=float(mae.mean()), fit_seconds=float(fits["fit_seconds"].sum()),
            failed_fits=0, forecast_floor_count=int(fits["forecast_floor_count"].sum())))
        for fit in fits.to_dict(orient="records"):
            group = losses.loc[losses["fit_id"].eq(fit["fit_id"]) & scored]
            folds.append(dict(candidate_id=candidate_id, **parameters, fold_start=fit["origin"],
                fold_end=fit["origin"] + pd.offsets.MonthEnd(0), training_first_target=fit["training_first_target"],
                training_last_target=fit["training_last_target"], last_label_end=fit["last_label_end"],
                training_rows=fit["training_rows"], target_scale=fit["target_scale"], n=len(group),
                mean_qlike=float(group["qlike"].mean()) if len(group) else None,
                mae_volatility_pp=float(group["mae_pp"].mean()) if len(group) else None,
                fit_seconds=fit["fit_seconds"], seed=42))
        print(f"Completed {candidate_id}: {len(dates)} scored dates.", flush=True)
    scores = pd.DataFrame(candidate_scores)
    save_frame(scores, output / "candidate_scores")
    save_frame(pd.DataFrame(folds), output / "fold_scores")
    chosen = choose_candidate(scores)
    parameters = {name: int(chosen[name]) for name in ["max_leaf_nodes", "max_iter", "l2_regularization"]}
    code_sha, code_files = code_fingerprint(root)
    record = dict(config=config, config_sha256=sha256_file(config_path), code_sha256=code_sha, code_files=code_files,
        source=source, m2_selection_sha256=sha256_file(args.m2_selection.resolve()),
        m3_specification_sha256=sha256_file(args.m3_specification.resolve()),
        m3_validation_sha256=sha256_file(args.m3_validation.resolve()),
        selected_candidate=str(chosen["candidate_id"]), selected_parameters=parameters, fixed_parameters=FIXED,
        candidate_scores=scores.to_dict(orient="records"), frozen_ewma_decay=m2["selected_decay"],
        selection_target_start="2021-01-01", selection_target_end="2022-12-31", selection_n=len(reference_dates),
        frozen_at_actual_utc=pd.Timestamp.now(tz="UTC").isoformat(), sklearn_version=sklearn.__version__, threads=1,
        elapsed_seconds=perf_counter() - before,
        policy="Twelve fixed configurations, monthly expanding training-only 2021-2022 scoring; minimum day-weighted QLIKE, simplicity ties.")
    freeze_json(output / "selection.json", record)
    (output / "report.md").write_text("# M4 training-only tree selection\n\n" + record["policy"] + "\n\n" +
        markdown_table(scores) + f"\n\nSelected: {record['selected_candidate']}; {parameters}. No validation targets used.\n", encoding="utf-8")
    print(json.dumps({key:record[key] for key in ["selected_candidate", "selected_parameters", "selection_n", "elapsed_seconds"]}, indent=2))


def validate(root, config, config_path, output, args):
    selection = checked_json(args.selection.resolve())
    processed, source, _ = verified_source(root, args.source_run)
    checks = [selection["source"] == source, selection["config_sha256"] == sha256_file(config_path),
        selection["code_sha256"] == code_fingerprint(root)[0], selection["selection_target_end"] == "2022-12-31",
        selection["m2_selection_sha256"] == sha256_file(args.m2_selection.resolve()),
        selection["m3_specification_sha256"] == sha256_file(args.m3_specification.resolve()),
        selection["m3_validation_sha256"] == sha256_file(args.m3_validation.resolve())]
    if not all(checks):
        raise ValueError("Code/configuration, prior frozen models or inputs changed since train-only selection.")
    m2 = verified_m2_selection(root, args.m2_selection.resolve(), source)
    m3_spec = checked_json(args.m3_specification.resolve())
    previous = json.loads(args.m3_validation.read_text(encoding="utf-8"))
    if previous["source"] != source or previous["specification_sha256"] != sha256_file(args.m3_specification.resolve()):
        raise ValueError("The accepted M3 comparison must match its specification and input snapshot.")
    daily = pd.read_parquet(processed / "daily.parquet", filters=[("date", "<=", pd.Timestamp("2024-12-31", tz="UTC"))])
    executed = pd.Timestamp.now(tz="UTC")
    har, har_fits, har_audit = walk_forward_har(daily, "2023-01-01", "2024-12-31", executed_at=executed)
    tree, fits, audits = walk_forward_tree(daily, "2023-01-01", "2024-12-31", selection["selected_parameters"], executed)
    for name, frame in [("tree_monthly_fits", fits), ("tree_fit_training_rows", audits), ("har_monthly_fits", har_fits), ("har_fit_training_rows", har_audit)]:
        save_frame(frame, output / name)
    if len(fits) != 24 or len(har_fits) != 24 or not fits["status"].eq("fitted").all() or not har_fits["status"].eq("fitted").all():
        write_json(output / "failure.json", dict(message="Monthly fitting failed; no comparison dates were selectively dropped."))
        raise ValueError("Monthly fitting failure: see saved ledgers.")
    forecasts = dict(persistence=persistence(daily, "2023-01-01", "2024-12-31", executed_at=executed),
        ewma=ewma(daily, "2023-01-01", "2024-12-31", m2["selected_decay"], executed_at=executed), har=har, tree=tree)
    for model, frame in forecasts.items():
        save_table(frame, output / f"{model}_predictions.parquet", PREDICTION_FIELDS)
        if model != "tree":
            old = pd.read_parquet(args.m3_validation.parent / f"{model}_predictions.parquet")
            for field in ["raw_variance_forecast", "variance_forecast", "origin_eligible", "common_origin_eligible"]:
                pd.testing.assert_series_equal(frame[field], old[field], check_exact=True)
    paired = add_tree_scores(daily, forecasts)
    excluded = paired.loc[~paired["scored"], "target_date"].dt.strftime("%Y-%m-%d").tolist()
    if excluded != previous["common_excluded_dates"]:
        raise ValueError("The common sample changed from M3; investigate rather than silently rescore.")
    metrics, differences = metric_tables(paired)
    for old in previous["metrics"]:
        new = metrics.loc[metrics["period"].eq(old["period"]) & metrics["model"].eq(old["model"])].iloc[0]
        assert new["n"] == old["n"]
        np.testing.assert_allclose([new["mean_qlike"], new["mae_volatility_pp"]], [old["mean_qlike"], old["mae_volatility_pp"]], atol=1e-12, rtol=0)
    eligibility, eligibility_dates = eligibility_audit(paired, forecasts)
    eligibility.loc[eligibility["model"].eq("tree"), "own_requirement"] = "30 preceding complete days, all eight finite predictors, and a valid monthly fit"
    for name, frame in [("common_metrics", metrics), ("paired_differences", differences), ("paired_daily_losses", paired),
        ("eligibility_summary", eligibility), ("eligibility_dates", eligibility_dates), ("tree_features", tree_features(daily)),
        ("common_excluded_dates", paired.loc[~paired["scored"], ["target_date", "exclusion"]])]:
        save_frame(frame, output / name)
    intervals, block_audit = [], []
    for candidate, baseline in PAIRS:
        comparison = f"{candidate}_minus_{baseline}"
        temporary = paired.copy()
        temporary["delta_qlike"] = paired[f"{candidate}_qlike"] - paired[f"{baseline}_qlike"]
        temporary["delta_mae_pp"] = paired[f"{candidate}_mae_pp"] - paired[f"{baseline}_mae_pp"]
        for length in [7, 14, 30]:
            interval, draws, blocks, covered = paired_block_bootstrap(temporary, length, 2000, 42)
            interval["comparison"] = comparison
            intervals.append(interval)
            save_frame(draws, output / f"bootstrap_{comparison}_{length}d_draws")
            if comparison == "ewma_minus_persistence":
                dates = pd.DatetimeIndex(paired.loc[paired["scored"], "target_date"])
                _, positions = calendar_blocks(dates, length)
                no_gap = all((np.diff(dates[row].asi8) == pd.Timedelta(days=1).value).all() for row in positions)
                if not no_gap:
                    raise ValueError("A bootstrap block bridged a calendar gap.")
                block_audit.append(dict(block_days=length, candidate_blocks=len(blocks), covered_n=len(covered), no_gap_bridges=no_gap))
                save_frame(blocks, output / f"bootstrap_{length}d_block_starts")
                save_frame(covered, output / f"bootstrap_{length}d_covered_dates")
    intervals = pd.concat(intervals, ignore_index=True)
    save_frame(intervals, output / "paired_block_intervals")
    distribution, sensitivity = diagnostics(paired, output)
    floor_rows = []
    for floor in [1e-14, 1e-12, 1e-10]:
        mask = paired["scored"]
        raw = paired.loc[mask, "tree_raw_forecast"]
        q, m = score_arrays(paired.loc[mask, "rv"], np.maximum(raw, floor))
        floor_rows.append(dict(floor=floor, tree_qlike=float(q.mean()), tree_mae_pp=float(m.mean()), clipped_n=int(raw.lt(floor).sum())))
    save_frame(pd.DataFrame(floor_rows), output / "tree_floor_sensitivity")
    candidate, decisions = select_development_candidate(differences, intervals)
    protocol = dict(status="proposed_for_review_not_executed", test_start="2025-01-01", test_end="2025-12-31",
        primary_metric="mean(log(h) + RV/h)", secondary_metric="mean(abs(100*sqrt(h)-100*sqrt(RV))) in percentage points",
        proposed_candidate=candidate, primary_comparison=f"{candidate}_minus_persistence", selection_decisions=decisions,
        tree_selection_sha256=sha256_file(args.selection.resolve()), m2_selection_sha256=sha256_file(args.m2_selection.resolve()),
        m3_specification_sha256=sha256_file(args.m3_specification.resolve()), tree_parameters=selection["selected_parameters"],
        tree_fixed_parameters=FIXED, ewma_decay=m2["selected_decay"], har_configuration=m3_spec["config"],
        common_history_calendar_days=30, forecast_floor=1e-12, primary_block_days=7, sensitivity_block_days=[14, 30],
        bootstrap_replicates=2000, bootstrap_seed=42, modeling_seed=42, threads=1,
        refit="First UTC date of each month; expanding labels from 2020 fully completed by origin; no retuning.",
        quality="288 adjacent returns plus preceding close; invalid RV remains null; no fills; fixed 95% valid-day and 90% common-date annual gates.",
        multiplicity="One preselected candidate-versus-persistence primary QLIKE contrast; other pairwise, MAE and subgroup intervals exploratory, unadjusted.",
        no_final_test_access=True, code_sha256=code_fingerprint(root)[0], lock_sha256=sha256_file(root / "uv.lock"),
        created_at_actual_utc=pd.Timestamp.now(tz="UTC").isoformat())
    freeze_json(output / "proposed_final_protocol.json", protocol)
    result = dict(status="passed", interpretation="Development evidence only; intervals exploratory and unadjusted for model selection or multiplicity.",
        source=source, selection_sha256=sha256_file(args.selection.resolve()), code_sha256=code_fingerprint(root)[0],
        sklearn_version=sklearn.__version__, selected_parameters=selection["selected_parameters"], frozen_ewma_decay=m2["selected_decay"],
        metrics=metrics.to_dict(orient="records"), differences=differences.to_dict(orient="records"), bootstrap=intervals.to_dict(orient="records"),
        eligibility=eligibility.to_dict(orient="records"), block_audit=block_audit, common_excluded_dates=excluded,
        sample_change_from_m3=False, prior_predictions_reproduced_exactly=True, fit_count=len(fits), failed_fits=0,
        tree_fit_seconds=float(fits["fit_seconds"].sum()), tree_fit_seconds_min=float(fits["fit_seconds"].min()), tree_fit_seconds_max=float(fits["fit_seconds"].max()),
        tree_training_rows_first=int(fits["training_rows"].iloc[0]), tree_training_rows_last=int(fits["training_rows"].iloc[-1]),
        forecast_floor_count=int(fits["forecast_floor_count"].sum()), raw_prediction_min=float(fits["raw_prediction_min"].min()),
        floor_sensitivity=floor_rows, error_distribution=distribution.to_dict(orient="records"),
        influence_sensitivity=sensitivity.to_dict(orient="records"), proposed_final_candidate=candidate, candidate_decisions=decisions)
    write_json(output / "report.json", result)
    plots(paired, output, root)
    (output / "report.md").write_text("# M4 four-model development validation\n\n" + result["interpretation"] +
        "\n\n" + markdown_table(metrics) + "\n\n## Paired differences\n\n" + markdown_table(differences) +
        "\n\n## Paired bootstrap intervals\n\n" + markdown_table(intervals) +
        "\n\n## Signed-error distributions\n\n" + markdown_table(distribution) +
        f"\n\nProposed final candidate: {candidate}. 2025 remains untouched.\n", encoding="utf-8")
    print(json.dumps({key:result[key] for key in ["status", "metrics", "proposed_final_candidate", "tree_fit_seconds", "forecast_floor_count"]}, indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=["training", "validation"])
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-run", default="m1-development")
    parser.add_argument("--config", type=Path, default=Path("configs/m4.toml"))
    parser.add_argument("--m2-selection", type=Path, default=Path("reports/m2-training-final/selection.json"))
    parser.add_argument("--m3-specification", type=Path, default=Path("reports/m3-freeze-reviewed/specification.json"))
    parser.add_argument("--m3-validation", type=Path, default=Path("reports/m3-validation-reviewed/report.json"))
    parser.add_argument("--selection", type=Path)
    args = parser.parse_args(argv)
    try:
        root = Path.cwd()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", args.run_id):
            raise ValueError("Invalid run ID.")
        config_path = args.config.resolve()
        config = load_config(config_path)
        if args.stage == "validation" and args.selection is None:
            raise ValueError("Validation requires a frozen training --selection file.")
        output = root / "reports" / args.run_id
        if output.exists():
            raise FileExistsError("Use a fresh run ID; previous work is preserved.")
        output.mkdir(parents=True)
        if args.stage == "training":
            train(root, config, config_path, output, args)
        else:
            validate(root, config, config_path, output, args)
        return 0
    except Exception as error:
        print(f"M4 failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
