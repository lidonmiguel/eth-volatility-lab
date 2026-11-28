"""Read and verify saved research artifacts; no pipeline or model imports."""

from dataclasses import dataclass
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_ID = "m5-20261105T095723703934Z"
FINAL_RUN = "m5-final"
DEVELOPMENT_RUN = "m4-validation-reviewed"
REPORT_FIELDS = {
    "final": ["protocol_id", "protocol_sha256", "config", "gates", "quality", "metrics", "differences",
        "intervals", "inference", "extreme_threshold_rv", "extreme_common_n", "clipping", "eligibility", "exclusions"],
    "development": ["metrics", "differences", "bootstrap", "selected_parameters", "frozen_ewma_decay",
        "eligibility", "block_audit", "sample_change_from_m3"],
}
TABLES = {
    "final": ["paired_daily_losses", "common_metrics", "paired_block_intervals", "har_predictions",
        "persistence_predictions", "extreme_subgroup_metrics"],
    "development": ["common_metrics", "paired_differences", "paired_block_intervals"],
}
BLOCK_DAYS = (7, 14, 30)
PERIODS = {"overall": "Full year", "2025-Q1": "Q1", "2025-Q2": "Q2", "2025-Q3": "Q3", "2025-Q4": "Q4"}
COMPARATORS = {"persistence": "Persistence", "ewma": "EWMA", "tree": "Tree"}
DOCS = {
    "2026-results": ("Registered 2026 historical holdout results", "docs/2026-holdout-results.md"),
    "next-protocol": ("Additional historical holdout protocol (finalized)", "docs/next-evaluation-protocol.md"),
    "next-registration": ("Historical holdout registration steps", "docs/next-evaluation-registration.md"),
    "improvement-1": ("Training correlations and next protocol", "docs/improvement-1-results.md"),
    "m5-results": ("M5 final results", "docs/m5-results.md"),
    "final-protocol": ("Accepted final-test protocol", "docs/final-test-protocol.md"),
    "methodology": ("Experimental methodology", "docs/methodology.md"),
    "reproduction": ("Exact reproduction instructions", "docs/reproduction.md"),
    "roadmap": ("Project roadmap", "docs/roadmap.md"),
    "m4-results": ("M4 development results", "docs/m4-results.md"),
    "requirements": ("Requirements and data-use conditions", "docs/requirements.md"),
}


def digest_json(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def digest_table(frame):
    columns = [c for c in frame if c not in {"executed_at", "fit_seconds", "prediction_seconds"}]
    return hashlib.sha256(frame[columns].to_json(orient="split", date_format="iso", date_unit="ns",
        double_precision=15).encode()).hexdigest()


def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def report_digest(report, stage):
    return digest_json({key: report[key] for key in REPORT_FIELDS[stage]})


def safe_run(run):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", run):
        raise ValueError("Artifact run IDs must be simple local directory names.")
    return run


def reproduction_command(root, stage):
    """A fresh external run, never an action performed by the viewer."""
    def fresh(stem):
        for suffix in range(1, 1000):
            value = f"{stem}-{suffix}"
            if not (root / "reports" / value).exists():
                return value
        raise ValueError("Choose a fresh reproduction run ID in reports/.")
    prefix = "$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'\n" + \
        "$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')\n" + \
        "$env:OMP_NUM_THREADS = '1'\n$env:OPENBLAS_NUM_THREADS = '1'\n"
    development_run, final_run = fresh("m6-rebuild-development"), fresh("m6-rebuild-final")
    commands = f"& $projectPython scripts/rebuild_dashboard_artifacts.py --development-run {development_run} --final-run {final_run}\n" + \
        f"$env:ETH_VOLATILITY_DEVELOPMENT_RUN = '{development_run}'\n" + \
        f"$env:ETH_VOLATILITY_FINAL_RUN = '{final_run}'"
    return prefix + commands


class ArtifactError(ValueError):
    def __init__(self, message, stage="final", root=ROOT):
        super().__init__(message)
        self.command = reproduction_command(root, stage)


def read_json(path, stage, root):
    if not path.is_file():
        raise ArtifactError(f"Missing saved artifact: {path.relative_to(root).as_posix()}", stage, root)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as error:
        raise ArtifactError(f"Cannot read saved artifact: {path.name}. {error}", stage, root) from error


def read_table(path, stage, root):
    if not path.is_file():
        raise ArtifactError(f"Missing saved artifact: {path.relative_to(root).as_posix()}", stage, root)
    try:
        return pd.read_parquet(path)
    except Exception as error:
        raise ArtifactError(f"Cannot read saved artifact: {path.name}. {error}", stage, root) from error


def artifact_key(root, final_run=FINAL_RUN, development_run=DEVELOPMENT_RUN):
    """Invalidate the memory cache if any evidence file changes or disappears."""
    paths = [root / "dashboard/evidence.json", root / f"protocols/{PROTOCOL_ID}/protocol.json",
        root / f"protocols/{PROTOCOL_ID}/models.json"]
    for stage, run in [("final", safe_run(final_run)), ("development", safe_run(development_run))]:
        paths += [root / "reports" / run / "report.json"]
        paths += [root / "reports" / run / (name + ".parquet") for name in TABLES[stage]]
    from portable import PROJECT, reference_root
    original_manifest = PROJECT / "ci/original-reference.json"
    paths.append(original_manifest)
    if original_manifest.is_file():
        original = json.loads(original_manifest.read_text())
        originals = reference_root()
        paths.extend(originals / name for name in original["files"])
        paths.extend(originals / entry["canonical_path"] for entry in original["files"].values())
        paths.extend(originals / entry["path"] for entry in original["reports"].values())
    return tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size) if path.exists()
        else (str(path), None, None) for path in paths)


