# Final-test protocol: accepted, frozen and executed

Status: **accepted and executed, 2026-11-05** under the user's M5 instruction. Protocol **`m5-20261105T095723703934Z`** was frozen at 09:57:31.738708 UTC, before first final-data access at 09:58:03.588861 UTC. [Immutable protocol](../protocols/m5-20261105T095723703934Z/protocol.json) SHA-256: **`68a44d1938dd9ade329f6301ef44bb87093c58785609d50664ce322b93ae99ff`**. The [model specification](../protocols/m5-20261105T095723703934Z/models.json) and original pre-access document/configuration bytes are archived beside it. The final test has now been evaluated; [M5 results](m5-results.md) report the locked primary outcome. It is no longer available for new tuning.

The original [M4 proposal](../reports/m4-validation-reviewed/proposed_final_protocol.json) and [development results](m4-results.md) remain unchanged. The accepted design below preserves their settings and inference rule. No candidate/settings changed after final access, no implementation defect occurred after access, and the code fingerprint still matches the pre-access freeze.

## Question, dates and units

Can the preselected procedure forecast next-day Binance spot **ETH/USDT** realized variance more accurately than persistence? The final target dates are exactly **2025-01-01 through 2025-12-31 inclusive**, 365 UTC calendar days. No rolling horizon, annualization, cross-exchange substitution or date-window extension is permitted. ETH/USDT is not ETH/USD.

Use five-minute close-to-close log returns and complete-day RV as specified in [methodology](methodology.md). Daily volatility is `100*sqrt(RV)` percent. Assign each return to the date of the current bar's open; the day-boundary return requires the prior day's final close. A logical target-D forecast is issued at **D 00:00 UTC**, after D-1 finishes, using no target-D bar. Disclose the nominal 00:05 publication delay and idealized historical availability assumption. Actual retrospective execution timestamps are separate from logical cutoffs.

## Selection rule and frozen candidate

Tree hyperparameters are selected solely on the 2021-2022 training subperiod, using all twelve configurations and monthly expanding fits. The frozen tree has **3 maximum leaves, 200 iterations, L2=0**. No tree setting is selected from 2023-2024 errors.

The documented development **model-family** rule starts with persistence and examines frozen EWMA, HAR and tree in that simplicity order. Replace the incumbent only when the candidate-minus-incumbent mean QLIKE is below **-0.01** and its primary seven-day paired 95% interval lies entirely below zero. The reduction must pass on the full sample and block-supported subset; if the interval is unavailable or uncertain, retain the simpler incumbent. MAE reports a tradeoff and does not become the selection metric after results.

Applying that rule to 2023-2024 selects **HAR**: EWMA does not establish a reduction versus persistence; HAR passes the nominal rule versus persistence; the tree's primary interval versus HAR includes zero. The inconclusive tree-versus-HAR comparison **does not establish equivalence**. The tree has the lowest development point QLIKE but is not promoted under the uncertainty rule. The 30-day sensitivity result cannot replace the predeclared seven-day decision. These development comparisons are exploratory and unadjusted for selection/multiplicity. HAR's worse validation volatility MAE, positive bias and influential-date sensitivity remain material reservations; selection alone does not claim general superiority.

## Frozen procedures and fitting schedule

| Method | Fixed procedure |
| --- | --- |
| Persistence | `h[D]=RV[D-1]`; one preceding complete day for operational availability. |
| EWMA | Daily decay **0.80**, initialization/reset from 30 consecutive complete calendar days, recurrence `h[D+1]=0.80*h[D]+0.20*RV[D]`. Invalid days clear state. No retuning. |
| HAR | OLS/intercept in variance levels with prior 1/7/30-calendar-day components. Train-only predictor means/std, minimum 60 labeled rows, rank four, standardized condition at most 1e8. No log target or retransformation. |
| Tree | `HistGradientBoostingRegressor`, squared-error loss; maximum leaves **3**, iterations **200**, L2 **0**, learning rate **0.05**, minimum leaf size **30**, seed **42**, `early_stopping=False`, maximum bins **255**. Eight documented features only; no categorical, monotonic or interaction constraints, no warm starts, all features available to splits. |

Tree features at D are `RV[D-1]`, `RV[D-2]`, `RV[D-7]`, prior 7-/30-day RV means, prior-day signed log return, `log1p` prior-day ETH volume and `log1p` prior seven-day mean ETH volume. Each window uses actual consecutive calendar dates. No new feature, seasonality term, event exclusion, feature selection or native missing-value routing is permitted. All components must be finite; no imputation is planned.

Tree target scaling is `s=max(mean(training RV),1e-12)` at each fit: train on `RV/s`, multiply predictions by the same s. No logarithm, exponential retransformation or bias correction. Histogram bins are fitted on training predictors only. Use the locked environment, including scikit-learn 1.9.1, with one computational thread; record versions/lock hash and actual fitting time.

