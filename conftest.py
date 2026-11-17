"""Active pytest isolation around the unchanged pre-access registration tests."""

import json
from pathlib import Path
import shutil

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent
REGISTRATION_ID = "additional-holdout-2026-20261117T104405965421Z"


@pytest.fixture(scope="session")
def registration_source_fixture(tmp_path_factory):
    """Frozen source plus synthetic hash-only inputs; never copy real observations."""
    root = tmp_path_factory.mktemp("registration-source")
    snapshot = PROJECT_ROOT / "protocols" / REGISTRATION_ID
    record = json.loads((snapshot / "registration.json").read_text(encoding="utf-8"))
    for name in record["files_sha256"]:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(snapshot / "files" / name, target)
    # These unit tests only hash the history inputs. They never parse market data.
    # Deliberately labeled synthetic bytes cannot be mistaken for accepted Parquet.
    for name in record["history_files_sha256"]:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"synthetic-test-only registration history digest fixture\n")
    return root


@pytest.fixture(autouse=True)
def isolate_frozen_registration_tests(request, monkeypatch):
    """Change only test paths, keeping registration checks and source bytes intact."""
    module = request.module
    if Path(module.__file__).resolve() != PROJECT_ROOT / "tests/test_holdout_runner.py":
        return
    root = request.getfixturevalue("registration_source_fixture")
    monkeypatch.setattr(module, "ROOT", root)
    monkeypatch.setattr(module.runner, "ROOT", root)
    monkeypatch.setattr(module.registration, "ROOT", root)
