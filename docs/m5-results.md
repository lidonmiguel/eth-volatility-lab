# M5: Locked 2025 final evaluation

Executed **2026-11-05** on real, checksum-verified Binance spot **ETH/USDT** five-minute data. The final candidate and inference rules were frozen before final-year data access. **The final test is now opened and evaluated**, not available for future tuning. No dashboard, commit or push is included. Existing M1-M4 work and run directories are preserved.

## Frozen protocol and selection audit

- Protocol identifier: **`m5-20261105T095723703934Z`**.
- [Protocol JSON](../protocols/m5-20261105T095723703934Z/protocol.json), SHA-256 **`68a44d1938dd9ade329f6301ef44bb87093c58785609d50664ce322b93ae99ff`**.
- [Model specification](../protocols/m5-20261105T095723703934Z/models.json), SHA-256 **`43c7365d6065f5639c1e03c6329d0e2274b2da1ff8650414b244a2ae85a3ad5a`**. Both files have checksum companions.
- Protocol locked at **2026-11-05 09:57:31.738708 UTC**; [first-access marker](../reports/m5-first-access.json) at **09:58:03.588861 UTC**, before the first final-year request. The frozen directory preserves original protocol/methodology/configuration bytes and code hashes. [Active protocol](final-test-protocol.md) explains the accepted design.

The original sequential simplicity rule is applied without modification: candidate-minus-incumbent mean QLIKE must be below **-0.01**, on both full and block-supported samples, and the primary seven-day 95% interval must lie wholly below zero. The pre-access audit reproduces all four development forecasts/availability flags exactly and the original paired intervals to 1e-12:

| Development step | QLIKE difference | Seven-day 95% interval | Replace incumbent? |
| --- | ---: | --- | --- |
| EWMA minus persistence | -0.074510 | [-0.159374, +0.024566] | No |
| HAR minus persistence | -0.141620 | [-0.315294, -0.030804] | Yes |
| Tree minus HAR | -0.049144 | [-0.092159, +0.008398] | No |

Thus **HAR is the frozen primary candidate**, persistence the primary comparator, **QLIKE the primary metric**, and daily-volatility **MAE the secondary metric**. The inconclusive tree-versus-HAR comparison **does not establish equivalence**; it fails to establish the required improvement. The lower tree point score or favorable 30-day sensitivity cannot change the fixed selection rule. These development comparisons remain exploratory and unadjusted for selection/multiplicity.

Target dates are exactly **2025-01-01 through 2025-12-31 inclusive**. The frozen contract includes prior 1/7/30 consecutive UTC calendar-day HAR components, intercept/OLS in variance levels, training-only predictor standardization, expanding monthly fits from 2020, quality exclusions, the finite forecast floor **1e-12**, and the unchanged gap-aware bootstrap (seven days primary, 14/30 sensitivity, 2,000 replicates, seed **42**). No logarithmic target or retransformation is used for HAR. Incomplete days/returns are never zero-filled or compressed into adjacent observations.

## Pre-access implementation and test integrity

M5 introduces a separate protocol-gated runner and fixed final-year archive type. The existing development archive/CLI and default HAR/tree calls continue rejecting 2025. The reviewed extensions to `acquisition.py`, `har.py` and `tree.py` only add explicit archive units and an opt-in exact-full-2025 replay. Model equations, features, estimation, grids, losses and bootstrap code are unchanged. Exact development replay and synthetic tests precede the freeze. The initial mixed-unit test fixture was corrected before freezing; no empirical final outcome was used in that correction.

Windows Application Control blocks the `.venv` launcher on this machine. The existing managed **CPython 3.12.12** executable is permitted and loads the same locked packages from `.venv/Lib/site-packages`, with `src` on the process's Python path. No dependency, interpreter version, security policy or model setting was changed. Exact commands appear below and in [reproduction](reproduction.md).

All **125 tests pass before acquisition** (4.48 seconds), with [timestamped preflight JUnit output](../reports/m5-20261105T095723703934Z-preflight/tests.xml). **No implementation defect or model/configuration change occurred after final-data access.** The frozen code fingerprint still matches the executed and replayed code. The primary candidate was never reselected from test scores.

## Acquisition, timestamp units and quality

