"""Build training-only HAR correlation evidence from an accepted local M1 snapshot."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))

from artifacts import PROTOCOL_ID, safe_run
from correlations import CORRELATION_RUN, END, START, VARIABLES, load_correlations, strongest
from eth_volatility_lab.acquisition import sha256_file, write_json
from eth_volatility_lab.har import COMPONENTS, daily_calendar, har_features
from eth_volatility_lab.m2 import verified_source
from eth_volatility_lab.m5 import verify_protocol


def training_sample(daily):
    """Use only target dates 2020-2022 and preceding December-2019 warm-up."""
    first, last = pd.Timestamp(START, tz="UTC"), pd.Timestamp(END, tz="UTC")
    # Preserve the original HAR rolling arithmetic's full December warm-up.
    warmup = pd.Timestamp("2019-12-01", tz="UTC")
    history = daily.loc[daily["date"].between(warmup, last)].copy()
    calendar = daily_calendar(history).reindex(pd.date_range(warmup, last, tz="UTC"))
    calendar.index.name = "date"
    calendar["valid_day"] = calendar["valid_day"].eq(True)
    calendar["rv"] = calendar["rv"].where(calendar["valid_day"])
    features = har_features(calendar.reset_index())
    rows = features.merge(calendar[["rv", "valid_day"]].reset_index(),
        left_on="target_date", right_on="date", how="left", validate="one_to_one")
    rows = rows.loc[rows["target_date"].between(first, last)].copy()
    rows["next_day_rv"] = rows["rv"]
    rows["label_end"] = rows["target_date"] + pd.Timedelta(days=1)
    rows["included"] = rows["origin_eligible"] & rows["valid_day"] & np.isfinite(rows[VARIABLES]).all(axis=1)
    rows["exclusion_reason"] = [";".join(reason for reason, failed in [
        ("invalid_target_day", not target), ("incomplete_prior_30_calendar_days", not origin)] if failed)
        for target, origin in zip(rows["valid_day"], rows["origin_eligible"], strict=True)]
    sample = rows.loc[rows["included"], ["target_date", "logical_cutoff", "feature_date", "max_source_bar_end", "label_end", *VARIABLES]].reset_index(drop=True)
    ledger = rows[["target_date", "valid_day", "origin_eligible", "included", "exclusion_reason"]].reset_index(drop=True)
    if len(sample) < 3 or sample[VARIABLES].nunique().lt(2).any():
        raise ValueError("At least three complete rows and nonconstant variables are required.")
    assert COMPONENTS == VARIABLES[:3]
    return sample, ledger


def matrices(sample):
    """Spearman is Pearson of average ranks, including tied/zero observations."""
    values = sample[VARIABLES]
    if not np.isfinite(values).all().all():
        raise ValueError("Both matrices require identical complete rows; no pairwise deletion.")
    return {"pearson": values.corr(method="pearson"),
            "spearman": values.rank(method="average").corr(method="pearson")}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-run", default="m1-development")
    parser.add_argument("--run-id", default=CORRELATION_RUN)
    args = parser.parse_args(argv)
    try:
        output = ROOT / "reports" / safe_run(args.run_id)
        if output.exists():
            raise FileExistsError("Existing correlation evidence is preserved; choose a fresh --run-id.")
        protocol, _ = verify_protocol(ROOT, ROOT / f"protocols/{PROTOCOL_ID}/protocol.json", ROOT / "configs/m5.toml")
        processed, snapshot, _ = verified_source(ROOT, args.source_run)
        daily = pd.read_parquet(processed / "daily.parquet", columns=["date", "rv", "valid_day"], filters=[
            ("date", ">=", pd.Timestamp("2019-12-01", tz="UTC")), ("date", "<=", pd.Timestamp(END, tz="UTC"))])
        sample, ledger = training_sample(daily)
        result = matrices(sample)
        output.mkdir(parents=True)
        sample.to_parquet(output / "sample.parquet", index=False)
        ledger.to_parquet(output / "eligibility.parquet", index=False)
        report = dict(schema_version=1, scope="training_only", target_start=START, target_end=END,
            variables=VARIABLES, calendar_n=len(ledger), included_n=len(sample), excluded_n=int((~ledger["included"]).sum()),
            first_included_target=str(sample["target_date"].min().date()), last_included_target=str(sample["target_date"].max().date()),
            invalid_target_n=int((~ledger["valid_day"]).sum()), incomplete_origin_n=int((~ledger["origin_eligible"]).sum()),
            source=snapshot, frozen_m5_code_sha256=protocol["code_sha256"],
            har_features_sha256=sha256_file(ROOT / "src/eth_volatility_lab/har.py"),
            generated_at_actual_utc=pd.Timestamp.now(tz="UTC").isoformat(),
            matrices={method: frame.to_numpy().tolist() for method, frame in result.items()},
            strongest={method: strongest(frame) for method, frame in result.items()},
            files_sha256={name: sha256_file(output / name) for name in ["sample.parquet", "eligibility.parquet"]},
            interpretation="Nested calendar windows share observations. Marginal association is not incremental forecast value; no feature selection or new evaluation data.")
        write_json(output / "report.json", report)
        (output / "report.sha256").write_text(sha256_file(output / "report.json") + "\n", encoding="utf-8")
        load_correlations(ROOT, args.run_id)
        print(json.dumps({key: report[key] for key in ["included_n", "excluded_n", "first_included_target", "last_included_target", "strongest"]}, indent=2))
        return 0
    except (ValueError, OSError, KeyError) as error:
        print(f"Correlation build stopped: {error}", file=sys.stderr)
        print("Requires an accepted local M1 development snapshot; see docs/reproduction.md. No download or model fit is performed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
