"""Read accepted 2026 summaries offline; never import or execute research jobs."""

from dataclasses import dataclass
import json
from pathlib import Path
import tomllib

import numpy as np
import pandas as pd

from artifacts import ArtifactError, ROOT, digest_json, digest_table, file_sha, safe_run

HOLDOUT_RUN = "holdout-2026-registered"
REGISTRATION_ID = "additional-holdout-2026-20261117T104405965421Z"
REGISTRATION_URL = f"https://github.com/lidonmiguel/eth-volatility-lab/releases/tag/{REGISTRATION_ID}"
TABLES = ["sample_metrics", "paired_intervals", "influence_metrics", "influence_intervals"]
REPORT_FIELDS = ["status", "data_kind", "gates", "primary", "metrics", "intervals",
    "operational_coverage", "excluded_dates", "monthly_refits", "fitting_failures", "clipping"]
MODELS = ["har", "persistence", "ewma"]


def report_digest(report):
    return digest_json({key: report[key] for key in REPORT_FIELDS})


def reproduction_command(root):
    for suffix in range(1, 1000):
        run = f"dashboard-holdout-replay-{suffix}"
        if not (root / "reports" / run).exists() and not (root / "data/processed" / run).exists():
            break
    else:
        raise ValueError("Choose a fresh holdout reproduction run ID.")
    return (
        "$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'\n"
        "$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')\n"
        "$env:OMP_NUM_THREADS = '1'\n$env:OPENBLAS_NUM_THREADS = '1'\n"
        "# Restore the registered bundle, accepted history and cache first; see docs/reproduction.md.\n"
        "& $projectPython scripts/evaluate_2026_holdout.py --mode real "
        "--manifest .cache/holdout-registration/registration.json "
        f"--receipt protocols/{REGISTRATION_ID}/receipt.json --run-id {run} --offline\n"
        "if ($LASTEXITCODE -ne 0) { throw 'Registered replay failed; do not substitute results.' }\n"
        f"$env:ETH_VOLATILITY_HOLDOUT_RUN = '{run}'"
    )


class HoldoutArtifactError(ArtifactError):
    def __init__(self, message, root=ROOT):
        ValueError.__init__(self, message)
        self.command = reproduction_command(Path(root))


def paths(root, run):
    snapshot = Path(root) / "protocols" / REGISTRATION_ID
    directory = Path(root) / "reports" / safe_run(run)
    return [Path(root) / "dashboard/holdout-evidence.json", snapshot / "registration.json",
        snapshot / "receipt.json", snapshot / "files/configs/next-evaluation.toml",
        directory / "report.json", *[directory / (name + ".parquet") for name in TABLES]]


def holdout_key(root=ROOT, run=HOLDOUT_RUN):
    return tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size) if path.is_file()
        else (str(path), None, None) for path in paths(root, run))


def contrast(frame, comparator="persistence", scenario="base", loss="delta_qlike", block_days=7):
    rows = frame.loc[frame["scenario"].eq(scenario) & frame["block_days"].eq(block_days)
        & frame["comparison"].eq("har_minus_" + comparator) & frame["loss_difference"].eq(loss)]
    if len(rows) != 1:
        raise ValueError(f"Expected exactly one saved {block_days}-day comparison.")
    return rows.iloc[0].to_dict()


@dataclass(frozen=True)
class HoldoutEvidence:
    report: dict
    tables: dict
    config: dict
    receipt: dict
    run: str

    def metrics(self):
        rows = self.tables["sample_metrics"]
        return rows.loc[rows["block_days"].eq(7)].set_index("model").loc[MODELS]

    def interval(self, comparator="persistence", scenario="base", loss="delta_qlike", block_days=7):
        """Seven-day blocks are primary; 14/30-day base intervals are saved sensitivities."""
        table = "paired_intervals" if scenario == "base" else "influence_intervals"
        return contrast(self.tables[table], comparator, scenario, loss, block_days)