@dataclass(frozen=True)
class Evidence:
    report: dict
    protocol: dict
    models: dict
    final: dict
    development_report: dict
    development: dict
    daily: pd.DataFrame
    interval: dict
    mae_interval: dict
    final_run: str
    development_run: str

    def metrics(self, period="overall"):
        frame = self.final["common_metrics"]
        return frame.loc[frame["period"].eq(period) & frame["model"].isin(["har", "persistence"])].set_index("model").loc[["har", "persistence"]]

    def block_interval(self, block_days=7, loss="delta_qlike", comparison="har_minus_persistence"):
        """A saved paired interval; 7 days is primary, 14 and 30 are the pre-declared sensitivities."""
        if block_days not in BLOCK_DAYS:
            raise ValueError("Saved intervals exist only for 7, 14 and 30 day blocks.")
        frame = self.final["paired_block_intervals"]
        rows = frame.loc[frame["comparison"].eq(comparison) & frame["block_days"].eq(block_days) & frame["loss_difference"].eq(loss)]
        if len(rows) != 1:
            raise ValueError(f"Expected one saved {comparison} {loss} interval for {block_days}-day blocks.")
        return rows.iloc[0].to_dict()

    def period_comparison(self, comparator="persistence"):
        """HAR against one saved comparator per 2025 period, from saved common-sample means only."""
        if comparator not in COMPARATORS:
            raise ValueError("Unknown saved comparator.")
        frame = self.final["common_metrics"].set_index(["period", "model"])
        rows = []
        for period, label in PERIODS.items():
            har, other = frame.loc[(period, "har")], frame.loc[(period, comparator)]
            if int(har["n"]) != int(other["n"]):
                raise ValueError("Saved period metrics must share one common sample.")
            rows.append({"Period": label, "Dates": int(har["n"]), "HAR QLIKE": har["mean_qlike"],
                f"{COMPARATORS[comparator]} QLIKE": other["mean_qlike"], "QLIKE difference": har["mean_qlike"] - other["mean_qlike"],
                "HAR MAE (pp)": har["mae_volatility_pp"], f"{COMPARATORS[comparator]} MAE (pp)": other["mae_volatility_pp"],
                "MAE difference (pp)": har["mae_volatility_pp"] - other["mae_volatility_pp"]})
        return pd.DataFrame(rows)


