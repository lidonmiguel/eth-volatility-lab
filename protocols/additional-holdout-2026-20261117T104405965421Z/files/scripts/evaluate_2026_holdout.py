"""Separate historical-holdout runner: receipt-gated real mode or offline synthetic replay.

No changes to M5's sealed runners/date guards. Pure numerical functions perform no
I/O; real market access exists only after independent registration verification.
"""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import zipfile
from types import SimpleNamespace

import numpy as np
import pandas as pd

from holdout_registration import (ROOT, RegisteredHoldout, digest, verify_m5, verify_receipt, write_new)
from eth_volatility_lab.acquisition import Archive, Downloader, read_archive
from eth_volatility_lab.baselines import ewma, persistence
from eth_volatility_lab.comparison import calendar_blocks, paired_block_bootstrap
from eth_volatility_lab.evaluation import score_arrays
from eth_volatility_lab.har import COMPONENTS, daily_calendar, fit_har, har_features, positive_forecast, training_rows
from eth_volatility_lab.quality import check_bars, realized_variance
from eth_volatility_lab.schemas import BAR_FIELDS, DAILY_FIELDS, PREDICTION_FIELDS, save_table

MODELS = ("persistence", "ewma", "har")
CONTRASTS = (("har", "persistence"), ("har", "ewma"))


def records(frame):
    return frame.astype(object).where(pd.notna(frame), None).to_dict(orient="records")


def load_spec(path):
    with Path(path).open("rb") as handle:
        spec = tomllib.load(handle)
    expected = dict(study="additional_historical_holdout", registration_required_before_data_access=True,
        target_start="2026-01-01", target_end="2026-10-31", target_calendar_days=304,
        primary_candidate="har", primary_comparator="persistence", secondary_comparator="ewma", ewma_decay=.80,
        logical_issue_utc="00:00:00", nominal_processing_deadline_utc="00:05:00", training_start="2020-01-01",
        refit_frequency="monthly_expanding", har_windows_calendar_days=[1, 7, 30], har_target_scale="variance_levels",
        har_estimator="ordinary_least_squares", har_fit_intercept=True,
        har_predictor_scaling="training_only_population_standard_deviation", minimum_training_rows=60,
        maximum_standardized_condition=1e8, forecast_floor=1e-12, common_history_calendar_days=30,
        ewma_restart_calendar_days=30, expected_returns_per_valid_day=288,
        timestamp_unit_pre_2025="ms", timestamp_unit_2025_and_2026="us",
        minimum_valid_day_fraction=.95, minimum_common_fraction=.90, minimum_valid_days=289, minimum_common_days=274,
        primary_metric="qlike_logh_y_over_h", secondary_metric="volatility_mae_percentage_points",
        practical_qlike_reduction=.01, primary_rule="full_mean < -0.01 and covered_mean < -0.01 and primary_ci_high < 0",
        primary_block_days=7, sensitivity_block_days=[14, 30], bootstrap_replicates=2000, bootstrap_seed=42,
        bootstrap_minimum_candidate_blocks=20, bootstrap_percentiles=[.025, .975],
        bootstrap_calendar_policy="complete_contiguous_blocks_no_gap_bridging_no_wrap",
        influence_exclusion_counts=[5, 10],
        influence_ranking="descending_absolute_har_minus_persistence_qlike_then_ascending_utc_date",
        influence_inference="descriptive_no_refit_rebuild_blocks_after_deletion", secondary_inference="exploratory_unadjusted",
        exchange="binance", market="spot", symbol="ETHUSDT", interval="5m",
        original_m5_protocol_id="m5-20261105T095723703934Z")
    expected["refit_dates"] = pd.date_range("2026-01-01", "2026-10-01", freq="MS").strftime("%Y-%m-%d").tolist()
    if any(spec.get(key) != value for key, value in expected.items()):
        raise ValueError("The runner requires the finalized dates, settings, inference and calendar contract unchanged.")
    return spec


