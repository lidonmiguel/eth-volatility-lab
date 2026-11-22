# Implementation roadmap

Status: **M1-M6 implemented; first improvement and protocol finalization delivered, 2026-11-05**. The original dashboard browser review is completed as confirmed in the improvement request, superseding the previous pending status. The improvement adds a training-correlation view with an audited unchanged sample and a finalized additional historical-holdout protocol awaiting registration. [M1](m1-results.md), [M2](m2-results.md), [M3](m3-results.md), [M4](m4-results.md), [M5](m5-results.md), [M6](m6-results.md), [improvement findings](improvement-1-results.md) and [reproduction](reproduction.md) document evidence/commands. The accepted final protocol and results remain unchanged; 2025 cannot become an untouched tuning period again.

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

**Delivered:** checksum-verified/cached acquisition, configuration and typed schemas, UTC quality/return/variance construction, persistence, saved diagnostics, validation QLIKE/MAE and a basic plot. All yearly development/validation gates pass; 2025 was not downloaded. Pilot metrics are pipeline checks only.

**Dependencies:** this protocol; the selected CPython 3.12.12 isolated environment; resolved/locked M1 dependencies; source access and terms snapshot. No application, notebook or fitted model is required.

**Small checkpoints, in order:**

1. Freeze configuration: market, interval, UTC dates/splits, timestamp units, epsilon and quality gates. Define schemas and synthetic test fixtures first.
2. Build sequential archive acquisition with published/computed checksums, manifest, timeouts, bounded retries, atomic writes and resume. The implemented pilot uses December 2019 warm-up and January-February 2020, with its preceding anchor. Test both millisecond/microsecond inputs synthetically; do not acquire January 2025 for a migration pilot.
3. Add schema/grid/duplicate/OHLC/volume checks, complete calendar ledger and RV with its preceding close. Preserve invalid dates as null with reasons. Record same-exchange repairs explicitly.
4. Add persistence, causal eligibility/alignment, QLIKE, volatility-MAE, saved predictions and separate outcome joins. Validate on synthetic fixtures and the fixed real 2020 pilot first. Keep all 2025 data untouched in M1.
5. After pilot acceptance, acquire only the **2020-2024 development scope plus warm-up/anchor**. Produce **2023-2024 validation-only** persistence scores. Leave 2025 unacquired and uninspected until its later authorized evaluation. Measure resources to replace estimates.

The implemented runner has only pilot and development modes, with explicit rejection of 2025 acquisition/scoring and a hashed accepted-pilot gate before expansion. A future final-test mode would require frozen M4 records and separate authorization. Each disconnected pilot segment needs its own preceding bar.

