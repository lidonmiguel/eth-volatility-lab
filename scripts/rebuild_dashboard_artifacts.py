"""Reconstruct the opened study's dashboard evidence from pinned archives, without retuning.

This independent reproduction uses the original frozen code and settings. It does
not recreate historical run metadata, issue a new preregistration, or overwrite a run.
"""

import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))

from artifacts import PROTOCOL_ID, load_evidence, safe_run
from eth_volatility_lab.acquisition import Archive, Downloader, read_archive, sha256_file, write_json
from eth_volatility_lab.baselines import ewma, persistence
from eth_volatility_lab.comparison import calendar_blocks, paired_block_bootstrap
from eth_volatility_lab.har import walk_forward_har
from eth_volatility_lab.m2 import save_frame
from eth_volatility_lab.m3 import eligibility_audit
from eth_volatility_lab.m4 import PAIRS, add_tree_scores, metric_tables
from eth_volatility_lab.m5 import (FinalArchive, aggregate, bootstrap_tables, final_inference,
    quality_gates, records, verify_protocol)
from eth_volatility_lab.quality import check_bars, realized_variance
from eth_volatility_lab.schemas import PREDICTION_FIELDS, save_table
from eth_volatility_lab.tree import walk_forward_tree


def source_entries(path):
    manifest = json.loads(path.read_text(encoding="utf-8"))
    expected = [Archive("2019-11-30", "daily")]
    expected += [Archive(month.strftime("%Y-%m"), "monthly") for month in pd.date_range("2019-12-01", "2024-12-01", freq="MS")]
    expected += [FinalArchive(f"2025-{month:02d}", "monthly") for month in range(1, 13)]
    entries = manifest["archives"]
    if len(entries) != 74 or len({row["filename"] for row in entries}) != 74:
        raise ValueError("The source configuration must contain exactly the accepted 74 unique archives.")
    for archive, row in zip(expected, entries, strict=True):
        if (row["filename"], row["kind"], row["url"], row["timestamp_unit"]) != (
                archive.filename, archive.kind, archive.url, archive.timestamp_unit):
            raise ValueError("Source scope/order/URL/units differ from the fixed experiment.")
        digest = row["sha256"]
        if len(digest) != 64 or any(character not in "0123456789abcdef" for character in digest):
            raise ValueError("Every accepted source must have a lowercase SHA-256 checksum.")
    return list(zip(expected, entries, strict=True))


def accepted_source(archive, entry, downloader):
    path, observed = downloader.fetch(archive)
    if observed["sha256"] != entry["sha256"]:
        raise ValueError(f"Upstream/cached bytes changed since the accepted study: {archive.filename}. No model was retuned.")
    return read_archive(path, archive, entry["sha256"])


def final_anchor(bars):
    anchor = bars.loc[[pd.Timestamp("2024-12-31 23:55", tz="UTC")]].reset_index()
    if len(anchor) != 1 or not anchor["bar_valid"].all():
        raise ValueError("The preceding development close must be valid.")
    # The full development grid contains nulls; normalize the sliced object flag
    # before concatenating it with boolean final-archive flags.
    anchor["in_archive_range"] = anchor["in_archive_range"].eq(True)
    return anchor


def forecasts(daily, start, end, models, final):
    executed = pd.Timestamp.now(tz="UTC")
    har, har_fits, _ = walk_forward_har(daily, start, end, executed_at=executed, final_test=final)
    tree, tree_fits, _ = walk_forward_tree(daily, start, end, models["tree_parameters"], executed, final_test=final)
    expected_fits = 12 if final else 24
    if len(har_fits) != expected_fits or len(tree_fits) != expected_fits or not har_fits["status"].eq("fitted").all() or not tree_fits["status"].eq("fitted").all():
        raise ValueError("A frozen-model fit failed; no dates or candidates may be silently removed.")
    return dict(persistence=persistence(daily, start, end, executed_at=executed),
        ewma=ewma(daily, start, end, models["ewma_decay"], executed_at=executed), har=har, tree=tree)


def development_artifacts(daily, models, output):
    prediction = forecasts(daily, "2023-01-01", "2024-12-31", models, False)
    paired = add_tree_scores(daily, prediction)
    metrics, differences = metric_tables(paired)
    intervals, block_audit = [], []
    for candidate, baseline in PAIRS:
        comparison = f"{candidate}_minus_{baseline}"
        losses = paired.copy()
        losses["delta_qlike"] = paired[f"{candidate}_qlike"] - paired[f"{baseline}_qlike"]
        losses["delta_mae_pp"] = paired[f"{candidate}_mae_pp"] - paired[f"{baseline}_mae_pp"]
        for length in [7, 14, 30]:
            interval, _, starts, covered = paired_block_bootstrap(losses, length, 2000, 42)
            interval["comparison"] = comparison
            intervals.append(interval)
            if comparison == "ewma_minus_persistence":
                dates = pd.DatetimeIndex(paired.loc[paired["scored"], "target_date"])
                _, positions = calendar_blocks(dates, length)
                assert all((np.diff(dates[row].asi8) == pd.Timedelta(days=1).value).all() for row in positions)
                block_audit.append(dict(block_days=length, candidate_blocks=len(starts), covered_n=len(covered), no_gap_bridges=True))
    intervals = pd.concat(intervals, ignore_index=True)
    eligibility, _ = eligibility_audit(paired, prediction)
    eligibility.loc[eligibility["model"].eq("tree"), "own_requirement"] = "30 preceding complete days, all eight finite predictors, and a valid monthly fit"
    for name, frame in [("common_metrics", metrics), ("paired_differences", differences), ("paired_block_intervals", intervals)]:
        save_frame(frame, output / name)
    return dict(metrics=records(metrics), differences=records(differences), bootstrap=records(intervals),
        selected_parameters=models["tree_parameters"], frozen_ewma_decay=models["ewma_decay"],
        eligibility=records(eligibility), block_audit=block_audit, sample_change_from_m3=False)


