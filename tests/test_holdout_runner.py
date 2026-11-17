"""Synthetic holdout mechanics and mocked registration; no 2026 market I/O."""

import copy
import ast
import json
from pathlib import Path
import sys
import socket
import zipfile

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import evaluate_2026_holdout as runner
import holdout_registration as registration
from eth_volatility_lab.acquisition import Archive, read_archive
from eth_volatility_lab.baselines import ewma, persistence
from eth_volatility_lab.har import har_features
# Execute the unchanged pure M5 rule in isolation; importing its high-level
# runner would unnecessarily load the unrelated native tree dependencies.
node = next(node for node in ast.parse((ROOT/"src/eth_volatility_lab/m5.py").read_text(encoding="utf-8")).body
    if isinstance(node, ast.FunctionDef) and node.name == "final_inference")
namespace = {}
exec(compile(ast.Module(body=[node], type_ignores=[]), "frozen_m5_final_inference", "exec"), namespace)
final_inference = namespace["final_inference"]


@pytest.fixture(scope="module")
def spec():
    return runner.load_spec(ROOT / "configs/next-evaluation.toml")


@pytest.fixture(scope="module")
def fixture_daily():
    return runner.synthetic_daily()


def test_january_features_and_ten_completed_label_refits(spec, fixture_daily):
    forecasts, fits, audit = runner.forecast_har(fixture_daily, spec, pd.Timestamp.now(tz="UTC"))
    assert len(forecasts) == 304 and len(fits) == 10
    assert fits["origin"].dt.strftime("%Y-%m-%d").tolist() == spec["refit_dates"]
    assert (audit["label_end"] <= audit["fit_origin"]).all()
    assert (audit["max_source_bar_end"] <= audit["target_date"]).all()
    # The gap makes late-December targets ineligible as HAR fitting rows.
    assert fits.iloc[0]["last_training_target"] == pd.Timestamp("2025-12-23", tz="UTC")
    assert not forecasts.iloc[:23]["origin_eligible"].any()
    assert forecasts.iloc[23:]["origin_eligible"].all()
    row = forecasts.loc[forecasts["target_date"].eq(pd.Timestamp("2026-01-24", tz="UTC"))].iloc[0]
    original = har_features(fixture_daily).set_index("target_date").loc["2026-01-24"]
    np.testing.assert_array_equal(row[runner.COMPONENTS].to_numpy(), original[runner.COMPONENTS].to_numpy())
    assert row["logical_cutoff"] == pd.Timestamp("2026-01-24", tz="UTC")
    assert fits.iloc[-1]["last_label_end"] <= pd.Timestamp("2026-10-01", tz="UTC")


def test_complete_december_supplies_january_features_and_last_label(spec, fixture_daily):
    daily = fixture_daily.copy()
    daily.loc[daily["date"].eq(pd.Timestamp("2025-12-24", tz="UTC")), ["rv", "valid_day"]] = [.001, True]
    predicted, fits, _ = runner.forecast_har(daily, spec, pd.Timestamp.now(tz="UTC"))
    history = daily.set_index("date")["rv"]
    assert predicted.iloc[0]["rv_1d"] == history.loc["2025-12-31"]
    assert predicted.iloc[0]["rv_7d"] == pytest.approx(history.loc["2025-12-25":"2025-12-31"].mean())
    assert predicted.iloc[0]["rv_30d"] == pytest.approx(history.loc["2025-12-02":"2025-12-31"].mean())
    assert fits.iloc[0]["last_training_target"] == pd.Timestamp("2025-12-31", tz="UTC")
    assert fits.iloc[0]["last_label_end"] == pd.Timestamp("2026-01-01", tz="UTC")


def test_future_mutation_cannot_change_earlier_forecasts(spec, fixture_daily):
    changed = fixture_daily.copy()
    changed.loc[changed["date"].ge(pd.Timestamp("2026-06-15", tz="UTC")), "rv"] *= 100
    executed = pd.Timestamp("2026-11-01", tz="UTC")
    before, _, _ = runner.forecast_har(fixture_daily, spec, executed)
    after, _, _ = runner.forecast_har(changed, spec, executed)
    mask = before["target_date"].le(pd.Timestamp("2026-06-15", tz="UTC"))
    pd.testing.assert_frame_equal(before.loc[mask], after.loc[mask], check_exact=True)
    for function, args in [(persistence, ()), (ewma, (.8,))]:
        a = function(fixture_daily, spec["target_start"], spec["target_end"], *args, executed_at=executed)
        b = function(changed, spec["target_start"], spec["target_end"], *args, executed_at=executed)
        pd.testing.assert_frame_equal(a.loc[mask], b.loc[mask], check_exact=True)


