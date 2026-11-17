"""Prepare a review bundle and verify independently published holdout registrations.

No stage in this module downloads market data, registers a release, commits or pushes.
Real execution checks GitHub's current release/tag/asset, not a self-attested local JSON.
"""

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "lidonmiguel/eth-volatility-lab"
M5_ID = "m5-20261105T095723703934Z"
HISTORY_FILES = ["data/processed/m5-final/daily.parquet", "data/processed/m5-final/bars.parquet",
                 "reports/m5-final/inputs.json", "reports/m5-final/report.json"]


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_new(path, value):
    path = Path(path)
    text = json.dumps(value, indent=2, allow_nan=False, default=str) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def required_files(root):
    names = {"docs/next-evaluation-protocol.md", "docs/next-evaluation-registration.md", "docs/holdout-runner.md",
        "configs/next-evaluation.toml", "configs/m5.toml", "configs/source-checksums.json", "pyproject.toml", "uv.lock"}
    for directory in ["src/eth_volatility_lab", "scripts", "tests"]:
        names.update(path.relative_to(root).as_posix() for path in (root / directory).glob("*.py"))
    names.update(path.relative_to(root).as_posix() for path in (root / "protocols" / M5_ID).iterdir() if path.is_file())
    return sorted(names)


def verify_m5(root):
    """Check M5's original hashes/configuration without importing its unused tree.

    The original m5 module imports tree/scikit-learn at module import time. Its
    integrity checks need no fitted model or third-party native tree extension.
    """
    from eth_volatility_lab.pipeline import code_fingerprint
    directory = root / "protocols" / M5_ID
    expected_protocol = "68a44d1938dd9ade329f6301ef44bb87093c58785609d50664ce322b93ae99ff"
    if digest(directory / "protocol.json") != expected_protocol:
        raise ValueError("The original M5 protocol bytes changed.")
    for name in ["protocol", "models"]:
        if digest(directory / (name + ".json")) != (directory / (name + ".sha256")).read_text(encoding="utf-8").strip():
            raise ValueError("An original M5 checksum companion disagrees.")
    protocol = json.loads((directory / "protocol.json").read_text(encoding="utf-8"))
    with (root / "configs/m5.toml").open("rb") as handle:
        config = tomllib.load(handle)
    if (protocol["status"] != "locked_before_final_data_access" or protocol["config"] != config
            or protocol["code_sha256"] != code_fingerprint(root)[0]
            or protocol["config_sha256"] != digest(root / "configs/m5.toml")
            or protocol["models_sha256"] != digest(directory / "models.json")):
        raise ValueError("Original M5 code/configuration/models changed after freeze.")
    for name, expected in protocol["snapshots"].items():
        if digest(directory / name) != expected:
            raise ValueError("An original M5 snapshot changed.")
    return protocol, json.loads((directory / "models.json").read_text(encoding="utf-8"))


