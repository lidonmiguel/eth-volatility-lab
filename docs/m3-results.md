# M3: Calendar-day HAR and audited baseline comparison

Executed **2026-11-04**, using verified real Binance spot **ETH/USDT** five-minute candles. This is **2023-2024 development validation**, not a final-test result. No 2025 candles were downloaded, processed or evaluated. No tree or application is implemented. Existing M1/M2 data, code and run directories are preserved; no commit or push is made.

## Fixed specification and timing

For target UTC date D, define the components and forecast:

```text
x1[D]  = RV[D-1]
x7[D]  = (1/7)  * sum(RV[D-j], j=1..7)
x30[D] = (1/30) * sum(RV[D-j], j=1..30)
raw_h[D] = beta0 + beta1*x1[D] + beta7*x7[D] + beta30*x30[D]
h[D] = max(raw_h[D], 1e-12)
display_volatility[D] = 100 * sqrt(h[D])
```

The response is daily realized variance in **squared decimal-return levels**; displayed volatility is unannualized percent per day. The intercept/OLS level specification was already documented. There is **no log target, exponentiation, retransformation or bias correction**, and no HAR hyperparameter search. [Methodology](methodology.md) defines the five-minute returns and complete-day RV target.

Each component requires every actual consecutive UTC calendar date in its window. Invalid daily rows remain null; physically absent dates are reindexed as invalid before rolling. No forward fill, zero fill or compression of time is allowed. An invalid day makes the next 30 HAR origins unavailable, although a valid target can still be used later for fitting if its own feature window is complete.

The logical forecast origin is **D 00:00 UTC**, after D-1 completes; predictors contain no observations from D. The nominal publication delay and historical availability limitations remain those in the methodology. Actual execution timestamps are stored separately. At monthly origin F, training includes eligible target dates beginning **2020-01-01** only when `target_date + 1 day <= F`. Thus the latest possible fitting label is F-1, with features through F-2. All earlier observed validation labels may enter subsequent expanding fits. Coefficients remain fixed within each month; features update daily.

OLS uses the existing NumPy `linalg.lstsq(rcond=None)` with an intercept. Predictor centering and population-standard-deviation scaling use only each fit's training rows, improving conditioning while preserving the statistical OLS model. Both training transforms and equivalent raw coefficients are saved. See official [least-squares](https://numpy.org/doc/2.3/reference/generated/numpy.linalg.lstsq.html) and [condition-number](https://numpy.org/doc/2.3/reference/generated/numpy.linalg.cond.html) references, checked 2026-11-04. No dependency was added.

The training-only freeze fixes at least 60 complete labeled rows, full rank four, finite values and standardized design condition at most 1e8. A constant component, failed/ill-conditioned fit or nonfinite prediction is an explicit failure, not a substituted baseline or a new exclusion. A failed fit stops the scored comparison with diagnostics. Negative finite forecasts would be floored and counted; missing targets stay missing. The frozen M2 EWMA decay is **0.80**, without retuning.

## Inputs, freeze and numerical audit

Accepted run artifacts, all ignored by Git:

- [Training-only freeze](../reports/m3-freeze-reviewed/specification.json), with adjacent SHA-256 and initial fitting rows.
- [Validation report](../reports/m3-validation-reviewed/report.json) and [monthly fit ledger](../reports/m3-validation-reviewed/monthly_fits.csv).
- [Row-level fitting audit](../reports/m3-validation-reviewed/fit_training_rows.csv), [target-aligned features](../reports/m3-validation-reviewed/har_features.csv) and separate pre-scoring forecast files.

M3 rehashes the same **62 archives** and processed input snapshot as M1/M2; the source stops on **2024-12-31**. Its immutable M1 daily SHA-256 is `7bb047983d457be95caef0727121e46d535edde966d827d3abeff55ece6e01ba`. M2 selection checksum is `dbdbb043b3a7d0155b20d42ecc677ac484f381fc1b4251bb0dc9f32243da289f`. The freeze verifies unchanged M2 baseline/scoring/bootstrap code and records input, code and configuration hashes before reading validation targets. A later replay uses new output directories; it never overwrites earlier runs.

