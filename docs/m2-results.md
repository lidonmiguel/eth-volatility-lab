# M2: training exploration and daily EWMA

Executed **2026-11-04**, offline against the accepted, checksum-verified M1 Binance spot ETH/USDT snapshot. Previous work and M1 metrics are preserved. No new data/dependencies, HAR, tree model or dashboard were introduced. The 2025 final test was neither downloaded nor evaluated. All empirical tables/figures below come from real verified data; synthetic values occur only in tests.

## Evaluation contract and QLIKE audit

The implemented primary score remains M1's **`log(h) + y/h`**, with realized variance y in squared decimal-return units and positive forecast h. It can be negative. The additional, separately named `normalized_qlike` is **`y/h - log(y/h) - 1`**, defined only for strictly positive y/h. In exact arithmetic it is nonnegative.

```text
QLIKE_original = QLIKE_normalized + log(y) + 1
QLIKE_original(model A) - QLIKE_original(model B)
    = QLIKE_normalized(model A) - QLIKE_normalized(model B)
```

The removed `-log(y)-1` terms depend only on the target. Their omission permits negative original scores without changing rankings or paired differences on identical positive-target samples. The normalized diagnostic never replaces or relabels M1 values. A valid zero target stays zero: original QLIKE remains finite, while the normalized diagnostic is undefined and is not forced into existence by flooring y.

On all **700 positive validation targets**, rankings agree and the maximum paired-difference discrepancy is **7.11e-15**; the maximum target-constant identity error is **5.33e-15**. The real-data audit is saved as `qlike_contract_audit.json`, and independent synthetic tests cover the identity/rankings and zero-target behavior. Recomputed persistence exactly reproduces the M1 common-sample score/count to the asserted 1e-12 tolerance.

For target date D, both methods issue at logical **D 00:00 UTC**, using only completed dates through D-1. The target covers `[D 00:00, (D+1) 00:00)` UTC. The original bar-open/day-boundary assignment and required preceding close remain unchanged. Source-bar ends may not exceed cutoff; forecasts are saved before outcomes are joined. Actual retrospective execution/freeze timestamps are recorded honestly rather than presented as historical publication times.

## Training-only descriptive findings (2020-2022)

There are **1,081 complete valid days out of 1,096**, with 15 invalid days retained as missing calendar positions. Every summary and exploratory figure is restricted to these training dates; no validation/final outcomes choose features, plots or EWMA settings. December 2019 supplies causal initialization only, not descriptive observations.

| Variable and units | Mean | Median | 95th percentile | Maximum |
| --- | --- | --- | --- | --- |
| Daily log return, 100 x log return | 0.174206 | 0.246245 | 8.246161 | 23.37502 |
| Daily realized variance, squared decimal returns | 0.00291402 | 0.00153629 | 0.00837334 | 0.1639695 |
| Daily volatility, percent | 4.589961 | 3.919553 | 9.150596 | 40.493145 |
| Daily base volume, ETH | 817,925 | 680,922 | 1,859,968 | 4,663,240 |
| Daily quote volume, USDT | 1.224781e9 | 1.104924e9 | 3.163789e9 | 1.164152e10 |

The full table includes counts, sample standard deviations, minimum, 1st/5th/99th percentiles, skewness and excess kurtosis. The smallest daily log return is **-59.05344 in 100 x log-return units**, not a -59% simple return. Return excess kurtosis is **16.982965**, and RV is strongly right-skewed (skewness **14.895376**). These are descriptive heavy-tail indications; no normality or predictive significance claim is made. Valid zero daily RV and zero daily volume counts are both zero; no positive observation was invented for log plots.

Calendar-lag correlations retain gaps and require valid endpoints, rather than compressing the series:

| Series | Lag 1 day (1,065 pairs) | Lag 7 days (1,059 pairs) | Lag 30 days (1,036 pairs) |
| --- | --- | --- | --- |
| Daily log return | -0.095875 | -0.039970 | 0.010103 |
| Realized variance | 0.342377 | 0.136956 | 0.021486 |
| Log realized variance | 0.734722 | 0.471791 | 0.170733 |
| ETH volume | 0.721673 | 0.476029 | 0.203035 |

Volatility/volume show descriptive persistence; daily return correlations are comparatively small. Raw-RV correlation is sensitive to the very large valid observations. Unlike model eligibility, an ACF lag only requires its two calendar endpoints, not an entirely complete intervening window. No inappropriate independent-white-noise confidence bands are shown.

Mean daily volatility is **4.948602% on Wednesdays**, **3.859052% on Saturdays**, and **4.087298% on Sundays**. On the same complete days, average intraday RV contribution is largest at **16:00-17:00 UTC (5.922625% of daily RV)** and smallest at **05:00-06:00 UTC (2.827119%)**. Hourly RV/volume shares are computed within each day then averaged with equal day weight; weekday/hour tables include coverage counts. These are sample associations, potentially confounded by regimes and exclusions, not a demonstrated seasonal forecasting edge.

