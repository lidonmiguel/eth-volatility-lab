"""Verify registered bytes independently of live checkout line-ending conversion."""

import hashlib
import json
from pathlib import Path
import subprocess

REGISTRATION_ID = "additional-holdout-2026-20261117T104405965421Z"
MANIFEST_SHA256 = "0a4e3d5a53e424167e85fd7610f54fc28bd461a0a27893859730f26b92f1ac8b"
CHECKSUM_PATH = "configs/source-checksums.json"


def sha(content):
    return hashlib.sha256(content).hexdigest()


def newline_normalized(content):
    return content.replace(b"\r\n", b"\n")


def byte_status(content):
    return dict(sha256=sha(content), bytes=len(content), crlf_lines=content.count(b"\r\n"),
        lf_characters=content.count(b"\n"))


def git_bytes(root, ref, name):
    try:
        # Direct object lookup avoids git-show's revision/path ambiguity and its
        # Windows filename probe when a test fixture has a deep working path.
        return subprocess.check_output(["git", "-C", str(root), "cat-file", "blob", ref + ":" + name], stderr=subprocess.PIPE)
    except subprocess.SubprocessError as error:
        raise ValueError("Required Git object is unavailable; use a full clone containing the original registration commit.") from error


def verify(root):
    root = Path(root)
    directory = root / "protocols" / REGISTRATION_ID
    raw_manifest = (directory / "registration.json").read_bytes()
    if sha(raw_manifest) != MANIFEST_SHA256:
        raise ValueError("Registered manifest bytes differ from the pinned accepted digest.")
    if (directory / "registration.sha256").read_text().strip() != MANIFEST_SHA256:
        raise ValueError("Registered manifest checksum companion disagrees.")
    manifest = json.loads(raw_manifest)
    if manifest["registration_id"] != REGISTRATION_ID or manifest["review_only"]:
        raise ValueError("Expected the original publishable registered package.")
    live = []
    for name, expected in manifest["files_sha256"].items():
        # Byte hashes apply to the registered copy, with no newline normalization.
        frozen = (directory / "files" / name).read_bytes()
        if sha(frozen) != expected:
            raise ValueError("Registered snapshot checksum mismatch: " + name)
        path = root / name
        if not path.is_file():
            status = "missing"
        else:
            content = path.read_bytes()
            status = "exact_match" if content == frozen else (
                "line_endings_only" if newline_normalized(content) == newline_normalized(frozen) else "content_differs")
        live.append(dict(path=name, status=status))
    frozen = (directory / "files" / CHECKSUM_PATH).read_bytes()
    current = (root / CHECKSUM_PATH).read_bytes()
    blob = git_bytes(root, "HEAD", CHECKSUM_PATH)
    receipt = json.loads((directory / "receipt.json").read_text(encoding="utf-8"))
    if receipt["manifest_sha256"] != MANIFEST_SHA256 or receipt["registration_id"] != REGISTRATION_ID:
        raise ValueError("Saved receipt is not linked to this registered manifest.")
    registered_name = f"protocols/{REGISTRATION_ID}/files/{CHECKSUM_PATH}"
    original_blob = git_bytes(root, receipt["registration_commit"], registered_name)
    if original_blob != frozen:
        raise ValueError("Original registration commit's snapshot bytes differ.")
    return dict(status="passed" if all(row["status"] in {"exact_match", "line_endings_only"} for row in live) else "live_drift",
        frozen_snapshot_verified=True, frozen_files=len(live), manifest_sha256=MANIFEST_SHA256,
        registration_id=REGISTRATION_ID, registration_commit=receipt["registration_commit"],
        original_registration_snapshot_blob_verified=True,
        live_content_matches=all(row["status"] in {"exact_match", "line_endings_only"} for row in live),
        live_byte_mismatches=[row for row in live if row["status"] != "exact_match"],
        checksum_manifest=dict(path=CHECKSUM_PATH, frozen=byte_status(frozen), live=byte_status(current),
            head_git_blob=byte_status(blob), all_json_values_equal=json.loads(frozen) == json.loads(current) == json.loads(blob),
            live_vs_head_newlines_only=current != blob and newline_normalized(current) == newline_normalized(blob)),
        scope="Local snapshot and Git-object audit, not a new independent GitHub timestamp verification. "
            "Live newline differences are disclosed, never substituted for the registered byte hash. "
            "Accepted history/market data are not read; frozen real-execution receipt checks remain unchanged.")
