"""Read and validate saved training-only correlations without research imports."""

from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd

from artifacts import ArtifactError, ROOT, file_sha, safe_run

CORRELATION_RUN = "har-training-correlations"
VARIABLES = ["rv_1d", "rv_7d", "rv_30d", "next_day_rv"]
LABELS = {
    "rv_1d": "HAR 1-day RV",
    "rv_7d": "HAR 7-day mean RV",
    "rv_30d": "HAR 30-day mean RV",
    "next_day_rv": "Next-day RV (target)",
}
START, END = "2020-01-01", "2022-12-31"


def reproduction_command():
    return (
        "$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'\n"
        "$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')\n"
        "& $projectPython scripts/build_training_correlations.py --source-run m1-development --run-id training-correlations-rebuilt\n"
        "$env:ETH_VOLATILITY_CORRELATION_RUN = 'training-correlations-rebuilt'"
    )


class CorrelationArtifactError(ArtifactError):
    def __init__(self, message):
        super().__init__(message)
        self.command = reproduction_command()


def correlation_key(root=ROOT, run=CORRELATION_RUN):
    directory = Path(root) / "reports" / safe_run(run)
    return tuple((name, (directory / name).stat().st_mtime_ns, (directory / name).stat().st_size)
        if (directory / name).is_file() else (name, None, None)
        for name in ["report.json", "report.sha256", "sample.parquet", "eligibility.parquet"])


def strongest(matrix):
    """Largest absolute association, preserving the signed coefficient and fixed ties."""
    pairs = [(left, right, float(matrix.loc[left, right]))
             for i, left in enumerate(VARIABLES[:3]) for right in VARIABLES[i + 1:3]]
    targets = [(name, VARIABLES[-1], float(matrix.loc[name, VARIABLES[-1]])) for name in VARIABLES[:3]]
    return {"predictor_pair": max(pairs, key=lambda row: abs(row[2])),
            "target_association": max(targets, key=lambda row: abs(row[2]))}


def exclusion_tables(ledger):
    """Mutually exclusive counts and annual coverage from the saved eligibility flags."""
    invalid = ~ledger["valid_day"]
    history = ~ledger["origin_eligible"]
    categories = pd.DataFrame({"Exclusion category": ["Invalid target only", "Incomplete prior history only", "Both reasons"],
        "Dates": [int((invalid & ~history).sum()), int((history & ~invalid).sum()), int((invalid & history).sum())]})
    annual = []
    for year, group in ledger.groupby(ledger["target_date"].dt.year):
        annual.append({"Target year": int(year), "Calendar dates": len(group), "Included": int(group["included"].sum()),
            "Excluded": int((~group["included"]).sum()), "Invalid targets": int((~group["valid_day"]).sum()),
            "Incomplete prior history": int((~group["origin_eligible"]).sum())})
    return categories, pd.DataFrame(annual)


@dataclass
class Correlations:
    report: dict
    sample: pd.DataFrame
    eligibility: pd.DataFrame

    def matrix(self, method):
        if method not in {"pearson", "spearman"}:
            raise ValueError("Choose Pearson or Spearman.")
        return pd.DataFrame(self.report["matrices"][method], index=VARIABLES, columns=VARIABLES)


def load_correlations(root=ROOT, run=CORRELATION_RUN):
    directory = Path(root) / "reports" / safe_run(run)
    names = ["report.json", "report.sha256", "sample.parquet", "eligibility.parquet"]
    for name in names:
        if not (directory / name).is_file():
            raise CorrelationArtifactError(f"Missing saved correlation artifact: reports/{run}/{name}")
    try:
        if file_sha(directory / "report.json") != (directory / "report.sha256").read_text(encoding="utf-8").strip():
            raise ValueError("Correlation report SHA-256 mismatch.")
        report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
        if (report["schema_version"], report["scope"], report["target_start"], report["target_end"], report["variables"]) != (
                1, "training_only", START, END, VARIABLES):
            raise ValueError("Correlation artifact must use the fixed 2020-2022 training scope.")
        for name in ["sample.parquet", "eligibility.parquet"]:
            if file_sha(directory / name) != report["files_sha256"][name]:
                raise ValueError(f"Correlation artifact SHA-256 mismatch: {name}")
        sample = pd.read_parquet(directory / "sample.parquet")
        ledger = pd.read_parquet(directory / "eligibility.parquet")
        calendar = pd.date_range(START, END, tz="UTC")
        if not pd.DatetimeIndex(ledger["target_date"]).equals(calendar):
            raise ValueError("Correlation eligibility must preserve all training calendar dates.")
        selected = pd.DatetimeIndex(ledger.loc[ledger["included"], "target_date"])
        if not ledger["included"].equals((ledger["valid_day"] & ledger["origin_eligible"]).rename("included")):
            raise ValueError("Correlation eligibility changed from complete target/prior-30-day rules.")
        expected_reasons = [";".join(reason for reason, failed in [
            ("invalid_target_day", not target), ("incomplete_prior_30_calendar_days", not origin)] if failed)
            for target, origin in zip(ledger["valid_day"], ledger["origin_eligible"], strict=True)]
        if ledger["exclusion_reason"].tolist() != expected_reasons:
            raise ValueError("Saved correlation exclusion reasons disagree with eligibility flags.")
        if (report["invalid_target_n"], report["incomplete_origin_n"]) != (
                int((~ledger["valid_day"]).sum()), int((~ledger["origin_eligible"]).sum())):
            raise ValueError("Saved correlation exclusion counts disagree with eligibility records.")
        if not pd.DatetimeIndex(sample["target_date"]).equals(selected):
            raise ValueError("The two matrices must use the same complete dated rows.")
        if (len(sample), len(ledger), int((~ledger["included"]).sum())) != (
                report["included_n"], report["calendar_n"], report["excluded_n"]):
            raise ValueError("Correlation sample counts disagree.")
        if len(sample) < 3 or not np.isfinite(sample[VARIABLES]).all().all() or sample[VARIABLES].lt(0).any().any():
            raise ValueError("Correlation sample requires finite nonnegative complete cases.")
        for column, offset in [("logical_cutoff", 0), ("feature_date", -1), ("label_end", 1)]:
            if not sample[column].equals((sample["target_date"] + pd.Timedelta(days=offset)).rename(column)):
                raise ValueError("Correlation target/forecast alignment changed.")
        if not sample["max_source_bar_end"].eq(sample["logical_cutoff"]).all():
            raise ValueError("Correlation predictors exceed their forecast cutoff.")
        if (sample["target_date"].min().strftime("%Y-%m-%d"), sample["target_date"].max().strftime("%Y-%m-%d")) != (
                report["first_included_target"], report["last_included_target"]):
            raise ValueError("Correlation sample date bounds disagree.")
        result = Correlations(report, sample, ledger)
        for method in ["pearson", "spearman"]:
            matrix = result.matrix(method)
            values = sample[VARIABLES] if method == "pearson" else sample[VARIABLES].rank(method="average")
            expected = values.corr(method="pearson")
            if not np.isfinite(matrix).all().all() or not np.allclose(matrix, expected, atol=1e-12, rtol=1e-12):
                raise ValueError(f"Saved {method} matrix disagrees with its common sample.")
        return result
    except (KeyError, ValueError, TypeError, OSError) as error:
        raise CorrelationArtifactError(f"Invalid saved training correlations: {error}") from error