@dataclass(frozen=True)
class HoldoutArchive(Archive):
    def __post_init__(self):
        if self.kind != "monthly" or not re.fullmatch(r"2026-(0[1-9]|10)", self.period):
            raise ValueError("Only January through October 2026 monthly ETHUSDT archives are authorized.")

    @property
    def timestamp_unit(self):
        return "us"


def save(frame, output, name):
    save_table(frame, output / (name + ".parquet"))


def forecast_har(daily, spec, executed_at):
    """Reuse M5's statistical primitives with the separately authorized date range."""
    first, last = (pd.Timestamp(spec[key], tz="UTC") for key in ["target_start", "target_end"])
    history = daily.loc[daily["date"].le(last)].copy()
    features = har_features(history)
    result = features.loc[features["target_date"].between(first, last)].copy().reset_index(drop=True)
    if not pd.DatetimeIndex(result["target_date"]).equals(pd.date_range(first, last, tz="UTC")):
        raise ValueError("HAR requires every requested UTC calendar date, retaining invalid days.")
    result["common_origin_eligible"] = result["origin_eligible"]
    result["model"] = "har"
    result["executed_at"] = pd.Timestamp(executed_at)
    result["target_end"] = result["target_date"] + pd.Timedelta(days=1)
    result["raw_variance_forecast"] = np.nan
    result["variance_forecast"] = np.nan
    result["status"] = "incomplete_30_day_history"
    result["fit_id"] = ""
    fits, audits = [], []
    for origin in pd.date_range(first, last, freq="MS", tz="UTC"):
        rows = training_rows(history, origin, spec["training_start"], features)
        fitted = fit_har(rows, spec["minimum_training_rows"], spec["maximum_standardized_condition"])
        fit_id = origin.strftime("har-%Y-%m")
        month = result["target_date"].ge(origin) & result["target_date"].lt(origin + pd.offsets.MonthBegin(1))
        eligible = month & result["origin_eligible"]
        raw = fitted.predict_raw(result.loc[eligible, COMPONENTS].to_numpy(dtype=float))
        result.loc[eligible, "raw_variance_forecast"] = raw
        result.loc[eligible, "variance_forecast"] = positive_forecast(raw, spec["forecast_floor"])
        result.loc[eligible, "status"] = "predicted"
        result.loc[month, "fit_id"] = fit_id
        audit = rows[["target_date", "feature_date", "max_source_bar_end", "label_end"]].copy()
        audit["fit_origin"], audit["fit_id"] = origin, fit_id
        audits.append(audit)
        record = dict(fit_id=fit_id, origin=origin, training_rows=len(rows), last_training_target=rows["target_date"].max(),
            last_label_end=rows["label_end"].max(), rank=fitted.rank, standardized_condition=fitted.standardized_condition,
            status="fitted", clipping_n=int((raw < spec["forecast_floor"]).sum()))
        record.update({"coefficient_" + key: float(value) for key, value in zip(["intercept", *COMPONENTS], fitted.coefficients, strict=True)})
        record.update({"training_mean_" + key: float(value) for key, value in zip(COMPONENTS, fitted.feature_means, strict=True)})
        record.update({"training_scale_" + key: float(value) for key, value in zip(COMPONENTS, fitted.feature_scales, strict=True)})
        fits.append(record)
    result["volatility_forecast_percent"] = 100 * np.sqrt(result["variance_forecast"])
    return result, pd.DataFrame(fits), pd.concat(audits, ignore_index=True)


def eligibility(daily, benchmark):
    targets = benchmark[["target_date", "common_origin_eligible"]].merge(daily[["date", "rv", "valid_day", "reasons"]],
        left_on="target_date", right_on="date", how="left", validate="one_to_one")
    targets["valid_target"] = targets["valid_day"].eq(True)
    targets["scored"] = targets["valid_target"] & targets["common_origin_eligible"]
    targets["exclusion"] = [";".join(reason for reason, flag in [
        ("invalid_target", not valid), ("incomplete_prior_30_days", not common)] if flag)
        for valid, common in zip(targets["valid_target"], targets["common_origin_eligible"], strict=True)]
    return targets


