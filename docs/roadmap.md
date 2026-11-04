# Implementation roadmap

Status: **planning only, 2026-11-04**. Every milestone is pending. Outputs, modules and commands below are future work, not existing functionality.

Objective: one forecast per day of the next UTC calendar day's ETH/USDT realized variance, displayed as daily volatility percent. The [methodology](methodology.md) defines the experimental contract; [requirements](requirements.md) documents sources, access conditions, stack and estimates.

## Order and gates

```text
M1: verified acquisition -> quality -> daily RV -> persistence
  -> M2: development exploration + EWMA
  -> M3: HAR
  -> M4: one tree model + validation selection
  -> M5: frozen final evaluation
  -> M6: saved-prediction application + portfolio explanation
```

Complete one milestone before adding complexity. No further model should hide unresolved data/alignment/benchmark defects. One package, a small CLI, configuration and local Parquet/JSON artifacts are sufficient; no live feed, separate backend or hosted database is required.

## M1: Acquisition, quality, realized variance, and persistence

**Purpose:** validate the full data-to-benchmark path before regression or ML.

**Dependencies:** this protocol; a runnable Python >=3.11 environment; resolved/locked M1 dependencies; source access and terms snapshot. No application, notebook or fitted model is required.

**Small checkpoints, in order:**

1. Freeze configuration: market, interval, UTC dates/splits, timestamp units, epsilon and quality gates. Define schemas and synthetic test fixtures first.
2. Build sequential archive acquisition with published/computed checksums, manifest, timeouts, bounded retries, atomic writes and resume. Pilot December 2019/January 2020 and December 2024/January 2025, including the preceding anchor, to check warm-up and timestamp migration before full acquisition.
3. Add schema/grid/duplicate/OHLC/volume checks, complete calendar ledger and RV with its preceding close. Preserve invalid dates as null with reasons. Record same-exchange repairs explicitly.
4. Add persistence, causal eligibility/alignment, QLIKE, volatility-MAE, saved predictions and separate outcome joins. Validate on fixtures and pre-2025 pilot targets first. The January 2025 pilot is for parser/structural checks only: do not inspect its outcomes, plots or losses before M5.
5. After pilot acceptance, acquire the frozen scope and audit structural quality across all dates. Produce **2023-2024 validation-only** persistence scores. Keep 2025 outcomes sealed from EDA/performance inspection; structural validity/count checks are allowed. Measure resources to replace estimates.

