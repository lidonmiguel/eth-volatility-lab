# Reproducing M1-M6

M1 implements development-only Binance spot ETH/USDT acquisition, quality checks, daily RV and persistence; its CLI still rejects 2025. M2-M4 add the frozen comparisons. M5 separately freezes and executes the exact final year under an immutable protocol; it is now evaluated. Run from the repository root. Python/dependencies, data, plots and reports are local; no secrets or exchange account are needed. See the final M5 section for the permitted interpreter on this machine and the original-protocol offline replay.

## Environment (Windows PowerShell)

Prerequisite: `uv` on PATH. This implementation was exercised with uv 0.11.24 on Windows x64 and CPython 3.12.12. The project supports the tested Python 3.12 minor series; `.python-version` fixes the patch version and `uv.lock` fixes dependency versions and distribution hashes. See [uv's official project guide](https://docs.astral.sh/uv/guides/projects/).

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache\uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.python'
uv python install 3.12.12 --no-bin --no-registry
uv sync --locked
```

The commands install the managed interpreter inside `.python`, create `.venv`, and do not register Python or modify the global interpreter/PATH. These directories and `.cache` are ignored. `./scripts/bootstrap.ps1` is an equivalent convenience wrapper only where local policy permits script execution. This machine blocks `.ps1` execution, so the verified reproduction path is the manual commands above; do not change execution policy for this project. On Linux/macOS use the same uv commands with equivalent environment-variable syntax, then `.venv/bin/python`; those platforms have not been exercised here.

**Current Windows M5 execution:** Application Control now blocks the `.venv/Scripts/python.exe` launcher, including elevated execution. The already-installed underlying managed CPython **3.12.12** is permitted and imports the **same locked `.venv` packages** using the explicit process path in the M5 section. No policy, binary, interpreter version or dependency was replaced. Earlier `.venv` commands are the original milestone entry points; when needed, run their `-m ...` arguments through `& $projectPython` after the M5 path setup below.

NumPy is restricted below 2.4 for the tested pandas 2.x combination after the initial newest-NumPy resolution emitted compatibility deprecations. The lock selects NumPy 2.3.5. Matplotlib is introduced in M1 because this milestone explicitly requires a forecast plot. M4 adds scikit-learn 1.9.1 and direct threadpoolctl 3.7.0, preserving prior runtime versions; their transitive packages are recorded in the same lock. No dashboard dependency is installed.

## Tests, then pilot, then development

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m eth_volatility_lab --mode pilot --run-id pilot
.\.venv\Scripts\python.exe -m eth_volatility_lab --mode development --run-id development
```

Use fresh run IDs: existing run directories are never overwritten. Ordinary tests use synthetic data and mocked HTTP only; test scratch files are confined to `.cache/pytest`. The real pipeline has no synthetic-data fallback.

The pilot downloads December 2019, January/February 2020, and November 30, 2019 for the preceding close. It evaluates January 1-February 29, 2020 as **pipeline checks, not model-performance evidence**. Millisecond and microsecond normalization are both tested synthetically; the real pilot does not access January 2025.

Development mode refuses to proceed without an accepted pilot record matching current code/config hashes. It then acquires December 2019 through December 2024 plus the preceding-close day, and evaluates **2023-01-01 to 2024-12-31**. It has no final-test mode. Market, dates, units, quality thresholds, throttle/timeouts and forecast floor are in [configs/m1.toml](../configs/m1.toml).

Each source ZIP is verified against its published SHA-256 checksum and tested for ZIP integrity before parsing. The cache is rehashed on reuse; a successful manifest is required. The terms snapshot and its hash are also retained. Source intervals with no candle remain missing; there is no imputation or zero-return replacement. Exact duplicate collapse and conflicting/invalid rows have explicit ledgers.

## Cached/offline replay

After a successful online run:

```powershell
.\.venv\Scripts\python.exe -m eth_volatility_lab --mode pilot --offline --run-id pilot-replay
.\.venv\Scripts\python.exe -m eth_volatility_lab --mode development --offline --run-id development-replay
```

Offline mode makes no HTTP requests and fails if a required cached ZIP/checksum/terms record is missing or corrupt. A changed code/configuration requires a new accepted pilot; a dependency change must update the lock deliberately, not by silently dropping `--locked`.

The two February-2020 missing stretches were also checked directly against the same exchange's public REST API. Reproduce this optional audit with the following command; it records raw responses, hashes and timestamps under ignored `data/raw/.../recovery-probes`, never changes the dataset, and never scores outcomes:

```powershell
.\.venv\Scripts\python.exe scripts/probe_pilot_gaps.py
# With the audited responses already cached:
.\.venv\Scripts\python.exe scripts/probe_pilot_gaps.py --offline
```

The February 9 interval returned no bars. The February 19 query returned only the already-known early-close candle, not the 70 missing bars. These are observed responses, not a claim that every historical gap has been individually probed. The audit also saves current `exchangeInfo` limits rather than assuming a permanent request allowance.

## Artifacts and interpretation

- `data/raw/binance/spot/ETHUSDT/5m/`: original ZIPs/checksums, terms snapshot and acquisition manifest. The anchor-day archive includes unused rows; only its last close enters the processed grid.
- `data/processed/<run_id>/bars.parquet`: full five-minute grid including the anchor, provenance, quality reasons and adjacent log returns.
- `data/processed/<run_id>/daily.parquet`: full daily calendar, counts, RV, volatility percent and invalid-day reasons.
- `reports/<run_id>/report.md` and `report.json`: data quality, coverage gates, score definitions, exact-date metrics, versions, input/config/code hashes, runtime and byte counts.
- `reports/<run_id>/inputs.json`, `bar_issues.parquet`, `daily_quality.parquet`, `excluded_dates.parquet`: provenance and complete diagnostic ledgers.
- `reports/<run_id>/predictions.parquet`: forecasts saved before joining outcomes; `scored_predictions.parquet`: observed outcomes and daily losses after gates pass.
- `reports/<run_id>/forecast_vs_observed.png`: saved daily volatility-percent plot on common eligible dates, with gaps retained.

All these generated files remain ignored by Git. Differences in run IDs, actual execution times, acquisition/cache counters and runtime are expected across replays; sorted data, eligibility and numerical scores must reproduce under the same verified inputs/code/environment. Historical archives may be revised upstream; retaining exact bytes/hashes is necessary to reproduce a particular snapshot.

QLIKE uses `log(h) + y/h` in squared decimal-return units; it may be negative. Volatility MAE is in **percentage points per daily observation**, not variance units or annualized percent. Report both persistence-only coverage and the stricter common eligibility requiring 30 preceding complete calendar days. Do not divide a QLIKE difference by a negative score to claim a percentage improvement.

The pilot technical gate differs explicitly from full-year validation: at least 95% valid pilot days and two common scored dates, with all exclusions reported. Development retains 95% valid days per study year and 90% common evaluation dates in each validation year. If development gates fail, the report is saved but metrics/plot are withheld and the command exits unsuccessfully. See the documented clarification in [methodology](methodology.md#2-quality-and-incomplete-day-policy).

No inference about another model, real-time availability, or the untouched 2025 test follows from these persistence results. Public display remains subject to the dataset terms in [requirements](requirements.md).

## M2: training-only exploration and frozen EWMA

Use the existing locked environment and accepted M1 development artifacts. M2 makes no network requests, adds no dependencies, rehashes all 62 recorded source ZIPs, and records hashes for the exact M1 report/daily/bar snapshot. It does not require rerunning M1 solely because new M2 source files change the current code fingerprint: an accepted historical M1 input snapshot remains usable and is verified independently. On a fresh checkout first run the M1 commands above.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m eth_volatility_lab.m2 --stage training --source-run m1-development --run-id m2-training-new
.\.venv\Scripts\python.exe -m eth_volatility_lab.m2 --stage validation --source-run m1-development --selection reports/m2-training-new/selection.json --run-id m2-validation-new
```

Use `--source-run development` instead if your M1 run used that ID. Choose fresh output IDs; nothing is overwritten. The source ID recorded for the executed M2 evidence is `m1-development`; accepted outputs are `reports/m2-training-final/` and `reports/m2-validation-final/`.

Training stage filters daily/bar reads to 2020-2022 (plus December-2019 warm-up for causal EWMA only), writes descriptive tables/plots, and selects lambda from the fixed five candidates on **2021-2022** common targets. It freezes selection/config/code/source hashes in `selection.json` and `selection.sha256` before the separate validation command can load 2023-2024 outcomes. Actual freeze time is recorded honestly as a retrospective execution time. A modified selection, changed code/config or changed input snapshot is rejected: rerun training before validation.

Validation issues both model predictions before joining outcomes, checks their common dates and reproduces M1 persistence, saves the original/normalized QLIKE audit, and computes overall/yearly scores and paired block uncertainty. Daily earlier validation RV updates EWMA state causally; it never changes the frozen decay. The 2025 test is unsupported and remains unacquired.

Training artifacts: `training_summary`, `training_acf` (calendar lags/pair counts), `training_weekday`, `training_utc_hour`, `training_extreme_volatility`, `training_extreme_returns`, `training_volume_association`, `training_excluded_dates`, `decay_candidates`, and `training_selection_dates`, saved as CSV/Parquet. Diagnostic PNGs cover history, distributions, autocorrelation, seasonality and associations.

Validation artifacts: `comparison_metrics.csv/.parquet`, `paired_daily_losses.csv/.parquet`, `excluded_dates.csv/.parquet`, separate model forecast files, `qlike_contract_audit.json`, `paired_block_intervals.csv/.parquet`, per-length bootstrap draws/block starts/covered dates, `validation_forecasts_and_losses.png`, and JSON/Markdown reports. All are ignored by Git. The authored [M2 results document](m2-results.md) provides the narrative and exact observed metrics.

Primary differences use **EWMA minus persistence**, with negative favoring EWMA. Bootstrap uses 2,000 fixed-seed-42 paired replicates, primary 7-calendar-day blocks and predeclared 14/30-day sensitivities, never crossing missing dates. These are comparison intervals, not daily prediction intervals. Replay with fresh IDs reproduces tables, selection, losses and seeded bootstrap draws under the same input/code/lock; actual run/freeze times naturally differ.

## M3: frozen HAR specification and monthly walk-forward evaluation

Reuse the locked environment, accepted M1 snapshot and original frozen M2 decay. No new dependency or download is needed. M3 verifies M2's selection-file checksum, training-only selection date, source snapshot, original baseline/scoring/bootstrap source hashes, and unchanged M2 configuration. Adding the new HAR module does not retune M2 or require its historical whole-project fingerprint to match the expanded codebase.

From the repository root, using fresh output IDs:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m eth_volatility_lab.m3 --stage freeze --run-id m3-freeze-new
.\.venv\Scripts\python.exe -m eth_volatility_lab.m3 --stage validation --specification reports/m3-freeze-new/specification.json --run-id m3-validation-new
```

Defaults refer to the existing `m1-development` input run, `reports/m2-training-final/selection.json`, and `reports/m2-validation-final/report.json`. On a fresh reconstruction, pass the actual matching paths/IDs to both stages as appropriate:

```powershell
.\.venv\Scripts\python.exe -m eth_volatility_lab.m3 --stage freeze --source-run development --m2-selection reports/m2-training-new/selection.json --run-id m3-freeze-fresh
.\.venv\Scripts\python.exe -m eth_volatility_lab.m3 --stage validation --source-run development --m2-selection reports/m2-training-new/selection.json --m2-validation reports/m2-validation-new/report.json --specification reports/m3-freeze-fresh/specification.json --run-id m3-validation-fresh
```

The freeze stage reads only daily targets through 2022, checks the initial OLS fit and writes `specification.json`/SHA-256 before validation. The validation stage requires that exact specification/code/config/snapshot, then refits on the first UTC date of each month using only targets fully completed by that origin. Predictor scaling is train-only; targets stay variance levels. There is no log retransformation, regularization search or use of final-test data. Failed fits stop scoring with saved diagnostics rather than reducing the comparison sample.

Accepted executed runs are `m3-freeze-reviewed` and `m3-validation-reviewed`. Generated artifacts include:

- Freeze: specification/checksum, training-only summary and initial labeled-row ledger.
- `har_features.csv/.parquet`: target-aligned complete-calendar components and origin availability.
- `monthly_fits.csv/.parquet`: coefficients, training transforms, rank/conditioning, label boundaries, status and clipping counts.
- `fit_training_rows.csv/.parquet`: every row/label end used by every monthly fit, with its fit origin.
- Three separate `*_predictions.parquet` files saved before outcome joins; `paired_daily_losses.csv/.parquet` and `common_metrics.csv/.parquet` on identical dates.
- `eligibility_summary` and `eligibility_dates`: operational forecasts, own scorable dates and common scorable dates, separately. Persistence operationally needs one preceding day, not 30. `common_excluded_dates` lists all shared exclusions.
- `paired_differences`, paired bootstrap intervals/draws and all admissible block starts/covered-date tables for HAR minus each baseline; 7 days primary, 14/30 sensitivity, 2,000 replicates, seed 42. Every block's internal calendar adjacency is independently asserted.
- Ten largest HAR QLIKE and volatility-MAE errors, floor-sensitivity table (1e-14/1e-12/1e-10), forecast/loss/fit/error PNGs and JSON/Markdown reports.

All outputs remain ignored. Reruns need fresh IDs and should reproduce coefficients, losses, coverage and seeded intervals under the same input/code/lock; actual freeze/execution times differ. M3 verifies that both M2 baseline metrics and the exact excluded-date list reproduce. The eligibility audit found no sample correction necessary; clarification concerns the distinction between persistence's own eligibility and the common comparison only. See [M3 results](m3-results.md) for actual results, error analysis and multiplicity/MAE limitations.

Executed verification: `m3-freeze-replay` and `m3-validation-replay` reproduce all 29 Parquet tables exactly against the reviewed runs (including the initial fitting ledger), ignoring only the actual `executed_at` field in forecast files. Freeze timestamps and their resulting specification checksum naturally differ; every other JSON result agrees. The saved check is `reports/m3-replay-verification.json`. The full suite passes 86 tests; JUnit output is `reports/m3-tests.xml`. To save a fresh test report without changing the numerical runs:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/m3-tests-new.xml
.\.venv\Scripts\python.exe -m compileall -q src tests
```

## M4: training-only tree selection and frozen four-model validation

Use the existing isolated interpreter and update its dependencies from the committed configuration/lock, without an unbounded upgrade:

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache/uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.python'
uv sync --locked
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m eth_volatility_lab.m4 --stage training --run-id m4-training-new
.\.venv\Scripts\python.exe -m eth_volatility_lab.m4 --stage validation --selection reports/m4-training-new/selection.json --run-id m4-validation-new
```

Both M4 stages are offline, rehashing the accepted 62-ZIP M1 snapshot and checking the original M2 freeze and M3 specification. Training reads daily targets only through **2022-12-31**, evaluates all twelve settings on **2021-2022** chronological targets with 24 monthly expanding fits each, and writes `selection.json`/SHA-256 before validation is allowed. Metadata hashes of the earlier M3 report are provenance checks, not training input outcomes. Validation evaluates **only the selected tree** alongside the three established methods on 2023-2024. There is no final-test mode.

The per-fit target mean is learned only from completed historical labels and inverted by multiplication before flooring. Eight predictors and the grid are fixed in `configs/m4.toml`; `tree.py` records all fixed estimator settings, including disabled early stopping. Every fit/prediction explicitly uses one numerical thread through threadpoolctl; the environment variables also bound import-time numeric thread pools. No native missing-value routing, imputer, log target or new feature search is used. Save actual run/freeze times honestly. Fresh run IDs are mandatory, and any code/configuration/input/freeze change requires a new training-stage selection.

Defaults refer to the existing `m1-development` source, `reports/m2-training-final/selection.json`, `reports/m3-freeze-reviewed/specification.json`, and `reports/m3-validation-reviewed/report.json`. All paths can be overridden for a complete reconstruction with fresh M1-M3 IDs:

```powershell
.\.venv\Scripts\python.exe -m eth_volatility_lab.m4 --stage training --source-run development --m2-selection reports/m2-training-new/selection.json --m3-specification reports/m3-freeze-fresh/specification.json --m3-validation reports/m3-validation-fresh/report.json --run-id m4-training-fresh
.\.venv\Scripts\python.exe -m eth_volatility_lab.m4 --stage validation --source-run development --m2-selection reports/m2-training-new/selection.json --m3-specification reports/m3-freeze-fresh/specification.json --m3-validation reports/m3-validation-fresh/report.json --selection reports/m4-training-fresh/selection.json --run-id m4-validation-fresh
```

Accepted runs are **`m4-training-reviewed`** and **`m4-validation-reviewed`**. Earlier `m4-training` / `m4-validation` runs are preserved; a plot-only revision changed code fingerprints but not model choices or numerical results. The training stage saves:

- `training_features.csv/.parquet`: actual-calendar feature/availability ledger, including missing dates.
- `candidate_scores.csv/.parquet`: exactly twelve configurations with identical target counts, losses, fitting times, failures and clipping.
- `fold_scores.csv/.parquet`: all 288 configuration/month rows, seeds, actual scored counts, label boundaries, scales and losses. The March 2021 fold has zero scores and a null mean, rather than a zero loss; no monthly mean averaging is used.
- One `candidate-NN/` directory each, with monthly fits, complete row-level fitting ledgers, predictions saved before scoring and full calendar daily-loss/eligibility tables.
- Hashed `selection.json`, all fixed settings, selected specification, source/configuration/code/dependency versions, and the training summary.

Validation saves separate pre-join forecasts for all four methods; calendar tree features; HAR/tree monthly fit and row-level training audits; `common_metrics`, all six `paired_differences`, daily paired losses, exclusions and operational/own/common eligibility. Prior model forecasts/availability reproduce exactly, with prior annual/overall metrics checked to 1e-12.

The unchanged paired bootstrap saves intervals, seeded draws for each comparison and 7/14/30-day length, all admissible block starts and supported dates. Every internal calendar step is asserted; the sample remains 700 dates with no gap-spanning blocks. `error_distribution`, `scored_error_ledger`, `har_date_contributions` and `har_influence_sensitivity` support the metric-disagreement analysis. Influence diagnostics never change headline scores, resampling or model selection. `tree_floor_sensitivity`, forecast and signed-error/contribution PNGs, reports, and a checksummed `proposed_final_protocol.json` complete the run.

These generated artifacts remain ignored. See [M4 results](m4-results.md) for actual numbers and [the proposed final-test protocol](final-test-protocol.md) for review before M5. The protocol proposes HAR under the existing primary uncertainty/simplicity rule; no tree retuning, 2025 acquisition, final-test execution or dashboard follows automatically from M4.

Executed offline replays `m4-training-replay` / `m4-validation-replay` reproduce **51 training and 45 validation Parquet tables exactly**, ignoring only actual execution/fitting/prediction durations/timestamps. Selection, all fold scales/scores, predictions, paired losses, intervals and seeded draws agree; JSON differs only in those measured times and the resulting freeze checksum. The saved check is `reports/m4-replay-verification.json`. Final verification passes 105 tests in 4.99 seconds with local `reports/m4-tests.xml`; compilation and document/whitespace checks pass. To save a fresh verification report:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/m4-tests-new.xml
.\.venv\Scripts\python.exe -m compileall -q src tests
```

## M5: accepted pre-access freeze and final-year replay

The accepted protocol is **`m5-20261105T095723703934Z`**, versioned in `protocols/` with model/configuration/document snapshots and SHA-256 companions. [Protocol JSON](../protocols/m5-20261105T095723703934Z/protocol.json) SHA-256 is **`68a44d1938dd9ade329f6301ef44bb87093c58785609d50664ce322b93ae99ff`**; [models JSON](../protocols/m5-20261105T095723703934Z/models.json) is **`43c7365d6065f5639c1e03c6329d0e2274b2da1ff8650414b244a2ae85a3ad5a`**. The source snapshots retain original bytes, including their original document-relative links; use the active documentation for navigation.

Use the existing isolated packages with the permitted exact-version interpreter, from the project root:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
& $projectPython -m eth_volatility_lab.m5 --stage execute --protocol protocols/m5-20261105T095723703934Z/protocol.json --run-id m5-final-replay-new --offline
& $projectPython -m pytest -q --junitxml=reports/m5-tests-new.xml
& $projectPython -m compileall -q src tests
```

Choose fresh IDs/report filenames on repeats. Offline mode makes **no requests**, verifies the twelve final ZIP/checksum/cache records and the 62 original development ZIPs, and fails on missing/corrupt inputs. All accepted source report/daily/bar hashes, frozen code/configuration and model/protocol checksums must match. Exact replay requires the original accepted M1/M2/M4 metadata and verified byte snapshots; rebuilding metadata with new timestamps is not the original frozen input identity. Environment installation on another machine follows the locked setup above; those platforms/policies are not independently validated.

### Historical first-execution order; already completed

Before any final-data access, `& $projectPython -m eth_volatility_lab.m5 --stage freeze` ran all 125 synthetic tests, verified the original sequential selection rule, reproduced all previous development forecasts/availability exactly, and checked the old seven-day paired intervals. It saved the timestamped protocol/model specification, original source document/configuration bytes, code hashes and initial development-only HAR coefficients. Freeze time was **2026-11-05 09:57:31.738708 UTC**. The [preflight run](../reports/m5-20261105T095723703934Z-preflight/tests.xml) and protocol manifest preserve that evidence.

The online command was then `& $projectPython -m eth_volatility_lab.m5 --stage execute --protocol protocols/m5-20261105T095723703934Z/protocol.json --run-id m5-final`. Before any final-year request, it saved `reports/m5-first-access.json` at **09:58:03.588861 UTC**, bound to the original protocol checksum. It downloaded twelve monthly 2025 archives into a separate `final-2025` raw cache and saved their checksums/provenance and terms snapshot. The original development files and manifest remain untouched.

**Do not run a new freeze now.** The runner rejects preregistration after final-year files/access exist. Replays use the original protocol, never a new candidate/settings choice or claimed fresh holdout. Code/configuration changes after freeze fail verification and require an explicit integrity audit before any repair, rather than silent refreezing. There were no such post-access changes or defects in the accepted run.

### Data, quality and fitting contracts

The archive type permits exactly the twelve 2025 monthly ETHUSDT spot/5m files and declares **microseconds** explicitly; development archives remain milliseconds. `timestamp_unit_audit` saves raw integer/parsed date endpoints and counts. The verified December 31, 2024 23:55 candle supplies the preceding close in milliseconds; `check_bars` handles the mixed native-unit close quantums without changing return/day assignment. Invalid, missing and conflicting bars remain in ledgers; there is no price/return imputation or time compression.

Quality gates run before scoring: 288 valid adjacent returns and preceding close per valid RV day, at least 95% complete final days and 90% shared eligible targets. Failed gates save diagnostics and withhold metrics. The accepted final sample has **365 complete and shared days with zero exclusions**. Existing development history supplies prior 30-day components and training labels; no state reset occurs at January 1.

HAR and the descriptive frozen tree refit on twelve first-of-month origins using completed labels only. The exact-full-2025 opt-in date argument does not change features, estimation or settings. Default development calls remain sealed. HAR's January coefficients exactly match the model specification fitted before acquisition; later observed labels may update monthly coefficients under the locked adaptive procedure. Predictions are saved before outcome scoring. Nonfinite/failed fits stop the comparison, not selectively remove dates or invoke a fallback.

### Artifact locations and verification

Accepted runs: **`reports/m5-final/`** and **`reports/m5-final-replay/`**, with corresponding `data/processed/<run_id>/` directories. Generated artifacts stay ignored; protocol/model specifications and authored results are versionable.

- `inputs.json`: twelve archive URLs, published/computed hashes, source units, bytes/times, terms hash and original development snapshot identity.
- `timestamp_unit_audit`, `daily_quality`, `bar_issues`, `quality.json`, `excluded_dates`, `eligibility_summary` and `eligibility_dates`: complete date/source/unit/quality and operational/own/common ledgers.
- Processed `bars.parquet`: 2025 plus preceding anchor; `daily.parquet`: unchanged December-2019/2020-2024 history plus final daily RV. No development target is recalculated or overwritten.
- Separate model `*_predictions.parquet`, `har_monthly_fits`, `har_fit_training_rows`, descriptive tree fitting/row ledgers: timing/availability, coefficients/scales, completed-label boundaries and failures.
- `common_metrics`, `paired_differences`, `paired_daily_losses`: equal-day-weighted overall/quarterly results. The sole primary contrast is HAR minus persistence in QLIKE; MAE and all other pairs/breakdowns are secondary/exploratory and unadjusted.
- `paired_block_intervals`, `bootstrap_calendar_audit`, per-length block starts/covered dates and all seeded paired draws: unchanged 7-day primary/14-/30-day sensitivity procedure, 2,000 replicates, seed 42, no source blocks bridging gaps, minimum 20 blocks. Full/supported counts/means are explicit.
- `floor_sensitivity`, `largest_har_qlike_errors`, `largest_har_mae_pp_errors`, `forecast_bias` and `extreme_subgroup_*`: exploratory diagnostics. The subgroup threshold is the pre-access 2020-2022 training RV 90th percentile, not a final quantile.
- `report.json/.md` and `final_forecasts_and_losses.png`: final conclusions, protocol linkage and actual observations. `implementation_defects_after_access` is empty; final candidate/settings are unchanged.

The accepted offline replay makes **0 requests with 12 cache hits** and reproduces **51 Parquet tables exactly**, including the two processed tables. Forecasts, coefficients, fit rows, quality/exclusions, losses, supported blocks and seeded draws agree. Numerical JSON reports agree after ignoring actual run times/durations, run paths/acquisition counters and the resulting input-report checksum. [Verification](../reports/m5-replay-verification.json) records this and confirms the freeze-before-access chronology and unchanged frozen code. The full suite passes **125 tests**; [final JUnit](../reports/m5-tests.xml), compilation, whitespace/document checks and visual inspection are complete.

### Portable reconstruction from a clean checkout

The original archival replay above intentionally requires historical run metadata whose hashes were frozen. Those generated reports are not committed. The separate **`scripts/rebuild_dashboard_artifacts.py`** route reconstructs the dashboard's numerical evidence without pretending to recreate historical execution timestamps or creating a new preregistration.

After the root locked research setup, with the explicit managed interpreter/package path from the README:

```powershell
& $projectPython scripts/rebuild_dashboard_artifacts.py
```

It reads the original immutable protocol/model specification and verifies the frozen research code/configuration. `configs/source-checksums.json` contains **only 74 accepted archive filenames, URLs, declared units and SHA-256 checksums**; it contains no OHLCV observations or generated report content. Files are acquired through the existing bounded, checksum-verified downloader. The exact development/preceding-close/final grids are rebuilt, then the original feature, HAR/EWMA/tree/persistence and scoring/bootstrap functions are called with the frozen settings. There is no hyperparameter search, new selection rule, observation removal or final-year redesign.

The command creates `reports/m4-validation-reviewed/` and `reports/m5-final/` when both are absent. These are labeled **independent reconstruction of the opened study**, not the original historical run metadata. All required saved dashboard tables and report projections must match the versioned numerical digests in `dashboard/evidence.json` before success is reported. The existing strict M5 archival verifier remains unchanged. The original protocol, models and checksums are never rewritten.

For cached reproduction with no network requests:

```powershell
& $projectPython scripts/rebuild_dashboard_artifacts.py --offline --cache-root C:/path/to/accepted/binance/spot/ETHUSDT/5m
```

The cache root contains the 62 development/warm-up/anchor ZIP/checksum records and the `final-2025/` subdirectory containing the twelve final ZIP/checksum records. Existing verified terms/manifest records are required offline. Defaults use the project's own ignored raw cache; a shared cache is optional. Upstream bytes differing from the accepted source configuration cause a stop, even if the exchange publishes a new checksum. Reproduction does not silently adopt revisions.

Existing output directories cause a clear error and are not overwritten. Supply fresh `--development-run ID` and `--final-run ID` values, then set the matching dashboard environment variables when needed. To reconstruct the optional historical-repeat test's second final run, execute again with `--development-run reconstructed-development-repeat --final-run m5-final-replay`. Without that extra run, the single test requiring it is explicitly skipped. Source-only tests likewise skip evidence-dependent tests until local artifacts are rebuilt.

Once artifacts exist, install the separate dashboard extra and run the dashboard/full test commands below. The reconstruction produces the local files needed by the reader, not every historical exploratory plot/training-grid ledger; original M1-M4 stage commands remain available for those. No downloaded dataset, reconstructed report, cache or environment belongs in Git. See the [publication verification record](publication-check.md) for clean-checkout checks and their limits.

Read [M5 results](m5-results.md) for the actual primary/secondary evidence, negative quarter/subgroup findings and uncertainty. The final year is now opened. A saved-artifact application can present it, but a new model design requires a new prospective evaluation period.

## M6: optional local read-only dashboard

The dashboard reads accepted `reports/m5-final/` and `reports/m4-validation-reviewed/` artifacts, not exchange APIs. It uses a separate optional environment/lock to leave the **original M5 root `pyproject.toml`, `uv.lock`, model code and results unchanged**. The original M5 protocol verifier still passes. Frozen result hashes/numerical digests are checked by the viewer; there is no in-app regeneration or fallback data.

From the repository root, install once (package installation requires network access; subsequent launch does not):

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache/uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.python'
uv sync --project dashboard --extra app --locked --python .python/cpython-3.12.12-windows-x86_64-none/python.exe
```

Launch with the permitted managed interpreter; the launcher supplies the optional package path and dashboard working directory/configuration:

```powershell
.\.python\cpython-3.12.12-windows-x86_64-none\python.exe dashboard/run.py
```

Open **http://127.0.0.1:8501**. Loopback binding, headless startup, disabled usage telemetry and file watching are configured in `dashboard/.streamlit/config.toml`. `--port 8502` selects another local instance. Ctrl+C stops a foreground server. Root research packages/settings are not modified by launch.

The default final view shows the complete frozen 365-date primary comparison and saved interval/margin, with MAE secondary in percentage points. Explorer date/day filters and Q3/extreme examples are descriptive. The methodology view provides local documentation links, separately labeled 2023-2024 development results and descriptive 2025 alternatives. None of these controls changes the annual headline, executes training/download commands or selects models.

`dashboard/evidence.json` records numerical digests of the original M4/M5 evidence and exact protocol/model hashes. Run timestamps/durations are excluded so an exactly reproduced saved run can be viewed. `ETH_VOLATILITY_FINAL_RUN` / `ETH_VOLATILITY_DEVELOPMENT_RUN` select simple local report-directory names; otherwise defaults remain unchanged. Missing/mismatched evidence shows a clear error, expected path and exact fresh-run reproduction commands. Execute those outside the app, preserving prior outputs and the original final protocol. The reader accepts only matching numerical results; it never updates its digest file.

Run all research and optional dashboard tests:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'dashboard/.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'dashboard') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = 'false'
.\.python\cpython-3.12.12-windows-x86_64-none\python.exe -m pytest -q --junitxml=reports/m6-tests-new.xml
```

The accepted run passes **140 tests in 8.54 seconds**, including the original 125 and fifteen evidence/UI tests. The three views are rendered by Streamlit `AppTest`, with range/day/Q3/extreme controls, local documentation deep links, primary values/units/intervals, missing/corrupt evidence and rejection of unsafe paths checked. A test forbids external connections/DNS while allowing Windows asyncio's local loopback pair. The launched server's health/HTML and 60 bundled local assets return HTTP 200. All 222 protected research/results files retain their hashes; [verification record](../reports/m6-verification.json) and [JUnit](../reports/m6-tests.xml) are local ignored artifacts.

**Original browser review completed:** the owner confirmed completion in the first improvement request, superseding the initial automation-blocked pending status. Historical M6/publication counts above are retained. Automated rendering of the new training-correlation view is recorded separately below; it is not presented as a new native-browser review or screenshot. See [M6 review history](m6-results.md) and [dashboard setup](../dashboard/README.md).

## First improvement: training correlations and next protocol

The [additional evaluation protocol](next-evaluation-protocol.md) was finalized before access for the **2026-01-01 through 2026-10-31 UTC historical holdout**, following the owner's confirmation of no forecast-performance inspection. It retains primary HAR/persistence and secondary HAR/EWMA (0.80), with the original M5 primary criterion. The separate runner/registration utility and synthetic tests were completed on **2026-11-17**, followed by the separately authorized registration and real evaluation documented [below](#registered-january-october-2026-historical-holdout). The earlier readiness task itself did not open data or register anything.

The correlation generator runs entirely offline against an **accepted local M1 development snapshot**. It verifies the existing M5 code/protocol and M1 source checksums, then reads only daily RV/validity observations from December 2019 through **2022-12-31**, with scored/described target rows restricted to **2020-01-01 through 2022-12-31**. December is warm-up only. Hash verification may cover the existing development source files through 2024; no validation outcomes are read into the analysis. It performs no model fit, search or acquisition and leaves all existing results unchanged.

From the repository root, use the locked research environment:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')
& $projectPython scripts/build_training_correlations.py --source-run m1-development --run-id har-training-correlations
```

If an accepted M1 run is absent in a source-only checkout, first follow the root locked setup and run the original M1 pilot/development commands using fresh IDs:

```powershell
& $projectPython -m eth_volatility_lab --mode pilot --run-id correlation-source-pilot
& $projectPython -m eth_volatility_lab --mode development --run-id correlation-source-development
& $projectPython scripts/build_training_correlations.py --source-run correlation-source-development --run-id har-training-correlations
```

Those separate M1 commands acquire **development data only, ending 2024**, if absent; they do not access a new evaluation period. Use `--offline` on those M1 commands when the required verified cache/terms are already present. A newly reconstructed M1 snapshot is a new provenance record, not historical M5 run metadata. The correlation command always consumes saved local data and itself has no download mode. Portable M4/M5-only reconstruction does not produce the M1 processed daily table, so it is not a substitute for this prerequisite.

Outputs, all ignored by Git, are:

- `reports/har-training-correlations/sample.parquet`: the same complete four-variable rows for both methods, with target/cutoff/feature/label-end timestamps.
- `eligibility.parquet`: all 1,096 training target dates, included flags and explicit exclusion reasons, including calendar gaps.
- `report.json` / `report.sha256`: scope/provenance, sample counts/dates, two four-variable matrices, computed strongest associations and table hashes.

Pearson is computed in variance levels; Spearman is Pearson on each column's average ranks, retaining ties and valid zeros. No pairwise deletion, imputation, sample-specific normalization, feature selection or inferential p-values are used. Both matrices are recomputed from the same saved complete sample during read validation. The accepted artifact has **740 included / 356 excluded** dates; 15 invalid targets and 347 incomplete origins overlap on six dates.

The dashboard additionally derives mutually exclusive exclusion counts directly from that same saved ledger: **9 target-only + 341 history-only + 6 both = 356**. Its annual table shows **149, 184 and 23** exclusions for 2020/2021/2022. January 1–23, 2022 are excluded because the invalid December 24, 2021 day remains in their prior-30-day windows; no 2022 target is invalid. The saved daily-quality/bar-issue records establish missing bars on 14 invalid days and invalid close timestamps on seven days, with six overlapping. The independent quality-window test verifies all original eligibility flags without changing the artifacts or sample. See [the exclusion audit](improvement-1-results.md#verified-exclusion-audit-no-sample-change).

For an independent repeat, never overwrite the first run:

```powershell
& $projectPython scripts/build_training_correlations.py --source-run m1-development --run-id har-training-correlations-replay
$env:ETH_VOLATILITY_CORRELATION_RUN = 'har-training-correlations-replay'
& $projectPython dashboard/run.py
```

Without an override the new view uses `har-training-correlations`. Existing views keep their original accepted run defaults. Select **Training correlations** or open `http://127.0.0.1:8501/?view=correlations`. Source-run names may be overridden explicitly; saved metadata records the actual run/hash. Report directories are never overwritten. A missing-artifact message includes a command for a separate rebuilt run and its matching environment variable; if that ID already exists, select another fresh ID.

Run the relevant contracts, or the complete suite:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'dashboard/.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'dashboard') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = 'false'
& $projectPython -m pytest -q tests/test_correlations.py tests/test_dashboard.py tests/test_har.py tests/test_m5.py
& $projectPython -m pytest -q --junitxml=reports/improvement-1-tests-new.xml
```

New synthetic fixtures exercise dates, gaps, ties, next-day alignment and source-only missing-artifact rendering; optional saved-evidence checks compare against the real original HAR training rows. All empirical findings in [the improvement report](improvement-1-results.md) use the verified real artifact. No Git operations or registration/data-access commands are run by generation, tests or the application.

## Separate 2026 historical-holdout runner: readiness only

The following is the **historical readiness record**, completed before registration/data access on **2026-11-17**. Its frozen [runner contract](holdout-runner.md) documents temporal alignment, full/support scores, influence/block rebuilding, package contents and limitations. The subsequently authorized registration and real execution are documented in the next section. The pre-access documents are preserved as evidence rather than edited after outcomes.

With the existing research interpreter/package path, perform a fully offline synthetic check and replay using fresh IDs:

```powershell
& $projectPython scripts/evaluate_2026_holdout.py --mode synthetic --run-id holdout-synthetic-new --offline
& $projectPython scripts/evaluate_2026_holdout.py --mode synthetic --run-id holdout-synthetic-new-replay --replay-run holdout-synthetic-new --offline
& $projectPython -m pytest -q tests/test_holdout_runner.py tests/test_har.py tests/test_quality.py tests/test_ewma.py tests/test_forecasts.py tests/test_comparison.py tests/test_acquisition.py tests/test_gates.py --junitxml=reports/holdout-runner-preflight-new.xml
& $projectPython scripts/holdout_registration.py prepare --preflight reports/holdout-runner-preflight-new.xml --output .cache/holdout-registration-review-new
```

The last command creates a **review-only** candidate, never a registration, commit, push or release. It includes exact snapshots/digests and accepted pre-2026 history hashes, but no market observations. Executable edits after the preflight require new tests. A publishable candidate additionally requires `--for-registration` and clean approved committed source. A review candidate cannot unlock real mode, even with a locally fabricated receipt.

Actual checks: **115 relevant tests passed**, and the **complete 196-test suite passed** using the same locked interpreter/packages under the host user with fresh scratch/cache paths. When alternating Windows users, use fresh project-local `--basetemp=.cache/pytest-own-new` and `-o cache_dir=.cache/pytest-cache-own-new` to avoid another user's scratch permissions. The initial native-import/UI cold-start delay was resolved without changing libraries or frozen M5 files. See the runner record for exact measurements and the benign pytest warning.

The two saved synthetic runs reproduce **36 Parquet tables** exactly apart from actual execution timestamps. Full/support counts are 281/281 for the base fixture, 276/272 after five-date deletion and 271/262 after ten-date deletion; unsupported dates lie in short retained calendar runs. This is pipeline validation only. Full/support QLIKE and MAE are separate fields, not implicitly interchangeable scores.

Real `--offline` forbids market downloads but still performs authenticated independent registration verification on GitHub. Fully network-free provenance cannot be established by a plain unsigned local receipt; only synthetic replay is fully offline here. No actual GitHub publication is exercised in this milestone; service evidence is mocked in tests, while real mode implements fail-closed server/tag/asset checks.

## Registered January-October 2026 historical holdout

**Completed 2026-11-17**, after separate owner authorization to register and execute. [Results and integrity record](2026-holdout-results.md) distinguish this additional historical holdout from M5 and prospective evaluation. Original protocol/configuration/runner bytes and the registration tag stay frozen. Do not prepare a new pre-access registration for this now-opened period.

The [registration workflow](next-evaluation-registration.md) was followed in the existing **private** `lidonmiguel/eth-volatility-lab` repository. Source commit `1ab32eda5b5727accd9d3c9f074995d5b86e4558` preceded a clean-source publishable freeze; registration commit `eaf54bce09f56f55ef10e90189821be5114159b6` contains the exact 53-file snapshot and manifest/companion. The fixed ID is `additional-holdout-2026-20261117T104405965421Z`. The [receipt](../protocols/additional-holdout-2026-20261117T104405965421Z/receipt.json) records live release/tag/asset verification and the independent **10:44:53 UTC** timestamp; first access was **10:45:32.853063 UTC**. No public publication was required.

With the existing locked research environment, the executed preparation, receipt and run commands were:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'

# Historical preparation only, after reviewed source commit and passing full suite:
& $projectPython scripts/holdout_registration.py prepare --for-registration --preflight reports/holdout-runner-full-tests.xml --output .cache/holdout-registration
# Snapshot commit/push and private release creation followed registration guide section 3.
& $projectPython scripts/holdout_registration.py capture-receipt --manifest .cache/holdout-registration/registration.json --release-id 448484816 --registration-commit eaf54bce09f56f55ef10e90189821be5114159b6 --output .cache/holdout-registration-receipt.json
if ($LASTEXITCODE -ne 0) { throw 'Receipt failed; do not open the holdout.' }
& $projectPython scripts/evaluate_2026_holdout.py --mode real --manifest .cache/holdout-registration/registration.json --receipt .cache/holdout-registration-receipt.json --run-id holdout-2026-registered
```

The **304 valid/common dates pass both unchanged coverage gates**; ten monthly refits succeed. No code defect or protocol deviation required a correction. Cached replay used:

```powershell
& $projectPython scripts/evaluate_2026_holdout.py --mode real --manifest .cache/holdout-registration/registration.json --receipt .cache/holdout-registration-receipt.json --run-id holdout-2026-registered-replay --offline
```

Use a fresh run ID for each further replay; existing outputs are never overwritten. The cached replay made **zero market requests**, used ten verified cache hits and reproduced all **35 Parquet tables** exactly apart from actual forecast execution timestamps. Registration authentication still contacts GitHub. Numerical verification must preserve the original source settings and source-archive bytes, not select another candidate based on these results.

If the ignored package directory is absent, recover the **same registered bundle**, not a new freeze, using a fresh package directory:

```powershell
$registrationId = 'additional-holdout-2026-20261117T104405965421Z'
$package = Join-Path (Get-Location) '.cache/holdout-registration'
if (Test-Path -LiteralPath $package) { throw 'Package path exists; inspect it or choose a fresh path.' }
gh release download $registrationId --repo lidonmiguel/eth-volatility-lab --pattern ($registrationId + '.zip') --dir $package
if ($LASTEXITCODE -ne 0) { throw 'Cannot recover the independently registered bundle.' }
$bundle = Join-Path $package ($registrationId + '.zip')
$expected = (Get-Content -LiteralPath ('protocols/' + $registrationId + '/bundle.sha256') -Raw).Trim()
if ((Get-FileHash -LiteralPath $bundle -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) { throw 'Bundle checksum mismatch.' }
Expand-Archive -LiteralPath $bundle -DestinationPath $package
# ZIP contains files/, registration.json and registration.sha256; restore ZIP checksum companion.
Copy-Item -LiteralPath ('protocols/' + $registrationId + '/bundle.sha256') -Destination (Join-Path $package 'bundle.sha256')
& $projectPython scripts/evaluate_2026_holdout.py --mode real --manifest (Join-Path $package 'registration.json') --receipt ('protocols/' + $registrationId + '/receipt.json') --run-id holdout-2026-new-replay --offline
```

This replay also requires the four exact accepted pre-2026 history files pinned in the manifest, the unchanged bound source and the verified 2026 archive/terms cache. A fresh machine without the cache can omit `--offline` **only after** verifying the same registration; accepted-history hashes still must match. A source-only clone is not sufficient to reproduce the original pinned local provenance without recovering those accepted inputs. A machine with 2026 archives but no original first-access marker stops for an access audit rather than silently creating a backdated marker; preserve `reports/holdout-access/<registration_id>.json` with an authorized backup when migrating the accepted cache. Do not fabricate history, receipts or access markers to bypass these checks.

Generated tables/provenance remain in ignored `reports/holdout-2026-registered/`, `reports/holdout-2026-registered-replay/`, `reports/holdout-2026-verification.json` and `data/processed/holdout-2026-registered/`. The English results document and registration receipt/checksums are versioned; observations, ZIPs, numerical report artifacts and environments are not. The report JSON SHA-256 is `fa873f105064d8dab8aaf230200d87c503bd3c35dd2e8683b04e19533b40356c`.

Before registration, the full **196-test** suite passed in 18.20 seconds using the same managed interpreter/locked packages, fresh host-owned pytest paths and warmed optional UI imports as described in the readiness record. No code changed afterward. All 222 protected original files, the M5 fingerprint and the registration manifest were checked again after real execution and replay. Gap/support audits identify January 1 as unsupported after five-date deletion, plus August 18 after ten-date deletion; no source block crosses the deletions. No claim of full/support equality is made for those sensitivities.

## 2026 dashboard view: saved artifacts and verification

The app now separates **2025 final evaluation** from **2026 historical holdout**. The original 2025 headline/explorer and M4 development tables remain unchanged. Open `http://127.0.0.1:8501/?view=holdout` after the usual launch:

```powershell
.\.python\cpython-3.12.12-windows-x86_64-none\python.exe dashboard/run.py
```

The 2026 view requires only these five ignored files in `reports/holdout-2026-registered/`: `report.json`, `sample_metrics.parquet`, `paired_intervals.parquet`, `influence_metrics.parquet`, and `influence_intervals.parquet`. The versioned `dashboard/holdout-evidence.json` pins their accepted numerical content and the registered manifest/receipt/configuration hashes. It contains no prices, returns or observations. Preserve it rather than regenerating digests for different results. The app also reads the versioned registered manifest, receipt and configuration snapshot. No M4/M5 report is required to render this separate view, and no pipeline/research code is imported by the viewer.

The [registered replay and bundle-recovery commands above](#registered-january-october-2026-historical-holdout) regenerate the five files outside the app with frozen settings and accepted inputs. They require exact pre-2026 history, the registered bundle and the verified archive cache/access provenance; a source-only checkout does not contain those inputs. Do not make a new registration or fabricate a marker for this opened period. To display an accepted identical replay, set its fresh report ID:

```powershell
$env:ETH_VOLATILITY_HOLDOUT_RUN = 'holdout-2026-registered-replay'
& $projectPython dashboard/run.py
```

This is separate from `ETH_VOLATILITY_FINAL_RUN` (2025) and `ETH_VOLATILITY_DEVELOPMENT_RUN` (2023-2024). The app invalidates its memory cache when any required file changes or disappears, rejects mismatched numerical content and shows the exact external replay command plus prerequisites when files are absent. The app is offline; the external registered runner still contacts GitHub to verify its receipt, including with its market-download `--offline` option.

Run the relevant real-workspace contracts after optional dashboard setup:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) 'dashboard/.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'dashboard') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = 'false'
& $projectPython -m pytest -q tests/dashboard_holdout tests/test_dashboard.py tests/test_correlations.py tests/test_m5.py --basetemp=.cache/pytest-dashboard-review-new -o cache_dir=.cache/pytest-dashboard-review-cache --junitxml=reports/dashboard-review-tests-new.xml
```

Choose fresh user-owned scratch paths when alternating Windows accounts. The 13 new tests include direct equality with accepted daily losses, both offline evaluation views, 2026 deep links independent of M5 reports, missing/corrupt evidence, local receipt hashes and the original M5/registered-package integrity checks. New tests are nested under `tests/dashboard_holdout/` so the already-registered top-level file inventory remains unchanged. No root dependency/lock, original research module, registered script or frozen test is edited.

**Historical workaround, now superseded:** the original dashboard integration used a relocated fixture workspace because frozen registration tests accessed the opened real cache. The active root `conftest.py` now supplies synthetic isolated paths automatically to those unchanged tests. Run the normal suite in the regular checkout with its cache present, or in a source-only clone; do not copy real data merely to satisfy unit-test registration hashes, delete the accepted cache or weaken a guard. See [the auditability record](auditability.md) for reproduction of the original failure, regular/clean-checkout verification, exact checksum-byte diagnosis and the new read-only `python -m audit` command.

Historical dashboard verification: **13 new tests and 65 broader relevant checks passed in the real repository; all 209 passed in the then-isolated workspace**. The initial opened-root run's 197 passes/one failure/11 setup errors are retained in its JUnit rather than silently hidden. [Presentation verification details](2026-holdout-results.md#dashboard-publication-2026-11-17) record times, warning and loopback health/route smoke. All displayed values still come from the original registered outputs; this update adds no performance analysis or model choice.


## Active audit and source-only verification

The root test harness now isolates only the frozen holdout-runner test paths, preserving their files and guard implementations. Use the ordinary pytest command; no relocation or market input is required for registration unit tests. The standard-library `python -m audit` verifies all 53 registered snapshot files and the original registration Git object, then diagnoses live-file differences separately. It deliberately does not normalize a registered byte hash, query GitHub or read market history. A live LF checksum JSON is reported as line-endings-only against the frozen CRLF copy. [Exact commands, hashes and actual checkout results](auditability.md).

[Publication inventory](publication-inventory.md) is a local, file-by-file owner-review draft. It does not authorize licensing, data redistribution, public hosting or exposing original Git history/identity. Generated JUnit, caches and empirical series remain local; tracked reports and the small aggregate `docs/results-summary.json` make findings readable without broken GitHub links to ignored report directories.

## Concise cross-platform setup

The separate [manual Numerical Reproduction CI](ci/numerical-reproduction.md) reconstructs M4/M5 from checksum-pinned archives, compares frozen evidence and captures the actual Linux dashboard. Its workflow is manual, private and does not acquire the 2026 holdout.

The [2026-11-21 repeat](ci/numerical-reproduction.md#latest-execution) records exact dispatch commands, all new discrepancies and three fresh captures. The reconstructed canonical contents repeat across Linux runs, but the original reference guard still fails; use the documented opt-in preview only with its visible warning. Prior runs, original reference files and their results remain unchanged.

Prerequisites: Git, uv and an OS-approved Python 3.12 runtime. Both existing locks target Python 3.12; 3.12.12 is the documented version. These are setup commands, not a claim that the blocked 2026-11-20 verification completed. On this Windows host, Application Control currently blocks the managed interpreters; an approved installation/path is required. No security-policy change or bypass is part of setup.

PowerShell environment:

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache/uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.python'
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
```

macOS/Linux shell environment:

```bash
export UV_CACHE_DIR="$PWD/.cache/uv"
export UV_PYTHON_INSTALL_DIR="$PWD/.python"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
```

Then run these same commands from the repository root in either shell:

```sh
uv sync --locked --python 3.12.12
uv sync --project dashboard --extra app --locked --python 3.12.12
uv run --locked python -m audit
uv run --locked python -c "import os,pathlib,site; p=pathlib.Path('dashboard/.venv')/('Lib/site-packages' if os.name=='nt' else 'lib/python3.12/site-packages'); site.addsitedir(str(p)); import pytest; raise SystemExit(pytest.main(['-q','-ra']))"
uv run --project dashboard --extra app --locked python dashboard/run.py
```

Both environments are installed from their own existing locks; root pytest receives the optional dashboard packages without changing either dependency configuration. The last command reuses the existing launcher, which handles Windows/POSIX environment paths and binds to loopback. Open `http://127.0.0.1:8501`. No empirical reports are included in a source-only clone; the viewer gives reproduction instructions rather than fabricated results.

For research-only setup, omit the dashboard sync and run `uv run --locked python -m pytest -q -ra` instead of the combined-package test command. That mode can legitimately skip optional UI tests in addition to empirical tests, so its skip count must not be compared silently with a two-environment run. Exact installation/command success and skip reasons must be recorded for each execution. The local Windows blocker is retained in the [third-review record](review3-verification.md), alongside the subsequent successful private CI verification of both the historical and candidate full SHAs. [Manual CI instructions](ci/README.md) describe the active explicit-ref workflow; [actual results](ci-results.json) retain 190 passed/27 empirical skips for both initial refs and 196 passed/32 skips for the later numerical-CI source-only control. The later authorized [numerical CI](ci/numerical-reproduction.md#latest-execution) now supplies [real Linux preview captures](images/numerical-ci/README.md); exact canonical reproduction remains failed and is reported separately.

## Authenticated original-cell reproduction

Completed on 2026-11-23: [Linux run 45084381060](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45084381060), tested source/workflow **c64ad8042aeefce63b89f193d462d5920c6236f8**. It passes original-bound numerical verification and the normal dashboard. Historical preview/exact-only failures above remain historical; no original hash is refreshed. Earlier Windows runtime blocking is resolved for the documented project-local uv/Python setup. This run covers M4/M5, not a new 2026 test.

Recommended authenticated private CI replay (fresh ephemeral directories and both unchanged locks are handled by the workflow):

```sh
gh workflow run numerical-reproduction.yml --repo lidonmiguel/eth-volatility-lab --ref main -f checkout_sha=c64ad8042aeefce63b89f193d462d5920c6236f8
gh run list --repo lidonmiguel/eth-volatility-lab --workflow numerical-reproduction.yml
gh run watch RUN_ID --repo lidonmiguel/eth-volatility-lab --exit-status
gh run download RUN_ID --repo lidonmiguel/eth-volatility-lab --name numerical-evidence-RUN_ID --dir reports/numerical-ci-download-RUN_ID
```

The separately approved [private original-reference release](https://github.com/lidonmiguel/eth-volatility-lab/releases/tag/numerical-reference-20261122) contains only `original-reference-20261122.zip`, 932,397 bytes, SHA-256 `71584323291fdc534312cf4763079a73a81e54073f23e37c86fe100b28e1e293`. The manifest pins release asset ID, member hashes, explicit schemas/keys and both known original-evidence newline encodings. `ci/fetch_originals.py` requires the expected private repository and an authorized token, checks the entire ZIP and fixed 35-member inventory, and extracts only to a new directory. The workflow token remains `contents: read` and is exposed only to the reconstruction step. Do not put this ZIP/original tables or any market archives in Git or job-output uploads. The new reference deposit does not backdate independent registration of extra originals.

For a local Linux diagnostic, after installing both locks and exposing dashboard packages as above, use a fresh output/cache/reference root and an existing repository-authorized `GH_TOKEN` (do not echo or save it):

```sh
export PYTHONPATH="dashboard/.venv/lib/python3.12/site-packages:src"
export GITHUB_REPOSITORY=lidonmiguel/eth-volatility-lab GITHUB_RUN_ID=local
export REQUESTED_CHECKOUT_SHA="$(git rev-parse HEAD)"
export ETH_VOLATILITY_ORIGINAL_ROOT="$PWD/.cache/original-reference-local-fresh"
uv run --locked --no-sync python ci/numerical_reproduction.py run --cache-root "$PWD/.cache/market-local-fresh"
uv run --locked --no-sync python -m pytest -q -ra
uv run --locked --no-sync python -m audit
uv run --project dashboard --extra app --locked --no-sync python dashboard/run.py
```

Use a clean checkout without existing `reports/m4-validation-reviewed` or `reports/m5-final`; the frozen script refuses overwrites. The downloaded reference copies are isolated from generated outputs. Current original-bound loader checks exact provenance/schema/keys/eligibility/missing/clipping state before per-cell tolerance; a canonical mismatch without authenticated references fails. `require_canonical=True` still requires all original canonical digests. This is numerical reproduction, not byte identity. [Every numeric column, maximum-date keys and inference checks](original-cell-linux-results-20261123.json), [active policy and rationale](numerical-comparison.md), [real browser captures](images/original-cell-ci-20261123/README.md).
