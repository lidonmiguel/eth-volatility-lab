"""Synthetic final-year authorization, mixed source units and locked inference checks."""

import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
import zipfile

import numpy as np
import pandas as pd
import pytest

from eth_volatility_lab.acquisition import Archive, Downloader, read_archive
from eth_volatility_lab.baselines import persistence
from eth_volatility_lab.har import walk_forward_har
from eth_volatility_lab.m4 import candidate_grid
from eth_volatility_lab.m5 import FinalArchive, final_inference, load_config, quality_gates, selection_review
from eth_volatility_lab.quality import check_bars, realized_variance
from eth_volatility_lab.tree import walk_forward_tree

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("period,kind", [("2024-12", "monthly"), ("2026-01", "monthly"),
    ("2025-13", "monthly"), ("2025-1", "monthly"), ("2025-01-01", "daily")])
def test_final_archive_has_exact_fixed_scope(period, kind):
    with pytest.raises(ValueError, match="twelve monthly"):
        FinalArchive(period, kind)


def test_development_archive_stays_sealed_and_final_units_are_explicit():
    with pytest.raises(ValueError, match="2025"):
        Archive("2025-01", "monthly")
    assert Archive("2024-12", "monthly").timestamp_unit == "ms"
    archives = [FinalArchive(f"2025-{month:02d}", "monthly") for month in range(1, 13)]
    assert len(archives) == 12 and all(archive.timestamp_unit == "us" for archive in archives)
    assert archives[-1].end == pd.Timestamp("2026-01-01", tz="UTC")


def test_checksum_cache_and_real_parser_preserve_microseconds(tmp_path, monkeypatch):
    archive = FinalArchive("2025-01", "monthly")
    start = pd.Timestamp("2025-01-01", tz="UTC")
    opened = start.value // 1000
    closed = (start + pd.Timedelta(minutes=5) - pd.Timedelta(microseconds=1)).value // 1000
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as handle:
        handle.writestr(archive.filename.replace(".zip", ".csv"), f"{opened},100,101,99,100,2,{closed},200,3,1,100,0\n")
    content = buffer.getvalue()
    checksum = (hashlib.sha256(content).hexdigest() + "  " + archive.filename + "\n").encode()
    def synthetic_download(self, url, path):
        path.write_bytes(checksum if url.endswith("CHECKSUM") else content)
    monkeypatch.setattr(Downloader, "_download", synthetic_download)
    path, entry = Downloader(tmp_path, SimpleNamespace()).fetch(archive)
    assert entry["timestamp_unit"] == "us"
    assert entry["sha256"] == hashlib.sha256(content).hexdigest()
    raw = read_archive(path, archive, entry["sha256"])
    assert raw["open_time"].iloc[0] == start
    assert raw["close_time"].iloc[0] == start + pd.Timedelta(minutes=5) - pd.Timedelta(microseconds=1)
    assert raw["in_archive_range"].all()
    offline = Downloader(tmp_path, SimpleNamespace(), offline=True)
    assert offline.fetch(archive)[1]["timestamp_unit"] == "us"
    assert offline.counts == dict(network_requests=0, cache_hits=1)