Same-day RV and ETH volume have Pearson correlation **0.651299** and rank correlation **0.800361**. This is contemporaneous descriptive association, not availability of future volume or evidence for a predictive volume feature. EWMA uses only past RV.

Largest training-volatility dates include **2021-05-19 (40.493145%)**, **2020-03-13 (34.191127%)** and **2020-03-12 (22.633382%)**. The top ten volatility and absolute-return dates are saved with actual returns/volumes. Extreme valid observations are retained, not winsorized or removed to improve scores; no external news explanation is inferred.

**Hypotheses, separate from findings:** persistent variation motivates evaluating a causal smoother and later the already-planned HAR summaries. Calendar/volume associations might warrant separately preregistered training-only investigation, but are not added to the model or used to alter M3's specified feature set. None of these findings establishes price-direction predictability.

## EWMA definition, training-only selection, and gaps

```text
h[d+1 | d] = lambda * h[d | d-1] + (1-lambda) * RV[d]
```

This is a daily decay on RV built from five-minute bars. Mean RV over December 1-30, 2019 initializes the December 31 forecast; observing December 31 updates January 1, 2020. An invalid calendar day clears state. Thirty consecutive valid days then initialize a new mean for the following date. There is no drop-and-compress operation, zero imputation or carry through an unobserved day. The fixed 1e-12 floor adjusts issued forecasts only; neither model needed it on the common validation dates.

The request to freeze decay before comparing 2023-2024 supersedes the earlier EWMA-specific tuning-on-validation plan. Selection now uses **2021-01-01 through 2022-12-31** inside training, with 2020 supplying earlier state/history. The consecutive 2021/2022 blocks have **181 and 342 common dates**, respectively: **523/730** dates overall, with 207 excluded. All candidates use exactly that date set and equal day weights. No random cross-validation, validation-target tuning or future transformation fit occurs.

| Daily decay | Common training-subperiod dates | Original mean QLIKE | Volatility MAE (pp) |
| --- | --- | --- | --- |
| 0.80 | 523 | -5.209796243 | 1.165927346 |
| 0.90 | 523 | -5.169353015 | 1.331075353 |
| 0.94 | 523 | -5.128616982 | 1.482294516 |
| 0.97 | 523 | -5.069959992 | 1.722096692 |
| 0.99 | 523 | -4.999037810 | 2.073311941 |

**Frozen decay: 0.80**, the lowest training-subperiod QLIKE. The five values were already specified and span faster/slower smoothing; no grid expansion follows validation. This is the fastest tested candidate, not a continuous optimum. Numerical ties use absolute tolerance 1e-10 and candidate order. The initialization and decay are not fitted again on validation. Causal state updates use each newly completed daily RV.

The accepted `selection.json`/SHA-256 companion was written by the training stage before the separate validation stage read its target values. It records the actual freeze time, source/config/code hashes and full candidate table. Validation refuses changed inputs/code/config or an altered freeze. The final audit-only rerun preserved the same selected decay and numerical results.

Missingness matters beyond the 15 invalid training days: the complete preceding-30-day rule excludes many subsequent targets, disproportionately reducing 2021 internal selection coverage. This complete-case rule can bias the selected decay toward better-covered periods. It is reported, not silently relaxed. Correlations and descriptive statistics use all valid training days; model selection uses its stricter shared calendar rule.

## Paired 2023-2024 development comparison

Both frozen methods are recomputed on **700 identical common dates** within **2023-01-01 to 2024-12-31**. Of the 731 calendar targets, **31 are excluded: March 24-April 23, 2023 inclusive**. March 24 is invalid; the following 30 origins have incomplete prior-history windows. The complete date/reason ledger is saved, with **334/365** scored days in 2023 and **366/366** in 2024. No algorithm failure was removed selectively. The earlier M1 persistence-only 729-date figure remains a separate eligibility result, not the comparison sample here.

| Period | Days | Persistence QLIKE | EWMA QLIKE | EWMA minus persistence | Persistence MAE (pp) | EWMA MAE (pp) | MAE difference (pp) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-2024 | 700 | -5.967266754 | -6.041777081 | -0.074510328 | 0.834161623 | 0.802428091 | -0.031733532 |
| 2023 | 334 | -6.194500516 | -6.286669443 | -0.092168927 | 0.724959847 | 0.654273007 | -0.070686840 |
| 2024 | 366 | -5.759900424 | -5.818296074 | -0.058395650 | 0.933815703 | 0.937629724 | +0.003814021 |

Lower is better; differences are always **EWMA minus persistence**, so negative favors EWMA. MAE is in **daily-volatility percentage points**, not variance units or annualized percent. Scores use equal daily weighting. EWMA has lower observed mean QLIKE in both years, but slightly higher volatility MAE in 2024.

Normalized QLIKE on the same 700 strictly positive targets is **0.497603237 for persistence** and **0.423092909 for EWMA**. Its paired difference is the same **-0.074510328**. These positive diagnostic levels are explicitly distinct from the original negative M1 score levels; they must not be substituted into prior tables.

## Paired temporal uncertainty and conclusion

