"""Compare all preserved original prediction cells with an independent reconstruction."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
from artifacts import REPORT_FIELDS, digest_table
from portable import compare_table, manifest, original_file, reference_root
from reconstructed import report_changes


def conclusions(original, actual, stage):
    rankings = []
    for period in sorted({row["period"] for row in original["metrics"]}):
        for metric in ["mean_qlike", "mae_volatility_pp"]:
            def ranked(report):
                return [row["model"] for row in sorted((r for r in report["metrics"] if r["period"] == period),
                    key=lambda row:(row[metric], row["model"]))]
            left, right = ranked(original), ranked(actual)
            rankings.append(dict(period=period, metric=metric, original=left, reconstructed=right, unchanged=left == right))
    interval_field = "bootstrap" if stage == "development" else "intervals"
    def bands(report):
        return {(row["comparison"], row["block_days"], row["loss_difference"]):
            ("below_zero" if row["ci_high"] < 0 else "above_zero" if row["ci_low"] > 0 else "includes_zero")
            for row in report[interval_field]}
    result = dict(rankings=rankings, rankings_unchanged=all(row["unchanged"] for row in rankings),
        interval_conclusions_unchanged=bands(original) == bands(actual), interval_comparisons=len(bands(original)))
    if stage == "final":
        from eth_volatility_lab.m5 import final_inference
        def decision(report):
            return final_inference(pd.DataFrame(report["differences"]), pd.DataFrame(report["intervals"]))
        result.update(original_registered_decision=decision(original), reconstructed_registered_decision=decision(actual),
            registered_decision_unchanged=decision(original) == decision(actual))
    return result


def metric_trace(original, actual):
    rows = []
    for model in ["persistence", "ewma", "har", "tree"]:
        for source, frame in [("original", original), ("reconstructed", actual)]:
            selected = frame.loc[frame["scored"]].sort_values("target_date")
            h, y = selected[model + "_forecast"].to_numpy(), selected["rv"].to_numpy()
            for metric, recomputed in [("qlike", np.log(h) + y/h),
                    ("mae_pp", np.abs(100*np.sqrt(h) - 100*np.sqrt(y)))]:
                delta = np.abs(recomputed - selected[model + "_" + metric].to_numpy())
                index = int(np.argmax(delta))
                rows.append(dict(model=model, source=source, metric=metric,
                    max_recalculation_difference=float(delta[index]), target_date=str(selected.iloc[index].target_date),
                    within_existing_atol=bool((delta <= 1e-12).all())))
    return rows


def compare_all(root=ROOT, originals=None, development_run="m4-validation-reviewed", final_run="m5-final"):
    root, originals = Path(root), Path(originals) if originals else reference_root()
    meta = manifest(root)
    runs = dict(development=development_run, final=final_run)
    result = dict(schema_version=1, files={}, reports={}, all_originals_present=True)
    for relative, entry in meta["files"].items():
        actual_path = root / "reports" / runs[entry["stage"]] / (entry["name"] + ".parquet")
        result["files"][relative] = compare_table(root, relative, actual_path, originals)
        canonical_path = originals / entry["canonical_path"]
        old = json.loads(canonical_path.read_text())
        frame = pd.read_parquet(originals / relative)
        current = json.loads(frame[[c for c in frame if c not in {"executed_at", "fit_seconds", "prediction_seconds"}]].to_json(
            orient="split", date_format="iso", date_unit="ns", double_precision=15))
        changed_tokens = []
        for index, (left, right) in enumerate(zip(old["data"], current["data"], strict=True)):
            for col, (a, b) in enumerate(zip(left, right, strict=True)):
                if a != b:
                    changed_tokens.append(dict(row=index, column=old["columns"][col], saved_json_value=a, current_json_value=b))
        result["files"][relative]["serialization_trace"] = dict(
            same_original_values_reencoded_identically=digest_table(frame) == entry["canonical_sha256"],
            parsed_json_equal=old == current, changed_json_tokens=len(changed_tokens), examples=changed_tokens[:3])
    for stage, entry in meta["reports"].items():
        original = json.loads(original_file(entry["path"], entry, originals).read_text())
        actual = json.loads((root / "reports" / runs[stage] / "report.json").read_text())
        changes = report_changes({key:original[key] for key in REPORT_FIELDS[stage]},
            {key:actual[key] for key in REPORT_FIELDS[stage]})
        result["reports"][stage] = dict(changes=changes, numerical_agreement=all(row["accepted"] for row in changes),
            conclusions=conclusions(original, actual, stage))
        run = "m4-validation-reviewed" if stage == "development" else "m5-final"
        old_ledger = pd.read_parquet(originals / f"reports/{run}/paired_daily_losses.parquet")
        new_ledger = pd.read_parquet(root / "reports" / runs[stage] / "paired_daily_losses.parquet")
        result["reports"][stage]["metric_trace"] = metric_trace(old_ledger, new_ledger)
    result["numerical_agreement"] = all(row["numerical_agreement"] for row in result["files"].values()) and all(
        row["numerical_agreement"] and row["conclusions"]["rankings_unchanged"] and
        row["conclusions"]["interval_conclusions_unchanged"] and row["conclusions"].get("registered_decision_unchanged", True)
        and all(item["within_existing_atol"] for item in row["metric_trace"]) for row in result["reports"].values())
    result["byte_identity"] = all(row["byte_identity"] for row in result["files"].values())
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-root", type=Path, required=True)
    parser.add_argument("--development-run", default="m4-validation-reviewed")
    parser.add_argument("--final-run", default="m5-final")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare_all(ROOT, args.original_root, args.development_run, args.final_run)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(dict(numerical_agreement=result["numerical_agreement"], byte_identity=result["byte_identity"], files=len(result["files"]))))
    raise SystemExit(0 if result["numerical_agreement"] else 1)