def test_common_eligibility_and_ewma_restart(spec, fixture_daily):
    p = persistence(fixture_daily, spec["target_start"], spec["target_end"])
    e = ewma(fixture_daily, spec["target_start"], spec["target_end"], .8)
    assert p["origin_eligible"].sum() == 304 and p["common_origin_eligible"].sum() == 281
    assert e["origin_eligible"].equals(p["common_origin_eligible"])
    seed = fixture_daily.set_index("date").loc["2025-12-25":"2026-01-23", "rv"].mean()
    assert e.iloc[23]["raw_variance_forecast"] == pytest.approx(seed)


@pytest.mark.parametrize("unit", ["ms", "us"])
def test_explicit_units_and_synthetic_new_year_return(tmp_path, candles, unit):
    frame = candles("2026-01-01", days=1, unit=unit)
    frame.loc[frame.index > 0, ["open", "high", "low", "close"]] = 110.
    anchor, raw = frame.iloc[:1].copy(), frame.iloc[1:].copy()
    archive = type("SyntheticArchive", (), {"filename":"ETHUSDT-5m-synthetic.zip", "timestamp_unit":unit,
        "start":pd.Timestamp("2026-01-01", tz="UTC"), "end":pd.Timestamp("2026-01-02", tz="UTC")})()
    divisor = 1000000 if unit == "ms" else 1000
    source = pd.DataFrame({"open_time":raw["open_time"].astype("int64") // divisor,
        **{key:raw[key] for key in ["open", "high", "low", "close", "base_volume"]},
        "close_time":raw["close_time"].astype("int64") // divisor,
        **{key:raw[key] for key in ["quote_volume", "trade_count", "taker_base_volume", "taker_quote_volume"]}, "ignore":0})
    path = tmp_path / archive.filename
    with zipfile.ZipFile(path, "w") as handle:
        handle.writestr(archive.filename.replace(".zip", ".csv"), source.to_csv(index=False, header=False))
    parsed = read_archive(path, archive, registration.digest(path))
    assert parsed["in_archive_range"].all()
    anchor["bar_valid"] = True
    if unit == "ms":
        with pytest.raises(ValueError, match="microsecond"):
            runner.combine_candles(anchor, parsed, archive.start, archive.end)
    else:
        _, daily, _, _ = runner.combine_candles(anchor, parsed, archive.start, archive.end)
        assert daily.iloc[0]["valid_returns"] == 288
        assert daily.iloc[0]["rv"] == pytest.approx(np.log(1.1)**2)


@pytest.mark.parametrize("period,kind", [("2025-12","monthly"),("2026-11","monthly"),("2026-01-01","daily")])
def test_archive_scope_stays_separate_from_m5(period, kind):
    with pytest.raises(ValueError):
        runner.HoldoutArchive(period, kind)
    with pytest.raises(ValueError):
        Archive("2026-01", "monthly")


def paired_fixture():
    dates = pd.date_range("2020-01-01", periods=20, tz="UTC").append(pd.DatetimeIndex([pd.Timestamp("2020-02-01", tz="UTC")])).append(pd.date_range("2020-02-15", periods=20, tz="UTC"))
    frame = pd.DataFrame({"target_date":dates, "scored":True})
    for model, loss in [("persistence", 1.), ("ewma", .99), ("har", .98)]:
        frame[model + "_qlike"] = loss
        frame[model + "_mae_pp"] = abs(loss)
    frame.loc[20, "har_qlike"] = 3.
    return frame


def test_full_and_supported_scores_explain_isolated_dates(spec, tmp_path):
    metrics, intervals = runner.bootstrap_analysis(paired_fixture(), spec, [7], tmp_path)
    assert set(metrics["full_n"]) == {41} and set(metrics["supported_n"]) == {40}
    assert set(metrics["candidate_blocks"]) == {28}
    support = pd.read_parquet(tmp_path / "base_7d_support.parquet")
    assert support.loc[~support["supported"], "target_date"].iloc[0] == pd.Timestamp("2020-02-01", tz="UTC")
    assert support.loc[~support["supported"], "unsupported_reason"].iloc[0] == "contiguous_run_shorter_than_7_days"
    row = intervals.loc[intervals["comparison"].eq("har_minus_persistence") & intervals["loss_difference"].eq("delta_qlike")].iloc[0]
    assert row["covered_mean"] == pytest.approx(-.02) and row["full_mean"] > 0
    assert not runner.primary_decision(intervals, spec)["meaningful_qlike_improvement_supported"]
    a = pd.read_parquet(tmp_path / "base_har_minus_persistence_7d_draws.parquet")
    b = pd.read_parquet(tmp_path / "base_har_minus_ewma_7d_draws.parquet")
    assert len(a) == len(b) == 2000
    np.testing.assert_allclose(a["delta_qlike"] - b["delta_qlike"], -.01, atol=1e-12)