**Outputs:** minimal CLI/configuration; dependency lock and verified setup instructions; raw/provenance manifest; normalized bars; daily RV/quality tables; repair/exclusion ledger; persistence predictions and validation metrics/counts; runtime/storage measurements; concise M1 report. Use [artifact contracts](requirements.md#3-planned-local-architecture-and-contracts); generated data/reports remain ignored by Git.

**Meaningful tests:** hand-calculated two-day returns/RV; midnight assignment and required preceding close; UTC leap day; milliseconds/microseconds; missing first/interior/final bar and next-day propagation; exact/conflicting duplicates; invalid prices and partial-day rejection; legitimate zero returns; mocked 404/429/5xx, corrupt ZIP/checksum and resume; exact persistence shift; target-day data forbidden; zero-target QLIKE and percent-unit MAE.

**Acceptance criteria:**

- Every requested artifact has a provenance/hash entry or explicit failure. Reruns reuse verified files and reproduce deterministically ordered outputs without duplicates.
- Each valid RV day has 288 adjacent returns and a preceding close. Missing returns never become zero; conflicts are never silently resolved.
- Synthetic expected targets, dates and metric values pass documented numerical tolerances. Future-bar mutation leaves an earlier forecast unchanged.
- Full-year development quality/common-eligibility gates pass, or the experiment stops before final performance inspection. The short pilot separately requires 95% valid days and at least two common scored dates, with all exclusions disclosed; see the recorded pre-metric clarification.
- Every eligible validation origin has a persistence prediction; exclusions and persistence-only/common-date coverage are explicit. No 2025 performance or unsupported outperformance claim appears.
- A second local run rebuilds pilot/validation artifacts from recorded inputs/configuration using verified English instructions. No credentials or market datasets are committed.
- A forecast key is unique per run/model/target date; its source-bar ends never exceed its cutoff. A development request that includes a 2025 score fails clearly instead of opening the holdout accidentally.

## M2: Development exploration and EWMA

**Purpose:** understand the target and evaluate causal smoothing before adding regression.

**Delivered:** training-only 2020-2022 summaries/distributions, calendar ACF, UTC-hour/day-of-week patterns, volume association and extreme observations; 30-day-reset daily EWMA; five-candidate train-only chronological selection; a hashed decay freeze; common-date 2023-2024 comparison and paired 7-/14-/30-day block intervals. No additional dependencies or downloads were required. The point losses favor EWMA, but all primary-loss sensitivity intervals include zero, so persistence remained the simpler incumbent at M2 completion.

**Dependencies:** accepted M1, daily table, saved persistence and fixed splits. Reuse Matplotlib introduced for the required M1 plot; EWMA uses NumPy.

**Outputs:** reproducible training report/CSV/Parquet/PNG artifacts; training log-return/RV/volatility distributions, autocorrelation/persistence, volume relationships, coverage and extreme training periods; five EWMA replays on 2021-2022 training targets; frozen decay 0.80; validation-only paired scores, exclusion dates, QLIKE-equivalence audit and block-bootstrap intervals.

**Meaningful tests:** hand-calculated recursion, constant-series behavior, future-label mutation, 30-consecutive-day restart, shared scoring dates/equal daily weighting, training-only exploratory thresholds.

**Acceptance criteria:** no sealed-test plots; no daily/intraday decay confusion; warm-up-only initialization; lambda selected entirely within initial training and frozen before validation; shared-date coverage and temporal uncertainty reported. These pass. The improvement rule does not pass its uncertainty condition; persistence remained the incumbent at this stage. A non-conclusive comparison is a valid M2 result.

## M3: HAR with calendar-day predictors

**Purpose:** test a small interpretable multi-horizon variance regression.

**Delivered:** backward-looking 1/7/30-calendar-day features with explicit gaps; an OLS-in-levels specification frozen using 2020-2022 only; 24 monthly expanding fits with full label/scaling/numerical audit records; three-model comparison on exactly 700 common dates; operational-versus-common eligibility ledgers; paired 7/14/30-day block intervals, largest-error analysis and saved plots. No fit failed, no forecast needed flooring, and M1/M2 baselines/sample reproduce without a correction.

**Dependencies:** accepted M1-M2, calendar-preserving features and the monthly evaluation runner. Reuse NumPy least squares for this four-coefficient OLS problem; no new dependency is necessary. Scikit-learn remains deferred to M4.

**Outputs:** 1/7/30-calendar-day HAR; monthly fit metadata; aligned validation predictions; coefficient/floor diagnostics; three-model common-date score/comparison table.

**Meaningful tests:** known dated rolling means, incomplete windows remain ineligible, no 5/22 equity convention, correct feature/target shift and fit cutoff, negative/nonfinite handling, month-boundary refits and future-data mutation.

**Acceptance criteria:** every fit contains only completed admissible labels; all three models share explicit scored dates; raw/floored outputs are auditable; no silent log retransformation; retain the simpler incumbent unless the validation rule supports replacement. These checks pass. HAR passes the nominal primary QLIKE rule against incumbent persistence and is a provisional QLIKE-only development incumbent, while superiority to EWMA remains uncertain and overall MAE is worse. Do not treat pointwise development intervals as final proof.

## M4: Single tree and development selection

**Purpose:** test limited nonlinearity without an open-ended search on a small daily dataset.

**Delivered:** the documented eight calendar-aware predictors and exactly twelve histogram boosting configurations; 288 monthly expanding fits scored exclusively on 2021-2022, a hashed training selection, 24 validation refits of the selected tree, four-model comparison on the unchanged 700 dates, all six gap-aware paired comparisons, error-bias/distribution/date-contribution diagnostics and a proposed final-test protocol. Selected tree: maximum leaves 3, iterations 200, L2=0. No fitting failures or forecast clipping occurred. Original baseline predictions reproduce exactly.

**Dependencies:** accepted M3 and the fixed feature list, 12-candidate grid, seed and refit schedule. M4 introduces locked scikit-learn 1.9.1 for the single tree family and threadpoolctl for one-thread execution; no second boosting framework.

**Outputs:** tree candidate predictions; bounded search/failure ledger; training-only target-scale metadata; monthly runtime; four-model common-date scores; tree hyperparameters and overall validation-selected method; frozen configuration and final-report template.

**Meaningful tests:** feature as-of schema; training-only scale/inverse transform; disabled random early stopping; reproducibility under recorded versions/seed; no scored label in fitting and no model-specific favorable-date selection; grid-count bound.

**Acceptance criteria:** at most 12 tree candidates; no test-derived choices; paired-block uncertainty/practical margin used; selected method and four frozen configurations recorded before opening test errors. Do not promote a tree that fails to establish meaningful improvement.

**Outcome and selection amendment:** all checks pass. The later M4 request moves tree hyperparameter selection entirely to 2021-2022 with chronological monthly refits, superseding the original validation-tuning plan. The tree's observed validation QLIKE is lowest, but its primary interval versus HAR includes zero. The fixed sequential rule retains **HAR as the proposed final candidate**, with its MAE and influential-date limitations recorded. Thirty-day sensitivity cannot replace the primary seven-day decision; development intervals are exploratory and unadjusted for selection/multiplicity.

## M5: Freeze and final evaluation

**Purpose:** answer the question once on a chronological holdout with honest stability/uncertainty analysis.

**Delivered:** verified original-rule HAR selection with no equivalence inference; timestamped hashed protocol/model specification before access; twelve checksum-verified microsecond archives with the development millisecond anchor; 365/365 valid/common targets, no exclusions; 12 monthly expanding HAR refits and frozen descriptive alternatives; primary/secondary paired effects, gap-aware bootstrap, quarterly/error/subgroup/floor diagnostics and exact offline replay of 51 tables. No model/settings changes or implementation defects occurred after access.

**Dependencies:** accepted M4, immutable snapshot/configuration, exclusion ledger and frozen selection/margin. Use existing NumPy for bootstrap.

**Outputs:** locked daily 2025 predictions/monthly refits; paired losses; overall/quarterly scores/counts; 7-/14-/30-day block intervals; floor diagnostics; forecasts/outcomes and error-time plots; largest-error analysis and training-threshold extreme subgroup; conclusion allowing baseline retention.

**Meaningful tests:** no label beyond refit cutoff; save predictions before outcome joins; unequal-month common-date aggregation; same paired date blocks, no block crossing a missing date, seeded intervals; distinction between comparison and day-level prediction uncertainty.

**Acceptance criteria:** no retuning; preselected-model versus persistence is the primary test comparison; other rankings/subgroups are descriptive. Dates, subset coverage, block counts and assumptions are explicit. Negligible/uncertain/unstable gains do not justify complexity. Post-test redesign needs a new future holdout, rather than reusing 2025 as untouched.

**Outcome:** all checks pass. Under protocol `m5-20261105T095723703934Z`, HAR-minus-persistence QLIKE is **-0.125484**, primary seven-day 95% interval **[-0.181799, -0.076448]**; this passes the frozen practical-margin/uncertainty rule. MAE difference is **-0.081666 pp**, secondary interval **[-0.153228, -0.022731]**. Annual secondary evidence favors HAR, while Q3/extreme-subgroup MAE do not. The lower descriptive tree scores do not change the preselected primary method. All extra comparisons remain exploratory/unadjusted. The final test is now consumed.

## M6: Saved-prediction application and portfolio delivery

**Purpose:** explain/explore the historical experiment without building a live forecasting service.

**Implemented under the current M6 request:** three local read-only views: frozen final HAR/persistence evaluation; a UTC date-range/day forecast explorer with saved Q3/extreme-day caveats; methodology/provenance plus local documentation and separately labeled development/descriptive model tables. Data is read only from accepted M4/M5 artifacts. A versioned numerical digest contract rejects changed evidence, and missing files show exact external reproduction commands. No pipeline, estimator, market API, data editor or trading action is imported/exposed. The requested three-view scope focuses on saved daily volatility; historical price/volume browsing is not added to this milestone.

**Dependencies:** accepted M5, saved artifacts/schemas and documented attribution/license/display conditions. Streamlit is an optional `app` extra in a separate `dashboard/pyproject.toml`/lock, preserving the M5 root environment/fingerprint. NumPy/pandas/PyArrow match the existing research versions; Altair provides bundled local charts.

**Outputs:** local interactive market/date/model filters, historical price/volume and daily volatility, saved forecasts/outcomes, overall/quarterly metrics, comparison intervals, coverage/exclusions and methodology/source information. Cache reads by artifact version. Provide tested setup/run/rebuild instructions and a concise portfolio narrative: question, method, evidence, limitations and justified final model. Public hosting is a later step conditional on data-use rights; local interaction is the first deliverable.

**Meaningful tests:** artifact/date/unit validation, fixed selection reproduces report metrics, clear missing-artifact state, correct USDT/daily-percent/percentage-point labels, validation versus test distinction, no exchange requests or fits during interaction. Offline smoke test with saved artifacts; filtered subsets cannot masquerade as the headline benchmark.

**Acceptance criteria:** application/report agree; coverage and evaluation dates are visible; no synthetic numbers are presented as market results, trading signals or price-direction forecasts. Rebuild is documented from inputs/environment/configuration. Public display requires actual rights, not mere technical reachability.

**Original verification:** 140 tests passed, including automated three-view rendering, matching metrics/intervals/units, range/day/preset controls, frozen annual headlines, local document links, corrupted/missing artifact states and external-network-blocked execution. Local health/HTML and 60 bundled static assets returned HTTP 200. All 222 protected research/protocol/M4/M5 files and the original M5 fingerprint were unchanged. The initial browser automation block is historical; the owner subsequently confirmed the original review completed. The publication suite later reached 145 tests. See [M6 results](m6-results.md) and the separate new-view verification below.

## Improvement 1: next protocol and training correlations

**Purpose:** prepare an honest out-of-period replication and explain the overlap of existing HAR inputs without selecting new features.

**Delivered:** [finalized evaluation protocol](next-evaluation-protocol.md) for the owner-selected **2026-01-01 through 2026-10-31 UTC** additional historical holdout; primary HAR/persistence replication using the original M5 criterion; secondary HAR/frozen-EWMA (0.80); fixed timing/monthly refits, common eligibility, gap-aware bootstrap and absolute paired-loss influence ranking for excluding 5/10 dates descriptively. The owner confirmed no prior forecast-performance inspection; no prospective claim is made. [Configuration](../configs/next-evaluation.toml) and [exact registration steps](next-evaluation-registration.md) were frozen before access. Registration and evaluation were subsequently completed on **2026-11-17**; see the separate results below.

**Outputs:** offline saved correlation generator, complete-row sample, full exclusion ledger, checksummed report, Pearson/Spearman matrices and fourth dashboard view. Both matrices use 740 identical 2020–2022 target rows; 356 of 1,096 calendar dates are excluded. Prior December-2019 observations provide warm-up only. Existing HAR features and quality/UTC rules are reused; M5 source/configuration/locks/protocol/results are preserved.

**Exclusion audit:** the original ledger gives 9 invalid-target-only, 341 history-only and 6 overlapping exclusions. Annual excluded counts are 149/184/23; the 23 dates in 2022 are January 1–23, carrying the invalid December 24, 2021 observation in their 30-day windows. Independent daily-quality reconstruction matches every flag. No saved sample or correlation result is changed.

**Dependencies:** accepted local M1 development snapshot and existing locked research/dashboard environments. No dependency installation, new model, feature selection or revised final-test claim is needed.

**Meaningful tests:** hand-calculated feature/target values; invalid and absent calendar dates; post-training mutation invariance; target-day exclusion from predictors; identical complete cases with average-rank ties; saved sample/matrix/date/count/hash integrity; missing-artifact commands; offline rendering independent of M5 artifacts; equality with original HAR training rows.

**Acceptance criteria:** same row set for all variables/methods; all target dates within 2020–2022; source availability no later than forecast origin; explicit sample/exclusion bounds; strongest pairs calculated from saved matrices; no causal/incremental-value claim; frozen M5 verifier passes and protected results remain unchanged. See [actual results and verification](improvement-1-results.md).

## Exact next implementation milestone

**Runner readiness delivered, 2026-11-17:** the separate runner/registration utility are implemented outside M5's source tree. 115 relevant tests and the full 196-test suite pass; offline synthetic replay reproduces 36 tables and ten monthly refits. Full/support metrics, gap ledgers, influence re-ranking/block reconstruction and receipt verification are implemented. The primary rule matches M5; no full/support equality requirement is added. All 222 protected original files remain unchanged. See [readiness evidence and limitations](holdout-runner.md).

**Registered evaluation completed, 2026-11-17:** the source and 53-file freeze were reviewed/committed and pushed to the existing private repository. The release receipt was independently verified before first access. All ten microsecond source archives pass checksums; all **304 dates** are valid/common, with ten monthly refits and no clipping/failures. HAR meets the original primary QLIKE criterion (full/supported mean -0.135542, seven-day 95% interval [-0.243094, -0.046098]); secondary volatility MAE is worse. HAR/EWMA is inconclusive; excluding ten influential dates produces a primary-contrast interval crossing zero. All 222 original protected files remain unchanged. A cached replay reproduces 35 tables with no market requests. [Full findings, receipt and reproduction](2026-holdout-results.md).

**Dashboard integration completed, 2026-11-17:** a separate **2026 historical holdout** view presents the saved 304-date primary result and its MAE/EWMA/influence caveats; **2025 final evaluation** remains the default with unchanged values. Local report/table digests and registered receipt/configuration hashes are verified offline. Thirteen new real-workspace tests pass, and all 209 tests pass in an isolated fixture copy without the real raw cache; the frozen pre-access registration fixtures correctly reject that opened cache in a naive full-suite run. No frozen code/guards or accepted observations were altered. [Artifact prerequisites, checks and limitations](2026-holdout-results.md#dashboard-publication-2026-11-17).

The registered historical evaluation and its read-only presentation are complete, not a pending unseen test. A future improvement needs its own scope and honest evaluation design; do not retune or rewrite this registered analysis. Ablation, cumulative-error diagnostics and position-sizing simulation remain later tasks, not implemented here.

## Genuine execution gates

**Numerical Reproduction CI executed, 2026-11-20:** the manual exact-SHA M4/M5 workflow verifies all 74 original archives, reconstructs reports/correlations and captures the real Linux app in an explicitly labeled preview. All complete report values agree within `1e-12`, but 11 exact canonical digests fail: empirical suite 202 passed/12 skipped/14 strict-fixture errors. The same SHA passes the source-only control (196 passed/32 skips). Frozen protocols/references remain unchanged. The remaining technical gap is a reviewed portable per-cell comparison policy, not a new model choice or public deployment. [Actual runs, discrepancies, captures and commands](ci/numerical-reproduction.md#latest-execution).

**Repeat verified, 2026-11-21:** refreshed official terms byte check and manually dispatched the existing workflow at `4892b1509fcadfc7df9954f653b91c7fde0dbd0d`. All 11 reconstructed canonical outputs match the prior Linux run, while none match the original references. Numerical changes, pass/skip/error counts and the remaining exact-acceptance gap repeat; all three fresh preview/browser captures pass. No model, tolerance or reference change was made. [Current evidence](ci/numerical-reproduction.md#latest-execution).

M1 resolved the local interpreter, source/anchor access and yearly quality/eligibility gates. Remaining limitations are explicit missing/invalid dates and historical availability/revision uncertainty. M6 retains a separate reuse/display gate for public presentation. If a later gate fails, record the concrete failure before changing design; never evade access restrictions, replace the market silently or promise ML outperformance.


## Local auditability improvement

The active root test harness isolates frozen registration tests from the real opened-period cache using synthetic hash-only fixtures. A separate standard-library audit verifies original snapshot bytes and distinguishes CRLF/LF checkout differences from actual source changes. README findings are organized around the research question and separately labeled 2025/2026 evidence. A compact aggregate summary and file-by-file publication inventory are prepared for owner review; subsequent owner authorization covers only commit/push to the existing private repository, without public sharing, licensing or model changes. [Actual checkout verification and limitations](auditability.md) - [Draft publication inventory](publication-inventory.md).

## Original-cell reproduction completed (2026-11-23)

Authenticated originals were compared against fresh Linux M4/M5 reconstructions: 16 tables, 49,308 finite numeric cells, zero tolerance violations and unchanged structural/eligibility/inference contracts. The original-bound active loader now accepts numerical agreement independently of byte/canonical identity, with legacy exact mode retained and original hashes preserved. All 74 archives pass checksums; numerical CI 236 passed/13 explicit skips and source-only CI 214 passed/35 explicit skips; normal dashboard views/interactions pass. [Actual source/run/results](original-cell-diagnosis.md#completed-corrected-execution-2026-11-23). The former missing-originals/access/portable-verification gap is resolved. Exact first CPU-level rounding remains an explicitly bounded diagnostic limitation, not an access blocker. No model, new evaluation period, original protocol or registered result was changed. Public release/licensing remain for owner review.