def validate(data):
    report, tables, config = data.report, data.tables, data.config
    if (report["status"], report["data_kind"]) != ("passed", "verified_real_holdout"):
        raise ValueError("Only the completed verified real historical holdout is accepted.")
    if (config["target_start"], config["target_end"], config["target_calendar_days"], config["ewma_decay"]) != (
            "2026-01-01", "2026-10-31", 304, .80):
        raise ValueError("Historical holdout dates or frozen EWMA differ.")
    gates = report["gates"]
    if not gates["passed"] or (gates["calendar_n"], gates["valid_n"], gates["common_n"]) != (304, 304, 304):
        raise ValueError("The accepted run has 304 valid/common target dates.")
    metrics = data.metrics()
    primary = data.interval()
    for name in ["paired_intervals", "influence_intervals"]:
        frame = tables[name]
        if not frame["seed"].eq(42).all() or not frame["replicates"].eq(2000).all():
            raise ValueError("Bootstrap settings disagree with the registered procedure.")
    for scenario in ["base", "exclude_5", "exclude_10"]:
        table = tables["sample_metrics" if scenario == "base" else "influence_metrics"]
        table = table.loc[table["scenario"].eq(scenario) & table["block_days"].eq(7)].set_index("model").loc[MODELS]
        if len(table) != 3 or not np.isfinite(table[["full_qlike", "supported_qlike", "full_mae_pp", "supported_mae_pp"]]).all().all():
            raise ValueError("Saved model scores must be finite and share one comparison sample.")
        for column in ["full_n", "supported_n", "candidate_blocks"]:
            if table[column].nunique() != 1:
                raise ValueError("Models have different saved comparison samples.")
        if not (table["full_n"] - table["supported_n"]).equals(table["unsupported_n"]):
            raise ValueError("Full/support counts disagree.")
        for comparator in ["persistence", "ewma"]:
            for loss, metric in [("delta_qlike", "qlike"), ("delta_mae_pp", "mae_pp")]:
                interval = data.interval(comparator, scenario, loss)
                np.testing.assert_allclose([interval["full_mean"], interval["covered_mean"]],
                    [table.loc["har", "full_" + metric] - table.loc[comparator, "full_" + metric],
                     table.loc["har", "supported_" + metric] - table.loc[comparator, "supported_" + metric]], rtol=0, atol=1e-12)
                if (interval["common_n"], interval["covered_n"]) != (table.iloc[0]["full_n"], table.iloc[0]["supported_n"]):
                    raise ValueError("Interval and model sample counts disagree.")
    meaningful = bool(primary["available"] and primary["full_mean"] < -config["practical_qlike_reduction"]
        and primary["covered_mean"] < -config["practical_qlike_reduction"] and primary["ci_high"] < 0)
    if meaningful != report["primary"]["meaningful_qlike_improvement_supported"]:
        raise ValueError("Saved decision disagrees with the original M5 success criterion.")
    np.testing.assert_allclose([report["primary"]["full_difference"], report["primary"]["supported_difference"]],
        [primary["full_mean"], primary["covered_mean"]], rtol=0, atol=1e-12)
    if not metrics["full_n"].eq(304).all() or report["excluded_dates"] or report["monthly_refits"] != 10:
        raise ValueError("Coverage or monthly refits differ from the accepted run.")


def load_holdout(root=ROOT, run=HOLDOUT_RUN):
    root = Path(root)
    required = paths(root, run)
    for path in required:
        if not path.is_file():
            raise HoldoutArtifactError(f"Missing saved holdout artifact: {path.relative_to(root).as_posix()}", root)
    try:
        manifest, registration_path, receipt_path, config_path, report_path, *table_paths = required
        pins = json.loads(manifest.read_text(encoding="utf-8"))
        if pins["schema_version"] != 1 or pins["registration_id"] != REGISTRATION_ID:
            raise ValueError("Dashboard holdout evidence identifies a different registration.")
        for name, path in [("manifest_sha256", registration_path), ("receipt_sha256", receipt_path), ("config_sha256", config_path)]:
            if file_sha(path) != pins[name]:
                raise ValueError(f"Saved registration integrity failed: {name}")
        registration = json.loads(registration_path.read_text(encoding="utf-8"))
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        if (receipt["manifest_sha256"] != pins["manifest_sha256"] or receipt["release_url"] != REGISTRATION_URL
                or receipt["registration_id"] != REGISTRATION_ID or registration["review_only"]
                or registration["files_sha256"]["configs/next-evaluation.toml"] != pins["config_sha256"]):
            raise ValueError("The saved verified receipt is not bound to this registered specification.")
        with config_path.open("rb") as handle:
            config = tomllib.load(handle)
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if report_digest(report) != pins["report"]:
            raise ValueError("Saved holdout report differs from the accepted numerical evidence.")
        tables = {name: pd.read_parquet(path) for name, path in zip(TABLES, table_paths, strict=True)}
        for name, table in tables.items():
            if digest_table(table) != pins["tables"][name]:
                raise ValueError(f"Saved holdout/{name} differs from the accepted numerical evidence.")
        data = HoldoutEvidence(report, tables, config, receipt, safe_run(run))
        validate(data)
        return data
    except (ValueError, KeyError, OSError, AssertionError, TypeError) as error:
        raise HoldoutArtifactError(f"Saved holdout evidence failed its integrity/metric contract: {error}", root) from error