def prepare(root, output, preflight, for_registration=False):
    """Freeze a candidate; eligibility for later publication requires clean source."""
    if output.exists():
        raise FileExistsError("Use a fresh package directory; prior packages are never overwritten.")
    verify_m5(root)
    tree = ET.parse(preflight)
    suites = list(tree.getroot().iter("testsuite"))
    counts = {key: sum(int(suite.get(key, 0)) for suite in suites) for key in ["tests", "failures", "errors", "skipped"]}
    if counts["tests"] < 1 or counts["failures"] or counts["errors"]:
        raise ValueError("A passing preflight JUnit report is required.")
    dirty = subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"], text=True).splitlines()
    if for_registration and dirty:
        raise ValueError("For publication, review/commit approved source first; do not discard existing work.")
    names = required_files(root)
    executable = [name for name in names if name.endswith(".py") or name in {"pyproject.toml", "uv.lock"}]
    if any((root / name).stat().st_mtime_ns > preflight.stat().st_mtime_ns for name in executable):
        raise ValueError("Executable files changed after preflight; rerun tests before preparing the package.")
    now = pd.Timestamp.now(tz="UTC")
    identifier = "additional-holdout-2026-" + now.strftime("%Y%m%dT%H%M%S%fZ")
    record = dict(schema_version=1, kind="historical_holdout_registration_package", registration_id=identifier,
        prepared_at_utc=now.isoformat(), review_only=not for_registration,
        source_commit=subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip(),
        source_worktree_status=dirty, target_start="2026-01-01", target_end="2026-10-31", target_calendar_days=304,
        owner_declaration="I have not inspected forecast performance for this period.",
        files_sha256={name: digest(root / name) for name in names},
        history_files_sha256={name: digest(root / name) for name in HISTORY_FILES},
        preflight=dict(**counts, junit_sha256=digest(preflight)),
        access_audit="Owner performance declaration and local metadata audit; market-history ignorance is not asserted.")
    # Names only: do not open an existing 2026 archive to conduct an access audit.
    if list((root / "data/raw").rglob("ETHUSDT-5m-2026-*.zip")):
        raise ValueError("A 2026 archive already exists; disclose prior access before preparing a fresh registration.")
    output.mkdir(parents=True)
    for name in names:
        destination = output / "files" / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((root / name).read_bytes())
    write_new(output / "registration.json", record)
    (output / "registration.sha256").write_text(digest(output / "registration.json") + "\n", encoding="utf-8")
    bundle = output / (identifier + ".zip")
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in [output / "registration.json", output / "registration.sha256", *sorted((output / "files").rglob("*"))]:
            if path.is_file():
                archive.write(path, path.relative_to(output).as_posix())
    (output / "bundle.sha256").write_text(digest(bundle) + "\n", encoding="utf-8")
    (output / "registration-notes.md").write_text(
        "Additional historical holdout: 2026-01-01 through 2026-10-31 UTC.\n"
        "Owner declaration: I have not inspected forecast performance for this period.\n"
        f"Manifest SHA-256: {digest(output / 'registration.json')}\nBundle SHA-256: {digest(bundle)}\n"
        "No project 2026 evaluation-data access or scores before registration; disclose any contrary access.\n"
        + ("REVIEW ONLY: this package cannot unlock real execution.\n" if record["review_only"] else "Prepared for timestamped registration; not itself a registration.\n"), encoding="utf-8")
    return record


def verify_package(root, manifest_path, require_publishable=True):
    manifest_path = Path(manifest_path)
    if not manifest_path.is_file():
        raise ValueError("Registration manifest is absent; no holdout access is permitted.")
    if digest(manifest_path) != manifest_path.with_suffix(".sha256").read_text(encoding="utf-8").strip():
        raise ValueError("Registration manifest checksum mismatch.")
    record = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (record["schema_version"], record["kind"], record["target_start"], record["target_end"], record["target_calendar_days"]) != (
            1, "historical_holdout_registration_package", "2026-01-01", "2026-10-31", 304):
        raise ValueError("Registration scope differs from the fixed historical holdout.")
    if require_publishable and (record["review_only"] or record["source_worktree_status"]):
        raise ValueError("A review-only/dirty-source package cannot authorize real access.")
    if not re.fullmatch(r"additional-holdout-2026-[0-9T]+Z", record["registration_id"]):
        raise ValueError("Invalid registration identifier.")
    if set(record["files_sha256"]) != set(required_files(root)) or set(record["history_files_sha256"]) != set(HISTORY_FILES):
        raise ValueError("Registration file list is incomplete or contains unapproved input paths.")
    for name, expected in record["files_sha256"].items():
        if digest(root / name) != expected or digest(manifest_path.parent / "files" / name) != expected:
            raise ValueError(f"Frozen protocol/configuration/runner/source changed: {name}")
    for name, expected in record["history_files_sha256"].items():
        if digest(root / name) != expected:
            raise ValueError(f"Accepted pre-2026 history changed: {name}")
    verify_m5(root)
    return record


class GitHubEvidence:
    """Use authenticated gh for registration provenance only, never market requests."""
    def json(self, resource):
        return json.loads(subprocess.check_output(["gh", "api", "--hostname", "github.com", f"repos/{REPOSITORY}/{resource}"]))

    def asset(self, identifier):
        return subprocess.check_output(["gh", "api", "--hostname", "github.com", f"repos/{REPOSITORY}/releases/assets/{identifier}",
            "--header", "Accept: application/octet-stream"])

    def commit(self, tag):
        obj = self.json("git/ref/tags/" + tag)["object"]
        for _ in range(5):
            if obj["type"] == "commit":
                return obj["sha"]
            if obj["type"] != "tag":
                break
            obj = self.json("git/tags/" + obj["sha"])["object"]
        raise ValueError("Cannot resolve registration tag to a commit.")