@pytest.mark.parametrize("full,covered,upper,available", [(-.02,-.02,-.001,True),(-.01,-.02,-.001,True),
    (-.02,-.01,-.001,True),(-.02,-.02,0.,True),(-.02,-.02,-.001,False),(-.005,-.02,-.001,True)])
def test_strict_success_rule_equals_original_m5(spec, full, covered, upper, available):
    row = dict(scenario="base", comparison="har_minus_persistence", block_days=7, loss_difference="delta_qlike",
        available=available, full_mean=full, covered_mean=covered, ci_high=upper, ci_low=-.1, common_n=41, covered_n=40)
    table = pd.DataFrame([row, {**row,"loss_difference":"delta_mae_pp"}])
    differences = pd.DataFrame([dict(period="overall", comparison="har_minus_persistence", delta_qlike=full, delta_mae_pp=0.)])
    assert runner.primary_decision(table, spec)["meaningful_qlike_improvement_supported"] == final_inference(differences, table)["meaningful_qlike_improvement_supported"]


def test_influence_ties_and_blocks_are_rebuilt(spec, tmp_path):
    dates = pd.date_range("2020-01-01", periods=90, tz="UTC")
    frame = pd.DataFrame({"target_date":dates, "scored":True})
    for model in runner.MODELS:
        frame[model+"_qlike"], frame[model+"_mae_pp"] = 0., 0.
    frame.loc[[20,40,60,80,5,10,30,50,70,85], "har_qlike"] = [5,-5,4,-4,3,-3,2,-2,1,-1]
    shuffled = frame.sample(frac=1, random_state=3).reset_index(drop=True)
    ranked = runner.influence_ranking(shuffled)
    assert ranked.iloc[:4]["target_date"].tolist() == [dates[20],dates[40],dates[60],dates[80]]
    _, intervals = runner.influence_sensitivity(shuffled, spec, tmp_path)
    for count in [5,10]:
        removed = pd.read_parquet(tmp_path / f"exclude_{count}_removed_dates.parquet")
        assert removed["target_date"].tolist() == ranked.iloc[:count]["target_date"].tolist()
        support = pd.read_parquet(tmp_path / f"exclude_{count}_7d_support.parquet")
        blocks = pd.read_parquet(tmp_path / f"exclude_{count}_7d_blocks.parquet")
        retained = set(support["target_date"])
        assert len(support) == 90-count
        for start in blocks["block_start"]:
            assert set(pd.date_range(start, periods=7, tz="UTC")) <= retained
        assert not set(removed["target_date"]) & retained
    assert frame["scored"].all() and set(intervals["scenario"]) == {"exclude_5","exclude_10"}


def test_insufficient_blocks_do_not_create_another_success_rule(spec):
    metrics, intervals = runner.bootstrap_analysis(paired_fixture().iloc[:10], spec, [7])
    assert not intervals["available"].any() and set(metrics["supported_n"]) == {10}
    assert not runner.primary_decision(intervals, spec)["meaningful_qlike_improvement_supported"]


def test_single_interior_invalid_day_can_fail_the_fixed_gate(spec, fixture_daily, tmp_path):
    daily = fixture_daily.copy()
    daily.loc[daily["date"].eq(pd.Timestamp("2025-12-24", tz="UTC")), ["rv","valid_day"]] = [.001,True]
    daily.loc[daily["date"].eq(pd.Timestamp("2026-04-15", tz="UTC")), ["rv","valid_day","reasons"]] = [np.nan,False,"synthetic_gap_only"]
    result = runner.run_daily(daily, spec, tmp_path/"failed-quality", "synthetic_test_only")
    assert result["gates"]["common_n"] == 273 and result["metrics_withheld"]
    assert not (tmp_path/"failed-quality/paired_daily_losses.parquet").exists()


