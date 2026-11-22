"""Package preserved original derived evidence for private numerical verification."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import subprocess
import zipfile

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
from artifacts import TABLES, REPORT_FIELDS, digest_table, report_digest


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inventory():
    result = {}
    for stage, run in [("development", "m4-validation-reviewed"), ("final", "m5-final")]:
        names = list(dict.fromkeys([*TABLES[stage], "paired_daily_losses",
            *[model + "_predictions" for model in ["persistence", "ewma", "har", "tree"]]]))
        for name in names:
            keys = ["target_date", "model"] if name.endswith("_predictions") else ["target_date"]
            if name in {"common_metrics", "extreme_subgroup_metrics"}:
                keys = ["period", "model"]
            elif name == "paired_differences":
                keys = ["period", "comparison"]
            elif name == "paired_block_intervals":
                keys = ["comparison", "block_days", "loss_difference"]
            result[f"reports/{run}/{name}.parquet"] = dict(stage=stage, name=name, keys=keys)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.manifest.exists():
        raise FileExistsError("Never overwrite a reference package or manifest.")
    protected_bytes = (ROOT / ".cache/m6-protected.json").read_bytes()
    protected = {key.replace("\\", "/"): value for key, value in json.loads(protected_bytes).items()}
    reference = json.loads((ROOT / "dashboard/evidence.json").read_text())
    files, payloads = {}, {}
    for relative, details in inventory().items():
        data = (ROOT / relative).read_bytes()
        if sha(data) != protected[relative]:
            raise ValueError("Original differs from the historical local preservation hash: " + relative)
        frame = pd.read_parquet(ROOT / relative)
        canonical = frame[[c for c in frame if c not in {"executed_at", "fit_seconds", "prediction_seconds"}]].to_json(
            orient="split", date_format="iso", date_unit="ns", double_precision=15).encode()
        known = reference[details["stage"]].get(details["name"])
        if known is not None and sha(canonical) != known:
            raise ValueError("Original canonical digest differs from tracked evidence: " + relative)
        files[relative] = dict(**details, sha256=sha(data), canonical_sha256=sha(canonical),
            canonical_path="canonical/" + relative + ".json", rows=len(frame),
            arrow_schema=[dict(name=field.name, type=str(field.type), nullable=field.nullable)
                for field in pq.read_schema(ROOT / relative)],
            pandas_dtypes={c:str(frame[c].dtype) for c in frame},
            provenance="tracked_dashboard_digest_and_local_preservation" if known else "historical_local_preservation_hash_only")
        payloads[relative], payloads[files[relative]["canonical_path"]] = data, canonical
    reports = {}
    for stage, run in [("development", "m4-validation-reviewed"), ("final", "m5-final")]:
        relative = f"reports/{run}/report.json"
        data = (ROOT / relative).read_bytes()
        if sha(data) != protected[relative] or report_digest(json.loads(data), stage) != reference[stage]["report"]:
            raise ValueError("Original report provenance failed: " + relative)
        reports[stage] = dict(path=relative, sha256=sha(data), canonical_sha256=reference[stage]["report"])
        payloads[relative] = data
    manifest = dict(schema_version=1, reference_evidence_sha256=sha((ROOT / "dashboard/evidence.json").read_bytes()),
        protected_inventory_sha256=sha(protected_bytes),
        provenance_limit="Extra prediction/ledger byte hashes come from the preexisting local M6 preservation inventory; their new private deposit is not a backdated independent registration.",
        files=files, reports=reports)
    committed = subprocess.check_output(["git", "show", "HEAD:dashboard/evidence.json"], cwd=ROOT)
    if json.loads(committed) != reference:
        raise ValueError("Local evidence content differs from the committed evidence.")
    manifest["reference_evidence_git_blob_sha256"] = sha(committed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED) as archive:
        for relative, data in payloads.items():
            archive.writestr(relative, data)
        archive.writestr("NOTICE.md", (ROOT / "ci/DATA_NOTICE.md").read_bytes())
    manifest["bundle_sha256"] = sha(args.output.read_bytes())
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(files=len(files), bundle_sha256=manifest["bundle_sha256"], bytes=args.output.stat().st_size)))


if __name__ == "__main__":
    main()