def test_mixed_ms_anchor_and_us_final_bars_assign_first_return_correctly(candles):
    raw = candles(start="2025-01-01", unit="us")
    raw.loc[raw.index[0], "timestamp_unit"] = "ms"
    raw.loc[raw.index[0], "close_time"] = pd.Timestamp("2024-12-31 23:59:59.999", tz="UTC")
    raw.loc[raw.index[0], "raw_open_time"] = str(pd.Timestamp("2024-12-31 23:55", tz="UTC").value // 1_000_000)
    raw.loc[raw.index[1]:, ["open", "high", "low", "close"]] = 110.0
    first, end = pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2025-01-03", tz="UTC")
    bars, issues, counts = check_bars(raw, first, end)
    daily = realized_variance(bars, first, end)
    assert issues.empty and counts["missing_slots_with_anchor"] == 0
    assert daily["valid_returns"].tolist() == [288, 288]
    assert daily["rv"].iloc[0] == pytest.approx(np.log(1.1)**2)
    assert daily["rv"].iloc[1] == 0
    _, _, missing_counts = check_bars(raw.iloc[1:], first, end)
    assert missing_counts["missing_slots_with_anchor"] == 1


@pytest.fixture
def final_daily():
    dates = pd.date_range("2019-12-01", "2025-12-31", tz="UTC")
    rng = np.random.default_rng(85)
    return pd.DataFrame(dict(date=dates, rv=np.exp(rng.normal(-7, .6, len(dates))), valid_day=True,
        daily_log_return=rng.normal(0, .02, len(dates)), base_volume=rng.uniform(100, 2000, len(dates))))


def test_final_monthly_har_boundaries_and_future_invariance(final_daily):
    with pytest.raises(ValueError, match="2025"):
        walk_forward_har(final_daily, "2025-01-01", "2025-12-31")
    original, fits, rows = walk_forward_har(final_daily, "2025-01-01", "2025-12-31", final_test=True)
    assert len(fits) == 12 and fits["status"].eq("fitted").all()
    assert fits["training_last_target"].iloc[0] == pd.Timestamp("2024-12-31", tz="UTC")
    assert fits["training_last_target"].iloc[1] == pd.Timestamp("2025-01-31", tz="UTC")
    assert (rows["label_end"] <= rows["fit_origin"]).all()
    assert original["max_source_bar_end"].le(original["logical_cutoff"]).all()
    changed = final_daily.copy()
    changed.loc[changed["date"].ge(pd.Timestamp("2025-06-10", tz="UTC")), "rv"] *= 30
    modified, other_fits, _ = walk_forward_har(changed, "2025-01-01", "2025-12-31", final_test=True)
    past = original["target_date"].le(pd.Timestamp("2025-06-10", tz="UTC"))
    np.testing.assert_array_equal(original.loc[past, "raw_variance_forecast"], modified.loc[past, "raw_variance_forecast"])
    columns = [c for c in fits if c not in {"raw_prediction_min", "forecast_floor_count"}]
    pd.testing.assert_frame_equal(fits.iloc[:6][columns], other_fits.iloc[:6][columns])
    with pytest.raises(ValueError, match="exactly"):
        walk_forward_har(final_daily, "2025-01-01", "2025-11-30", final_test=True)


def test_final_tree_scope_and_completed_monthly_labels(final_daily):
    with pytest.raises(ValueError, match="2025"):
        walk_forward_tree(final_daily, "2025-01-01", "2025-12-31", candidate_grid()[0])
    forecast, fits, audit = walk_forward_tree(final_daily, "2025-01-01", "2025-12-31", candidate_grid()[0], final_test=True)
    assert len(fits) == 12 and forecast["origin_eligible"].all()
    assert (audit["label_end"] <= audit["fit_origin"]).all()
    assert fits["training_last_target"].iloc[0] == pd.Timestamp("2024-12-31", tz="UTC")
    with pytest.raises(ValueError, match="exactly"):
        walk_forward_tree(final_daily, "2024-12-01", "2025-12-31", candidate_grid()[0], final_test=True)


def test_final_quality_gate_precedes_scoring_and_keeps_missing_days(final_daily):
    ledger = final_daily.loc[final_daily["date"].dt.year.eq(2025)].reset_index(drop=True)
    forecast = persistence(final_daily, "2025-01-01", "2025-12-31")
    assert quality_gates(ledger, forecast)["passed"]
    changed = final_daily.copy()
    changed.loc[changed["date"].between(pd.Timestamp("2025-02-01", tz="UTC"), pd.Timestamp("2025-02-20", tz="UTC")), ["valid_day", "rv"]] = [False, np.nan]
    ledger = changed.loc[changed["date"].dt.year.eq(2025)].reset_index(drop=True)
    result = quality_gates(ledger, persistence(changed, "2025-01-01", "2025-12-31"))
    assert not result["passed"] and result["valid_days"] == 345
    assert result["common_scored_days"] < 329


def test_original_selection_rule_is_used_without_equivalence_claim():
    report = dict(proposed_final_candidate="har", differences=[], bootstrap=[])
    for name, mean, high in [("ewma_minus_persistence", -.02, .01), ("har_minus_persistence", -.1, -.01), ("tree_minus_har", -.2, .01)]:
        report["differences"].append(dict(period="overall", comparison=name, delta_qlike=mean))
        report["bootstrap"].append(dict(comparison=name, block_days=7, loss_difference="delta_qlike", covered_mean=mean, ci_low=-.3, ci_high=high))
    review = selection_review(report)
    assert review["candidate"] == "har"
    assert review["inconclusive_tree_har_does_not_establish_equivalence"]


@pytest.mark.parametrize("mean,high,supported", [(-.02, -.001, True), (-.005, -.001, False), (-.02, .001, False), (.02, .05, False)])
def test_frozen_primary_inference_requires_margin_and_uncertainty(mean, high, supported):
    differences = pd.DataFrame([dict(period="overall", comparison="har_minus_persistence", delta_qlike=mean, delta_mae_pp=.1)])
    intervals = pd.DataFrame([dict(comparison="har_minus_persistence", block_days=7,
        loss_difference=loss, available=True, covered_mean=mean, ci_low=-.1 if loss=="delta_qlike" else .01,
        ci_high=high if loss=="delta_qlike" else .2) for loss in ["delta_qlike", "delta_mae_pp"]])
    inference = final_inference(differences, intervals)
    assert inference["meaningful_qlike_improvement_supported"] == supported
    assert inference["secondary_mae_deterioration_supported"]
    assert inference["final_candidate_not_reselected"]


@pytest.mark.parametrize("before,after", [('primary_candidate = "har"','primary_candidate = "tree"'),
    ('test_end = "2025-12-31"','test_end = "2026-12-31"'),
    ('primary_block_days = 7','primary_block_days = 30'),
    ('timestamp_unit_2025 = "us"','timestamp_unit_2025 = "ms"')])
def test_m5_config_rejects_candidate_date_inference_or_unit_changes(tmp_path, before, after):
    path = tmp_path / "bad.toml"
    path.write_text((ROOT / "configs/m5.toml").read_text().replace(before, after))
    with pytest.raises(ValueError, match="without retuning"):
        load_config(path)
