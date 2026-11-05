# M4: Training-selected histogram boosting and four-model validation

Executed **2026-11-04**, offline on verified real Binance spot **ETH/USDT** data. All project artifacts are in English; synthetic observations are used only in tests. Existing M1-M3 implementation and run artifacts are preserved. **2025 remains unacquired and unevaluated**. No dashboard, final-test execution, commit or push is included.

## Specification and training-only freeze

Use only the documented `HistGradientBoostingRegressor` family and eight predictors. At target UTC date D:

```text
RV[D-1], RV[D-2], RV[D-7]
mean(RV[D-7:D-1]), mean(RV[D-30:D-1])  # inclusive endpoints
daily_log_return[D-1]
log1p(ETH_base_volume[D-1])
log1p(mean(ETH_base_volume[D-7:D-1]))
```

No feature follows from prior validation errors. Reindex actual UTC dates before every shift/window; require complete 30-day RV history and eight finite predictors. Invalid days stay missing, never compressed or zero-filled. The volume transform applies **after** averaging seven calendar days. No imputation or estimator-native missing routing is used; a nonfinite predictor on a declared valid source day fails explicitly.

Fit squared-error boosting on `RV / max(mean(training RV),1e-12)` separately in each expanding training fold. Multiply predictions by that same training scale to recover variance levels, then apply the common finite-forecast floor `max(raw_h,1e-12)`. No log target, exponential retransformation or bias correction is involved. No fitted feature scaler is needed; histogram bins are learned from each training fit only.

The target-D forecast has logical cutoff **D 00:00 UTC**, using only completed days through D-1. Every first-of-month fit uses eligible targets from **2020-01-01** with `target_date + 1 day <= fit_origin`. Coefficients/trees remain fixed within the month; features update daily. This matches HAR's walk-forward schedule and permits only already-observed earlier validation labels in later fits. Actual execution time is stored separately from the historical logical cutoff.

**Selection amendment:** the M4 request supersedes the roadmap's original tree tuning on validation. All hyperparameter selection now uses **2021-01-01 through 2022-12-31**, inside initial training, with earlier 2020 data providing causal fitting history. Each configuration gets 24 monthly expanding fits; all use **523 identical scored targets** (181 in 2021, 342 in 2022). The other 207 calendar targets remain in the loss/exclusion ledgers. March 2021 has zero eligible targets because quality gaps invalidate its histories; its fold score is null, not zero, and the fit is still recorded. Aggregate scores weight individual scored days equally, not monthly means equally.

The budget is exactly **12 configurations**, with no expansion or second model family. Fixed settings: learning rate **0.05**, minimum leaf size **30**, squared-error loss, seed **42**, **early stopping disabled**, maximum bins **255**, all eight features eligible at splits, no categorical/monotonic/interaction constraints, no warm starts and **one computation thread**. Remaining settings are explicit in the hashed selection. Minimum fitting rows are 60; all failures abort comparison instead of selecting favorable dates/candidates.

| ID | Max leaves | Iterations | L2 | Training-subperiod QLIKE | Volatility MAE (pp) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 01 | 3 | 100 | 1 | -5.227483379 | 1.097031448 |
| 02 | 3 | 100 | 0 | -5.229706337 | 1.095969928 |
| 03 | 3 | 200 | 1 | -5.228785977 | 1.089044942 |
| **04** | **3** | **200** | **0** | **-5.229892252** | **1.088408571** |
| 05 | 7 | 100 | 1 | -5.224872170 | 1.113851203 |
| 06 | 7 | 100 | 0 | -5.225427162 | 1.118544652 |
| 07 | 7 | 200 | 1 | -5.207406860 | 1.151719507 |
| 08 | 7 | 200 | 0 | -5.206188783 | 1.159045003 |
| 09 | 15 | 100 | 1 | -5.223325944 | 1.119805689 |
| 10 | 15 | 100 | 0 | -5.222135065 | 1.117046102 |
| 11 | 15 | 200 | 1 | -5.193442106 | 1.168858381 |
| 12 | 15 | 200 | 0 | -5.186555817 | 1.169954947 |