Refit HAR and the selected tree **on the first UTC date of every month**, using expanding eligible labeled targets beginning 2020-01-01 whose intervals have ended by that origin. The latest possible training target is the preceding day, with features ending one day earlier. January 1 may use completed labels through December 31, 2024. February may use completed January 2025 labels, and so on. This is a **locked adaptive walk-forward procedure**, not a single fixed-parameter holdout fit. Parameters, transforms and bins remain fixed within each month; daily predictors and causal EWMA state update after completed days.

Use original development history and warm-up/anchor, not a new EWMA initialization at the test boundary. Every method applies `max(raw_h,1e-12)` to finite forecasts only. Save raw values, clipping counts, scales, fit rows/label ends and failures; nonfinite values or fitting failure stop scoring rather than becoming selective exclusions or fallback predictions. Report 1e-14/1e-10 floor sensitivity without changing selection.

## Data quality and common sample

Use the same checksum-verified archive/cache and conservative quality contract. Parse **microseconds explicitly for 2025 archives**, preserving original units; preceding 2024 archives remain millisecond inputs. Do not guess units or use final-year observations to change parser rules. Synthetic unit/boundary checks precede acquisition. Preserve source checksums, acquisition times, terms snapshot and revision uncertainty.

A valid daily target requires **288 valid bars, a valid immediately preceding close and 288 finite adjacent returns**. Retain null RV with reasons for incomplete days; no interpolation, forward fill, zero return fill, conflicting-duplicate selection or alternative venue. Retain valid extreme observations. Only documented same-exchange recovery with provenance is permitted; unresolved conflicts remain invalid.

Operational issuance depends on information available at the origin. Scoring also requires the eventual valid target. Compare all four on **identical valid targets with 30 complete preceding calendar days**, while reporting each model's own operational and scorable coverage. Persistence itself still requires only one prior day. Any extra tree-predictor or model failure is an investigation/failed run, not permission to silently shrink the benchmark.

Save all target dates and exclusion reasons. Do not assume the future test has 365 eligible scores or the same exclusions as development. Keep the fixed annual gates of **95% valid RV days** and **90% common scored target dates**. If a gate fails, withhold performance claims and record the failure before a reviewed protocol amendment; do not alter dates/rules after inspecting model scores.

## Metrics, comparisons and uncertainty

The **primary metric** is daily mean `QLIKE(y,h)=log(h)+y/h`, with variance in squared decimal-return units. It can be negative and handles valid zero y. Lower is better. The **secondary metric** is daily-volatility MAE, `mean(abs(100*sqrt(y)-100*sqrt(h)))`, in **percentage points**. Weight eligible dates equally, not months/quarters equally. Separately named normalized QLIKE is diagnostic only on positive y; it does not replace the primary score.

The sole prespecified **primary final contrast is HAR minus persistence in QLIKE**. Report its paired mean, 95% interval, practical-margin assessment and common coverage. A claim of improvement requires a mean below -0.01 and the primary interval wholly below zero; otherwise state that reliable meaningful improvement was not established. Do not switch the final candidate, metric, sign convention or interval length based on test rankings. The fixed 0.01 threshold is a project judgment, not a universal materiality criterion.

Report overall and quarterly/year totals for all four methods; all six pairwise QLIKE/MAE differences, temporal plots, largest errors, bias and clipping are additional descriptive results. The initial-training RV 90th percentile defines the extreme-volatility subgroup; do not define it from test quantiles. Secondary MAE, other pairwise contrasts, subgroups and sensitivity intervals are **exploratory and unadjusted**, without simultaneous/familywise confidence or additional confirmatory claims. No favorable quarter or subset replaces the headline sample.

Use the unchanged paired moving-block procedure: **7 consecutive calendar days primary; 14/30 sensitivity; 2,000 replicates; NumPy seed 42**. Enumerate all overlapping full-length blocks within uninterrupted common-date runs, draw uniformly with replacement, concatenate and trim to the number of covered unique dates. Assert every internal date step is one UTC day; never bridge a missing date. Save block starts, supported dates, draws and full/supported means. Fewer than 20 blocks makes an interval unavailable, not permission to select another favorable procedure. Use identical resampled dates for all model losses. Intervals concern the saved loss sequence, not daily predictive uncertainty or every source of fitting/revision/selection uncertainty.

## Freeze, execution and future reuse

M5 completed this review, passed 125 synthetic tests and exactly reproduced previous development forecasts before freezing the accepted model/configuration/code/lock hashes. The original M1-M4 defaults still reject final-year access; the separate M5 runner requires the exact frozen protocol. An explicit exact-full-2025 option extends HAR/tree date authorization without changing their statistical procedures. The runner rejects a new preregistration after final access; numerical replays use the original immutable protocol with fresh output IDs.

The executed run saved predictions before outcome scoring, verified input integrity/eligibility and released the locked report. No tuning, feature redesign, model replacement, date removal or search expansion may use these final-test results. Any later redesign is exploratory and needs a new future test period for confirmation. The lower descriptive final tree losses do not change the preselected HAR primary contrast. Public display remains subject to the separate data-use review; no dashboard was built in M5.