@pytest.fixture
def published_fixture(tmp_path):
    # Mocked provider only: no publication or actual registration is performed.
    preflight = tmp_path/"unit-preflight.xml"
    preflight.write_text('<testsuites><testsuite tests="1" failures="0" errors="0" skipped="0"/></testsuites>')
    package = tmp_path/"package"
    record = registration.prepare(ROOT, package, preflight)
    assert record["review_only"]
    record.update(review_only=False, source_worktree_status=[], prepared_at_utc=(pd.Timestamp.now(tz="UTC")-pd.Timedelta(days=4)).isoformat())
    (package/"registration.json").write_text(json.dumps(record), encoding="utf-8")
    (package/"registration.sha256").write_text(registration.digest(package/"registration.json"), encoding="utf-8")
    bundle = package/(record["registration_id"]+".zip")
    with zipfile.ZipFile(bundle,"w") as archive:
        for path in [package/"registration.json",package/"registration.sha256",*sorted((package/"files").rglob("*"))]:
            if path.is_file():
                archive.write(path,path.relative_to(package).as_posix())
    (package/"bundle.sha256").write_text(registration.digest(bundle), encoding="utf-8")
    stamp = (pd.Timestamp.now(tz="UTC")-pd.Timedelta(days=2)).isoformat()
    release = dict(id=99,draft=False,tag_name=record["registration_id"],created_at=stamp,published_at=stamp,
        html_url=f"https://github.com/{registration.REPOSITORY}/releases/tag/{record['registration_id']}",
        assets=[dict(id=100,name=bundle.name,updated_at=stamp)])
    class Provider:
        def json(self, resource):
            assert resource == "releases/99"
            return copy.deepcopy(release)
        def asset(self, identifier):
            assert identifier == 100
            return bundle.read_bytes()
        def commit(self, tag):
            assert tag == record["registration_id"]
            return "a"*40
    provider, receipt = Provider(), tmp_path/"test-only-receipt.json"
    registration.capture_receipt(ROOT, package/"registration.json",99,"a"*40,receipt,provider)
    return package,receipt,provider,release


def test_receipt_matches_independent_bundle_and_first_access(published_fixture,tmp_path):
    package,receipt,provider,_ = published_fixture
    verified = registration.verify_receipt(ROOT,package/"registration.json",receipt,provider)
    marker = runner.access_marker(tmp_path,verified)
    assert marker.is_file() and runner.access_marker(tmp_path,verified) == marker
    changed = registration.RegisteredHoldout(verified.manifest,{**verified.evidence,"bundle_sha256":"f"*64})
    with pytest.raises(ValueError,match="different registration"):
        runner.access_marker(tmp_path,changed)