def load_evidence(root=ROOT, final_run=FINAL_RUN, development_run=DEVELOPMENT_RUN, *, require_canonical=False):
    root = Path(root)
    final_run, development_run = safe_run(final_run), safe_run(development_run)
    manifest = read_json(root / "dashboard/evidence.json", "final", root)
    protocol_path = root / f"protocols/{PROTOCOL_ID}/protocol.json"
    model_path = protocol_path.parent / "models.json"
    protocol, models = read_json(protocol_path, "final", root), read_json(model_path, "final", root)
    if file_sha(protocol_path) != manifest["protocol_sha256"] or file_sha(model_path) != manifest["models_sha256"]:
        raise ArtifactError("Frozen protocol or model specification failed its SHA-256 integrity check.", root=root)
    reports, tables = {}, {}
    from portable import reference_root, verify_report, verify_table
    check_original_cells = bool(os.environ.get("ETH_VOLATILITY_ORIGINAL_ROOT")) or reference_root().is_dir()
    for stage, run in [("final", final_run), ("development", development_run)]:
        directory = root / "reports" / run
        report = read_json(directory / "report.json", stage, root)
        try:
            matches = report_digest(report, stage) == manifest[stage]["report"]
        except (KeyError, ValueError):
            matches = False
        if not matches and require_canonical:
            raise ArtifactError(f"Saved {stage} report differs from the accepted numerical evidence. Canonical identity required.", stage, root)
        if not matches or check_original_cells:
            try:
                verify_report(root, stage, report)
            except (OSError, ValueError, KeyError, AssertionError) as error:
                raise ArtifactError(f"Saved {stage} report differs from the accepted numerical evidence: {error}", stage, root) from error
        reports[stage], tables[stage] = report, {}
        for name in TABLES[stage]:
            frame = read_table(directory / (name + ".parquet"), stage, root)
            canonical_match = digest_table(frame) == manifest[stage][name]
            if not canonical_match and require_canonical:
                raise ArtifactError(f"Saved {stage}/{name} differs from the accepted numerical evidence. Canonical identity required.", stage, root)
            if not canonical_match or check_original_cells:
                reference_run = FINAL_RUN if stage == "final" else DEVELOPMENT_RUN
                try:
                    verify_table(root, f"reports/{reference_run}/{name}.parquet", frame, directory / (name + ".parquet"))
                except (OSError, ValueError, KeyError, AssertionError) as error:
                    raise ArtifactError(f"Saved {stage}/{name} differs from the accepted numerical evidence: {error}", stage, root) from error
            tables[stage][name] = frame
    try:
        daily, interval, mae_interval = validate_evidence(reports["final"], protocol, tables["final"], models)
    except (ValueError, KeyError, AssertionError) as error:
        raise ArtifactError(f"Saved final evidence failed its date/unit/metric contract: {error}", root=root) from error
    return Evidence(reports["final"], protocol, models, tables["final"], reports["development"],
        tables["development"], daily, interval, mae_interval, final_run, development_run)


