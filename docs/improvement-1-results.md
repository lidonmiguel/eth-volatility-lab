# Improvement 1: next evaluation specification and training correlations

Initially completed on **2026-11-05** with an unregistered protocol draft, offline training-only descriptive evidence and a dashboard view. The owner subsequently finalized the dates and the historical design, as recorded below. No new evaluation data were accessed, no model was changed, and no commit or push was made. Existing work and generated research results are preserved.

## Finalized protocol and registration status

[Next evaluation protocol](next-evaluation-protocol.md) is now **FINALIZED, awaiting registration**, not registered or executed. It fixes HAR versus persistence as the primary QLIKE replication and HAR versus frozen daily EWMA **lambda 0.80** as secondary. The original M5 primary rule remains unchanged: full and block-supported mean differences must both be below **-0.01**, and the primary seven-day 95% interval must have upper bound below zero. Seven-day gap-aware blocks, 2,000 replicates, seed 42, 20-block minimum, monthly expanding HAR fits, positivity and calendar/quality rules are retained. Secondary comparisons and sensitivity intervals are exploratory and unadjusted.

The owner chose **2026-01-01 through 2026-10-31 UTC**, 304 targets, and confirmed **"I have not inspected forecast performance for this period."** It is an **additional historical holdout**, not a prospective evaluation. The initial draft's prospective alternative is superseded; no further date/design choice is pending. This declaration does not assert that all market prices/events were unknown. The [matching configuration](../configs/next-evaluation.toml) fixes the settings, and [registration instructions](next-evaluation-registration.md) specify offline preflight, an immutable local snapshot/hash bundle, independent timestamped publication and receipt verification before any new data request.

The protocol predefines the 5-/10-date sensitivity ranking by descending absolute HAR-minus-persistence QLIKE, ties by ascending date. Both contrasts use the same retained dates, no model is refitted, and blocks are rebuilt without bridging gaps. These sensitivities cannot replace or rescue the headline test. The separate runner was subsequently implemented and verified on **2026-11-17**; see [readiness evidence](holdout-runner.md). Finalization/readiness does not register the study, authorize acquisition or execute the real evaluation.

## Data, alignment and complete-row sample

Source: accepted local checksum-verified M1 Binance spot **ETH/USDT** five-minute archive snapshot, `m1-development`. The generator verifies its source manifest/raw checksums and the original M5 fingerprint, then reads only December-2019 warm-up and **2020–2022** daily RV/validity observations. Verification of existing archive hashes through 2024 is provenance checking, not analysis of validation outcomes.

All dates below refer to **target dates**. Reuse the original `har_features` function: a row for target D has `rv_1d=RV[D-1]`, prior 7-/30-consecutive-calendar-day RV means, forecast cutoff `D 00:00 UTC`, feature date D−1, and label `next_day_rv=RV[D]`, revealed only at D+1 midnight. The full December warm-up is retained to reproduce the original rolling arithmetic exactly. No target-day observation enters its predictors.

| Sample item | Count / dates |
| --- | --- |
| Requested target interval | 2020-01-01 through 2022-12-31 UTC |
| Calendar target dates | 1,096 |
| Same complete rows in both matrices | **740** |
| First / last included target | 2020-01-01 / 2022-12-31 |
| Excluded target dates | **356** |
| Invalid daily target | 15 |
| Incomplete preceding 30-day calendar history | 347 |
| Dates in both exclusion categories | 6 |

Counts for the two reasons overlap: `15 + 347 - 6 = 356`. The existing HAR common-eligibility rule propagates an invalid history day through the following 30 origins; it does not imply 356 invalid RV targets. The sample is not 740 consecutive days. Calendar gaps remain present in the saved 1,096-date ledger, with every excluded date/reason visible in the dashboard. Persistence's own one-day requirement is unchanged.

### Verified exclusion audit: no sample change

The existing `eligibility.parquet` records divide the excluded dates into **9 invalid-target-only**, **341 incomplete-history-only**, and **6 with both reasons**: `9 + 341 + 6 = 356`. Independently reconstructing the prior-30-day complete flags from the saved M1 daily validity ledger reproduces every original eligibility flag. The dashboard now shows these mutually exclusive categories and annual coverage rather than only overlapping totals.

| Target year | Calendar dates | Included | Excluded | Invalid targets |
| --- | ---: | ---: | ---: | ---: |
| 2020 | 366 | 217 | 149 | 8 |
| 2021 | 365 | 181 | 184 | 7 |
| 2022 | 365 | 342 | 23 | 0 |

All 15 invalid target days have fewer than 288 valid adjacent returns. The saved M1 quality records show **14 days with missing bars** and **7 days with an invalid observed bar**, overlapping on **6 days**. The seven existing bar-issue records are all `invalid_close_time`; they are not invented outliers or price-direction filters. The invalid dates are 2020-02-09, 02-19, 03-04, 04-25, 06-28, 11-30, 12-21, 12-25; and 2021-02-11, 03-06, 04-20, 04-25, 08-13, 09-29, 12-24.

The **23 exclusions in 2022 are exactly January 1–23**, despite every 2022 target being valid. Their prior-30-day windows still contain the last invalid training-history day, **2021-12-24**. January 24's window begins December 25 and becomes complete. Earlier invalid days similarly affect later origins, and affected windows can overlap. The 341 history-only exclusions therefore reject comparison eligibility for otherwise valid targets; they do not erase or impute those target observations. The same **740-row sample and both original correlation matrices are retained**, and the saved report/sample/eligibility files are not rewritten.

The saved sample equals the original M3 HAR training rows **exactly**, in dates and all three predictors/target values. All four variables share those same rows. Pearson uses variance levels; Spearman is Pearson on average ranks, with ties retained. No pairwise deletion, zero fill, outlier deletion or log transformation is used.