def test_absent_receipt_stops_cli_before_data_access(monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError("Holdout loader reached without registration")
    monkeypatch.setattr(runner,"load_real_data",forbidden)
    monkeypatch.setattr(registration,"GitHubEvidence",forbidden)
    assert runner.main(["--mode","real","--run-id","test-absent-receipt-only"]) == 1
    assert not (ROOT/"reports/test-absent-receipt-only").exists()


def test_mismatched_receipt_stops_cli_before_data_access(published_fixture,monkeypatch):
    package,receipt,provider,_ = published_fixture
    value = json.loads(receipt.read_text())
    value["manifest_sha256"] = "0"*64
    receipt.write_text(json.dumps(value))
    monkeypatch.setattr(registration,"GitHubEvidence",lambda:provider)
    monkeypatch.setattr(runner,"load_real_data",lambda *args:pytest.fail("Holdout accessed with mismatched receipt"))
    assert runner.main(["--mode","real","--run-id","test-mismatched-receipt-only","--manifest",str(package/"registration.json"),"--receipt",str(receipt)]) == 1


@pytest.mark.parametrize("relative",["docs/next-evaluation-protocol.md","configs/next-evaluation.toml","scripts/evaluate_2026_holdout.py"])
def test_changed_frozen_files_block_receipt(published_fixture,monkeypatch,relative):
    package,receipt,provider,_ = published_fixture
    original = registration.digest
    monkeypatch.setattr(registration,"digest",lambda path:"0"*64 if Path(path)==ROOT/relative else original(path))
    with pytest.raises(ValueError,match="Frozen protocol/configuration/runner"):
        registration.verify_receipt(ROOT,package/"registration.json",receipt,provider)


@pytest.mark.parametrize("defect",["draft","tag","asset","stale"])
def test_plain_local_receipt_cannot_replace_independent_proof(published_fixture,defect):
    package,receipt,provider,release = published_fixture
    if defect == "draft":
        release["draft"] = True
    elif defect == "tag":
        release["tag_name"] = "different"
    elif defect == "asset":
        provider.asset = lambda identifier:b"different-published-bundle"
    else:
        release["assets"][0]["updated_at"] = (pd.Timestamp.now(tz="UTC")-pd.Timedelta(days=1)).isoformat()
    with pytest.raises(ValueError):
        registration.verify_receipt(ROOT,package/"registration.json",receipt,provider)


def test_review_only_package_cannot_unlock_real_execution(tmp_path):
    preflight = tmp_path/"preflight.xml"
    preflight.write_text('<testsuites><testsuite tests="1" failures="0" errors="0"/></testsuites>')
    registration.prepare(ROOT,tmp_path/"review",preflight)
    with pytest.raises(ValueError,match="review-only"):
        registration.verify_package(ROOT,tmp_path/"review/registration.json")


def test_first_access_marker_cannot_predate_registration(published_fixture,tmp_path):
    package,receipt,provider,_ = published_fixture
    verified = registration.verify_receipt(ROOT,package/"registration.json",receipt,provider)
    marker = runner.access_marker(tmp_path,verified)
    value = json.loads(marker.read_text())
    value["first_access_at_utc"] = (pd.Timestamp(verified.evidence["registered_at_utc"])-pd.Timedelta(days=1)).isoformat()
    marker.write_text(json.dumps(value))
    with pytest.raises(ValueError,match="does not follow"):
        runner.access_marker(tmp_path,verified)


def test_unmarked_existing_holdout_cache_requires_audit(published_fixture,tmp_path):
    package,receipt,provider,_ = published_fixture
    verified = registration.verify_receipt(ROOT,package/"registration.json",receipt,provider)
    cache = tmp_path/"data/raw/synthetic-test-only"
    cache.mkdir(parents=True)
    (cache/"ETHUSDT-5m-2026-01.zip").write_bytes(b"synthetic-test-only")
    with pytest.raises(ValueError,match="unmarked 2026 cache"):
        runner.access_marker(tmp_path,verified)


def test_cli_offline_replay_and_forecast_save_before_scoring(spec,tmp_path,monkeypatch):
    (tmp_path/"configs").mkdir()
    (tmp_path/"configs/next-evaluation.toml").write_bytes((ROOT/"configs/next-evaluation.toml").read_bytes())
    monkeypatch.setattr(runner,"ROOT",tmp_path)
    monkeypatch.setattr(runner,"verify_m5",lambda root:registration.verify_m5(ROOT))
    def no_network(*args,**kwargs):
        raise AssertionError("Synthetic replay attempted network access")
    monkeypatch.setattr(socket.socket,"connect",no_network)
    monkeypatch.setattr(socket,"getaddrinfo",no_network)
    monkeypatch.setattr(registration,"GitHubEvidence",no_network)
    score = runner.score_arrays
    current = ["cli-first"]
    def check_saved(*args):
        assert all((tmp_path/"reports"/current[0]/(model+"_predictions.parquet")).exists() for model in runner.MODELS)
        return score(*args)
    monkeypatch.setattr(runner,"score_arrays",check_saved)
    assert runner.main(["--mode","synthetic","--run-id","cli-first","--offline"]) == 0
    current[0] = "cli-replay"
    assert runner.main(["--mode","synthetic","--run-id","cli-replay","--replay-run","cli-first","--offline"]) == 0
    for path in (tmp_path/"reports/cli-first").glob("*.parquet"):
        left,right = pd.read_parquet(path),pd.read_parquet(tmp_path/"reports/cli-replay"/path.name)
        pd.testing.assert_frame_equal(left.drop(columns=["executed_at"],errors="ignore"),right.drop(columns=["executed_at"],errors="ignore"),check_exact=True)


def test_offline_synthetic_replay_matches_numerical_tables(spec,fixture_daily,tmp_path):
    first,second = tmp_path/"first",tmp_path/"second"
    a = runner.run_daily(fixture_daily,spec,first,"synthetic_test_only")
    b = runner.run_daily(fixture_daily.copy(),spec,second,"synthetic_test_only")
    assert a["gates"] == b["gates"] == dict(calendar_n=304,valid_n=304,common_n=281,required_valid_n=289,required_common_n=274,passed=True)
    assert a["monthly_refits"] == b["monthly_refits"] == 10
    for path in first.glob("*.parquet"):
        left,right = pd.read_parquet(path),pd.read_parquet(second/path.name)
        pd.testing.assert_frame_equal(left.drop(columns=["executed_at"],errors="ignore"),right.drop(columns=["executed_at"],errors="ignore"),check_exact=True)
    paired = pd.read_parquet(first/"paired_daily_losses.parquet")
    assert paired.loc[paired["scored"],"har_operational"].all()
    assert set(a["operational_coverage"]) == set(runner.MODELS)
