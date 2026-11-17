"""Isolation, byte-level audit and narrow Git attribute regression checks."""

import json
from pathlib import Path
import shutil
import subprocess

import pytest

from audit.verification import CHECKSUM_PATH, REGISTRATION_ID, sha, verify

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def audit_copy(tmp_path):
    source = ROOT / "protocols" / REGISTRATION_ID
    shutil.copytree(source, tmp_path / "protocols" / REGISTRATION_ID)
    record = json.loads((source / "registration.json").read_text())
    for name in record["files_sha256"]:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / "files" / name, target)
    return tmp_path


def test_frozen_snapshot_and_original_git_object_agree():
    result = verify(ROOT)
    assert result["frozen_snapshot_verified"] and result["frozen_files"] == 53
    assert result["original_registration_snapshot_blob_verified"]
    assert result["checksum_manifest"]["frozen"]["sha256"] == "41d4749d24276a34bddacea85a40c8f042f9c1ee3c3e889954221e74786634f6"


def test_clean_checkout_lf_live_copy_is_reported_without_rehashing_freeze(audit_copy):
    path = audit_copy / CHECKSUM_PATH
    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
    result = verify(audit_copy)
    assert result["frozen_snapshot_verified"] and result["live_content_matches"]
    assert {"path": CHECKSUM_PATH, "status": "line_endings_only"} in result["live_byte_mismatches"]
    assert result["checksum_manifest"]["live"]["sha256"] != result["checksum_manifest"]["frozen"]["sha256"]
    assert result["checksum_manifest"]["all_json_values_equal"]


def test_frozen_byte_tampering_is_rejected(audit_copy):
    path = audit_copy / "protocols" / REGISTRATION_ID / "files" / CHECKSUM_PATH
    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
    with pytest.raises(ValueError, match="snapshot checksum mismatch"):
        verify(audit_copy)


def test_other_live_edits_are_not_accepted_as_newlines(audit_copy):
    path = audit_copy / CHECKSUM_PATH
    path.write_bytes(path.read_bytes() + b" ")
    result = verify(audit_copy)
    assert result["frozen_snapshot_verified"] and not result["live_content_matches"]
    assert {"path": CHECKSUM_PATH, "status": "content_differs"} in result["live_byte_mismatches"]


def test_synthetic_registration_fixture_uses_no_real_history_or_archives(registration_source_fixture):
    root = registration_source_fixture
    assert not (root / "data/raw").exists()
    for name in ["daily.parquet", "bars.parquet"]:
        assert (root / "data/processed/m5-final" / name).read_bytes().startswith(b"synthetic-test-only")
    assert root != ROOT


def test_git_preserves_only_the_specific_checksum_json(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitattributes").write_bytes((ROOT / ".gitattributes").read_bytes())
    directory = tmp_path / "configs"
    directory.mkdir()
    raw = b'{\r\n  "synthetic": true\r\n}\r\n'
    for name in ["source-checksums.json", "unrelated.json"]:
        (directory / name).write_bytes(raw)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "core.autocrlf=true", "add", "."], check=True, capture_output=True)
    frozen = subprocess.check_output(["git", "-C", str(tmp_path), "show", ":configs/source-checksums.json"])
    other = subprocess.check_output(["git", "-C", str(tmp_path), "show", ":configs/unrelated.json"])
    assert frozen == raw and other == raw.replace(b"\r\n", b"\n")
    exported = tmp_path / "exported"
    exported.mkdir()
    subprocess.run(["git", "-C", str(tmp_path), "-c", "core.autocrlf=true", "checkout-index", "--all",
        "--prefix=" + exported.as_posix() + "/"], check=True)
    assert (exported / CHECKSUM_PATH).read_bytes() == raw
    assert (exported / "configs/unrelated.json").read_bytes() == other


def test_compact_results_have_no_daily_observations_and_disclose_uncertainty():
    summary = json.loads((ROOT / "docs/results-summary.json").read_text())
    assert len(summary["periods"]) == 2
    a, b = summary["periods"]
    assert a["full_n"] == 365 and b["full_n"] == 304
    assert a["models"]["har"]["volatility_mae_pp"] < a["models"]["persistence"]["volatility_mae_pp"]
    assert b["models"]["har"]["volatility_mae_pp"] > b["models"]["persistence"]["volatility_mae_pp"]
    assert b["secondary_har_minus_frozen_ewma"]["95_interval"][1] > 0
    assert b["exclude_ten_influential_dates"]["95_interval"][1] > 0
    assert "owner review" in summary["publication_status"]
    for entry in summary["periods"]:
        assert entry["primary_qlike_difference"] == pytest.approx(entry["models"]["har"]["qlike"] - entry["models"]["persistence"]["qlike"])


def test_compact_results_match_accepted_local_reports_when_available():
    path = ROOT / "reports/holdout-2026-registered/report.json"
    if not path.is_file():
        pytest.skip("Accepted local empirical outputs are absent in a source-only checkout.")
    report = json.loads(path.read_text())
    summary = json.loads((ROOT / "docs/results-summary.json").read_text())["periods"][1]
    assert summary["primary_qlike_difference"] == report["primary"]["full_difference"]
    assert summary["supported_qlike_difference"] == report["primary"]["supported_difference"]
    interval = next(row for row in report["intervals"] if row["comparison"] == "har_minus_persistence"
        and row["block_days"] == 7 and row["loss_difference"] == "delta_qlike")
    assert summary["primary_95_interval"] == [interval["ci_low"], interval["ci_high"]]
