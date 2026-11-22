"""Capture additional development outputs without altering frozen computations."""

import importlib.util
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("frozen_reconstruction", ROOT / "scripts/rebuild_dashboard_artifacts.py")
rebuild = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rebuild)
original_forecasts = rebuild.forecasts
capture_directory = None


def capture(daily, start, end, models, final):
    forecasts = original_forecasts(daily, start, end, models, final)
    if not final:
        directory = capture_directory
        for model, frame in forecasts.items():
            rebuild.save_table(frame, directory / f"{model}_predictions.parquet", rebuild.PREDICTION_FIELDS)
        rebuild.save_frame(rebuild.add_tree_scores(daily, forecasts), directory / "paired_daily_losses")
    return forecasts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--development-run", default="m4-validation-reviewed")
    args, _ = parser.parse_known_args()
    capture_directory = ROOT / "reports" / rebuild.safe_run(args.development_run)
    rebuild.forecasts = capture
    raise SystemExit(rebuild.main())