def quality_gates(calendar, spec):
    n, valid, common = len(calendar), int(calendar["valid_target"].sum()), int(calendar["scored"].sum())
    if n != spec["target_calendar_days"]:
        raise ValueError("Quality denominator must remain the fixed target calendar.")
    return dict(calendar_n=n, valid_n=valid, common_n=common, required_valid_n=spec["minimum_valid_days"],
        required_common_n=spec["minimum_common_days"],
        passed=bool(valid >= spec["minimum_valid_days"] and common >= spec["minimum_common_days"]))


def join_and_score(daily, predictions):
    paired = eligibility(daily, predictions["persistence"])
    for model, frame in predictions.items():
        if not frame["target_date"].equals(paired["target_date"]):
            raise ValueError("Model target calendars disagree.")
        issued = frame["origin_eligible"]
        if (not frame.loc[issued, "max_source_bar_end"].le(frame.loc[issued, "logical_cutoff"]).all()
                or not frame["logical_cutoff"].equals(frame["target_date"])
                or not frame["target_end"].eq(frame["target_date"] + pd.Timedelta(days=1)).all()):
            raise ValueError("A forecast violates midnight availability or target alignment.")
        if (not np.isfinite(frame.loc[issued, "variance_forecast"]).all()
                or frame.loc[issued, "variance_forecast"].le(0).any()):
            raise ValueError("A model failed on an operational origin; no selective exclusion or fallback.")
        if not frame["common_origin_eligible"].equals(paired["common_origin_eligible"]):
            raise ValueError("Model common-date eligibility disagrees.")
        if model != "persistence" and not issued.equals(paired["common_origin_eligible"]):
            raise ValueError("HAR/EWMA availability must match the complete prior-30-day calendar.")
        paired[model + "_forecast"] = frame["variance_forecast"]
        paired[model + "_operational"] = issued
        paired[model + "_own_scorable"] = issued & paired["valid_target"]
        paired[model + "_qlike"] = np.nan
        paired[model + "_mae_pp"] = np.nan
        mask = paired["scored"]
        q, m = score_arrays(paired.loc[mask, "rv"], frame.loc[mask, "variance_forecast"])
        paired.loc[mask, model + "_qlike"] = q
        paired.loc[mask, model + "_mae_pp"] = m
    return paired