Select minimum day-weighted QLIKE; numerical ties within absolute **1e-10** favor fewer leaves, fewer iterations, then stronger L2. **Frozen selection: candidate-04, 3 leaves / 200 iterations / L2=0**. Its score is very close to candidate-02; this is a bounded selection, not evidence of a continuous optimum or parameter certainty. The practical 0.01 complexity margin applies to model-family replacement, not a post-hoc change to the documented hyperparameter tie rule.

The initial January 2021 fit has **217 labeled rows**, latest target 2020-11-29 because later histories fail completeness; the December 2022 fold has 709, latest target November 30. All fold boundaries, training means, actual scores, seeds, forecasts and row-level fitting data are saved. The [hashed training selection](../reports/m4-training-reviewed/selection.json) is written before the separate validation stage loads its outcomes. Input/code/configuration or selected-artifact changes are rejected. M2 decay remains **0.80**, and HAR remains the frozen level-OLS specification.

## Environment, numerical checks and coverage

M4 adds locked **scikit-learn 1.9.1** and direct **threadpoolctl 3.7.0** for explicit one-thread fits/predictions; SciPy, joblib, narwhals and cloudpickle are transitive dependencies. Existing M1/M2 package versions are retained. Official [estimator](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html) and [installation](https://scikit-learn.org/stable/install.html) documentation were checked 2026-11-04. The library supports missing-value routing, but this project's complete-case contract rejects such inputs. Its early-stopping split is disabled. The first import of newly installed native extensions was slow on this Windows machine; subsequent tests/runs complete normally, with no workaround to model settings.

The source snapshot remains **62 checksum-verified ZIPs**, December 2019-December 2024 plus the preceding anchor; M4 makes no market-data requests. M1's 462 missing bars, eight invalid close timestamps and 16 invalid study days remain unchanged. All prior persistence/EWMA/HAR forecasts and availability flags reproduce **exactly**, and their annual/overall scores reproduce to 1e-12.

There is **no change to the 700-date common validation sample**: 334 targets in 2023 and 366 in 2024. All 31 exclusions remain **2023-03-24 through 2023-04-23 inclusive**, combining the invalid target and subsequent incomplete history windows. All eight tree predictors are available whenever the common origin rule is met. Persistence has 730 operational forecasts and 729 own scorable dates; EWMA/HAR/tree each have 701 operational forecasts and 700 own scorable dates. Persistence's own rule requires **one** preceding valid day, not 30; extra persistence dates do not enter the common comparison. Full [eligibility](../reports/m4-validation-reviewed/eligibility_dates.csv) and [exclusion](../reports/m4-validation-reviewed/common_excluded_dates.csv) ledgers are saved.

All **288 training-selection tree fits** and **24 validation tree fits** succeed. The reviewed training selection takes **29.981 seconds**, with **19.961 seconds** summed estimator fitting; the selected tree's 24 validation fits total **1.632 seconds**, ranging **0.058-0.144 seconds** per fit. Validation training rows grow from **740 to 1,409**. Every fit completes its configured iteration count; no early stopping, fitting failure, nonfinite prediction or forecast clipping occurs. The minimum raw tree forecast is **0.000297545028111**. Floor sensitivity at 1e-14/1e-12/1e-10 leaves metrics unchanged. Actual per-fit and total timings are in the [training fold scores](../reports/m4-training-reviewed/fold_scores.csv) and [validation monthly ledger](../reports/m4-validation-reviewed/tree_monthly_fits.csv); these are machine-specific measurements, not compute guarantees.

## Common-date validation metrics

Primary QLIKE remains **`log(h)+y/h`** on squared decimal-return variance; negative scores are valid. Complementary MAE is **daily-volatility percentage points**, `mean(abs(100*sqrt(h)-100*sqrt(y)))`, without annualization. Normalized QLIKE is a separately named diagnostic on positive targets, with identical paired differences; no M1 score is relabeled.

| Target period | N | Model | Mean QLIKE | Volatility MAE (pp) |
| --- | ---: | --- | ---: | ---: |
| 2023-2024 | 700 | Persistence | -5.967267 | 0.834162 |
| 2023-2024 | 700 | EWMA | -6.041777 | 0.802428 |
| 2023-2024 | 700 | HAR | -6.108887 | 0.996984 |
| 2023-2024 | 700 | Tree | -6.158031 | 0.808655 |
| 2023 | 334 | Persistence | -6.194501 | 0.724960 |
| 2023 | 334 | EWMA | -6.286669 | 0.654273 |
| 2023 | 334 | HAR | -6.358948 | 1.086740 |
| 2023 | 334 | Tree | -6.432118 | 0.758423 |
| 2024 | 366 | Persistence | -5.759900 | 0.933816 |
| 2024 | 366 | EWMA | -5.818296 | 0.937630 |
| 2024 | 366 | HAR | -5.880689 | 0.915075 |
| 2024 | 366 | Tree | -5.907908 | 0.854495 |

The tree has the lowest observed QLIKE in each year; EWMA has the lowest overall MAE, and the tree the lowest 2024 MAE. Tree MAE is worse than persistence/EWMA in 2023. These are development rankings, not final proof. [Full-precision tables](../reports/m4-validation-reviewed/common_metrics.csv), [all yearly paired differences](../reports/m4-validation-reviewed/paired_differences.csv) and a [forecast/cumulative-loss plot](../reports/m4-validation-reviewed/four_model_forecasts.png) are saved.

## Paired differences and temporal uncertainty

All differences are **named candidate minus baseline**; negative favors the candidate. Reuse unchanged M2 calendar-aware moving blocks, 2,000 paired replicates, seed **42**, seven days primary and 14/30 sensitivity. Each block's internal adjacency is independently asserted. There are **688/674/642** admissible blocks at 7/14/30 days, covering all 700 dates without bridging the exclusion gap. Resampling concatenates independently sampled blocks by design. No refitting occurs inside bootstrap replicates.

| Comparison, overall | QLIKE difference | Seven-day 95% CI | MAE difference (pp) | Seven-day 95% CI (pp) |
| --- | ---: | --- | ---: | --- |
| EWMA minus persistence | -0.074510 | [-0.159374, +0.024566] | -0.031734 | [-0.085700, +0.021319] |
| HAR minus persistence | -0.141620 | [-0.315294, -0.030804] | +0.162822 | [+0.088910, +0.232178] |
| Tree minus persistence | -0.190764 | [-0.313714, -0.104975] | -0.025506 | [-0.087583, +0.031878] |
| HAR minus EWMA | -0.067110 | [-0.309154, +0.070452] | +0.194556 | [+0.118907, +0.268216] |
| Tree minus EWMA | -0.116254 | [-0.305476, -0.011638] | +0.006227 | [-0.041560, +0.048627] |
| Tree minus HAR | -0.049144 | [-0.092159, +0.008398] | -0.188329 | [-0.240059, -0.135433] |

| Tree comparison | 14-day QLIKE 95% CI | 30-day QLIKE 95% CI |
| --- | --- | --- |
| Minus persistence | [-0.307204, -0.112108] | [-0.291885, -0.116349] |
| Minus EWMA | [-0.324045, -0.014174] | [-0.299078, -0.014678] |
| Minus HAR | [-0.091561, +0.007703] | [-0.093815, -0.006574] |

Every model/metric/block-length interval is saved in [paired block intervals](../reports/m4-validation-reviewed/paired_block_intervals.csv), with block starts, covered dates and draws. The primary and 14-day tree-versus-HAR intervals include zero; the 30-day interval does not. **Do not select the favorable block length** or reinterpret the sensitivity result as the primary decision. Tree-versus-persistence/EWMA QLIKE intervals are below zero at these lengths, but all intervals remain **exploratory, pointwise and unadjusted for hyperparameter/model selection or multiple comparisons**. No simultaneous confidence or general superiority claim follows.

## Why HAR improves QLIKE while worsening volatility MAE

Observed error distributions on the full common sample:

| Model | Mean signed volatility error (pp) | Median signed error (pp) | Overforecast fraction | Median absolute error (pp) | 99th-percentile absolute error (pp) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Persistence | -0.003908 | -0.036786 | 48.7143% | 0.577188 | 4.320414 |
| EWMA | +0.145299 | +0.277135 | 65.8571% | 0.601314 | 3.869563 |
| HAR | +0.604060 | +0.765430 | 79.8571% | 0.888150 | 3.816306 |
| Tree | +0.308240 | +0.414594 | 73.2857% | 0.636630 | 3.755553 |

HAR's volatility bias is **+0.872746 pp in 2023** and **+0.358865 pp in 2024**. It overforecasts 86.5269% of 2023 common days. Its mean variance error is **+0.000238120018** in squared decimal-return units overall. This is observed bias, not a theoretical guarantee. The full [error distribution table](../reports/m4-validation-reviewed/error_distribution.csv) includes annual results and 5th/95th signed-error and 90th absolute-error quantiles; the [diagnostic plot](../reports/m4-validation-reviewed/metric_disagreement.png) shows empirical signed-error distributions and cumulative loss differences.

QLIKE penalizes underforecasting through `y/h`, which becomes large when realized variance greatly exceeds the forecast; the log term penalizes oversized forecasts differently. OLS targets mean variance, while absolute error in square-root volatility targets a different functional (a conditional median in volatility). Taking the square root of a variance mean is not generally the median volatility. These mathematical distinctions help interpret the tradeoff; they do not prove that this fitted HAR estimates the true conditional mean, or that its intercept causally explains every error. The observed positive bias and its distribution across many ordinary days are consistent with higher MAE despite less severe losses on some abrupt increases.

HAR beats persistence in QLIKE on only **39.2857%** of common days and in absolute volatility error on **35.5714%**. Versus EWMA, these fractions are **37.7143%** and **37.0000%**. Mean improvement therefore does not mean a majority of daily wins.

Each saved date contributes `paired_loss_difference/700` to the aggregate. The largest QLIKE contribution is **2023-08-17**, when observed daily volatility is 10.492933% but persistence/EWMA/HAR forecast 1.280236% / 1.090571% / 2.557992%. HAR-minus-persistence daily QLIKE is **-48.964995**, contributing **-0.069950** to the full mean difference -0.141620. HAR-minus-EWMA is **-74.041721**, contributing **-0.105774** to the full mean -0.067110. The single EWMA-relative contribution exceeds the net gain because other dates offset it. The complete [date-contribution ledger](../reports/m4-validation-reviewed/har_date_contributions.csv) retains every paired loss, influence rank and leave-one-out mean.

Descriptive algebraic sensitivity, with **no date deleted from inputs, headline metrics, bootstrap, selection or future protocol**:

| HAR comparison | Actual full mean QLIKE difference | Hypothetical mean without largest absolute-contribution date | Without five | Without ten |
| --- | ---: | ---: | ---: | ---: |
| Minus persistence | -0.141620 | -0.071773 | -0.024662 | +0.013154 |
| Minus EWMA | -0.067110 | +0.038719 | +0.059286 | +0.074215 |

The largest omitted contribution in each column is identified by its **absolute paired QLIKE difference**, not by selecting a favorable direction. These are influence diagnostics on already-observed validation losses, not replacement benchmarks or refitted models. They show that the apparent QLIKE gain is sensitive to a small number of valid dates. The [sensitivity table](../reports/m4-validation-reviewed/har_influence_sensitivity.csv) also ranks absolute paired MAE contributions, lists every affected date, and reports both metrics. The MAE difference remains positive versus both baselines in all these diagnostics. No valid extreme is labeled a data error, removed, clipped as an observation, or used to retune features/settings. External event causes are not inferred from dates.

## Proposed final candidate and test protocol

Apply the documented sequential simplicity/uncertainty rule in order **persistence -> EWMA -> HAR -> tree**, using QLIKE, margin 0.01 and the primary seven-day interval. EWMA does not replace persistence; HAR nominally replaces persistence; the tree does **not** replace HAR because its primary interval includes zero. **Proposed final candidate: HAR**, despite the tree's better point QLIKE and lower MAE. This follows the fixed rule rather than changing the decision criterion after seeing results. Influential-date sensitivity, HAR's MAE tradeoff and multiple-comparison uncertainty are reservations for review, not evidence of final superiority.

The [proposed final-test protocol](final-test-protocol.md) is ready for review, with a matching hashed JSON artifact. It fixes **2025-01-01 to 2025-12-31**, primary QLIKE, secondary volatility MAE, HAR-versus-persistence as the single primary contrast, all four frozen settings, expanding monthly refits, unchanged data-quality/exclusion gates and gap-aware bootstrap. Other comparisons are exploratory and unadjusted. No tuning or model replacement may use final-test outcomes. The M4 CLI rejects 2025 and has no final-test stage; M5 remains unexecuted.

## Tests and exact reproduction

The full suite passes **105 tests in 4.99 seconds** on the final run; [JUnit output](../reports/m4-tests.xml) is saved locally. New synthetic coverage verifies known eight-feature values, actual missing/absent calendar days, volume validation, linear train-only target scaling/inversion including valid zero targets, disabled random early stopping, fixed grid/ties, fit-label cutoffs and monthly scale boundaries, future RV/return/volume/quality mutation invariance, explicit failures, checksum mutation rejection, budget/configuration drift, the sequential simplicity rule and 2025 rejection. Prior M1-M3 tests remain unchanged.

A complete second training/validation execution, `m4-training-replay` / `m4-validation-replay`, reproduces all **96 Parquet tables exactly: 51 training and 45 validation**, including all twelve configurations' predictions, fold scores/scales, fitting rows, every paired loss and seeded bootstrap draw. Only execution timestamps, measured fitting/prediction durations and the resulting selection-file checksum differ. Selected parameters and every other JSON result/protocol field agree. [Replay verification](../reports/m4-replay-verification.json) records this and confirms unchanged prior source/tests/configurations/results, 62 source ZIPs and no 2025 data files. Compilation, whitespace checks and local documentation links pass. Both final plots were visually inspected for units, readable labels and preserved missing-date gaps.

From the repository root in PowerShell, with accepted M1-M3 artifacts and fresh output IDs:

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

Accepted outputs are [training-reviewed](../reports/m4-training-reviewed/report.md) and [validation-reviewed](../reports/m4-validation-reviewed/report.json). The runners preserve existing directories, checksum-verify cached data and require an unchanged hashed training selection before validation. [Reproduction instructions](reproduction.md) document source/freeze overrides for a fresh reconstruction. Raw data, environments, generated tables/plots and proposed JSON outputs remain ignored; authored English documents/configuration/code and the dependency lock are versionable.

## Limitations and next milestone

Only one venue/USDT quote market and one historical regime sequence are studied. Complete-case exclusions can bias coverage. Archived timestamps/checksums do not demonstrate historical midnight delivery or absence of revisions. Training selection has 523 covered targets, one empty fold and very similar candidate scores; neither the grid nor bootstrap includes all sources of parameter/selection uncertainty. The primary tree-versus-HAR conclusion varies with block length, while the fixed primary rule remains unchanged. HAR's mean gain is influential-date-sensitive and its secondary-metric tradeoff is material. None of this is final-test evidence or a trading recommendation.

There is no technical blocker to reviewing M5. **Next: review and freeze the proposed final-test protocol before separately implementing/executing the locked 2025 replay.** Do not open 2025 or build the dashboard during M4. Public display retains its separate data-use gate.
