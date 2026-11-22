"""Fetch the owner-approved original-reference copy from its private release asset."""

import hashlib
import io
import json
import os
from pathlib import Path
import zipfile

import requests

ROOT = Path(__file__).resolve().parents[1]


def fetch(directory):
    meta = json.loads((ROOT / "ci/original-reference.json").read_text())
    asset = meta["private_asset"]
    token = os.environ["GH_TOKEN"]
    if os.environ.get("GITHUB_REPOSITORY") != asset["repository"]:
        raise ValueError("Reference download is restricted to its authorized private repository.")
    headers = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"}
    base = "https://api.github.com/repos/" + asset["repository"]
    response = requests.get(base, headers=headers, timeout=(10, 60))
    response.raise_for_status()
    if response.json().get("private") is not True:
        raise ValueError("Original-reference transfer requires the repository to remain private.")
    response = requests.get(base + "/releases/assets/" + str(asset["asset_id"]),
        headers={**headers, "Accept": "application/octet-stream"}, timeout=(10, 60))
    response.raise_for_status()
    if hashlib.sha256(response.content).hexdigest() != meta["bundle_sha256"]:
        raise ValueError("Private original-reference bundle checksum mismatch.")
    expected = set(meta["files"]) | {entry["canonical_path"] for entry in meta["files"].values()} | {
        entry["path"] for entry in meta["reports"].values()} | {"NOTICE.md"}
    directory = Path(directory).resolve()
    if directory.exists():
        raise FileExistsError("Use a fresh ephemeral original-reference directory.")
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        if len(archive.namelist()) != len(expected) or set(archive.namelist()) != expected:
            raise ValueError("Unexpected original-reference ZIP inventory.")
        for item in archive.infolist():
            target = (directory / item.filename).resolve()
            if not target.is_relative_to(directory) or ((item.external_attr >> 16) & 0o170000) == 0o120000:
                raise ValueError("Unsafe original-reference archive member.")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(item))
    for relative, entry in meta["files"].items():
        for name, expected_hash in [(relative, entry["sha256"]), (entry["canonical_path"], entry["canonical_sha256"])]:
            if hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected_hash:
                raise ValueError("Original-reference member checksum mismatch: " + name)
    for entry in meta["reports"].values():
        if hashlib.sha256((directory / entry["path"]).read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("Original report member checksum mismatch.")
    return dict(status="verified", bundle_sha256=meta["bundle_sha256"], original_tables=len(meta["files"]),
        private_asset_id=asset["asset_id"], approval_date=asset["approved_on"])