The initial 2020-2022 fit has **740 complete labeled rows**, first target 2020-01-01 and last 2022-12-31. These are fewer than all valid RV dates because fitting also requires complete prior 30-day histories. Initial equivalent raw coefficients are:

| Intercept | RV 1-day | RV 7-day mean | RV 30-day mean |
| ---: | ---: | ---: | ---: |
| 0.000713316657 | 0.563783543100 | 0.040504753926 | 0.043576004418 |

All **24 monthly fits succeed**, with rank four. Training rows expand from **740 to 1,409**. Standardized design condition numbers range **2.3291-2.5673**, compared with **663.8174-852.0613** before predictor scaling. The April 2023 fit's latest eligible training target is **2023-03-23**, label end March 24, because the later rows lack complete histories; it does not invent a March 31 label. The December 2024 fit ends with target **2024-11-30**, completed December 1.

The smallest issued raw HAR forecast is **0.000570417745476**. There are **zero nonfinite predictions, fitting failures, negative forecasts or floored forecasts**. Floors 1e-14/1e-12/1e-10 produce identical validation scores without reselection. Conditioning and coefficients are visible in the [fit diagnostic plot](../reports/m3-validation-reviewed/har_fit_diagnostics.png).

## Eligibility audit and calendar gaps

There are 731 validation calendar dates. Operational availability is determined at issuance; own scoring also requires a valid later target. The comparison additionally requires the shared 30-day history rule.

| Model | Operational forecasts | Own scorable targets | Common scorable targets | Own requirement |
| --- | ---: | ---: | ---: | --- |
| Persistence | 730 | 729 | 700 | One preceding complete day |
| Frozen EWMA | 701 | 700 | 700 | Available state, initialized/reset using 30 consecutive complete days |
| HAR | 701 | 700 | 700 | Complete preceding 30 days and successful monthly fit |

Persistence **does not inherently require 30 days**. The comparison excludes 29 otherwise persistence-scorable dates solely to align models. It can issue a forecast for March 24 before discovering that day's invalid target, but cannot issue March 25 after the invalid preceding day. EWMA/HAR also issue March 24 but cannot score it; their history/state then recovers only for April 24.

All **31 common exclusions are 2023-03-24 through 2023-04-23 inclusive**: the invalid March 24 target and the next 30 target dates with incomplete prior history. The full [exclusion ledger](../reports/m3-validation-reviewed/common_excluded_dates.csv) and [per-model/date ledger](../reports/m3-validation-reviewed/eligibility_dates.csv) distinguish reasons. The M1 source has 462 missing grid bars, eight invalid close timestamps and 16 invalid study days; no missing return was repaired with zero. See [M1 quality results](m1-results.md).

The audit reproduces both prior baseline scores and the **exact M2 excluded-date list** on the same source. The original block builder already excludes calendar gaps. M3 independently asserts that **every adjacent pair inside every resampling block is exactly one UTC day apart**. No eligibility or bootstrap correction was required; all three models and paired intervals were nevertheless recomputed together. This clarification prevents interpreting the common sample as persistence's operational coverage. Complete-case exclusion can still bias inference around outages and extreme events.

## Common-sample validation metrics

Lower is better. Primary QLIKE remains `log(h) + y/h` in squared decimal-return variance units. It omits the target-only terms `-log(y)-1`, so negative scores are allowed. On positive targets, normalized `y/h - log(y/h) - 1` gives identical paired differences and rankings and is saved as a separately named diagnostic. **MAE is in percentage points of daily volatility**, `abs(100*sqrt(y) - 100*sqrt(h))`. No annualization or percentage interpretation of QLIKE reductions is used.

| Target period | N | Model | Mean QLIKE | Volatility MAE (pp) |
| --- | ---: | --- | ---: | ---: |
| 2023-2024 | 700 | Persistence | -5.967267 | 0.834162 |
| 2023-2024 | 700 | EWMA, decay 0.80 | -6.041777 | 0.802428 |
| 2023-2024 | 700 | HAR | -6.108887 | 0.996984 |
| 2023 | 334 | Persistence | -6.194501 | 0.724960 |
| 2023 | 334 | EWMA, decay 0.80 | -6.286669 | 0.654273 |
| 2023 | 334 | HAR | -6.358948 | 1.086740 |
| 2024 | 366 | Persistence | -5.759900 | 0.933816 |
| 2024 | 366 | EWMA, decay 0.80 | -5.818296 | 0.937630 |
| 2024 | 366 | HAR | -5.880689 | 0.915075 |