def bootstrap_analysis(paired, spec, lengths, output=None, prefix="base"):
    """Enumerate actual calendar blocks and reuse the exact frozen M2/M5 draws."""
    valid = paired.loc[paired["scored"]].sort_values("target_date").reset_index(drop=True)
    dates = pd.DatetimeIndex(valid["target_date"])
    summaries, intervals = [], []
    for length in lengths:
        starts, positions = calendar_blocks(dates, length)
        for block in positions:
            if not (np.diff(dates[block].asi8) == pd.Timedelta(days=1).value).all():
                raise ValueError("A bootstrap source block crosses a UTC calendar gap.")
        supported_positions = np.unique(positions)
        covered = np.zeros(len(valid), dtype=bool)
        covered[supported_positions] = True
        support = pd.DataFrame({"target_date": dates, "supported": covered})
        support["unsupported_reason"] = np.where(covered, "", f"contiguous_run_shorter_than_{length}_days")
        if output:
            save(support, output, f"{prefix}_{length}d_support")
            save(pd.DataFrame({"block_start": starts, "block_days": length}), output, f"{prefix}_{length}d_blocks")
        for model in MODELS:
            summaries.append(dict(scenario=prefix, model=model, block_days=length, full_n=len(valid), supported_n=int(covered.sum()),
                unsupported_n=int((~covered).sum()), candidate_blocks=len(starts),
                full_qlike=float(valid[model + "_qlike"].mean()),
                supported_qlike=float(valid.loc[covered, model + "_qlike"].mean()) if covered.any() else None,
                full_mae_pp=float(valid[model + "_mae_pp"].mean()),
                supported_mae_pp=float(valid.loc[covered, model + "_mae_pp"].mean()) if covered.any() else None))
        for candidate, baseline in CONTRASTS:
            contrast = candidate + "_minus_" + baseline
            temporary = paired.copy()
            for loss in ["qlike", "mae_pp"]:
                temporary["delta_" + loss] = paired[candidate + "_" + loss] - paired[baseline + "_" + loss]
            if len(starts) < spec["bootstrap_minimum_candidate_blocks"]:
                for loss in ["qlike", "mae_pp"]:
                    values = valid[candidate + "_" + loss] - valid[baseline + "_" + loss]
                    intervals.append(dict(scenario=prefix, comparison=contrast, block_days=length, loss_difference="delta_" + loss,
                        available=False, full_mean=float(values.mean()), covered_mean=float(values[covered].mean()) if covered.any() else None,
                        common_n=len(valid), covered_n=int(covered.sum()), candidate_blocks=len(starts), ci_low=None, ci_high=None,
                        reason="Fewer than 20 distinct contiguous blocks; interval unavailable."))
                continue
            stats, draws, _, _ = paired_block_bootstrap(temporary, length, spec["bootstrap_replicates"], spec["bootstrap_seed"])
            for row in records(stats):
                intervals.append(dict(**row, scenario=prefix, comparison=contrast, available=True,
                    inference_role="primary" if prefix == "base" and contrast == "har_minus_persistence" and length == 7
                    and row["loss_difference"] == "delta_qlike" else "exploratory_unadjusted"))
            if output:
                save(draws, output, f"{prefix}_{contrast}_{length}d_draws")
    return pd.DataFrame(summaries), pd.DataFrame(intervals)


def primary_decision(intervals, spec):
    row = intervals.loc[intervals["scenario"].eq("base") & intervals["comparison"].eq("har_minus_persistence")
        & intervals["block_days"].eq(7) & intervals["loss_difference"].eq("delta_qlike")].iloc[0]
    passed = bool(row["available"] and row["full_mean"] < -spec["practical_qlike_reduction"]
        and row["covered_mean"] < -spec["practical_qlike_reduction"] and row["ci_high"] < 0)
    return dict(meaningful_qlike_improvement_supported=passed, full_difference=float(row["full_mean"]),
        supported_difference=None if pd.isna(row["covered_mean"]) else float(row["covered_mean"]),
        full_n=int(row["common_n"]), supported_n=int(row["covered_n"]),
        criterion=spec["primary_rule"], matches_frozen_m5_final_inference=True,
        full_equals_supported_required=False, secondary_comparison_cannot_change_decision=True)


def influence_ranking(paired):
    ranking = paired.loc[paired["scored"], ["target_date", "har_qlike", "persistence_qlike"]].copy()
    ranking["paired_difference"] = ranking["har_qlike"] - ranking["persistence_qlike"]
    ranking["absolute_paired_difference"] = ranking["paired_difference"].abs()
    ranking = ranking.sort_values(["absolute_paired_difference", "target_date"], ascending=[False, True], kind="stable").reset_index(drop=True)
    ranking["influence_rank"] = np.arange(1, len(ranking) + 1)
    return ranking