def validate_evidence(report, protocol, tables, models):
    if report["protocol_id"] != PROTOCOL_ID or report["config"] != protocol["config"]:
        raise ValueError("Protocol linkage does not match the frozen final comparison.")
    ledger = tables["paired_daily_losses"]
    dates = pd.DatetimeIndex(ledger["target_date"])
    expected = pd.date_range("2025-01-01", "2025-12-31", tz="UTC")
    if not dates.equals(expected) or not ledger["scored"].all() or not ledger["valid_target"].all():
        raise ValueError("The final sample must be the saved 365 paired UTC dates.")
    if report["gates"]["common_scored_days"] != len(ledger) or not report["gates"]["passed"]:
        raise ValueError("Final sample coverage does not match the saved quality gates.")
    daily = pd.DataFrame({"target_date": ledger["target_date"], "observed": 100 * np.sqrt(ledger["rv"]),
        "extreme": ledger["rv"].ge(models["initial_training_rv_p90"]), "date_label": dates.strftime("%Y-%m-%d")})
    if not np.isfinite(daily["observed"]).all():
        raise ValueError("Observed daily volatility must be finite.")
    metrics = tables["common_metrics"]
    for model in ["har", "persistence"]:
        forecast = tables[model + "_predictions"]
        if not pd.DatetimeIndex(forecast["target_date"]).equals(dates):
            raise ValueError("Forecast target dates do not align.")
        if not forecast["logical_cutoff"].equals(ledger["target_date"]) or not forecast["target_end"].eq(ledger["target_date"] + pd.Timedelta(days=1)).all():
            raise ValueError("Forecast issue/target timestamps are not the frozen UTC convention.")
        if not forecast["max_source_bar_end"].le(forecast["logical_cutoff"]).all():
            raise ValueError("A predictor timestamp exceeds its issue cutoff.")
        h, y = ledger[model + "_forecast"].to_numpy(), ledger["rv"].to_numpy()
        if not np.isfinite(h).all() or not (h > 0).all():
            raise ValueError("Variance forecasts must be finite and positive.")
        np.testing.assert_allclose(h, forecast["variance_forecast"], rtol=0, atol=0)
        np.testing.assert_allclose(np.log(h) + y / h, ledger[model + "_qlike"], rtol=0, atol=1e-12)
        volatility = 100 * np.sqrt(h)
        np.testing.assert_allclose(np.abs(volatility - daily["observed"]), ledger[model + "_mae_pp"], rtol=0, atol=1e-12)
        row = metrics.loc[metrics["period"].eq("overall") & metrics["model"].eq(model)].iloc[0]
        np.testing.assert_allclose([row["mean_qlike"], row["mae_volatility_pp"]],
            [ledger[model + "_qlike"].mean(), ledger[model + "_mae_pp"].mean()], rtol=0, atol=1e-12)
        daily[model] = volatility
        daily[model + "_absolute_error_pp"] = ledger[model + "_mae_pp"]
        daily[model + "_signed_error_pp"] = volatility - daily["observed"]
        daily[model + "_qlike"] = ledger[model + "_qlike"]
    # Frozen EWMA (secondary comparator) from the same pinned ledger; no separate prediction table is read.
    h, y = ledger["ewma_forecast"].to_numpy(), ledger["rv"].to_numpy()
    if not np.isfinite(h).all() or not (h > 0).all():
        raise ValueError("EWMA variance forecasts must be finite and positive.")
    np.testing.assert_allclose(np.log(h) + y / h, ledger["ewma_qlike"], rtol=0, atol=1e-12)
    daily["ewma"] = 100 * np.sqrt(h)
    np.testing.assert_allclose(np.abs(daily["ewma"] - daily["observed"]), ledger["ewma_mae_pp"], rtol=0, atol=1e-12)
    daily["ewma_absolute_error_pp"] = ledger["ewma_mae_pp"]
    daily["ewma_signed_error_pp"] = daily["ewma"] - daily["observed"]
    daily["ewma_qlike"] = ledger["ewma_qlike"]
    daily["logical_cutoff"] = tables["har_predictions"]["logical_cutoff"]
    daily["feature_date"] = tables["har_predictions"]["feature_date"]
    daily["target_end"] = tables["har_predictions"]["target_end"]
    daily["mae_disadvantage_pp"] = daily["har_absolute_error_pp"] - daily["persistence_absolute_error_pp"]
    intervals = tables["paired_block_intervals"]
    common = intervals["comparison"].eq("har_minus_persistence") & intervals["block_days"].eq(7)
    q = intervals.loc[common & intervals["loss_difference"].eq("delta_qlike")].iloc[0].to_dict()
    m = intervals.loc[common & intervals["loss_difference"].eq("delta_mae_pp")].iloc[0].to_dict()
    np.testing.assert_allclose(q["full_mean"], (daily["har_qlike"] - daily["persistence_qlike"]).mean(), atol=1e-12, rtol=0)
    np.testing.assert_allclose(m["full_mean"], daily["mae_disadvantage_pp"].mean(), atol=1e-12, rtol=0)
    if int(daily["extreme"].sum()) != report["extreme_common_n"]:
        raise ValueError("Extreme-day dates differ from the saved training-threshold diagnostic.")
    extreme = tables["extreme_subgroup_metrics"]
    for model in ["har", "persistence"]:
        row = extreme.loc[extreme["period"].eq("overall") & extreme["model"].eq(model)].iloc[0]
        np.testing.assert_allclose(row["mae_volatility_pp"], daily.loc[daily["extreme"], model + "_absolute_error_pp"].mean(), atol=1e-12, rtol=0)
    return daily, q, m


def window(daily, start, end):
    start, end = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    if start > end:
        raise ValueError("Start date must be on or before end date.")
    return daily.loc[daily["target_date"].between(start, end)].copy()


def window_summary(selected, models=("har", "persistence", "ewma")):
    """Descriptive means over a chosen window of saved daily losses; never a test or a new interval."""
    return {model: {"mae_pp": float(selected[model + "_absolute_error_pp"].mean()),
        "qlike": float(selected[model + "_qlike"].mean()),
        "bias_pp": float(selected[model + "_signed_error_pp"].mean())} for model in models}


def inspect_day(evidence, selected):
    selected = pd.Timestamp(selected, tz="UTC")
    return evidence.daily.loc[evidence.daily["target_date"].eq(selected)].iloc[0]


def document_links(markdown):
    """Serve allowlisted local docs inside the app; never fetch remote Markdown/images."""
    def replace(match):
        label, target = match[1], match[2].split("#", 1)[0]
        name = Path(target).name
        for key, (_, relative) in DOCS.items():
            if Path(relative).name == name:
                return f"[{label}](?view=methodology&doc={key})"
        if target.startswith(("https://", "http://")):
            return f"[{label}]({target})"
        return label + " (`" + target + "`)"
    markdown = re.sub(r"!\[([^]]*)\]\(([^)]+)\)", r"Image: \1", markdown)
    return re.sub(r"\[([^]]+)\]\(([^)]+)\)", replace, markdown)


def read_document(key, root=ROOT):
    if key not in DOCS:
        raise ValueError("Unknown repository document.")
    path = Path(root) / DOCS[key][1]
    if not path.is_file():
        return f"Document unavailable: `{DOCS[key][1]}`. Restore this versioned repository file."
    return document_links(path.read_text(encoding="utf-8"))
