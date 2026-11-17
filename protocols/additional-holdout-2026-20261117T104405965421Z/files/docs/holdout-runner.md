# Separate 2026 historical-holdout runner

Prepared on **2026-11-17** for review. The real 2026 holdout remains unopened; registration, commit and push remain pending. `scripts/evaluate_2026_holdout.py` orchestrates only persistence, frozen EWMA (0.80) and variance-level HAR. It imports the unchanged statistical/data primitives rather than weakening M5's sealed date guards. No tree, feature selection, dashboard extension or new dependency is introduced here.

## Setup and offline fixture replay

Use the existing locked environments and permitted managed interpreter, from the repository root:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) 'dashboard/.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
& $projectPython -m pytest -q --junitxml=reports/holdout-runner-tests.xml
& $projectPython scripts/evaluate_2026_holdout.py --mode synthetic --run-id holdout-synthetic-check --offline
& $projectPython scripts/evaluate_2026_holdout.py --mode synthetic --run-id holdout-synthetic-replay --replay-run holdout-synthetic-check --offline
```

Use fresh run IDs. Synthetic mode generates positive synthetic daily RV with a fixed seed and one explicitly synthetic December-24 gap to test January's 30-day eligibility/restart. It does not load any market data. Its replay accepts only a checksummed artifact explicitly marked `synthetic_test_only`; it cannot read a real-data run through this option. All synthetic outputs are pipeline checks, never empirical results or evidence of model skill. Fixture dates may be 2026 without referring to actual 2026 observations. The tests additionally validate five-minute December/January returns and explicit source timestamp units.

## Temporal and sample contracts

Real targets are exactly January 1–October 31, 2026, 304 UTC dates. The information cutoff is target-D midnight, with the nominal 00:05 processing delay disclosed; retrospective execution times never masquerade as historical publication times. Ten first-of-month expanding HAR fits use eligible completed labels from 2020 onward, ending no later than each fit origin. Daily predictors are constructed with unchanged `har_features`; OLS, training-only scaling and positivity are reused. M5's high-level HAR runner remains sealed: the new script contains only the new monthly orchestration around the original low-level fit/predict functions.

All three forecast tables are saved before joining target outcomes and scoring. Persistence operational eligibility needs one prior valid day; common eligibility for all three needs the prior 30 consecutive valid calendar days and a valid target. EWMA continues its causal state, clears it at invalid days and restarts from 30 consecutive valid days. Nonfinite predictions or failed fits stop the run, without fallback or selective exclusion. Quality gates withhold scores below 289 valid or 274 common dates.

## Full versus supported scores and M5 criterion audit

`sample_metrics.parquet` separately reports each model's **full common-sample QLIKE/MAE** and **bootstrap-supported QLIKE/MAE**, with `full_n`, `supported_n`, `unsupported_n` and candidate-block count for each block length. `base_7d_support.parquet` lists every common date, support flag and reason; 14-/30-day support ledgers are analogous. Uncovered dates belong to contiguous common-date runs shorter than the block length. They stay in the full-sample headline and are not silently discarded. If there are fewer than twenty blocks, support statistics remain descriptive while the interval is explicitly unavailable.

The primary rule is unchanged from frozen M5 JSON `primary_inference` and `m5.final_inference`: **full mean HAR-minus-persistence QLIKE < -0.01 AND supported mean < -0.01 AND available seven-day CI upper bound < 0**. The supported-mean requirement is additional to a shortened verbal rule mentioning only a full mean and an interval, but is **already in M5 code and frozen text**, not introduced by this runner. There is no new requirement that full and supported date sets be equal, nor a new minimum supported-date fraction. Secondary HAR/EWMA, MAE and all sensitivity analyses are exploratory/unadjusted.

One consequence of the finalized period length is disclosed before access: 304 dates permit at most thirty common-date exclusions under the 90% gate. One invalid target with all thirty following origins still inside the period can exclude 31 dates, leaving **273 < 274**; the run then withholds scores. M5's 365-date denominator could tolerate that same 31-date loss. This is a consequence of the existing percentage rule, not a new criterion or a relaxation to be decided after seeing data.

The paired moving-block computation reuses M5's routine exactly: seven days primary, 14/30 descriptive, 2,000 replicates, seed 42, twenty-block minimum. Both contrasts use the same sampled calendar indices. Source blocks never cross gaps or wrap; supported unique dates determine the concatenated/truncated bootstrap sample size. No model refit occurs within bootstrap replicates.

Each influence scenario independently reranks the **original full common sample** by descending absolute HAR-minus-persistence QLIKE, exact ties by ascending date, then removes the first five or ten. This means ten total, not five followed by another ten. The ranking is not recomputed within bootstrap draws or from the secondary comparator. Forecasts/training remain fixed, removed dates create actual gaps, and seven-day blocks/support are rebuilt. Only the original headline determines the primary decision.

## Registration barrier and package contents

`scripts/holdout_registration.py prepare` creates a review-only, non-authorizing package by default. `--for-registration` additionally requires reviewed, committed, clean source. Both require a passing preflight JUnit report and no executable edits after that preflight. Neither command publishes, registers, commits, pushes or reads 2026 observations.

The generated `registration.json` and SHA-256 companion enumerate exact snapshots of:

- The finalized protocol, this runner document, registration guide and `configs/next-evaluation.toml`.
- Root `pyproject.toml`/`uv.lock`, original M5 configuration and accepted archive-checksum configuration.
- Every original research Python source, every local script/helper, and test sources.
- Original M5 protocol/model JSON, checksum companions and frozen snapshots.
- **Hashes only** for accepted pre-2026 `data/processed/m5-final/{daily,bars}.parquet` and `reports/m5-final/{inputs,report}.json`; these market files/reports are not included in the package.
- Source commit/worktree status, owner declaration, fixed dates and preflight counts/report hash.

The package directory contains `files/`, manifest/checksum, `<registration_id>.zip`, bundle checksum and release notes. It lives in ignored `.cache` until an approved registration task. A review-only package is explicitly rejected by real mode, even with a forged local receipt.

After an approved clean-source freeze and independent publication, `capture-receipt` verifies the authenticated GitHub release, resolved tag commit and actual downloaded bundle bytes. It records the manifest/bundle hashes and server times. Real execution repeats these checks; an arbitrary local receipt JSON is insufficient. The effective registration timestamp is the later of release publication and asset update, so mutable releases cannot backdate replacement bytes. Stale/replaced evidence fails, and the first-access marker cannot be rebound. These are provenance/access requirements, not additional statistical success conditions.

The real `--offline` option means **no market downloads**: verification of independent GitHub provenance still requires network access. Fully network-free replay is demonstrated only with synthetic fixtures. A plain cached unsigned receipt cannot independently authenticate its own timestamp, so this runner deliberately does not treat it as sufficient offline authorization.

M5 integrity is verified using its original code fingerprint and protocol/config/model/snapshot/checksum checks, with the original protocol digest additionally pinned. The helper avoids importing unused tree dependencies just to check hashes. Tests execute the unchanged pure M5 `final_inference` body in isolation and compare boundary decisions; the complete historical suite also passes. No frozen source is edited.

## Outputs and pending real execution

The [registration guide](next-evaluation-registration.md) provides exact package/publication/receipt commands. The future real command is:

```powershell
& $projectPython scripts/evaluate_2026_holdout.py --mode real --manifest .cache/holdout-registration/registration.json --receipt .cache/holdout-registration-receipt.json --run-id holdout-2026-registered
```

Do not run it in this milestone. Without a valid publishable registration/receipt it fails before any 2026 file read, cache initialization, market request or first-access marker. The authenticated registration check is separate from market-data access. Real data acquisition, when later authorized, uses only ten explicit microsecond monthly archives in `data/raw/binance/spot/ETHUSDT/5m/holdout-2026-jan-oct/`, with existing checksum/cache/quality primitives and the accepted 2025 final close. Acquisition provenance/unit/quality ledgers go to a fresh `data/processed/<run_id>/`, separate from M5.

`reports/<run_id>/` contains quality/eligibility, three saved prediction tables, ten monthly fit and row-level training ledgers, paired daily losses, full/support score tables, intervals, block starts/support dates/draws, influence rankings/removed dates and rebuilt sensitivity outputs. Reports state data kind, fixed primary decision, own/operational/common coverage, clipping and limitations. Quality failures release a ledger with metrics withheld; implementation failures stop without substituting another model. All generated files stay ignored by Git.

## Actual readiness verification, 2026-11-17

- **115 relevant tests pass in 10.73 seconds**; the **complete 196-test suite passes in 17.72 seconds**, with one benign pytest warning about an already-imported optional UI plugin during warm-up. JUnit records: `reports/holdout-runner-relevant-tests.xml` and `reports/holdout-runner-full-tests.xml`.
- `holdout-synthetic-check` and its replay are **synthetic pipeline checks**, not empirical results. Both retain 304 valid synthetic targets, **281 common dates and ten refits**. The 23 January exclusions come from the deliberately synthetic December-24 gap and unchanged 30-day rule. All **36 Parquet tables** reproduce exactly apart from actual execution timestamps.
- Base full/support counts are **281/281** at each block length. Five-date deletion gives **276 full / 272 supported**: four retained dates are in runs shorter than seven days. Ten-date deletion gives **271 / 262**, with nine such dates. Support ledgers enumerate every date/reason; full-sample headlines do not drop those dates silently.
- A separate synthetic loss-calendar test has **41 full / 40 supported dates** and one isolated unsupported date. Its unfavorable full mean blocks promotion despite a favorable supported interval. Strict -0.01/zero boundary decisions match M5. Influence source blocks are rebuilt and checked against actual retained dates.
- Missing/mismatched receipts stop before the real loader. Protocol/config/runner drift, review-only packages, draft/wrong-tag releases, altered assets, stale timestamps and incompatible/pre-registration markers are rejected. GitHub responses are **mocked in tests**: no live release/registration or end-to-end publication is claimed.
- All **222 protected original research/configuration/protocol/M4/M5 files** retain their hashes. M5 fingerprint remains `e9209686d4b4aefaf35a3ac5ba9a71e85b608cef8e719782eea6b9fe2b34abf8`; protocol checksum remains `68a44d1938dd9ade329f6301ef44bb87093c58785609d50664ce322b93ae99ff`. No 2026 market ZIP or real first-access marker exists. Audit: `reports/holdout-runner-readiness-verification.json`.

The initial sandboxed run stalled loading existing native SciPy/tree dependencies. Full verification succeeded with the same locked packages/interpreter under the host user, fresh user-owned pytest scratch/cache paths and optional UI imports warmed before the fixed AppTest timeout. No dependency, model, security policy or global Git configuration changed. When switching Windows users, use fresh project-local `--basetemp` and `-o cache_dir=...` rather than deleting another user's scratch path. The new standalone runner avoids unused native tree imports. Synthetic tests also exposed a timestamp JSON serialization defect, corrected before the review freeze with no real holdout access or effect on test integrity.

Real 2026 acquisition/quality/performance and live registration publication remain unexercised. The candidate is review-only until approved clean-source freezing and independent registration. Registration, commit and push remain pending; no empirical 2026 score is reported.