def influence_sensitivity(paired, spec, output=None):
    metrics, intervals = [], []
    for count in spec["influence_exclusion_counts"]:
        # Fresh ranking of the original full sample for each scenario, never a
        # sequential five-then-ten removal and never a reranking within draws.
        ranked = influence_ranking(paired)
        if len(ranked) <= count:
            raise ValueError("Influence sensitivity has insufficient common dates.")
        removed = ranked.iloc[:count].copy()
        retained = paired.copy()
        retained.loc[retained["target_date"].isin(removed["target_date"]), "scored"] = False
        name = f"exclude_{count}"
        if output:
            save(ranked, output, name + "_ranking")
            save(removed, output, name + "_removed_dates")
        m, i = bootstrap_analysis(retained, spec, [7], output, name)
        metrics.append(m)
        intervals.append(i)
    return pd.concat(metrics, ignore_index=True), pd.concat(intervals, ignore_index=True)


def run_daily(daily, spec, output, data_kind):
    if output.exists():
        raise FileExistsError("Choose a fresh run ID; existing outputs are preserved.")
    daily = daily_calendar(daily.loc[daily["date"].le(pd.Timestamp(spec["target_end"], tz="UTC"))]).reset_index()
    output.mkdir(parents=True)
    executed = pd.Timestamp.now(tz="UTC")
    p = persistence(daily, spec["target_start"], spec["target_end"], spec["forecast_floor"], executed)
    calendar = eligibility(daily, p)
    gates = quality_gates(calendar, spec)
    save(calendar, output, "eligibility")
    write_new(output / "quality.json", gates)
    if not gates["passed"]:
        result = dict(status="quality_failed", data_kind=data_kind, gates=gates, metrics_withheld=True)
        write_new(output / "report.json", result)
        return result
    h, fits, rows = forecast_har(daily, spec, executed)
    predictions = dict(persistence=p, ewma=ewma(daily, spec["target_start"], spec["target_end"], .80, spec["forecast_floor"], executed), har=h)
    save(fits, output, "har_monthly_fits")
    save(rows, output, "har_training_rows")
    for model, frame in predictions.items():
        save_table(frame, output / (model + "_predictions.parquet"), PREDICTION_FIELDS)
    # All three forecast files exist before any outcome join or score call.
    paired = join_and_score(daily, predictions)
    save(paired, output, "paired_daily_losses")
    metrics, intervals = bootstrap_analysis(paired, spec, [7, 14, 30], output)
    sensitivity_metrics, sensitivity_intervals = influence_sensitivity(paired, spec, output)
    for name, frame in [("sample_metrics", metrics), ("paired_intervals", intervals),
        ("influence_metrics", sensitivity_metrics), ("influence_intervals", sensitivity_intervals)]:
        save(frame, output, name)
    result = dict(status="passed", data_kind=data_kind, executed_at_utc=executed.isoformat(), gates=gates,
        primary=primary_decision(intervals, spec), metrics=records(metrics), intervals=records(intervals),
        operational_coverage={model: dict(issued_n=int(paired[model + "_operational"].sum()),
            own_scorable_n=int(paired[model + "_own_scorable"].sum())) for model in MODELS},
        excluded_dates=records(calendar.loc[~calendar["scored"], ["target_date", "exclusion", "reasons"]]),
        monthly_refits=len(fits), fitting_failures=0, clipping={model:int(frame["raw_variance_forecast"].lt(spec["forecast_floor"]).sum()) for model, frame in predictions.items()},
        limitations="Historical adaptive replication; secondary and influence comparisons exploratory/unadjusted. Synthetic outputs are pipeline checks, never empirical evidence.")
    write_new(output / "report.json", result)
    return result


def synthetic_daily():
    dates = pd.date_range("2019-12-01", "2026-10-31", tz="UTC")
    rng = np.random.default_rng(123)
    noise = rng.normal(0, .3, len(dates))
    state = np.zeros(len(dates))
    for i in range(1, len(dates)):
        state[i] = .65 * state[i-1] + noise[i]
    daily = pd.DataFrame(dict(date=dates, rv=np.exp(-7 + state), valid_day=True, reasons=""))
    # A synthetic past gap tests causal EWMA restarts and January eligibility.
    gap = daily["date"].eq(pd.Timestamp("2025-12-24", tz="UTC"))
    daily.loc[gap, ["rv", "valid_day", "reasons"]] = [np.nan, False, "synthetic_gap_only"]
    return daily


