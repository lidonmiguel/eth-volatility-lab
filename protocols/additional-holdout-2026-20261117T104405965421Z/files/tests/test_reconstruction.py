"""Source-only contracts for portable reproduction without historical report metadata."""

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("rebuild_dashboard_artifacts", ROOT / "scripts/rebuild_dashboard_artifacts.py")
rebuild = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rebuild)


def test_source_configuration_has_exact_scope_and_no_market_observations():
    pairs = rebuild.source_entries(ROOT / "configs/source-checksums.json")
    assert len(pairs) == 74
    assert sum(archive.timestamp_unit == "us" for archive, _ in pairs) == 12
    assert pairs[0][0].period == "2019-11-30"
    assert pairs[-1][0].period == "2025-12"
    assert all(set(entry) == {"filename", "kind", "url", "sha256", "timestamp_unit"} for _, entry in pairs)


@pytest.mark.parametrize("change", ["url", "sha256", "scope"])
def test_changed_source_scope_checksum_or_url_is_rejected(tmp_path, change):
    manifest = json.loads((ROOT / "configs/source-checksums.json").read_text())
    if change == "scope":
        manifest["archives"].pop()
    elif change == "sha256":
        manifest["archives"][0][change] = "not-a-checksum"
    else:
        manifest["archives"][0][change] = "https://example.invalid/other-market.zip"
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        rebuild.source_entries(path)


def test_prior_close_object_flag_is_restored_as_boolean_without_changing_values():
    bars = pd.DataFrame(dict(bar_valid=[True], in_archive_range=pd.Series([True], dtype=object).to_numpy(), close=[100.0]),
        index=pd.DatetimeIndex([pd.Timestamp("2024-12-31 23:55", tz="UTC")], name="open_time"))
    anchor = rebuild.final_anchor(bars)
    assert anchor["in_archive_range"].dtype == bool
    assert anchor["in_archive_range"].all()
    assert anchor["close"].tolist() == [100.0]
