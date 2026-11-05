# M1 implementation and validation record

Executed **2026-11-04**, with real Binance spot ETH/USDT five-minute archives and CPython 3.12.12. This is an authored implementation record; raw files and generated reports/plots/tables remain ignored by Git. No 2025 archive was downloaded or evaluated. No alternative model or dashboard was implemented.

## Implemented functionality

- Local managed interpreter, `.venv`, exact `.python-version`, dependency constraints and hashed `uv.lock`; bootstrap changes no global interpreter, PATH or registry.
- Validated TOML configuration, explicit twelve-field source format, declared millisecond/microsecond parsing into nanosecond UTC, and typed/versioned Parquet outputs.
- Sequential downloads, SHA-256 verification against published checksum files, ZIP integrity checks, bounded transient retries/backoff, atomic cache writes and hash-checked offline reuse. Source terms and retrieval metadata are retained.
- Full UTC bar/daily grids; preceding-close requirement; missing/invalid/conflicting-bar rejection with reasons; exact duplicate collapse with provenance. No imputation, zero-return filling or venue substitution.
- Log returns, complete-day realized variance and daily volatility percent; causal persistence forecasts saved before outcome joins; shared-30-day and persistence-only eligibility.
- Quality gates, QLIKE/MAE, excluded-date ledgers, JSON/Markdown reports and forecast-versus-observed PNGs.

## Data coverage and quality

The accepted development run is `m1-development`; `m1-development-replay` is its offline repeat. It used **62 verified ZIPs**: 61 monthly archives from December 2019 through December 2024 and November 30, 2019 for the preceding close. Each ZIP's published/computed SHA-256 appears in the input manifest.

The retained grid is **535,105 slots** including December warm-up and the anchor. The source has **462 missing slots**, **8 invalid observed close timestamps**, **0 exact/conflicting duplicates**, and **39 valid source-provided zero-volume bars**. The raw parse includes 287 unused earlier anchor-day rows, explicitly counted. The eight timestamp anomalies fail the expected inclusive five-minute close boundary, including one close preceding its open; they are not repaired arbitrarily.

| Study year | Calendar days | Valid RV days | Invalid RV days |
| --- | --- | --- | --- |
| 2020 | 366 | 358 | 8 |
| 2021 | 365 | 358 | 7 |
| 2022 | 365 | 365 | 0 |
| 2023 | 365 | 364 | 1 |
| 2024 | 366 | 366 | 0 |
| Total | 1,827 | 1,811 | 16 |

Invalid dates: 2020-02-09, 2020-02-19, 2020-03-04, 2020-04-25, 2020-06-28, 2020-11-30, 2020-12-21, 2020-12-25; 2021-02-11, 2021-03-06, 2021-04-20, 2021-04-25, 2021-08-13, 2021-09-29, 2021-12-24; 2023-03-24. December 2019 warm-up days are complete. Detailed reasons, bar counts, return counts and source rows are in the generated ledgers.

All study years pass the 95% valid-day gate. For full validation, 2023 retains **334/365 common dates (91.5068%)**, and 2024 retains **366/366 (100%)**: both exceed 90%. Common evaluation excludes March 24, 2023 as an invalid target, plus March 25-April 23 because their preceding 30-day windows are incomplete. This is intentional calendar-based exclusion, not compression of the series.

## Pilot acceptance and clarification

The fixed real pilot evaluates January 1-February 29, 2020, with December 2019 and its preceding close. It has 82 missing bars and one invalid close timestamp, affecting February 9/19. Same-exchange REST probes returned no missing February 9 bars and only the already-known early-close February 19 candle, not its missing interval. Raw probe responses/hashes are saved locally; an optional audit script reproduces the probes without modifying the dataset.

The initial pilot attempt (`m1-pilot`) correctly withheld scores when a full-year common-coverage gate was applied to the short pilot. Before releasing any metric, the distinction was documented: pilot acceptance requires 95% valid days and two or more common scored dates, while the full 2023-2024 validation retains its 90% annual common-coverage rule. The accepted pilot has **58/60 valid target days (96.6667%)**, 56 persistence-only scored dates and 39 common scored dates (65%). The missing-data policy, fixed pilot dates and full-validation thresholds were not relaxed.

Accepted pilot run: `m1-pilot-validated`; offline repeat: `m1-pilot-replay`. Its common-date QLIKE is **-5.3541138675**, volatility MAE **0.8427845843 percentage points**, on January 1-February 8, 2020. Persistence-only dates span January 1-February 29 with exclusions: QLIKE **-5.1405190436**, MAE **1.0065520055 percentage points**. These are **pipeline checks, not model-performance evidence**.