def load_synthetic_replay(root, run_id, spec):
    directory = root / "reports" / safe_id(run_id)
    source = json.loads((directory / "synthetic-fixture.json").read_text(encoding="utf-8"))
    if source.get("data_kind") != "synthetic_test_only" or source["fixture_sha256"] != digest(directory / "synthetic_daily.parquet"):
        raise ValueError("Replay requires a checksum-verified synthetic fixture, never a market-data substitute.")
    return pd.read_parquet(directory / "synthetic_daily.parquet")


def access_marker(root, registration):
    if not isinstance(registration, RegisteredHoldout):
        raise ValueError("Verified registration context is required before any holdout access.")
    directory = root / "reports" / "holdout-access"
    marker = directory / (registration.manifest["registration_id"] + ".json")
    evidence = registration.evidence
    if marker.exists():
        old = json.loads(marker.read_text(encoding="utf-8"))
        if old["registration"] != evidence:
            raise ValueError("Existing first access is bound to different registration evidence.")
        first_access = pd.Timestamp(old["first_access_at_utc"])
        if first_access.tzinfo is None or not pd.Timestamp(evidence["registered_at_utc"]) <= first_access <= pd.Timestamp.now(tz="UTC"):
            raise ValueError("First-access marker does not follow independently timestamped registration.")
    else:
        if list((root / "data/raw").rglob("ETHUSDT-5m-2026-*.zip")):
            raise ValueError("An unmarked 2026 cache already exists; audit prior access instead of backdating a marker.")
        now = pd.Timestamp.now(tz="UTC")
        if pd.Timestamp(evidence["registered_at_utc"]) > now:
            raise ValueError("Registration must precede first access.")
        write_new(marker, dict(registration=evidence, first_access_at_utc=now.isoformat()))
    return marker


def combine_candles(anchor, raw, first, stop):
    anchor = anchor.copy()
    if len(anchor) != 1 or not anchor["bar_valid"].all() or not anchor["timestamp_unit"].eq("us").all():
        raise ValueError("The accepted December-2025 microsecond preceding close is required.")
    if not anchor["open_time"].eq(first - pd.Timedelta(minutes=5)).all():
        raise ValueError("The first target requires the immediately preceding five-minute close.")
    anchor["in_archive_range"] = anchor["in_archive_range"].eq(True)
    bars, issues, quality = check_bars(pd.concat([anchor, raw], ignore_index=True), first, stop)
    return bars, realized_variance(bars, first, stop), issues, quality