Twelve monthly 2025 ZIPs were downloaded and verified against their published SHA-256 checksums and ZIP integrity. The first run made **25 requests**: twelve checksum/ZIP pairs and one terms snapshot. Archives total **5,336,453 bytes** and remain ignored by Git in the separate `data/raw/binance/spot/ETHUSDT/5m/final-2025/` cache, preserving the original development manifest.

All **105,120 final-year candles** parse with explicitly declared **microseconds**, not magnitude inference. The first raw open is `1735689600000000` for 2025-01-01 00:00 UTC; the last is `1767225300000000` for December 31 23:55 UTC. Every archive's first/last time is within its declared month; all opens are parseable and on-grid. The [unit audit](../reports/m5-final/timestamp_unit_audit.csv) records every file, original integer endpoints, counts and parsed boundaries. Official [Binance documentation](https://github.com/binance/binance-public-data) confirms the spot microsecond change beginning January 1, 2025; checked **2026-11-05**, before acquisition. The native-unit inclusive close-time check is unchanged.

The preceding **2024-12-31 23:55 UTC** candle comes from the checksum-verified development snapshot in **milliseconds**. It supplies the first return, assigned to January 1 under the existing bar-open convention. All preceding development daily observations are retained for features and fitting; no January feature/state reset or invented anchor is used.

| Final-year quality item | Actual count |
| --- | ---: |
| Expected five-minute candles | 105,120 |
| Verified preceding anchor | 1 |
| Missing grid bars | 0 |
| Invalid observed bars / invalid source rows | 0 / 0 |
| Exact duplicates / conflicting duplicate slots | 0 / 0 |
| Source-supplied zero-volume bars | 0 |
| Valid RV days | 365 / 365 |
| Common scored target dates | 365 / 365 |
| Excluded target dates | 0 |

Every final target has **288 valid adjacent returns**, valid preceding close and complete prior 30-day comparison history. Both the fixed **95% valid-day** and **90% common-date** gates pass at 100%, before scoring. Persistence's own operational requirement remains one prior complete day; its own/operational/common calendars happen to coincide here, as do those of the other methods. This does not retrospectively remove the documented 2020-2024 quality exclusions.

Full provenance, quality/exclusion and eligibility ledgers are saved in [inputs](../reports/m5-final/inputs.json), [quality report](../reports/m5-final/quality.json), [daily quality](../reports/m5-final/daily_quality.csv), [exclusions](../reports/m5-final/excluded_dates.csv) and [eligibility](../reports/m5-final/eligibility_summary.csv). No repair, imputation, cross-exchange substitution or outcome-based observation removal was needed. The final terms snapshot matches the earlier terms SHA-256; the separate public-display conditions remain documented in requirements.

## Forecast timing and expanding fits

One logical forecast per target day is issued at **D 00:00 UTC**, after D-1 completes; no bar opening on D enters features. The nominal 00:05 publication delay remains disclosed, with actual retrospective execution time saved separately. Predictions are persisted before joining outcomes for scores.

There are **12 successful monthly HAR fits**, with training rows expanding from **1,440 to 1,774**. The January fit's latest label is **2024-12-31**, ending January 1; February's latest is **2025-01-31**, ending February 1; December's latest is **2025-11-30**, ending December 1. All row-level label ends are no later than their fit origin. The initial coefficients exactly match the development-only model saved in the pre-access model specification. Later completed test labels enter subsequent fits under the locked adaptive procedure; they do not choose settings or models.

Every HAR fit has rank four and standardized condition number **2.4634-2.5159**. Minimum raw issued HAR variance is **0.000684339869192**. The separately frozen tree also completes 12 monthly descriptive refits. There are **zero fitting failures, nonfinite predictions or floored forecasts for all four methods**. Floors 1e-14/1e-12/1e-10 produce identical scores without reselection. [HAR monthly metadata](../reports/m5-final/har_monthly_fits.csv) and [row-level fitting audit](../reports/m5-final/har_fit_training_rows.csv) preserve the evidence. This is an expanding, adaptive walk-forward test, not a single fixed-coefficient holdout fit.

## Primary final result

Lower is better, with equal weight per scored target date:

| Frozen primary comparison | N | Mean QLIKE | Daily-volatility MAE (pp) |
| --- | ---: | ---: | ---: |
| Persistence | 365 | -5.485741723 | 1.056912950 |
| HAR | 365 | -5.611225738 | 0.975247076 |
| **HAR minus persistence** | **365** | **-0.125484016** | **-0.081665873** |

