"""Reference transfer must stop before extraction on scope/checksum failure."""

import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("fetch_original_test_module", ROOT / "ci/fetch_originals.py")
fetcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetcher)


@pytest.mark.parametrize("failure", ["public_repository", "corrupt_bundle"])
def test_reference_download_cannot_extract_unapproved_or_corrupt_data(monkeypatch, tmp_path, failure):
    (tmp_path / "ci").mkdir()
    meta = dict(private_asset=dict(repository="owner/private", asset_id=1), bundle_sha256=hashlib.sha256(b"expected").hexdigest())
    (tmp_path / "ci/original-reference.json").write_text(json.dumps(meta))
    monkeypatch.setattr(fetcher, "ROOT", tmp_path)
    monkeypatch.setenv("GH_TOKEN", "synthetic-test-token")
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/private")
    calls = []
    def get(url, **kwargs):
        calls.append(url)
        return SimpleNamespace(raise_for_status=lambda: None,
            json=lambda: {"private":failure != "public_repository"}, content=b"corrupt")
    monkeypatch.setattr(fetcher.requests, "get", get)
    destination = tmp_path / "reference"
    with pytest.raises(ValueError):
        fetcher.fetch(destination)
    assert not destination.exists()
    assert len(calls) == (1 if failure == "public_repository" else 2)
