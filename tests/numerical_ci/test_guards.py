"""Synthetic guard tests; no empirical values or market requests are needed."""

import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("numerical_ci_guard_module", ROOT / "ci/numerical_reproduction.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def test_changed_terms_stop_before_cache_creation(monkeypatch, tmp_path):
    monkeypatch.setattr(runner.requests, "get", lambda *a, **k: SimpleNamespace(
        content=b"changed terms", raise_for_status=lambda: None))
    cache = tmp_path / "market-cache"
    with pytest.raises(ValueError, match="no market request"):
        runner.prepare(cache)
    assert not cache.exists()


def test_reviewed_terms_are_saved_with_identical_bytes(monkeypatch, tmp_path):
    root = tmp_path / "repo"
    (root / "ci").mkdir(parents=True)
    content = b"synthetic terms\r\n"
    (root / "ci/terms-review.json").write_text(json.dumps(dict(
        download_url="https://example.invalid/terms", sha256=hashlib.sha256(content).hexdigest())))
    (root / "ci/DATA_NOTICE.md").write_text("Synthetic notice")
    monkeypatch.setattr(runner, "ROOT", root)
    monkeypatch.setattr(runner, "SHARE", tmp_path / "share")
    monkeypatch.setattr(runner.requests, "get", lambda *a, **k: SimpleNamespace(
        content=content, raise_for_status=lambda: None))
    cache = tmp_path / "cache"
    runner.prepare(cache)
    for folder in [cache, cache / "final-2025"]:
        assert (folder / "TERMS_AND_CONDITIONS.md").read_bytes() == content
        assert json.loads((folder / "manifest.json").read_text())["terms"]["sha256"] == hashlib.sha256(content).hexdigest()


def test_unapproved_artifact_fails_upload_finalization(monkeypatch, tmp_path):
    root = tmp_path / "repo"
    (root / "ci").mkdir(parents=True)
    (root / "ci/DATA_NOTICE.md").write_text("Synthetic notice")
    output = tmp_path / "output"
    share = output / "share"
    share.mkdir(parents=True)
    (share / "raw-market.zip").write_bytes(b"not approved")
    monkeypatch.setattr(runner, "ROOT", root)
    monkeypatch.setattr(runner, "OUTPUT", output)
    monkeypatch.setattr(runner, "SHARE", share)
    with pytest.raises(ValueError, match="Unapproved artifact"):
        runner.finalize()
    assert not (share / "manifest.json").exists()