def final_artifacts(daily, models, protocol, protocol_path, quality, output):
    prediction = forecasts(daily, "2025-01-01", "2025-12-31", models, True)
    final_daily = daily.loc[daily["date"].dt.year.eq(2025)].reset_index(drop=True)
    gates = quality_gates(final_daily, prediction["persistence"])
    if not gates["passed"]:
        raise ValueError("Frozen final quality gates failed; comparison stopped.")
    for model, frame in prediction.items():
        save_table(frame, output / f"{model}_predictions.parquet", PREDICTION_FIELDS)
    paired = add_tree_scores(daily, prediction)
    metrics, differences = aggregate(paired)
    intervals, _ = bootstrap_tables(paired)
    eligibility, _ = eligibility_audit(paired, prediction)
    eligibility.loc[eligibility["model"].eq("tree"), "own_requirement"] = "30 complete preceding days, eight finite predictors and successful monthly fit"
    for name, frame in [("common_metrics", metrics), ("paired_daily_losses", paired), ("paired_block_intervals", intervals)]:
        save_frame(frame, output / name)
    subgroup = paired.loc[paired["scored"] & paired["rv"].ge(models["initial_training_rv_p90"])]
    subgroup_metrics, _ = metric_tables(subgroup)
    save_frame(subgroup_metrics.assign(inference_role="exploratory_training_p90_subgroup"), output / "extreme_subgroup_metrics")
    return dict(protocol_id=protocol["protocol_id"], protocol_sha256=sha256_file(protocol_path), config=protocol["config"],
        gates=gates, quality=quality, metrics=records(metrics), differences=records(differences), intervals=records(intervals),
        inference=final_inference(differences, intervals), extreme_threshold_rv=models["initial_training_rv_p90"],
        extreme_common_n=len(subgroup), clipping={name:int(frame["raw_variance_forecast"].lt(1e-12).sum()) for name,frame in prediction.items()},
        eligibility=records(eligibility), exclusions=paired.loc[~paired["scored"], "target_date"].dt.strftime("%Y-%m-%d").tolist())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Use accepted cached archives without network requests.")
    parser.add_argument("--cache-root", type=Path, default=ROOT / "data/raw/binance/spot/ETHUSDT/5m")
    parser.add_argument("--development-run", default="m4-validation-reviewed")
    parser.add_argument("--final-run", default="m5-final")
    args = parser.parse_args(argv)
    try:
        protocol_path = ROOT / f"protocols/{PROTOCOL_ID}/protocol.json"
        protocol, models = verify_protocol(ROOT, protocol_path, ROOT / "configs/m5.toml")
        source_path = ROOT / "configs/source-checksums.json"
        entries = source_entries(source_path)
        dev_output = ROOT / "reports" / safe_run(args.development_run)
        final_output = ROOT / "reports" / safe_run(args.final_run)
        if dev_output == final_output or dev_output.exists() or final_output.exists():
            raise FileExistsError("Choose two fresh report run IDs; existing evidence is never overwritten.")
        config = SimpleNamespace(**protocol["config"])
        development = Downloader(args.cache_root.resolve(), config, args.offline)
        final = Downloader(args.cache_root.resolve() / "final-2025", config, args.offline)
        development.snapshot_terms()
        final.snapshot_terms()
        raw_development, raw_final = [], []
        for number, (archive, entry) in enumerate(entries, 1):
            print(f"[{number}/74] Verifying accepted source {archive.filename}", flush=True)
            frame = accepted_source(archive, entry, final if archive.timestamp_unit == "us" else development)
            (raw_final if archive.timestamp_unit == "us" else raw_development).append(frame)
        first, boundary, stop = (pd.Timestamp(value, tz="UTC") for value in ["2019-12-01", "2025-01-01", "2026-01-01"])
        bars, _, _ = check_bars(pd.concat(raw_development, ignore_index=True), first, boundary)
        daily_development = realized_variance(bars, first, boundary)
        anchor = final_anchor(bars)
        final_bars, _, quality = check_bars(pd.concat([anchor, *raw_final], ignore_index=True), boundary, stop)
        daily = pd.concat([daily_development, realized_variance(final_bars, boundary, stop)], ignore_index=True)
        dev_output.mkdir(parents=True)
        final_output.mkdir(parents=True)
        metadata = dict(reconstruction="Independent reproduction of an already-opened test; not a new preregistration or historical run metadata.",
            protocol_id=PROTOCOL_ID, source_manifest_sha256=sha256_file(source_path))
        write_json(dev_output / "report.json", {**development_artifacts(daily_development, models, dev_output), **metadata})
        write_json(final_output / "report.json", {**final_artifacts(daily, models, protocol, protocol_path, quality, final_output), **metadata})
        # A reconstruction is accepted only if every dashboard numerical digest matches the original evidence.
        loaded = load_evidence(ROOT, args.final_run, args.development_run)
        print(json.dumps(dict(status="accepted_evidence_reproduced", paired_final_dates=len(loaded.daily),
            development_run=args.development_run, final_run=args.final_run,
            network_requests=development.counts["network_requests"] + final.counts["network_requests"],
            cache_hits=development.counts["cache_hits"] + final.counts["cache_hits"]), indent=2), flush=True)
        return 0
    except Exception as error:
        print(f"Dashboard reconstruction failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