QLIKE is **`log(h)+y/h`**, with RV in squared decimal-return units. Negative scores are permitted; target-only normalization terms are omitted without changing paired differences. No percentage improvement is calculated from negative QLIKE levels. MAE is `mean(abs(100*sqrt(h)-100*sqrt(y)))` in **percentage points of daily volatility**, not variance units or annualized percent.

| Block length | Admissible blocks | Supported dates | QLIKE difference 95% interval | MAE difference 95% interval (pp) | Role |
| --- | ---: | ---: | --- | --- | --- |
| **7 days** | **359** | **365** | **[-0.181799497, -0.076447936]** | **[-0.153227592, -0.022730907]** | QLIKE primary; MAE secondary/exploratory |
| 14 days | 352 | 365 | [-0.177580754, -0.079594475] | [-0.158708755, -0.016785439] | Exploratory sensitivity |
| 30 days | 336 | 365 | [-0.167740223, -0.075729343] | [-0.147377422, -0.024375400] | Exploratory sensitivity |

The unchanged paired moving-block procedure uses 2,000 seed-42 replicates and percentile 95% intervals. Blocks use actual consecutive UTC dates; every internal step is asserted. All block lengths support all 365 dates, so full and supported means coincide. Source blocks never wrap or bridge gaps; sampled independent blocks are concatenated/truncated as prescribed. [Intervals](../reports/m5-final/paired_block_intervals.csv), block-start/covered-date tables and seeded draws are saved. No refitting is performed inside the bootstrap.

**Conclusion:** the final 2025 evidence supports HAR improving QLIKE over persistence under the frozen rule: the mean reduction exceeds the predeclared 0.01 practical margin and the primary interval is wholly below zero. **The overall MAE result also favors HAR**, with its secondary seven-day interval wholly below zero. MAE is secondary/exploratory and unadjusted, not an additional multiplicity-controlled confirmatory claim. These conclusions concern this venue, year, target proxy and locked adaptive procedure; they are not a promise of future or universal superiority.

## Descriptive stability and additional models

Quarter results are descriptive, not new primary tests or model-selection opportunities:

| Quarter | N | Persistence QLIKE | HAR QLIKE | HAR minus persistence | Persistence MAE (pp) | HAR MAE (pp) | MAE difference (pp) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2025-Q1 | 90 | -5.235426 | -5.391348 | -0.155922 | 1.382925 | 1.240934 | -0.141991 |
| 2025-Q2 | 91 | -5.481512 | -5.572530 | -0.091019 | 1.015740 | 0.940961 | -0.074778 |
| 2025-Q3 | 92 | -5.844474 | -5.929400 | -0.084926 | 0.720074 | 0.735429 | **+0.015355** |
| 2025-Q4 | 92 | -5.376068 | -5.546425 | -0.170357 | 1.115553 | 0.989067 | -0.126486 |

HAR has lower mean QLIKE in each quarter, but **its Q3 MAE is slightly worse**. Overall signed volatility bias is **+0.225669 pp**, with overprediction on **66.5753%** of dates, compared with persistence +0.002741 pp. The shift from validation's worse HAR MAE to this year's better annual MAE does not establish a causal explanation or remove the prior tradeoff. No error-driven changes followed either period.

The pre-access initial-training RV 90th-percentile threshold is **0.005290408347324**, using only complete 2020-2022 training days. It identifies **11** common final targets. In that exploratory subgroup HAR QLIKE is -1.360662 versus persistence -1.331202, while HAR MAE is **4.606929 pp versus 4.352996 pp**, worse. Small subgroup size and descriptive selection prohibit general extreme-event robustness claims. The threshold was not recomputed from 2025 quantiles.

Largest errors remain visible: on **2025-02-03**, observed volatility is 13.134845% versus HAR 4.413769% (8.721076 pp absolute error); on **2025-10-10**, observed is 11.759746% versus HAR 3.163001% (8.596746 pp error). Both methods miss abrupt increases. These dates remain in every applicable score and interval; no external news cause is inferred. [Largest-error tables](../reports/m5-final/largest_har_qlike_errors.csv) and the [forecast/loss plot](../reports/m5-final/final_forecasts_and_losses.png) show actual observations.