## Actual correlation findings

All values below are dimensionless, computed from the verified real saved sample, rounded to six decimal places. Complete four-by-four matrices are saved and shown in the dashboard.

| Input pair | Pearson | Spearman |
| --- | ---: | ---: |
| **1-day / 7-day** | **0.581743** | **0.766115** |
| 1-day / 30-day | 0.283886 | 0.493688 |
| 7-day / 30-day | 0.506341 | 0.664404 |

| Input versus next-day RV target | Pearson | Spearman |
| --- | ---: | ---: |
| **1-day** | **0.613884** | **0.679561** |
| 7-day | 0.402746 | 0.664292 |
| 30-day | 0.234805 | 0.445004 |

The **strongest predictor pair is 1-day/7-day for both methods**, ranked by absolute correlation among distinct inputs. The **1-day component has the strongest marginal target association for both methods**. Spearman's 7-day target association is close to the 1-day value, but is still lower in this sample; no significance or equivalence claim follows.

In plain English: the one-day input is included in both longer means, and all seven observations in the seven-day mean are also in the thirty-day mean. Their overlap is built into the inputs. Here the one-/seven-day summaries co-move most strongly, while yesterday's variance has the largest standalone association with tomorrow's variance. That does **not** establish which inputs add forecast value after controlling for the others. These dependent, quality-filtered training observations support a descriptive explanation, not causality, an ablation result, a new feature choice or out-of-sample improvement. Exclusions may change which volatility regimes are represented; missing-day effects are not assumed random. No correlation p-values or independent-row confidence intervals are reported.

## Reproduction and saved artifacts

From the root, after the documented locked research setup and accepted M1 snapshot:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')
& $projectPython scripts/build_training_correlations.py --source-run m1-development --run-id har-training-correlations
& $projectPython dashboard/run.py
```

Choose **Training correlations**, or open `http://127.0.0.1:8501/?view=correlations`. The accepted artifact already exists locally; repeat with a fresh `--run-id` rather than overwrite it. Set `ETH_VOLATILITY_CORRELATION_RUN` to that fresh ID before launch. [Full source setup, offline repeat and test commands](reproduction.md#first-improvement-training-correlations-and-next-protocol).

The external generator writes a checksummed JSON report, `sample.parquet`, and full `eligibility.parquet` under ignored `reports/har-training-correlations/`. It does not download or fit anything. On load the reader checks scope, file/report hashes, full calendar, shared sample, date/count/unit conventions, target/cutoff alignment and both matrices against the saved complete rows. The new view can render independently of M4/M5 artifacts; missing/corrupt evidence shows an explicit external command and no fabricated matrices. The original `dashboard/evidence.json` is unchanged.

## Verification and preservation

- **63 relevant tests passed** across correlations, dashboard, HAR and M5; the **complete suite passed 159 tests in 10.35 seconds**. The 14 new contracts use synthetic fixtures only for tests; empirical findings above come from the verified real artifact.
- Hand-calculated known HAR components and next-day label values pass. Explicit invalid days and absent rows produce the same calendar exclusions. Post-2022 synthetic mutation leaves the training sample/matrices unchanged, and modifying a target's RV cannot alter that same row's predictors.
- Both matrices use exactly the same complete rows, including tied-rank tests. Hash/matrix/date corruption is rejected. Streamlit renders both saved matrices, counts, actual strongest coefficients and two chart specifications with external connections/DNS forbidden. The missing-artifact view renders independently of M5 data. Original-view contracts still pass.
- Original M5 `verify_protocol` passes. All **222 protected research/configuration/protocol/M4/M5 files** retain their recorded hashes; frozen research files are byte-identical to committed HEAD. Fingerprint remains `e9209686d4b4aefaf35a3ac5ba9a71e85b608cef8e719782eea6b9fe2b34abf8`. Root dependencies/configuration/locks, protocol/checksum pairs, accepted M4/M5 outputs and source market data are unchanged.
- An independent offline repeat reproduces both saved Parquet tables exactly and the report apart from its actual generation timestamp. The local JUnit and integrity/replay records are `reports/improvement-1-tests.xml` and `reports/improvement-1-verification.json`.
- No new evaluation archive is present and no acquisition is performed in this milestone. Test outputs and generated correlation artifacts remain ignored by Git; the new test source is ordinary project code. No staging, commit or push is performed.

**Subsequent protocol finalization and exclusion verification:** the complete suite passes **162 tests in 10.72 seconds**, including three additional contracts for overlapping exclusion counts, invalid report totals, and independent reconstruction of the saved eligibility calendar. The real-data UI check confirms the displayed 9/341/6 categories, 149/184/23 annual exclusions and the 2022 carryover explanation with external networking blocked. The finalized TOML specification is checked against the original M5 settings, 304 dates, ten refits and integer quality thresholds. Original M5 integrity and all 222 protected hashes still pass. The correlation report retains SHA-256 `7a58a1013b2af856debf0ffba87a7bd46428c6147b66bd59038e69a728d65ae5`; neither matrices nor sample files are rewritten. Saved local verification is `reports/holdout-protocol-finalization-verification.json` and JUnit is `reports/holdout-protocol-finalization-tests.xml`. No registration directory, release or new-period result is created.

The original dashboard browser-review status is corrected to **completed according to the owner's update**, rather than retaining its obsolete pending blocker. This milestone's new view has automated offline rendering verification; no new native-browser review or screenshot is claimed. Model ablation, cumulative-error diagnostics, position-sizing simulation, actual protocol registration and new-period execution remain outside this work.
