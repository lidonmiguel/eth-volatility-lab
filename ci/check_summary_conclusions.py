"""Verify aggregate Linux conclusions using already approved score summaries only."""

import argparse
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
from artifacts import report_digest
from reconstructed import checked_report_reference
from compare_originals import conclusions


def check(summary_path):
    reference, _ = checked_report_reference(ROOT)
    summary = json.loads(Path(summary_path).read_text())
    result = dict(scope="Aggregate report conclusions only; original prediction cells and per-date development eligibility flags remain unverified on Linux",
        run_url=summary["run_url"], tested_sha=summary["checked_out_sha"], stages={})
    for stage in ["development", "final"]:
        original, actual = reference["stages"][stage], copy.deepcopy(reference["stages"][stage])
        for change in summary["complete_report_changes"][stage]:
            if not change["accepted"]:
                raise ValueError("A summarized report field failed its existing comparison.")
            parts, target = change["path"].strip("/").split("/"), actual
            for part in parts[:-1]:
                target = target[int(part)] if isinstance(target, list) else target[part]
            target[int(parts[-1]) if isinstance(target, list) else parts[-1]] = change["actual"]
        expected = next(row["actual"] for row in summary["canonical_checks"] if row["stage"] == stage and row["item"] == "report")
        if report_digest(actual, stage) != expected:
            raise ValueError("Recovered complete report does not match the observed Linux canonical digest.")
        result["stages"][stage] = dict(recovered_linux_report_hash_matches=True, actual_canonical_report_hash=expected,
            conclusions=conclusions(original, actual, stage), aggregate_eligibility_equal=original["eligibility"] == actual["eligibility"],
            per_date_original_vs_linux_flags_compared=False)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(check(args.summary), indent=2) + "\n")