def load_real_data(root, registration, offline, raw_output):
    marker = access_marker(root, registration)
    # These are the accepted, registration-pinned pre-2026 files only.
    history = pd.read_parquet(root / "data/processed/m5-final/daily.parquet")
    expected = pd.date_range("2019-12-01", "2025-12-31", tz="UTC")
    if not pd.DatetimeIndex(history["date"]).equals(expected):
        raise ValueError("Accepted pre-holdout history must retain the full calendar through December 2025.")
    anchor = pd.read_parquet(root / "data/processed/m5-final/bars.parquet", filters=[("open_time", "==", pd.Timestamp("2025-12-31 23:55", tz="UTC"))])
    request = SimpleNamespace(request_interval_seconds=1., maximum_attempts=5, connect_timeout_seconds=10, read_timeout_seconds=60)
    downloader = Downloader(root / "data/raw/binance/spot/ETHUSDT/5m/holdout-2026-jan-oct", request, offline)
    terms = downloader.snapshot_terms()
    frames, entries, units = [], [], []
    for month in range(1, 11):
        archive = HoldoutArchive(f"2026-{month:02d}", "monthly")
        path, entry = downloader.fetch(archive)
        if entry["timestamp_unit"] != "us" or entry["url"] != archive.url:
            raise ValueError("Holdout cache manifest unit/URL disagrees with the fixed archive.")
        frame = read_archive(path, archive, entry["sha256"])
        if not frame["in_archive_range"].all() or frame["open_time"].isna().any():
            raise ValueError("Explicit microsecond timestamps do not match the requested archive calendar.")
        units.append(dict(filename=archive.filename, declared_unit="us", rows=len(frame),
            first_raw_open=str(frame["raw_open_time"].iloc[0]), last_raw_open=str(frame["raw_open_time"].iloc[-1]),
            first_open=frame["open_time"].min(), last_open=frame["open_time"].max()))
        frames.append(frame)
        entries.append(entry)
    first, stop = pd.Timestamp("2026-01-01", tz="UTC"), pd.Timestamp("2026-11-01", tz="UTC")
    bars, daily, issues, quality = combine_candles(anchor, pd.concat(frames, ignore_index=True), first, stop)
    raw_output.mkdir(parents=True)
    save_table(bars.reset_index(), raw_output / "bars.parquet", BAR_FIELDS)
    save_table(daily, raw_output / "daily_quality.parquet", DAILY_FIELDS)
    save(issues, raw_output, "bar_issues")
    save(pd.DataFrame(units), raw_output, "timestamp_units")
    write_new(raw_output / "inputs.json", dict(registration=registration.evidence, first_access_marker=str(marker),
        archives=entries, terms=terms, quality=quality, acquisition=downloader.counts))
    return pd.concat([history, daily], ignore_index=True)


def safe_id(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", value):
        raise ValueError("Use a simple fresh run identifier.")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["synthetic", "real"], required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--offline", action="store_true", help="No market downloads; real mode still verifies GitHub registration online.")
    parser.add_argument("--replay-run", help="A previous synthetic fixture run, never a real holdout input.")
    args = parser.parse_args(argv)
    output = None
    try:
        spec = load_spec(ROOT / "configs/next-evaluation.toml")
        verify_m5(ROOT)
        output = ROOT / "reports" / safe_id(args.run_id)
        if output.exists():
            raise FileExistsError("Use a fresh run ID; prior outputs are never overwritten.")
        if args.mode == "real":
            if args.replay_run:
                raise ValueError("Real execution cannot consume a synthetic replay.")
            # Receipt verification precedes all holdout file reads/downloads and markers.
            registration = verify_receipt(ROOT, args.manifest, args.receipt)
            raw_output = ROOT / "data/processed" / safe_id(args.run_id)
            if raw_output.exists():
                raise FileExistsError("Processed output exists; use a fresh run ID.")
            daily = load_real_data(ROOT, registration, args.offline, raw_output)
            result = run_daily(daily, spec, output, "verified_real_holdout")
        else:
            if args.manifest or args.receipt:
                raise ValueError("Synthetic mode is not a registration or a way to unlock the real holdout.")
            daily = load_synthetic_replay(ROOT, args.replay_run, spec) if args.replay_run else synthetic_daily()
            result = run_daily(daily, spec, output, "synthetic_test_only")
            save(daily, output, "synthetic_daily")
            write_new(output / "synthetic-fixture.json", dict(data_kind="synthetic_test_only", fixture_sha256=digest(output / "synthetic_daily.parquet")))
        print(json.dumps(dict(status=result["status"], data_kind=result["data_kind"], gates=result["gates"],
            monthly_refits=result.get("monthly_refits"), output=str(output)), indent=2))
        return 0 if result["status"] == "passed" else 2
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError, zipfile.BadZipFile, np.linalg.LinAlgError) as error:
        if output is not None and output.is_dir() and not (output / "report.json").exists():
            write_new(output / "failure.json", dict(status="stopped", metrics_withheld=True, error=str(error)))
        print(f"Historical holdout stopped: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