All frozen methods were reported as specified, with the additional comparisons explicitly exploratory/unadjusted:

| Method, overall 2025 | N | Mean QLIKE | Volatility MAE (pp) |
| --- | ---: | ---: | ---: |
| Persistence | 365 | -5.485742 | 1.056913 |
| Frozen EWMA | 365 | -5.561373 | 1.026679 |
| **Preselected HAR** | 365 | -5.611226 | 0.975247 |
| Frozen tree, descriptive | 365 | -5.655143 | 0.904144 |

The tree has lower observed test point losses, but **HAR is not replaced after opening the final test**. All six paired comparisons/intervals and quarterly scores are saved in [metrics](../reports/m5-final/common_metrics.csv), [differences](../reports/m5-final/paired_differences.csv) and interval tables. They do not create new confirmatory claims or establish the optimal model. Future tree promotion/redesign would require a new prospective evaluation period.

## Tests, offline replay and reproduction

The complete suite passes **125 tests in 4.68 seconds** after execution; [JUnit output](../reports/m5-tests.xml) is saved locally. New synthetic tests cover exact final-year authorization, unchanged default access guards, checksum/cache and real archive parsing in microseconds, mixed millisecond-anchor/microsecond-candle first returns, monthly fit/label boundaries, future-data invariance, calendar quality gates, original selection without equivalence claims, frozen primary margin/uncertainty logic and rejection of candidate/date/unit/bootstrap drift. The existing M1-M4 tests remain intact.

The offline `m5-final-replay` uses **zero network requests and twelve verified cache hits**. All **51 Parquet tables reproduce exactly**, including normalized bars/combined daily history, predictions, fit coefficients/scales, exclusions, losses, block tables and seeded draws. Only actual execution/fitting durations/timestamps, run paths and derived input-report hashes differ. [Replay verification](../reports/m5-replay-verification.json) confirms protocol freeze before access, unchanged frozen code, preserved previous work and identical numerical reports. Online acquisition/processing takes 35.418 seconds and offline processing 4.824 seconds before plotting on this machine; these are measurements, not runtime guarantees. Compilation and document/whitespace checks also pass.

To reproduce now from the repository root, using the permitted existing interpreter, original immutable protocol and fresh output names:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
& $projectPython -m eth_volatility_lab.m5 --stage execute --protocol protocols/m5-20261105T095723703934Z/protocol.json --run-id m5-final-replay-new --offline
& $projectPython -m pytest -q --junitxml=reports/m5-tests-new.xml
```

The historical first command was `--stage freeze`, followed by online `--stage execute` into `m5-final`, then offline execution into `m5-final-replay`. **Do not run a new freeze now:** it rejects preregistration after any final-year access. Existing directories are never overwritten. Exact replay requires the accepted original M1/M2/M4 metadata, verified raw caches and locked environment; checksums pin those snapshots, not only their date ranges. A fresh metadata rebuild is not the original preregistration and cannot make this already-opened test untouched again. [Reproduction instructions](reproduction.md) separate first execution from subsequent replays.

## Limitations and portfolio application scope

Evidence is limited to one ETH/USDT venue and one final year. RV from five-minute returns is a proxy; archived receipt times/revisions cannot establish real-time midnight delivery. Historical development exclusions can affect fitted parameters even though 2025 is complete. The adaptive monthly procedure uses earlier observed final labels causally; it does not demonstrate that a fixed-coefficient model works unchanged. Moving-block inference assumes sufficiently representative temporal dependence and covers the saved loss sequence, not all parameter, proxy, revision or selection uncertainty. Secondary and additional comparisons are unadjusted. HAR still misses large jumps and does not improve MAE in every quarter or extreme subgroup. The opened test cannot be reused for redesign confirmation.

Recommended M6 scope is a **small local application reading saved artifacts only**: historical ETH/USDT price/volume and daily RV/volatility; forecasts versus outcomes; clear training/validation/final labels; preselected HAR/persistence primary result with intervals; all four methods marked appropriately; coverage/exclusions, protocol/source hashes and units. Include the negative quarter/subgroup findings and lower descriptive tree losses. No fitting, market downloads, new selection, live forecasts, trading signals or portfolio execution belongs in the UI. Public hosting remains conditional on the already-documented dataset/display rights. No technical blocker remains to this saved-artifact application; it has not been built in M5.