## Persistence validation metrics

Requested target dates: **2023-01-01 through 2024-12-31 inclusive**. One logical midnight forecast per eligible day, with preceding-day RV as forecast of current-day RV. Persistence has no fit parameters or refit step. Every evaluation uses only information available by its logical cutoff.

| Evaluation set | Scored days | Mean QLIKE | Volatility MAE (percentage points) |
| --- | --- | --- | --- |
| Common preceding-30-day eligibility, 2023-2024 | 700 | -5.9672667536 | 0.8341616230 |
| Persistence-only eligibility, 2023-2024 | 729 | -5.9787189485 | 0.8285533616 |
| Common eligibility, 2023 | 334 | -6.1945005161 | 0.7249598466 |
| Common eligibility, 2024 | 366 | -5.7599004240 | 0.9338157031 |

QLIKE is `log(h) + y/h` on variance in squared decimal-return units. Values can be negative; lower is better on the same dates/units. MAE is `mean(abs(100*sqrt(y) - 100*sqrt(h)))` in **daily-volatility percentage points**, not annualized percent. No forecast required the `1e-12` variance floor. The different sample sizes above must not be treated as a direct model comparison.

## Verification and actual resources

- **47 tests pass**, using only synthetic fixtures and mocked HTTP: UTC/midnight/anchor behavior, leap day, both timestamp units, missing/interior/final bars, invalid values, duplicates, zero values, causal target shifting, future-data mutation, quality gates, score units, checksum/cache corruption, retries and 2025 access guards.
- The offline pilot and full development replay used **0 HTTP requests**, with 4 and 62 cache hits respectively. Their daily tables, quality gates and metric dictionaries reproduce exactly.
- Both pilot and validation plots were visually inspected; axes use UTC target dates/daily percent, the pilot is explicitly labeled a pipeline check, and missing common dates remain gaps.
- Source ZIPs total **26,590,583 bytes**; normalized bar/daily Parquet totals **40,171,350 bytes** for one development run. The measured expansion took **156.422 seconds** including downloads with four pilot cache hits; the measured complete offline replay took **7.453 seconds** on this Windows machine. Timings are observations, not performance guarantees.
- Exactly 62 market ZIPs are present and none is from 2025. Raw data, cache, interpreter/environment and generated outputs remain ignored; no commit or push was made.
- PowerShell's existing execution policy blocks the convenience `.ps1` wrapper. The documented manual uv commands are verified and require no policy/global-environment change.

## Reproduction and artifact locations

Follow [exact reproduction commands](reproduction.md). Fresh runs can use IDs `pilot` and `development`; the executed records use IDs listed above. Key generated artifacts are:

- [Accepted pilot report](../reports/m1-pilot-validated/report.md) and [pilot plot](../reports/m1-pilot-validated/forecast_vs_observed.png).
- [Development report](../reports/m1-development/report.md), [JSON metrics/provenance](../reports/m1-development/report.json) and [validation plot](../reports/m1-development/forecast_vs_observed.png).
- [Offline development report](../reports/m1-development-replay/report.md).

These links work in the current local checkout. On a fresh clone they become available only after executing the pipeline with matching IDs; ignored generated artifacts are deliberately not published with source.

## Limitations and next milestone

The complete-case policy removes outages/anomalous days and their common-history windows, which can bias the sample; exclusion ledgers make this visible. REST recovery is not automatic and only the two pilot gaps were individually probed. Historical archive revisions/receipt timing remain unknown. There is no demonstrated real-time midnight delivery, latent-variance estimate, causal trading claim, model comparison or final-test result. Public hosting/display rights still need resolution under the recorded dataset terms.

Next is **M2: training-period exploration and daily EWMA**. Reuse the verified snapshot, inspect only development-permitted data, test the causal EWMA recursion and 30-day reset behavior, and tune only the documented five daily lambda candidates on 2023-2024. Keep 2025 sealed. HAR, trees and dashboard remain later work.

**Subsequent M2 amendment:** the later request requires freezing lambda before 2023-2024. Accordingly, M2 moved its selection to 2021-2022 targets inside initial training, preserving the fixed candidate grid; the paragraph above records the original M1 plan rather than the current tuning contract. See [M2 results](m2-results.md) and the updated methodology.
