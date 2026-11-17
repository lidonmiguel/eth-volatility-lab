"""Freeze before first access, then execute the locked 2025 calendar-day evaluation."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from time import perf_counter
import tomllib

import numpy as np
import pandas as pd

from .acquisition import Archive, Downloader, read_archive, sha256_file, write_json
from .baselines import ewma, persistence
from .comparison import calendar_blocks, paired_block_bootstrap
from .evaluation import score_arrays
from .har import fit_har, training_rows, walk_forward_har
from .m2 import markdown_table, save_frame, verified_source
from .m3 import eligibility_audit, verified_m2_selection
from .m4 import MODELS, PAIRS, add_tree_scores, checked_json, freeze_json, metric_tables, select_development_candidate
from .pipeline import code_fingerprint
from .quality import check_bars, realized_variance
from .schemas import BAR_FIELDS, DAILY_FIELDS, PREDICTION_FIELDS, save_table
from .tree import FEATURES, FIXED, walk_forward_tree


@dataclass(frozen=True)
class FinalArchive(Archive):
    """An explicit final-year archive; development Archive remains sealed by default."""

    def __post_init__(self):
        if self.kind != "monthly" or not re.fullmatch(r"2025-(0[1-9]|1[0-2])", self.period):
            raise ValueError("M5 permits exactly the twelve monthly 2025 ETHUSDT archives.")

    @property
    def timestamp_unit(self):
        return "us"


def load_config(path):
    with path.open("rb") as handle:
        config = tomllib.load(handle)
    expected = dict(schema_version=1, primary_candidate="har", primary_comparator="persistence",
        primary_metric="qlike_logh_y_over_h", secondary_metric="volatility_mae_percentage_points",
        test_start="2025-01-01", test_end="2025-12-31", training_start="2020-01-01",
        refit_frequency="monthly_expanding", har_windows_calendar_days=[1, 7, 30], target_scale="variance_levels",
        fit_intercept=True, minimum_training_rows=60, maximum_standardized_condition=1e8, forecast_floor=1e-12,
        floor_sensitivity=[1e-14, 1e-10], minimum_valid_day_fraction=.95, minimum_common_fraction=.90,
        common_history_calendar_days=30, timestamp_unit_2025="us", timestamp_unit_development="ms",
        request_interval_seconds=1.0, maximum_attempts=5, connect_timeout_seconds=10, read_timeout_seconds=60,
        bootstrap_seed=42, bootstrap_replicates=2000, bootstrap_block_days=[7, 14, 30], primary_block_days=7,
        practical_qlike_reduction=.01, minimum_bootstrap_blocks=20, extreme_training_quantile=.90)
    if config != expected:
        raise ValueError("M5 must preserve the reviewed dates, candidate, rules and settings without retuning.")
    return config


def records(frame):
    return frame.astype(object).where(pd.notna(frame), None).to_dict(orient="records")


def selection_review(report):
    differences, intervals = pd.DataFrame(report["differences"]), pd.DataFrame(report["bootstrap"])
    candidate, decisions = select_development_candidate(differences, intervals)
    if candidate != "har" or candidate != report["proposed_final_candidate"]:
        raise ValueError("HAR does not follow the original sequential rule; stop before opening the test.")
    details = []
    for decision in decisions:
        comparison = decision["comparison"]
        point = differences.loc[differences["period"].eq("overall") & differences["comparison"].eq(comparison)].iloc[0]
        interval = intervals.loc[intervals["comparison"].eq(comparison) & intervals["block_days"].eq(7)
            & intervals["loss_difference"].eq("delta_qlike")].iloc[0]
        details.append({**decision, "delta_qlike": float(point["delta_qlike"]),
            "ci_low": float(interval["ci_low"]), "ci_high": float(interval["ci_high"])})
    return dict(candidate=candidate, decisions=details,
        rule="Original sequential simplicity order; mean candidate-minus-incumbent QLIKE < -0.01 and seven-day 95% upper bound < 0.",
        inconclusive_tree_har_does_not_establish_equivalence=True)


def bootstrap_tables(paired, output=None, lengths=(7, 14, 30)):
    rows, audits = [], []
    dates = pd.DatetimeIndex(paired.loc[paired["scored"], "target_date"])
    for length in lengths:
        starts, positions = calendar_blocks(dates, length)
        if any(not (np.diff(dates[row].asi8) == pd.Timedelta(days=1).value).all() for row in positions):
            raise ValueError("Bootstrap source block bridges a missing calendar date.")
        audits.append(dict(block_days=length, candidate_blocks=len(starts),
            covered_n=len(np.unique(positions)), common_n=len(dates), no_gap_bridges=True))
    for candidate, baseline in PAIRS:
        comparison = f"{candidate}_minus_{baseline}"
        temporary = paired.copy()
        for loss in ["qlike", "mae_pp"]:
            temporary[f"delta_{loss}"] = paired[f"{candidate}_{loss}"] - paired[f"{baseline}_{loss}"]
        for length in lengths:
            try:
                interval, draws, starts, covered = paired_block_bootstrap(temporary, length, 2000, 42)
            except ValueError as error:
                if not str(error).startswith("Fewer than 20 distinct"):
                    raise
                for loss in ["delta_qlike", "delta_mae_pp"]:
                    rows.append(dict(comparison=comparison, block_days=length, loss_difference=loss,
                        available=False, ci_low=None, ci_high=None, covered_mean=None, reason=str(error)))
                continue
            interval["comparison"] = comparison
            interval["available"] = True
            interval["inference_role"] = np.where((comparison == "har_minus_persistence")
                & interval["loss_difference"].eq("delta_qlike") & (length == 7), "primary", "exploratory_unadjusted")
            rows.extend(records(interval))
            if output is not None:
                save_frame(draws, output / f"bootstrap_{comparison}_{length}d_draws")
                if comparison == "ewma_minus_persistence":
                    save_frame(starts, output / f"bootstrap_{length}d_block_starts")
                    save_frame(covered, output / f"bootstrap_{length}d_covered_dates")
    return pd.DataFrame(rows), pd.DataFrame(audits)


def freeze(root, args, config):
    if any("2025" in path.name for path in (root / "data/raw").rglob("*")) or (root / "reports/m5-first-access.json").exists():
        raise ValueError("A fresh preregistration cannot be created after final-data access; reuse the original frozen protocol.")
    now = pd.Timestamp.now(tz="UTC")
    identifier = now.strftime("m5-%Y%m%dT%H%M%S%fZ")
    preflight = root / "reports" / (identifier + "-preflight")
    preflight.mkdir()
    test_result = subprocess.run([sys.executable, "-m", "pytest", "-q", f"--junitxml={preflight / 'tests.xml'}"],
        cwd=root, capture_output=True, text=True)
    (preflight / "tests.txt").write_text(test_result.stdout + test_result.stderr, encoding="utf-8")
    print(test_result.stdout, flush=True)
    if test_result.returncode:
        raise ValueError("Pre-access synthetic regression tests failed; no final-data access is allowed.")
    processed, source, _ = verified_source(root, args.source_run)
    m2 = verified_m2_selection(root, args.m2_selection.resolve(), source)
    tree_selection = checked_json(args.m4_selection.resolve())
    proposal = checked_json(args.m4_validation.parent / "proposed_final_protocol.json")
    previous = json.loads(args.m4_validation.read_text(encoding="utf-8"))
    if tree_selection["source"] != source or previous["source"] != source or proposal["proposed_candidate"] != "har":
        raise ValueError("Development snapshots or proposed candidate disagree.")
    if proposal["tree_selection_sha256"] != sha256_file(args.m4_selection) or previous["selection_sha256"] != sha256_file(args.m4_selection):
        raise ValueError("M4 validation does not match its original training freeze.")
    extensions = []
    allowed = {"src/eth_volatility_lab/acquisition.py", "src/eth_volatility_lab/har.py", "src/eth_volatility_lab/tree.py"}
    for relative, old_hash in tree_selection["code_files"].items():
        actual = sha256_file(root / relative)
        if actual != old_hash:
            if relative not in allowed:
                raise ValueError(f"Unreviewed change to a frozen implementation: {relative}")
            extensions.append(dict(file=relative, before_sha256=old_hash, after_sha256=actual,
                purpose="Explicit final-year authorization/units only; original development behavior regression-tested exactly."))
    daily = pd.read_parquet(processed / "daily.parquet")
    executed = pd.Timestamp.now(tz="UTC")
    har, har_fits, _ = walk_forward_har(daily, "2023-01-01", "2024-12-31", executed_at=executed)
    tree, tree_fits, _ = walk_forward_tree(daily, "2023-01-01", "2024-12-31", tree_selection["selected_parameters"], executed)
    forecasts = dict(persistence=persistence(daily, "2023-01-01", "2024-12-31", executed_at=executed),
        ewma=ewma(daily, "2023-01-01", "2024-12-31", m2["selected_decay"], executed_at=executed), har=har, tree=tree)
    if not har_fits["status"].eq("fitted").all() or not tree_fits["status"].eq("fitted").all():
        raise ValueError("Development regression fits failed.")
    for model, frame in forecasts.items():
        old = pd.read_parquet(args.m4_validation.parent / f"{model}_predictions.parquet")
        for column in ["target_date", "raw_variance_forecast", "variance_forecast", "origin_eligible", "common_origin_eligible"]:
            pd.testing.assert_series_equal(frame[column], old[column], check_exact=True)
    paired = add_tree_scores(daily, forecasts)
    _, differences = metric_tables(paired)
    intervals, _ = bootstrap_tables(paired, lengths=(7,))
    for row in previous["bootstrap"]:
        if row["block_days"] == 7:
            current = intervals.loc[intervals["comparison"].eq(row["comparison"])
                & intervals["loss_difference"].eq(row["loss_difference"])].iloc[0]
            for field in ["covered_mean", "ci_low", "ci_high"]:
                np.testing.assert_allclose(current[field], row[field], atol=1e-12, rtol=0)
    review = selection_review(dict(differences=records(differences), bootstrap=records(intervals), proposed_final_candidate="har"))
    save_frame(differences, preflight / "development_paired_differences")
    save_frame(intervals, preflight / "development_primary_block_intervals")
    write_json(preflight / "selection_review.json", review)
    initial_rows = training_rows(daily, "2025-01-01")
    fitted = fit_har(initial_rows)
    initial_training = daily.loc[daily["date"].between(pd.Timestamp("2020-01-01", tz="UTC"), pd.Timestamp("2022-12-31", tz="UTC")) & daily["valid_day"]]
    models = dict(primary_candidate="har", primary_comparator="persistence", har=proposal["har_configuration"],
        har_equation="h[D]=beta0+beta1*RV[D-1]+beta7*mean(RV[D-7:D-1])+beta30*mean(RV[D-30:D-1])",
        initial_har_training_rows=len(initial_rows), initial_har_coefficients=fitted.coefficients.tolist(),
        initial_har_last_target=initial_rows["target_date"].max(), ewma_decay=m2["selected_decay"],
        tree_parameters=tree_selection["selected_parameters"], tree_fixed_parameters=FIXED, tree_features=FEATURES,
        target_retransformation="HAR variance levels; tree train-mean scaling inverted by multiplication; no log target.",
        initial_training_rv_p90=float(initial_training["rv"].quantile(.9)))
    destination = root / "protocols" / identifier
    destination.mkdir(parents=True)
    freeze_json(destination / "models.json", models)
    snapshots = {}
    for relative in ["docs/final-test-protocol.md", "docs/methodology.md", "configs/m5.toml"]:
        target = destination / Path(relative).name
        shutil.copyfile(root / relative, target)
        snapshots[target.name] = sha256_file(target)
    code_sha, code_files = code_fingerprint(root)
    record = dict(schema_version=1, protocol_id=identifier, status="locked_before_final_data_access",
        frozen_at_utc=pd.Timestamp.now(tz="UTC").isoformat(), client_review_date="2026-11-05",
        config=config, config_sha256=sha256_file(args.config), code_sha256=code_sha, code_files=code_files,
        models_sha256=sha256_file(destination / "models.json"), source=source,
        snapshots=snapshots, selection_review=review, reviewed_code_extensions=extensions,
        m4_selection_sha256=sha256_file(args.m4_selection), m4_validation_sha256=sha256_file(args.m4_validation),
        m4_proposal_sha256=sha256_file(args.m4_validation.parent / "proposed_final_protocol.json"),
        preaccess_tests_sha256=sha256_file(preflight / "tests.xml"), preflight_directory=str(preflight.relative_to(root)),
        existing_final_archives=0, locked_model_order=MODELS, primary_comparison="har_minus_persistence",
        primary_inference="Require full and block-supported mean QLIKE difference < -0.01 and seven-day percentile 95% upper bound < 0; otherwise meaningful improvement not established.",
        secondary_inference="MAE is secondary/exploratory; report signed effect and seven-day interval without changing candidate.",
        additional_analyses="Other pairwise contrasts, quarters, training-p90 subgroup, errors and 14/30-day/floor sensitivities are descriptive/exploratory and unadjusted.",
        quality_policy="288 valid adjacent returns and preceding close; no imputation; null incomplete days; common complete prior 30 calendar days; no model-failure exclusions.",
        bootstrap_policy="Unchanged M2 complete contiguous moving blocks; 2000 replicates, seed 42; minimum 20 candidate blocks; trim to supported unique-date count; save full/supported means.",
        no_final_outcome_model_changes=True, implementation_defects_policy="Stop and record defect/effect on test integrity before any fix/replay; never silently refreeze after access.",
        python_executable=sys.executable, python_version=sys.version,
        environment_note="Existing managed CPython 3.12.12 with project .venv site-packages; Windows blocked only the .venv launcher. No security policy or dependency change.")
    freeze_json(destination / "protocol.json", record)
    print(json.dumps(dict(protocol=str(destination / "protocol.json"), protocol_id=identifier,
        sha256=sha256_file(destination / "protocol.json"), selection_review=review), indent=2), flush=True)


def verify_protocol(root, path, config_path):
    protocol = checked_json(path)
    if protocol["status"] != "locked_before_final_data_access" or protocol["config"] != load_config(config_path):
        raise ValueError("The final protocol/configuration is not the original locked specification.")
    if protocol["code_sha256"] != code_fingerprint(root)[0] or protocol["config_sha256"] != sha256_file(config_path):
        raise ValueError("Code/configuration changed after freeze; stop and audit test integrity before proceeding.")
    models = checked_json(path.parent / "models.json")
    if sha256_file(path.parent / "models.json") != protocol["models_sha256"]:
        raise ValueError("Frozen model specification changed.")
    for name, digest in protocol["snapshots"].items():
        if sha256_file(path.parent / name) != digest:
            raise ValueError("A frozen protocol snapshot changed.")
    return protocol, models


def quality_gates(final_daily, persistence_forecasts):
    if len(final_daily) != 365 or not final_daily["date"].equals(pd.Series(pd.date_range("2025-01-01", "2025-12-31", tz="UTC"), name="date")):
        raise ValueError("Final quality ledger must contain all 365 fixed UTC dates.")
    valid = final_daily["valid_day"].to_numpy()
    common = persistence_forecasts["common_origin_eligible"].to_numpy() & valid
    return dict(calendar_days=365, valid_days=int(valid.sum()), valid_fraction=float(valid.mean()),
        common_scored_days=int(common.sum()), common_fraction=float(common.mean()),
        required_valid_fraction=.95, required_common_fraction=.90,
        passed=bool(valid.mean() >= .95 and common.mean() >= .90))


def aggregate(paired):
    metrics, differences = metric_tables(paired)
    metrics = metrics.loc[metrics["period"].eq("overall")].copy()
    differences = differences.loc[differences["period"].eq("overall")].copy()
    for quarter, group in paired.groupby(paired["target_date"].dt.quarter):
        if group["scored"].any():
            qmetrics, qdifferences = metric_tables(group)
            qmetrics = qmetrics.loc[qmetrics["period"].eq("overall")].assign(period=f"2025-Q{quarter}")
            qdifferences = qdifferences.loc[qdifferences["period"].eq("overall")].assign(period=f"2025-Q{quarter}")
            metrics = pd.concat([metrics, qmetrics], ignore_index=True)
            differences = pd.concat([differences, qdifferences], ignore_index=True)
    return metrics, differences


def final_inference(differences, intervals):
    point = differences.loc[differences["period"].eq("overall") & differences["comparison"].eq("har_minus_persistence")].iloc[0]
    primary = intervals.loc[intervals["comparison"].eq("har_minus_persistence")
        & intervals["block_days"].eq(7) & intervals["loss_difference"].eq("delta_qlike")].iloc[0]
    secondary = intervals.loc[intervals["comparison"].eq("har_minus_persistence")
        & intervals["block_days"].eq(7) & intervals["loss_difference"].eq("delta_mae_pp")].iloc[0]
    supported = bool(primary["available"] and point["delta_qlike"] < -.01 and primary["covered_mean"] < -.01 and primary["ci_high"] < 0)
    mae_improves = bool(secondary["available"] and point["delta_mae_pp"] < 0 and secondary["ci_high"] < 0)
    mae_worse = bool(secondary["available"] and point["delta_mae_pp"] > 0 and secondary["ci_low"] > 0)
    return dict(primary_candidate="har", primary_comparator="persistence", meaningful_qlike_improvement_supported=supported,
        qlike_statement="Meaningful HAR QLIKE improvement supported under the frozen rule." if supported else "Meaningful HAR QLIKE improvement not established under the frozen rule.",
        secondary_mae_improvement_supported=mae_improves, secondary_mae_deterioration_supported=mae_worse,
        mae_statement="Secondary MAE improvement supported." if mae_improves else (
            "Secondary MAE is worse for HAR." if mae_worse else "Secondary MAE improvement not established."),
        final_candidate_not_reselected=True)


def final_plots(paired, output, root):
    os.environ["MPLCONFIGDIR"] = str(root / ".cache/matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    figure, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True, layout="constrained")
    mask = paired["scored"]
    axes[0].plot(paired["target_date"], (100 * np.sqrt(paired["rv"])).where(mask), label="Observed", linewidth=.9)
    for model, color in [("persistence", "tab:orange"), ("har", "tab:red")]:
        axes[0].plot(paired["target_date"], (100 * np.sqrt(paired[f"{model}_forecast"])).where(mask), label=model.upper() if model == "har" else "Persistence", color=color, linewidth=.8)
    axes[0].set_ylabel("Daily volatility (%)")
    axes[0].legend(ncol=3)
    axes[1].plot(paired["target_date"], paired["har_qlike"] - paired["persistence_qlike"], label="HAR minus persistence: daily QLIKE")
    axes[1].axhline(0, color="black", linewidth=.6)
    axes[1].set(ylabel="Paired QLIKE difference", xlabel="Target UTC date; excluded dates remain gaps",
        xlim=(paired["target_date"].min(), paired["target_date"].max()))
    axes[1].legend()
    locator = mdates.AutoDateLocator(minticks=4, maxticks=7)
    axes[1].xaxis.set_major_locator(locator)
    axes[1].xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    figure.suptitle("Locked 2025 final evaluation: HAR versus persistence")
    figure.savefig(output / "final_forecasts_and_losses.png", dpi=150)
    plt.close(figure)


def execute(root, args, config):
    protocol, models = verify_protocol(root, args.protocol.resolve(), args.config.resolve())
    processed, source, _ = verified_source(root, protocol["source"]["source_run"])
    if source != protocol["source"]:
        raise ValueError("Development history changed since freeze.")
    marker = root / "reports/m5-first-access.json"
    protocol_sha = sha256_file(args.protocol)
    if marker.exists():
        if json.loads(marker.read_text())["protocol_sha256"] != protocol_sha:
            raise ValueError("Final-data access was already bound to a different original protocol.")
    else:
        write_json(marker, dict(protocol_id=protocol["protocol_id"], protocol_sha256=protocol_sha,
            first_access_started_at_utc=pd.Timestamp.now(tz="UTC").isoformat(), purpose="Locked M5 execution, before any final-year network request."))
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", args.run_id):
        raise ValueError("Invalid run ID.")
    output, destination = root / "reports" / args.run_id, root / "data/processed" / args.run_id
    if output.exists() or destination.exists():
        raise FileExistsError("Use a fresh run ID; all prior artifacts are preserved.")
    output.mkdir(parents=True)
    started = perf_counter()
    executed_at = pd.Timestamp.now(tz="UTC")
    from types import SimpleNamespace
    downloader = Downloader(root / "data/raw/binance/spot/ETHUSDT/5m/final-2025", SimpleNamespace(**config), args.offline)
    terms = downloader.snapshot_terms()
    frames, inputs, unit_rows = [], [], []
    for month in range(1, 13):
        archive = FinalArchive(f"2025-{month:02d}", "monthly")
        print(f"[{month}/12] Verifying {archive.filename} as explicit microseconds.", flush=True)
        path, entry = downloader.fetch(archive)
        if entry["timestamp_unit"] != "us":
            raise ValueError("The final manifest does not declare microsecond source units.")
        raw = read_archive(path, archive, entry["sha256"])
        unit_rows.append(dict(source_file=archive.filename, declared_unit="us", rows=len(raw),
            parsed_start=raw["open_time"].min(), parsed_last_open=raw["open_time"].max(),
            outside_archive_range=int((~raw["in_archive_range"]).sum()), unparseable_open_count=int(raw["open_time"].isna().sum()),
            raw_first_open=str(raw["raw_open_time"].iloc[0]), raw_last_open=str(raw["raw_open_time"].iloc[-1])))
        frames.append(raw)
        inputs.append(entry)
    anchor = pd.read_parquet(processed / "bars.parquet", filters=[("open_time", "==", pd.Timestamp("2024-12-31 23:55", tz="UTC"))])
    if len(anchor) != 1 or not anchor["bar_valid"].all() or not anchor["timestamp_unit"].eq("ms").all():
        raise ValueError("The verified preceding December 2024 close is missing or invalid.")
    write_json(output / "inputs.json", dict(protocol_id=protocol["protocol_id"], protocol_sha256=protocol_sha,
        terms=terms, archives=inputs, development_source=source,
        preceding_anchor="2024-12-31 23:55 UTC from the verified development snapshot; milliseconds.",
        policy="Frozen M1 checks; no imputation, repair or observation removal based on outcomes."))
    save_frame(pd.DataFrame(unit_rows), output / "timestamp_unit_audit")
    first, stop = pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2026-01-01", tz="UTC")
    raw = pd.concat([anchor, *frames], ignore_index=True)
    bars, issues, quality = check_bars(raw, first, stop)
    final_daily = realized_variance(bars, first, stop)
    history = pd.read_parquet(processed / "daily.parquet")
    daily = pd.concat([history, final_daily], ignore_index=True)
    if daily["date"].duplicated().any():
        raise ValueError("Development and final daily calendars overlap.")
    save_table(bars.reset_index(), destination / "bars.parquet", BAR_FIELDS)
    save_table(daily, destination / "daily.parquet", DAILY_FIELDS)
    save_frame(final_daily, output / "daily_quality")
    save_frame(issues, output / "bar_issues")
    p = persistence(daily, "2025-01-01", "2025-12-31", executed_at=executed_at)
    gates = quality_gates(final_daily, p)
    write_json(output / "quality.json", dict(protocol_id=protocol["protocol_id"], quality=quality, gates=gates,
        invalid_days=records(final_daily.loc[~final_daily["valid_day"]])))
    if not gates["passed"]:
        write_json(output / "report.json", dict(status="quality_failed", protocol_id=protocol["protocol_id"],
            quality=quality, gates=gates, metrics_withheld=True, no_protocol_changes=True))
        print("Frozen quality gates failed; metrics withheld. See the quality ledger.", flush=True)
        return 2
    har, har_fits, har_rows = walk_forward_har(daily, "2025-01-01", "2025-12-31", executed_at=executed_at, final_test=True)
    tree, tree_fits, tree_rows = walk_forward_tree(daily, "2025-01-01", "2025-12-31", models["tree_parameters"], executed_at, final_test=True)
    for name, frame in [("har_monthly_fits", har_fits), ("har_fit_training_rows", har_rows),
        ("tree_monthly_fits", tree_fits), ("tree_fit_training_rows", tree_rows)]:
        save_frame(frame, output / name)
    if len(har_fits) != 12 or len(tree_fits) != 12 or not har_fits["status"].eq("fitted").all() or not tree_fits["status"].eq("fitted").all():
        write_json(output / "implementation_failure.json", dict(message="Monthly fit failed; primary scoring stopped, no selective exclusions or setting changes.", test_outcomes_not_yet_scored=True))
        raise ValueError("A final monthly fit failed; review integrity before any repair.")
    first_coefficients = har_fits.iloc[0][["coefficient_intercept", "coefficient_rv_1d", "coefficient_rv_7d", "coefficient_rv_30d"]].to_numpy(dtype=float)
    np.testing.assert_allclose(first_coefficients, models["initial_har_coefficients"], atol=0, rtol=0)
    forecasts = dict(persistence=p, ewma=ewma(daily, "2025-01-01", "2025-12-31", models["ewma_decay"], executed_at=executed_at), har=har, tree=tree)
    for model, frame in forecasts.items():
        save_table(frame, output / f"{model}_predictions.parquet", PREDICTION_FIELDS)
    paired = add_tree_scores(daily, forecasts)
    metrics, differences = aggregate(paired)
    intervals, block_audit = bootstrap_tables(paired, output)
    inference = final_inference(differences, intervals)
    eligibility, eligibility_dates = eligibility_audit(paired, forecasts)
    eligibility.loc[eligibility["model"].eq("tree"), "own_requirement"] = "30 complete preceding days, eight finite predictors and successful monthly fit"
    for name, frame in [("common_metrics", metrics), ("paired_differences", differences), ("paired_daily_losses", paired),
        ("paired_block_intervals", intervals), ("bootstrap_calendar_audit", block_audit), ("eligibility_summary", eligibility),
        ("eligibility_dates", eligibility_dates), ("excluded_dates", paired.loc[~paired["scored"], ["target_date", "valid_target", "common_origin_eligible", "exclusion"]])]:
        save_frame(frame, output / name)
    floor_rows = []
    for model, frame in forecasts.items():
        for floor in [1e-14, 1e-12, 1e-10]:
            mask = paired["scored"]
            raw_values = frame.loc[mask, "raw_variance_forecast"]
            q, m = score_arrays(paired.loc[mask, "rv"], np.maximum(raw_values, floor))
            floor_rows.append(dict(model=model, floor=floor, qlike=float(q.mean()), mae_pp=float(m.mean()), clipped_n=int(raw_values.lt(floor).sum()), inference_role="exploratory"))
    save_frame(pd.DataFrame(floor_rows), output / "floor_sensitivity")
    scored = paired.loc[paired["scored"]].copy()
    scored["observed_volatility_percent"] = 100 * np.sqrt(scored["rv"])
    for column in ["har_qlike", "har_mae_pp"]:
        save_frame(scored.nlargest(10, column), output / f"largest_{column}_errors")
    subgroup = scored.loc[scored["rv"].ge(models["initial_training_rv_p90"])]
    if len(subgroup):
        subgroup_metrics, subgroup_differences = metric_tables(subgroup)
        save_frame(subgroup_metrics.assign(inference_role="exploratory_training_p90_subgroup"), output / "extreme_subgroup_metrics")
        save_frame(subgroup_differences.assign(inference_role="exploratory_training_p90_subgroup"), output / "extreme_subgroup_differences")
    bias_rows = []
    for model in MODELS:
        error = 100 * np.sqrt(scored[f"{model}_forecast"]) - scored["observed_volatility_percent"]
        bias_rows.append(dict(model=model, n=len(scored), mean_signed_error_pp=float(error.mean()),
            median_signed_error_pp=float(error.median()), overprediction_fraction=float(error.gt(0).mean()), inference_role="descriptive"))
    save_frame(pd.DataFrame(bias_rows), output / "forecast_bias")
    own = paired.loc[forecasts["persistence"]["origin_eligible"] & paired["valid_target"]]
    own_q, own_mae = score_arrays(own["rv"], own["persistence_forecast"])
    result = dict(status="passed", protocol_id=protocol["protocol_id"], protocol_sha256=protocol_sha,
        frozen_at_utc=protocol["frozen_at_utc"], executed_at_utc=executed_at.isoformat(),
        first_access=json.loads(marker.read_text()), config=config, code_sha256=protocol["code_sha256"],
        development_source=source, final_inputs_sha256=sha256_file(output / "inputs.json"),
        quality=quality, gates=gates, acquisition=downloader.counts,
        metrics=records(metrics), differences=records(differences), intervals=records(intervals), inference=inference,
        eligibility=records(eligibility), exclusions=paired.loc[~paired["scored"], "target_date"].dt.strftime("%Y-%m-%d").tolist(),
        invalid_days=final_daily.loc[~final_daily["valid_day"], "date"].dt.strftime("%Y-%m-%d").tolist(),
        block_audit=records(block_audit), floor_sensitivity=floor_rows, forecast_bias=bias_rows,
        har_fits=len(har_fits), tree_fits=len(tree_fits), fitting_failures=0,
        har_condition_min=float(har_fits["standardized_condition"].min()), har_condition_max=float(har_fits["standardized_condition"].max()),
        har_training_rows_first=int(har_fits["training_rows"].iloc[0]), har_training_rows_last=int(har_fits["training_rows"].iloc[-1]),
        har_raw_min=float(har_fits["raw_prediction_min"].min()), tree_fitting_seconds=float(tree_fits["fit_seconds"].sum()),
        clipping={name:int(frame["raw_variance_forecast"].lt(1e-12).sum()) for name,frame in forecasts.items()},
        persistence_own_metrics=dict(n=len(own), qlike=float(own_q.mean()), mae_volatility_pp=float(own_mae.mean())),
        extreme_threshold_rv=models["initial_training_rv_p90"], extreme_common_n=len(subgroup),
        processed_directory=str(destination.relative_to(root)), elapsed_seconds=perf_counter()-started,
        model_settings_changed_after_access=False, implementation_defects_after_access=[],
        interpretation="Primary locked HAR-versus-persistence QLIKE test; secondary MAE and all other breakdowns/comparisons exploratory, no candidate reselection.")
    write_json(output / "report.json", result)
    final_plots(paired, output, root)
    primary_intervals = intervals.loc[intervals["comparison"].eq("har_minus_persistence")]
    (output / "report.md").write_text("# M5 locked 2025 evaluation\n\n" + result["interpretation"] +
        f"\n\nProtocol: `{protocol['protocol_id']}`; SHA-256 `{protocol_sha}`.\n\n" + inference["qlike_statement"] +
        "\n\n" + inference["mae_statement"] + "\n\n## Metrics (quarters exploratory)\n\n" + markdown_table(metrics) +
        "\n\n## HAR minus persistence intervals (7-day QLIKE primary)\n\n" + markdown_table(primary_intervals) +
        "\n\n## Eligibility\n\n" + markdown_table(eligibility) +
        "\n\n![Final forecasts and losses](final_forecasts_and_losses.png)\n", encoding="utf-8")
    print(json.dumps(dict(protocol_id=protocol["protocol_id"], gates=gates,
        primary_metrics=records(metrics.loc[metrics["period"].eq("overall") & metrics["model"].isin(["har", "persistence"])]),
        primary_intervals=records(primary_intervals), inference=inference, acquisition=downloader.counts), indent=2), flush=True)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=["freeze", "execute"])
    parser.add_argument("--config", type=Path, default=Path("configs/m5.toml"))
    parser.add_argument("--source-run", default="m1-development")
    parser.add_argument("--m2-selection", type=Path, default=Path("reports/m2-training-final/selection.json"))
    parser.add_argument("--m4-selection", type=Path, default=Path("reports/m4-training-reviewed/selection.json"))
    parser.add_argument("--m4-validation", type=Path, default=Path("reports/m4-validation-reviewed/report.json"))
    parser.add_argument("--protocol", type=Path)
    parser.add_argument("--run-id")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args(argv)
    try:
        root = Path.cwd()
        config = load_config(args.config)
        if args.stage == "freeze":
            freeze(root, args, config)
            return 0
        if args.protocol is None or args.run_id is None:
            raise ValueError("Execution requires the original --protocol and a fresh --run-id.")
        return execute(root, args, config)
    except Exception as error:
        print(f"M5 failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