def remote_evidence(record, manifest_path, release_id, registration_commit, provider):
    if not isinstance(release_id, int) or release_id <= 0 or not re.fullmatch(r"[0-9a-f]{40}", registration_commit):
        raise ValueError("Receipt release/commit identifiers are invalid.")
    release = provider.json(f"releases/{release_id}")
    identifier = record["registration_id"]
    if (release["id"] != release_id or release["draft"] or not release["published_at"]
            or release["tag_name"] != identifier
            or release["html_url"] != f"https://github.com/{REPOSITORY}/releases/tag/{identifier}"
            or provider.commit(identifier) != registration_commit):
        raise ValueError("Published registration release/tag/commit does not match the receipt.")
    assets = [asset for asset in release["assets"] if asset["name"] == identifier + ".zip"]
    if len(assets) != 1:
        raise ValueError("Registration bundle asset is absent or ambiguous.")
    asset = assets[0]
    bundle_path = manifest_path.parent / (identifier + ".zip")
    expected = (manifest_path.parent / "bundle.sha256").read_text(encoding="utf-8").strip()
    content = provider.asset(asset["id"])
    if digest(bundle_path) != expected or hashlib.sha256(content).hexdigest() != expected:
        raise ValueError("Independently published registration asset checksum differs.")
    # Ensure the published bundle actually contains the current frozen manifest.
    import io
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        if archive.read("registration.json") != manifest_path.read_bytes():
            raise ValueError("Published manifest differs from the local registration.")
        for name, expected_file in record["files_sha256"].items():
            if hashlib.sha256(archive.read("files/" + name)).hexdigest() != expected_file:
                raise ValueError(f"Published frozen file differs: {name}")
    stamps = [pd.Timestamp(value) for value in [release["created_at"], release["published_at"], asset["updated_at"]]]
    if any(stamp.tzinfo is None or stamp > pd.Timestamp.now(tz="UTC") for stamp in stamps):
        raise ValueError("Independent registration timestamps are invalid or in the future.")
    if stamps[0] > stamps[1]:
        raise ValueError("Release creation follows publication.")
    if pd.Timestamp(record["prepared_at_utc"]) > max(stamps[1:]):
        raise ValueError("Registration publication precedes package preparation.")
    return dict(schema_version=1, repository=REPOSITORY, release_id=release_id, registration_commit=registration_commit,
        registration_id=identifier, manifest_sha256=digest(manifest_path), bundle_sha256=expected,
        asset_id=asset["id"], published_at_utc=stamps[1].isoformat(),
        registered_at_utc=max(stamps[1:]).isoformat(), release_url=release["html_url"])


def capture_receipt(root, manifest_path, release_id, registration_commit, output, provider=None):
    record = verify_package(root, manifest_path)
    evidence = remote_evidence(record, Path(manifest_path), release_id, registration_commit, provider or GitHubEvidence())
    write_new(output, evidence)
    return evidence


@dataclass(frozen=True)
class RegisteredHoldout:
    manifest: dict
    evidence: dict


def verify_receipt(root, manifest_path, receipt_path, provider=None):
    # Missing receipts fail before package/history reads or any external request.
    if receipt_path is None or not Path(receipt_path).is_file():
        raise ValueError("Verified registration receipt is absent; 2026 access is blocked.")
    receipt = json.loads(Path(receipt_path).read_text(encoding="utf-8-sig"))
    record = verify_package(root, Path(manifest_path))
    if receipt.get("manifest_sha256") != digest(manifest_path) or receipt.get("registration_id") != record["registration_id"]:
        raise ValueError("Receipt does not match the frozen protocol/configuration/runner manifest.")
    evidence = remote_evidence(record, Path(manifest_path), receipt["release_id"], receipt["registration_commit"], provider or GitHubEvidence())
    if evidence != receipt:
        raise ValueError("Receipt differs from independently verified registration evidence.")
    return RegisteredHoldout(record, evidence)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--output", type=Path, required=True)
    prep.add_argument("--preflight", type=Path, required=True)
    prep.add_argument("--for-registration", action="store_true")
    receipt = sub.add_parser("capture-receipt")
    receipt.add_argument("--manifest", type=Path, required=True)
    receipt.add_argument("--release-id", type=int, required=True)
    receipt.add_argument("--registration-commit", required=True)
    receipt.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.stage == "prepare":
            record = prepare(ROOT, args.output.resolve(), args.preflight.resolve(), args.for_registration)
            print(json.dumps(dict(registration_id=record["registration_id"], review_only=record["review_only"], status="prepared_not_registered")))
        else:
            print(json.dumps(capture_receipt(ROOT, args.manifest.resolve(), args.release_id, args.registration_commit, args.output.resolve())))
        return 0
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        print(f"Registration preparation/verification stopped: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
