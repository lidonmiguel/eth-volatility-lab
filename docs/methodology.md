# Experimental methodology

Status: **M1-M6 implemented, 2026-11-05**. This replaces the scaffold's rolling-next-24-hours wording with a fixed **next UTC calendar-day** forecast. Acquisition, quality checks, persistence, training exploration, EWMA, monthly variance-level HAR, one training-selected histogram boosting model, the locked 2025 final evaluation and local saved-evidence application are implemented. Dates, thresholds, grids and schedules below were frozen before final access, not chosen from final results. The subsequent training-only correlation view does not change the model or these original contracts; [the next evaluation protocol](next-evaluation-protocol.md) is finalized for the additional 2026-01-01–2026-10-31 historical holdout, awaiting registration with that period's data unopened.

## 1. Target and UTC convention

Use Binance spot ETH/USDT five-minute OHLCV. All processing uses timezone-aware UTC, never local time, daylight-saving rules or a chart's display timezone. Validate explicit timestamp units and the expected grid; see [requirements](requirements.md).

For UTC date `d` and `k = 0, ..., 287`, the bar opening at `d 00:00 + 5k minutes` covers `[open, open + 5 minutes)`. Let `C[d,k]` be its closing price, the last observed trade price within the interval. Normalize interval end to `open + 5 minutes`; the provider's inclusive close timestamp may be one native time unit earlier. Do not move the final bar into tomorrow because its normalized end is midnight.

Five-minute close-to-close log returns, in decimal units, and daily realized variance are:

```text
r[d,0] = log(C[d,0] / C[d-1,287])
r[d,k] = log(C[d,k] / C[d,k-1])  for k = 1, ..., 287

RV[d] = sum(r[d,k]^2 for k = 0, ..., 287)
volatility_percent[d] = 100 * sqrt(RV[d])
```

Assign the return to the UTC date of its **current bar's open timestamp**. The return from yesterday's 23:55 bar close to today's 00:00 bar close belongs to **today**. The return for today's 23:55 bar stays with today. This yields exactly 288 returns per complete day, with no shared target returns across days.

Require the valid preceding bar opening at **the prior date's 23:55 UTC**, with an exactly five-minute adjacent open timestamp. The first main target needs the 2019-12-31 23:55 bar; complete December warm-up RV also needs the 2019-11-30 23:55 bar. Preserve the anchor even though it is outside target dates. Do not substitute the first bar's open for the preceding close, or calculate returns across gaps.

RV is a sum: do not subtract the daily mean or divide by 288. Model squared decimal-return units. Display the square root in **percent per day**, without annualization. Synthetic variance `0.0004` corresponds to `2%`; this is a unit check, not a market observation. Realized variance is an ex-post proxy for market variation, not directly observed latent conditional variance.

## 2. Quality and incomplete-day policy