The predeclared primary procedure resamples **paired contiguous seven-calendar-day blocks**, 2,000 replicates, NumPy seed **42**, with percentile 95% intervals. Seven days preserves a weekly local dependence span appropriate to the 24/7 calendar as a practical fixed choice, not an empirically optimal dependence length. All overlapping full blocks inside uninterrupted eligible runs are equally likely; concatenate sampled blocks and trim to N=700. No block crosses the March/April gap or wraps the sample end to its start. Per-length starts, covered dates and draws are saved.

| Block length | Candidate blocks | Covered dates | Mean QLIKE difference | Paired 95% interval |
| --- | --- | --- | --- | --- |
| 7 days, primary | 688 | 700 | -0.074510328 | [-0.159374163, +0.024565970] |
| 14 days, sensitivity | 674 | 700 | -0.074510328 | [-0.159198623, +0.036738155] |
| 30 days, sensitivity | 642 | 700 | -0.074510328 | [-0.159004297, +0.034416331] |

The primary paired MAE-difference interval is **[-0.085700122, +0.021318985] percentage points**, also spanning zero. All lengths cover the same full sample here; the implementation explicitly reports reduced support if short runs cannot form blocks.

**Conclusion:** EWMA's observed mean losses are lower overall, but the primary QLIKE interval includes zero and the 14/30-day checks do not resolve that uncertainty. The predeclared 0.01 QLIKE point-reduction condition passes; its confidence condition fails. **A reliable improvement is not established, so persistence remains the simpler incumbent.** This does not prove equal future performance or that EWMA is inferior. It is development validation evidence, not a 2025 final-test conclusion.

## Tests, reproducibility and limitations

**67 tests pass**. New tests cover hand-calculated mean initialization/recursion, constant and true-zero RV, reset/reinitialization, preserved calendar gaps, future/current-outcome mutation, train-only decay selection under mutated 2023-2024 targets, invalid decay, issue-time leakage guards, QLIKE equivalence/rankings, matched model eligibility, deterministic paired block draws, gap boundaries, short-run support, calendar-aware training ACF and rejection of 2025 configuration. The complete M1 suite remains passing. No new package is required; rank correlation uses existing NumPy/pandas functionality.

The source is rehashed against M1's 62 verified ZIP records; processed daily/bar hashes and the original report are recorded. CSV/Parquet tables and PNGs live under ignored reports directories. See [reproduction instructions](reproduction.md#m2-training-only-exploration-and-frozen-ewma) for the separate training/freeze and validation commands, source-run naming and replay behavior.

An independent offline repeat (`m2-training-replay`, `m2-validation-replay`) reproduced the training tables, candidate scores/selected decay, paired daily validation losses, exclusions, interval tables and every seeded 7/14/30-day bootstrap draw exactly. Source ZIP count remained 62 with no 2025 archive. The source/dependency configuration was unchanged, and the complete test run is saved locally as `reports/m2-tests.xml`.

Local artifacts (generated and not tracked; rebuild them on a fresh clone):

- [Training report](../reports/m2-training-final/report.md), [selection/freeze](../reports/m2-training-final/selection.json), [distribution plots](../reports/m2-training-final/training_distributions.png), [seasonality](../reports/m2-training-final/training_seasonality.png).
- [Validation report](../reports/m2-validation-final/report.md), [exact JSON metrics and intervals](../reports/m2-validation-final/report.json), [paired daily losses](../reports/m2-validation-final/paired_daily_losses.csv), [exclusion ledger](../reports/m2-validation-final/excluded_dates.csv).
- [Validation forecasts/losses plot](../reports/m2-validation-final/validation_forecasts_and_losses.png) and [QLIKE audit](../reports/m2-validation-final/qlike_contract_audit.json).

Limitations: one venue/quote asset, archive revisions and unknown historical receipt times, informative quality exclusions, a small fixed decay grid, highly uneven internal-selection coverage, extreme valid losses, and possible nonstationarity. Block intervals describe the saved paired-loss sequence under local dependence/stability assumptions; they do not integrate all decay-selection/training/source uncertainty or provide daily prediction intervals. M1's development persistence outcomes were already examined, so this is not a newly untouched or preregistered confirmatory holdout. No features/settings were chosen from validation outcomes in M2. Public redistribution rights remain a separate gate.

Next milestone: **M3, the documented HAR variance-level regression with 1/7/30-calendar-day summaries and monthly causal expanding-window fits**. Keep both baselines frozen and compare on common dates; do not promote complexity without the existing practical/uncertainty rule. Leave 2025 sealed. No commit or push was made.

Primary references checked 2026-11-04: [Patton's original volatility-loss paper](https://public.econ.duke.edu/~ap172/Patton_vol_proxies_JoE_2011.pdf) for proxy-aware loss comparison; [Politis/Romano's primary bootstrap report](https://statistics.stanford.edu/technical-reports/stationary-bootstrap) for dependence-preserving resampling motivation. This project's fixed moving blocks are distinct from their random-length stationary bootstrap, as stated in the methodology. The QLIKE algebra and empirical equivalence checks above are explicit project verification, not borrowed performance claims.