Each overall mean weights individual common days equally, not each year equally. [Machine-readable metrics](../reports/m3-validation-reviewed/common_metrics.csv) retain full precision. [Forecasts and paired losses](../reports/m3-validation-reviewed/har_forecasts_and_losses.png) preserve missing-date gaps.

| Period | Comparison | Mean paired QLIKE difference | Mean paired MAE difference (pp) |
| --- | --- | ---: | ---: |
| 2023-2024 | HAR minus persistence | -0.141620 | +0.162822 |
| 2023-2024 | HAR minus EWMA | -0.067110 | +0.194556 |
| 2023 | HAR minus persistence | -0.164448 | +0.361780 |
| 2023 | HAR minus EWMA | -0.072279 | +0.432467 |
| 2024 | HAR minus persistence | -0.120789 | -0.018740 |
| 2024 | HAR minus EWMA | -0.062393 | -0.022554 |

## Paired temporal uncertainty

Reuse the unchanged M2 moving-block procedure: paired daily losses on identical targets, overlapping **complete consecutive calendar-day** blocks, uniform block resampling with replacement, concatenation/truncation to N=700, 2,000 replicates, NumPy generator seed **42**, percentile 95% intervals. Seven days is the documented primary weekly dependence horizon; 14 and 30 days are fixed sensitivity checks, not choices selected from these intervals. Resampling concatenates independent sampled blocks by design; it never constructs a source block across an excluded calendar date. No refitting occurs inside the bootstrap, so intervals concern this realized loss sequence rather than full model-estimation/selection uncertainty.

| Comparison | Block days | Candidate blocks | QLIKE difference 95% CI | MAE difference 95% CI (pp) |
| --- | ---: | ---: | --- | --- |
| HAR minus persistence | 7 | 688 | [-0.315294, -0.030804] | [+0.088910, +0.232178] |
| HAR minus persistence | 14 | 674 | [-0.308042, -0.035658] | [+0.068921, +0.250792] |
| HAR minus persistence | 30 | 642 | [-0.274652, -0.039800] | [+0.053730, +0.292591] |
| HAR minus EWMA | 7 | 688 | [-0.309154, +0.070452] | [+0.118907, +0.268216] |
| HAR minus EWMA | 14 | 674 | [-0.323714, +0.072103] | [+0.103379, +0.289919] |
| HAR minus EWMA | 30 | 642 | [-0.289061, +0.068264] | [+0.080865, +0.328525] |

All three block sizes cover all 700 common dates; no short run is omitted. Full block-start, covered-date and seeded-draw tables are saved for each comparison. Results are **pointwise and unadjusted for multiple comparisons**, including the earlier M2 comparison and future M4 candidates. They are not simultaneous confidence guarantees or proof of general superiority.

HAR has lower observed QLIKE than both baselines in both years. Its interval versus persistence is below zero at each documented block length and its mean reduction exceeds the predeclared 0.01 practical margin. Under that nominal QLIKE rule it becomes the **provisional QLIKE-only development incumbent**. The HAR-versus-EWMA interval includes zero at all lengths, so a reliable improvement over EWMA is **not established**. HAR's overall and 2023 volatility MAE are worse; its 2024 MAE is slightly better. The primary MAE intervals show an overall deterioration versus both baselines. These facts rule out an all-metric improvement claim. Retain all methods and the baseline comparisons for locked final evaluation, without redesigning HAR from these validation errors.

## Largest errors and temporal behavior

The ten largest HAR QLIKE and ten largest volatility-MAE errors are saved separately; the [error plot](../reports/m3-validation-reviewed/har_largest_errors.png) compares the five largest QLIKE days with all models. Selected actual observations are:

| Target UTC date | Observed daily volatility (%) | Persistence (%) | EWMA (%) | HAR (%) | HAR QLIKE | HAR absolute error (pp) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2023-08-17 | 10.492933 | 1.280236 | 1.090571 | 2.557992 | 9.494674 | 7.934941 |
| 2024-08-05 | 15.354896 | 4.922234 | 3.539471 | 4.386178 | 6.001799 | 10.968718 |
| 2024-12-09 | 7.224144 | 1.806084 | 3.134738 | 2.922808 | -0.956221 | 4.301336 |
| 2024-05-20 | 6.528239 | 1.821173 | 2.248299 | 2.712717 | -1.423045 | 3.815522 |
| 2024-01-03 | 7.121565 | 2.911547 | 2.476172 | 3.227678 | -1.998593 | 3.893886 |

All three methods miss abrupt increases. HAR's largest volatility-MAE error is August 5, 2024. After spikes it can overshoot: on **2024-08-06**, HAR forecasts 11.760790% against 5.888268% observed (5.872522 pp error); on **2023-08-18**, it forecasts 8.350000% against 3.076917% (5.273083 pp). These are observed forecast patterns, not claims about external event causes.

HAR's mean signed volatility error is **+0.872746 pp in 2023** and **+0.358865 pp in 2024**, consistent with elevated forecasts during many calmer periods. The positive intercept and OLS conditional-mean variance objective need not optimize absolute error in square-root volatility, which helps explain the QLIKE/MAE tradeoff; this is an interpretation, not a causal test. No error date is dropped, winsorized or used to retune the specification. Large errors and year-to-year differences limit the stability claim.

## Tests and reproduction

The full suite has **86 passing tests** (1.90 seconds on this run); [JUnit output](../reports/m3-tests.xml) is saved locally. New synthetic tests cover known 1/7/30-day values; leap days; missing and physically absent calendar days; next-day alignment; monthly labeled-window boundaries; known OLS coefficients and raw/standardized equivalence; negative prediction flooring and nonfinite failure; constant/rank-deficient designs; explicit failed fits; future-observation mutation leaving earlier forecasts/fits unchanged; frozen M2 checksum rejection; rejection of 2025/configuration drift; and gap-safe bootstrap blocks. Existing millisecond/microsecond, quality, EWMA, QLIKE and acquisition tests remain intact. Synthetic observations are confined to tests.

A second offline execution, `m3-freeze-replay` / `m3-validation-replay`, reproduces **all 29 Parquet tables exactly**, including the initial training ledger, monthly fits, forecasts, paired losses, coverage, intervals and bootstrap draws. Only actual execution/freeze timestamps and the resulting specification-file checksum differ. The JSON reports agree on every other field. [Replay verification](../reports/m3-replay-verification.json) records the checks. Compilation and whitespace checks pass; local documentation links resolve. Source archive count remains 62 with no 2025 data files.

From the project root in PowerShell, with the existing locked environment and accepted M1/M2 artifacts:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m eth_volatility_lab.m3 --stage freeze --run-id m3-freeze-new
.\.venv\Scripts\python.exe -m eth_volatility_lab.m3 --stage validation --specification reports/m3-freeze-new/specification.json --run-id m3-validation-new
```

Use fresh run IDs. Both stages are offline and checksum-verify the accepted source. The freeze reads daily targets only through **2022-12-31**; validation stops at **2024-12-31**. [Reproduction instructions](reproduction.md) document environment rebuilding and explicit source/selection/report overrides. Raw data, processed tables, environments, caches and generated reports/plots remain ignored; authored results and reproduction instructions are versionable project documentation.

## Limitations and next milestone

This is one USDT-quoted venue, complete-case historical data and an idealized midnight information cutoff; archive receipt times/revisions are not a live delivery guarantee. Excluded periods can differ from retained days, and variance measured at five minutes is an imperfect proxy. OLS in levels is sensitive to extremes. The block bootstrap approximates temporal dependence, has edge weighting and does not include refitting or selection uncertainty. Validation is reused across increasing model comparisons; its pointwise intervals and provisional winner cannot establish final superiority. The worse overall volatility MAE is a material tradeoff, not a hidden metric.

There is no blocker to M4's local research work. Public application display remains conditional on the data-use review documented in requirements. **Next milestone: M4, one histogram gradient boosting regressor using the existing fixed features, 12-candidate budget and expanding monthly schedule**, preserving the three methods and exactly paired dates. Freeze the final protocol before opening 2025. No tree, dashboard, final-test evaluation, commit or push is part of M3.