Preserve raw files and hashes; produce a calendar-indexed quality ledger before features. Explicit unit parsing must handle the 2025 timestamp migration documented in [requirements](requirements.md#5-outstanding-conditions-and-decision-log).

1. Validate schema, timestamp units, requested coverage and five-minute UTC alignment. Sort by bar open; record source ordering and discarded out-of-range rows.
2. Require finite positive OHLC, `low <= open/close <= high`, nonnegative finite base/quote volume and integer nonnegative trade count. Quarantine malformed/contradictory rows. Retain legitimate large returns, flagging them for review rather than removing or winsorizing based on outcomes.
3. Keys are `(exchange, pair, interval, open_time)`. Collapse exact duplicates only with a recorded count/provenance. Conflicting duplicates invalidate the bar until source reconciliation; never arbitrarily keep first/last.
4. Reindex to the complete expected calendar grid for diagnostics. Missing records stay missing. Log same-exchange recovery/repair attempts. Do not forward-fill prices, interpolate returns, fill missing returns with zero, substitute another exchange, or concatenate across a gap.
5. A valid RV day requires **288 valid bars, the valid preceding close and 288 finite adjacent returns**. Otherwise preserve its date with null RV/volatility and explicit reasons. A missing final bar may invalidate the following day's first return too. Exclude incomplete current days.
6. A source-supplied zero-volume bar with valid prices is distinguishable from a missing record: retain/flag it with the same adjacency checks. Legitimate flat-price returns can be zero; missing returns cannot. Retain/count a fully valid zero-RV day.
7. Require **30 consecutive valid calendar days** before an origin enters the common four-model comparison. Do not compress gaps into shorter lags/windows. Model-specific forecast failures remain visible rather than selectively disappearing from scores.

**Operational eligibility versus common comparison:** persistence itself needs only the preceding complete day. HAR needs the preceding 30 complete days for its largest feature window and a successful monthly fit; EWMA needs its initialized/reset state under the documented 30-day rule. The common comparison applies the 30-day rule to every method to match targets. A forecast can be issued operationally even if its future target later proves invalid and cannot be scored. M3 explicitly saves all three calendars: operational forecasts, own scorable dates, and common scorable dates. The audit reproduces M1/M2's 700-date sample without a numerical eligibility correction.

Predeclare feasibility gates: **95% valid RV days in each study year** and **90% common eligible target dates in each evaluation year**, after the preceding-30-day requirement and target validity. These are thresholds, not observed coverage. A failure pauses the experiment for a documented amendment before performance inspection; do not silently relax rules. Publish per-model coverage and common-date counts.

**M1 pilot clarification before releasing metrics:** the 90% common-date gate applies to the full 2023-2024 validation years, not a short technical pilot. The fixed January-February 2020 pilot must meet 95% valid daily targets and provide at least two common scored dates; it still reports its actual common coverage and every excluded day. Initial structural inspection found two incomplete February days and 65% common eligibility, before any pilot metric was released. Same-exchange REST probes confirmed the missing intervals were not recoverable. No missing-data rule, date window, or full-validation threshold was relaxed. The pilot checks mechanics, not comparative model evidence. Microsecond migration is tested synthetically instead of accessing any 2025 candles.

Origin eligibility depends only on quality information known at the origin. Ex-post target-validity filtering is common to all models and quality-based. List excluded dates and discuss complete-case selection bias, especially during outages/extreme periods. Nonfinite/model failures on otherwise eligible dates are failed runs to fix, not new exclusion criteria.

## 3. Forecast timing and predictor alignment

For target date **D**, use information through **D 00:00 UTC**, after date **d = D-1** completes. Issue one logical forecast `h[D | d]` of `RV[D]`. Predictors may use only bars opening before the cutoff whose intervals have fully ended by it. No bar opening on D is admissible, including its first five-minute bar.

Allow a nominal processing/publication delay until **00:05 UTC**, while retaining the midnight information cutoff and whole-day target. This would publish five minutes into D and must be disclosed; it does not authorize D's first bar as a predictor. Store logical cutoff and actual run/publication time separately. Historical archives/receipt metadata do not demonstrate midnight availability: this is an idealized historical backtest, not proof of a production-timely forecast.

Build `X[d]` from data through d; pair it with `RV[d+1]`. At cutoff D, a fitting row with feature date s is admissible only if its completed target date `s+1 <= D-1`. Thus the latest fitted row can use features D-2 and label D-1. Warm-up observations can supply features without entering scored target periods.

Each saved forecast declares target interval `[D 00:00, (D+1) 00:00)` UTC and asserts `max_source_bar_end <= logical_cutoff`. Record the actual retrospective run time separately; never fabricate a historical publication timestamp. For a hypothetical operational run, a missed 00:05 processing deadline is a recorded late/missing publication, not permission to change the information cutoff or target horizon.

The fixed initial tree feature set is:

- `RV[d]`, `RV[d-1]`, `RV[d-6]`, and 7-/30-calendar-day RV means ending on d.
- Daily signed log return `sum_k r[d,k]`.
- `log1p` of total ETH base volume on d and of trailing seven-day mean ETH volume.

HAR uses only the three variance summaries below. Require complete calendar windows. `log1p` has no fitted parameter. Any later learned scaler, imputer, clipping threshold or feature selection must fit inside each historical training window; no imputation is planned initially. Never use centered windows, backward fills, full-sample normalization or target-day volume.

**Alignment example:** the 2025-01-01 forecast uses features through 2024-12-31 and no January 1 bar. Its monthly refit may include labels through December 31 paired with features through December 30. January 1 RV is revealed only after that entire day completes and is joined to the saved prediction afterward.

## 4. Chronological splits and walk-forward protocol

Ranges are inclusive **target dates**, not feature dates. Invalid dates remain in the calendar; do not move split boundaries.

| Dates | Role | Allowed use |
| --- | --- | --- |
| 2019-12-01 to 2019-12-31 plus preceding close | Warm-up | Lags and EWMA state only; no reported scores. |
| 2020-01-01 to 2022-12-31 | Initial training | Training EDA, initial fits and training-only diagnostics. |
| 2023-01-01 to 2024-12-31 | Development validation | Daily prequential forecasts with monthly expanding refits; bounded tuning and selection. |
| 2025-01-01 to 2025-12-31 | Final test | One locked replay; no tuning, feature redesign or winner selection from its errors. |

**M2 selection amendment:** following the request to freeze decay before the 2023-2024 comparison, EWMA tuning uses only **2021-01-01 to 2022-12-31**, inside initial training. These are two consecutive chronological year blocks with equal weighting per common eligible day; 2020 and the December-2019 initialization supply earlier causal history. Five fixed candidates are replayed using only completed past RV, with no random split. A hashed selection artifact is written before validation reads its targets. This supersedes the earlier EWMA-specific validation-tuning plan; the remaining future model-selection procedures are unchanged. M2 is development evidence, not a newly untouched final test.

**M4 selection amendment, fixed before its validation execution:** the later M4 request similarly moves **all twelve tree configurations' hyperparameter selection to 2021-2022**, entirely inside initial training. Each candidate is replayed with 24 first-of-month expanding fits, using completed eligible labels from 2020 onward; all candidates score the same eligible target days, weighted equally. Choose minimum mean QLIKE, with absolute tie tolerance 1e-10 and ties favoring fewer leaves, fewer iterations, then stronger L2 regularization. Save every configuration, monthly fold boundaries/scores, train-only target scales, fitting rows, seed and predictions. A hashed selection freezes the chosen tree before its single 2023-2024 comparison. No feature, grid or transformation changes follow prior validation errors. This supersedes tree hyperparameter tuning on 2023-2024 in the original plan; validation still supports the fixed sequential choice between the four frozen methods.

1. At the beginning of every validation month, fit each candidate on eligible labeled rows with target dates from 2020-01-01 through the immediately preceding date. Predict daily during the month. Coefficients/tree stay fixed until next month; features and EWMA state update after each completed day.
2. Earlier validation labels may enter later fits **after** they are observed. This is expanding-window prequential evaluation. EWMA/tree hyperparameters are selected within 2020-2022 under the amendments above and stay fixed during 2023-2024. Validation supports the sequential model-family decision, never final-test tuning.
3. Freeze input snapshot, features, rules, hyperparameters, complexity decision, selection margin and evaluation script before viewing 2025 performance. Save configuration/protocol hashes and the selection table.
4. Replay 2025 with the same monthly schedule. February may use observed January labels but never future labels. The holdout is untouched for design/selection; the **locked adaptive procedure** can consume earlier test labels chronologically. Do not describe this as fixed-parameter evaluation.
5. Save predictions before scoring target outcomes. Report all four frozen methods descriptively, marking the validation-preselected method in advance. Do not promote a different model solely for winning the test table.

Require training target intervals to finish before forecast cutoff. For non-overlapping calendar-day labels an extra arbitrary one-day embargo is **not** necessary; enforce actual interval/availability checks instead of the scaffold's blanket gap rule. Historical predictor overlap across splits is legitimate. Unobserved target returns in a fit are leakage. Future overlapping horizons would require interval-based purging.

EDA influencing design uses training data; validation supports documented development decisions only. Before freezing, final-test audits may inspect structural quality, timestamps, flags and counts, but not outcome distributions, extreme-period plots, feature relationships or scores. Redesign after opening the test is exploratory and requires a new future test period for confirmation.

## 5. Models and bounded selection budget

Implement in order: persistence, EWMA, HAR, then one tree. Forecast variance in levels, on the same target and comparison dates. Outperformance is an open research question.

### Persistence

```text
h[d+1 | d] = RV[d]
```

Mandatory benchmark, no fitted parameter. Keep both persistence-only coverage and the separate shared-30-day eligibility score used for the model comparison.

### Daily EWMA

Use daily RV constructed from five-minute data; the decay parameter is **daily**, not intraday:

```text
h[d+1 | d] = lambda * h[d | d-1] + (1-lambda) * RV[d]
```

Initialize `h[2019-12-31 | 2019-12-30]` with mean RV over December 1-30, then update with December 31. After an invalid day, mark state unavailable and restart after 30 consecutive valid days, whose mean forecasts the following day. Do not compress gaps or carry an unverifiable state across them.

Try exactly **lambda = {0.80, 0.90, 0.94, 0.97, 0.99}**. In M2 select minimum mean QLIKE on the common **2021-2022 training subperiod**, with numerical ties following the listed order. The grid spans faster to slower daily smoothing and was fixed before comparing validation outcomes; it is not expanded after results. Freeze the chosen decay and carry its causal state through 2023-2024, updating after each completed day without retuning. The implemented selected value is **0.80**; it is the fastest tested candidate, not a claimed continuous optimum. No 2025 data is acquired or evaluated.

The forecast for D is saved at logical **D 00:00 UTC**, before consuming RV[D]. At initialization, the mean of December 1-30, 2019 forecasts December 31; its completed RV then updates the forecast for January 1, 2020. After an invalid date, discard state rather than carrying it across the gap: 30 consecutive valid dates initialize a fresh mean for the following day. Apply the shared floor to issued forecasts, not to missing targets or the recursive observations. Genuine valid zero RV is an observation; missing RV is not. There is no parameter-fitting/refitting step beyond the train-only decay selection.

For all candidate-grid tie breaks, treat finite mean QLIKE values within absolute tolerance `1e-10` of the minimum as tied. This numerical tolerance is separate from the practical complexity margin below.

### HAR in variance levels

Fit an intercept and ordinary least squares:

```text
RV[d+1] = beta0 + beta1 * RV[d]
                    + beta7 * mean(RV[d-j], j=0..6)
                    + beta30 * mean(RV[d-j], j=0..29) + error[d+1]
```

Use **1/7/30 calendar days** for a 24/7 market, not 5/22 equity trading days. No HAR hyperparameter search. Refit monthly; floor/count negative forecasts under the shared policy. This is a project HAR-style adaptation. [Corsi's primary publication](https://doi.org/10.1093/jjfinec/nbp001) identifies the model family, not evidence that these crypto windows are optimal. Publisher full text was inaccessible during planning.

M3 stores features on their **target date D**: `rv_1d = RV[D-1]`, `rv_7d = mean(RV[D-7:D-1])`, and `rv_30d = mean(RV[D-30:D-1])`, with inclusive date endpoints. Each window requires every actual UTC calendar day; invalid daily records remain null and absent calendar records are explicitly reindexed as invalid before rolling. Features use no part of D's outcome. A fit at month-opening F uses only complete rows with target dates from 2020-01-01 and `target_date + 1 day <= F`; predictor data end no later than each row's target opening. Coefficients are then held fixed within the month, while daily feature values update causally. Already-observed earlier validation labels may enter later monthly fits under the fixed expanding protocol.

The estimator is unregularized OLS with intercept, solved with existing NumPy `linalg.lstsq(rcond=None)`. The three training predictors are centered and divided by their training-row population standard deviations separately at each fit, purely for conditioning. The dependent variable remains RV in squared decimal-return levels, and equivalent raw-scale coefficients are saved. No log target, target retransformation or bias correction is used. This small OLS fit does not require installing scikit-learn; that dependency remains deferred to the tree milestone.

Before validation, a training-only freeze on 2020-2022 fixes the equation, monthly schedule, floor 1e-12, minimum 60 complete labeled rows, and fail-fast rules (constant component, rank below four, nonfinite values or standardized design condition above 1e8). No validation-based choice of transformation, regularization or threshold is allowed. A failed monthly fit is logged and stops the comparison; it is not replaced by a baseline or selectively removed. Every successful fit saves coefficients, training transforms, rank, conditioning, label boundaries and a row-level fitting ledger. These numerical controls do not change the statistical OLS specification.

### One histogram gradient boosting model

Use scikit-learn `HistGradientBoostingRegressor`, fixed section-3 features and squared-error loss in variance levels. For numerical conditioning, divide training targets by their training-window mean RV (floored at epsilon), and multiply predictions by that same factor. Record the factor; never learn it from scored targets. This is invertible numerical scaling, not a different target. No fitted feature scaling is needed.

Limit the grid to **12 configurations**: `max_leaf_nodes={3,7,15}`, `l2_regularization={0,1}`, `max_iter={100,200}`. Fix `learning_rate=0.05`, `min_samples_leaf=30`, `random_state=42`, and **`early_stopping=False`**, avoiding an implicit random validation split described in the [official estimator documentation](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html). Select minimum mean **2021-2022 training-subperiod QLIKE** under the M4 amendment; ties favor fewer leaves, fewer iterations, then stronger regularization. No second tree family or extra feature search.

At target D, the eight feature columns are `RV[D-1]`, `RV[D-2]`, `RV[D-7]`, 7-/30-day RV means ending D-1, signed daily log return on D-1, `log1p(ETH volume[D-1])`, and `log1p(mean(ETH volume[D-7:D-1]))`. The volume transform applies after the arithmetic mean, not before. Use natural logs and raw signed log-return units. Reindex the full UTC calendar before shifts/rolling. Require all eight finite components on a complete prior 30-day history; no imputation or native missing-value routing is used. A missing/invalid predictor on a supposedly valid source day is an input failure to investigate, not an undocumented scoring exclusion.

Each monthly training fold computes `scale = max(mean(training RV), 1e-12)`, fits squared-error boosting on `RV/scale`, and converts predictions back by multiplying by that same scale before the shared positivity floor. There is no log target, exponential retransformation or bias correction. Histogram bins are learned only by each training fit; no separate fitted predictor scaling is needed. Fix `max_bins=255`, all features eligible (`max_features=1`), no categorical/monotonic/interaction constraints, no warm starts, and one computation thread. Every fit is rebuilt from scratch. Record failures, timings, training scale and clipping; failures stop the comparison rather than dropping unfavorable dates.

### Positivity and log retransformation

Every method uses `h = max(raw_h, 1e-12)` in squared decimal-return units for scoring/display. Record raw/adjusted values and clipping counts by model/block. Nonfinite forecasts are failures, not floor values. Report floor sensitivity at `1e-10` and `1e-14`, without reselection. Frequent clipping requires investigation.

Keep valid zero observed RV as zero. The score below handles it. No log-target model is planned, so no retransformation correction is needed. A later `log(RV + epsilon)` protocol must recognize that `exp(prediction) - epsilon` is not generally the conditional mean variance. Specify a training-only smearing/bias correction using past out-of-fold residuals, retain positivity handling, and revalidate without reusing an opened final test. Do not silently exponentiate and claim unbiased mean forecasts.

## 6. Metrics and model-selection rule

Primary daily **QLIKE on variance**:

```text
QLIKE(y, h) = log(h) + y / h
```

`y = RV[D] >= 0`; `h > 0` after flooring. Lower mean is better. This form is finite at zero y and can be negative. For positive y, it differs from `y/h - log(y/h) - 1` by the target-only constant `log(y) + 1`; paired rankings/differences are identical. Do not express improvement as a percentage of a possibly negative score or compare absolute levels across variance units. Use natural logs and fixed units.

M2 keeps the existing `qlike`/M1 values and names the additional diagnostic `normalized_qlike`. In exact arithmetic the normalized form is nonnegative for strictly positive targets/forecasts. Removing its target-only `-log(y)-1` terms gives the original score and permits negative values. Identity: `QLIKE_original = QLIKE_normalized + log(y) + 1`. Normalization is undefined at y=0; no observed target is floored to make it work. The primary score still handles valid zeros. Tests and the saved real-data audit check constants, identical-sample rankings and paired differences; normalized scores never silently replace M1 metrics.

Complementary **MAE of daily volatility**, in percentage points:

```text
MAE_vol = mean(abs(100*sqrt(y) - 100*sqrt(h)))
```

Weight common valid target dates equally. Report overall/year/quarter scores, counts and persistence-relative paired differences. Do not average monthly means without accounting for different day counts. Retain valid extreme outcomes. [Patton (2011)](https://scholars.duke.edu/publication/792433) motivates proxy-robust volatility comparison losses; this does not establish that our source meets every theoretical assumption.

Predeclare **0.01 mean QLIKE units** as the practical complexity margin: a project judgment, not a universal cutoff. Complexity order is persistence, EWMA, HAR, tree. Starting with persistence, replace the incumbent only if the next frozen candidate's mean paired QLIKE reduction exceeds 0.01 and its paired 95% block interval lies entirely above zero **on validation**. Otherwise retain the simpler incumbent. MAE describes tradeoffs; it does not replace the selection metric after results are seen. Candidate-tuning intervals are descriptive and affected by selection. The validation-preselected method versus persistence is the primary confirmatory test comparison.

M2 reports differences with the opposite display sign: **EWMA minus persistence**, so negative favors EWMA; replacement requires a mean below -0.01 and a primary 95% interval entirely below zero. This is algebraically the same decision rule. The frozen decay is not changed by this comparison. For M2, the interval includes zero, so persistence remains the incumbent despite lower EWMA mean losses.

M3 uses **HAR minus baseline** for both paired comparisons. HAR passes the nominal primary QLIKE development rule versus the M2 incumbent persistence, but its interval versus EWMA includes zero and its overall volatility MAE is higher than either baseline. HAR becomes the provisional **QLIKE-only development incumbent** under the existing sequential rule; this is not general superiority, an application recommendation, or final-test proof. The reported 95% intervals are pointwise and unadjusted for the growing number of comparisons. Retain all baseline results and disclose selection uncertainty; do not switch the primary metric after viewing the tradeoff.

M4 reports all six **candidate-minus-baseline** contrasts. The training-frozen tree has lower observed validation QLIKE than HAR, but the primary seven-day paired interval for tree minus HAR includes zero. The sequential rule therefore retains **HAR as proposed final candidate**. A favorable 30-day sensitivity interval cannot override the fixed primary choice. All development intervals are exploratory and unadjusted for selection/multiplicity. Error-distribution and date-contribution diagnostics preserve every valid observation in headline scores and do not change models. At M4 completion the then-proposed protocol was ready for review and 2025 remained unopened; the following M5 acceptance records its subsequent locked execution.

**M5 acceptance and execution:** before final-year access, the original sequential rule and all four development forecasts were reverified exactly. The inconclusive tree-versus-HAR comparison does not establish equivalence. Protocol `m5-20261105T095723703934Z` freezes HAR/persistence, primary QLIKE and secondary volatility MAE, all settings and the existing seven-day inference rule. It was timestamped/hashed before acquisition, then executed without reselection or setting changes. The final test is now opened; [M5 results](m5-results.md) report its primary evidence and descriptive limitations. Earlier sealed-test wording describes the original prospective contract, not current data availability. New redesign needs a new future test period.

Use the primary seven-day block design for selection. If its interval cannot be estimated, retain the incumbent. If block coverage excludes dates from the full common set, require the 0.01 reduction on both the full set and the block-supported subset; report both. Sensitivity intervals may weaken the interpretation of evidence but cannot be chosen to manufacture a replacement.

## 7. Uncertainty and final analysis

Use a **paired moving-block bootstrap of daily loss differences**: contiguous **7-calendar-day blocks**, 2,000 replicates, NumPy seed 42. Concatenate sampled blocks and trim to the original scored length. Resample the same dates for all methods; report percentile 95% intervals for mean QLIKE and MAE differences. Repeat with 14-/30-day blocks as sensitivity, never selecting a favorable interval. Do not resample individual bars or each model independently.

Enumerate all overlapping full-length blocks in calendar order within each uninterrupted eligible run. Draw block indices uniformly with replacement from that list, concatenate, and trim to N observations, where N is the number of unique dates covered by at least one admissible block at that block length. Do not wrap a block from the sample's end to its beginning. Save N, candidate-block starts, the covered-date set and seed so this procedure can be reproduced exactly.

Blocks must lie within uninterrupted eligible-date runs; missing dates never become adjacent. Report full-block counts and covered dates. Use each block analysis's covered subset for both its point estimate and interval; disclose differences from full common-date scores. If fewer than 20 distinct full blocks exist, mark that interval unavailable. Dependence/stability assumptions remain limitations; intervals concern the saved loss sequence, not every source of training or revision uncertainty.

[Politis and Romano's primary research](https://doi.org/10.1080/01621459.1994.10476870) provides the dependence-preserving block-resampling motivation. Our fixed moving blocks are distinct from their random-length stationary bootstrap. Non-overlapping target days do not imply independent errors.

After freezing, report 2025 overall/quarterly scores, paired errors through time, forecasts/outcomes, largest errors, clipping and coverage. Define extreme volatility using the **initial 2020-2022 training RV 90th percentile**, not test quantiles; test subgroup analysis is descriptive. Multiple model/subgroup comparisons are exploratory. If improvements are negligible, uncertain or unstable, retain the simpler model and state that reliable improvement was not established. Comparison intervals are not predictive intervals for an individual day; individual-day interval estimation is outside initial scope.

## 8. Reproducibility checks and references

Persist source/config hashes, schemas, lock/environment, UTC splits, fit cutoffs, seeds, features, raw/adjusted forecasts and eligibility decisions. Tests must cover midnight assignment, prior anchors, units, leap days, gaps, duplicate conflicts, percent scaling, causal feature/label shifts, training cutoffs, floor/zero-target scoring and common-date aggregation. A future-data mutation must not change a past origin's features or prediction. HTTP tests are mocked; live pilot access is opt-in during implementation.

Method/library references linked above were checked **2026-11-04**; M5 rechecked official Binance unit/terms documentation on **2026-11-05**. The source register is in [requirements](requirements.md#6-official-source-register); milestones and acceptance criteria are in the [roadmap](roadmap.md). See [M1](m1-results.md), [M2](m2-results.md), [M3](m3-results.md), [M4](m4-results.md) and [M5](m5-results.md) for empirical evidence. Training correlations use actual calendar lags with pairwise-valid endpoints; intraday summaries use only complete training days, averaged with equal day weights. These descriptive associations do not alter model features/settings. The application remains unimplemented.