**Outputs:** minimal CLI/configuration; dependency lock and verified setup instructions; raw/provenance manifest; normalized bars; daily RV/quality tables; repair/exclusion ledger; persistence predictions and validation metrics/counts; runtime/storage measurements; concise M1 report. Use [artifact contracts](requirements.md#3-planned-local-architecture-and-contracts); generated data/reports remain ignored by Git.

**Meaningful tests:** hand-calculated two-day returns/RV; midnight assignment and required preceding close; UTC leap day; milliseconds/microseconds; missing first/interior/final bar and next-day propagation; exact/conflicting duplicates; invalid prices and partial-day rejection; legitimate zero returns; mocked 404/429/5xx, corrupt ZIP/checksum and resume; exact persistence shift; target-day data forbidden; zero-target QLIKE and percent-unit MAE.

**Acceptance criteria:**

- Every requested artifact has a provenance/hash entry or explicit failure. Reruns reuse verified files and reproduce deterministically ordered outputs without duplicates.
- Each valid RV day has 288 adjacent returns and a preceding close. Missing returns never become zero; conflicts are never silently resolved.
- Synthetic expected targets, dates and metric values pass documented numerical tolerances. Future-bar mutation leaves an earlier forecast unchanged.
- Yearly quality/common-eligibility gates pass, or the experiment stops for a documented amendment before final performance inspection.
- Every eligible validation origin has a persistence prediction; exclusions and persistence-only/common-date coverage are explicit. No 2025 performance or unsupported outperformance claim appears.
- A second local run rebuilds pilot/validation artifacts from recorded inputs/configuration using verified English instructions. No credentials or market datasets are committed.

## M2: Development exploration and EWMA

**Purpose:** understand the target and evaluate causal smoothing before adding regression.

**Dependencies:** accepted M1, daily table, saved persistence and fixed splits. Add Matplotlib here; EWMA uses NumPy.

**Outputs:** reproducible development report or thin notebook calling package logic; training log-return/RV/volatility distributions, autocorrelation/persistence, volume relationships, coverage and extreme training periods; five EWMA replays; validation-only scores/paired comparisons; selected daily lambda and state/reset records.

**Meaningful tests:** hand-calculated recursion, constant-series behavior, future-label mutation, 30-consecutive-day restart, shared scoring dates/equal daily weighting, training-only exploratory thresholds.

**Acceptance criteria:** no sealed-test plots; no daily/intraday decay confusion; warm-up-only initialization; lambda selected on validation; coverage and temporal comparison uncertainty reported. Keep persistence if smoothing does not meet the declared improvement rule. A negative result is valid.

## M3: HAR with calendar-day predictors

**Purpose:** test a small interpretable multi-horizon variance regression.

**Dependencies:** accepted M1-M2, calendar-preserving features and monthly evaluation runner. Add scikit-learn OLS.

**Outputs:** 1/7/30-calendar-day HAR; monthly fit metadata; aligned validation predictions; coefficient/floor diagnostics; three-model common-date score/comparison table.

**Meaningful tests:** known dated rolling means, incomplete windows remain ineligible, no 5/22 equity convention, correct feature/target shift and fit cutoff, negative/nonfinite handling, month-boundary refits and future-data mutation.

**Acceptance criteria:** every fit contains only completed admissible labels; all three models share explicit scored dates; raw/floored outputs are auditable; no silent log retransformation; retain the simpler incumbent unless the validation rule supports replacement.

## M4: Single tree and development selection

**Purpose:** test limited nonlinearity without an open-ended search on a small daily dataset.

**Dependencies:** accepted M3 and the fixed feature list, 12-candidate grid, seed and refit schedule. Reuse scikit-learn; add no second tree family.

**Outputs:** tree candidate predictions; bounded search/failure ledger; training-only target-scale metadata; monthly runtime; four-model common-date scores; tree hyperparameters and overall validation-selected method; frozen configuration and final-report template.

**Meaningful tests:** feature as-of schema; training-only scale/inverse transform; disabled random early stopping; reproducibility under recorded versions/seed; no scored label in fitting and no model-specific favorable-date selection; grid-count bound.

**Acceptance criteria:** at most 12 tree candidates; no test-derived choices; paired-block uncertainty/practical margin used; selected method and four frozen configurations recorded before opening test errors. Do not promote a tree that fails to establish meaningful improvement.

## M5: Freeze and final evaluation

**Purpose:** answer the question once on a chronological holdout with honest stability/uncertainty analysis.

**Dependencies:** accepted M4, immutable snapshot/configuration, exclusion ledger and frozen selection/margin. Use existing NumPy for bootstrap.

**Outputs:** locked daily 2025 predictions/monthly refits; paired losses; overall/quarterly scores/counts; 7-/14-/30-day block intervals; floor diagnostics; forecasts/outcomes and error-time plots; largest-error analysis and training-threshold extreme subgroup; conclusion allowing baseline retention.

**Meaningful tests:** no label beyond refit cutoff; save predictions before outcome joins; unequal-month common-date aggregation; same paired date blocks, no block crossing a missing date, seeded intervals; distinction between comparison and day-level prediction uncertainty.

**Acceptance criteria:** no retuning; preselected-model versus persistence is the primary test comparison; other rankings/subgroups are descriptive. Dates, subset coverage, block counts and assumptions are explicit. Negligible/uncertain/unstable gains do not justify complexity. Post-test redesign needs a new future holdout, rather than reusing 2025 as untouched.

## M6: Saved-prediction application and portfolio delivery

**Purpose:** explain/explore the historical experiment without building a live forecasting service.

**Dependencies:** accepted M5, saved artifacts/schemas and documented attribution/license/display conditions. Add Streamlit as an optional extra here.

**Outputs:** local interactive market/date/model filters, historical price/volume and daily volatility, saved forecasts/outcomes, overall/quarterly metrics, comparison intervals, coverage/exclusions and methodology/source information. Cache reads by artifact version. Provide tested setup/run/rebuild instructions and a concise portfolio narrative: question, method, evidence, limitations and justified final model. Public hosting is a later step conditional on data-use rights; local interaction is the first deliverable.

**Meaningful tests:** artifact/date/unit validation, fixed selection reproduces report metrics, clear missing-artifact state, correct USDT/daily-percent/percentage-point labels, validation versus test distinction, no exchange requests or fits during interaction. Offline smoke test with saved artifacts; filtered subsets cannot masquerade as the headline benchmark.

**Acceptance criteria:** application/report agree; coverage and evaluation dates are visible; no synthetic numbers are presented as market results, trading signals or price-direction forecasts. Rebuild is documented from inputs/environment/configuration. Public display requires actual rights, not mere technical reachability.

## Exact next implementation milestone

Start **M1 checkpoints 1-4**: freeze configuration/schemas; add synthetic UTC-boundary/gap fixtures; implement checksum-verified pilot acquisition, quality/RV construction and persistence scoring. Expand to M1 checkpoint 5 only after pilot tests pass. This implementation scope ends with the validated persistence pipeline and validation report, before EWMA, HAR, tree or application development.

## Genuine execution gates

No blocker prevents these completed planning documents. Implementation must establish source/anchor coverage and terms, a runnable locked Python environment, and the yearly quality/eligibility gates. Public presentation has the separate M6 reuse/display gate. If a gate fails, record the concrete failure and amend the design before viewing final scores; never evade access restrictions, replace the market silently or promise ML outperformance.
