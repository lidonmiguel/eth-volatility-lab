# ETH Volatility Lab

**Can next-day ETH volatility be forecast more accurately than simple recent-volatility baselines?**

A pre-registered, chronologically evaluated forecasting study of daily realized variance for Binance spot **ETH/USDT**, built from five-minute candles. A HAR model (1/7/30-day realized-variance components, monthly expanding refits) is compared with persistence, a daily EWMA and one gradient-boosted tree. The model choice and decision rule were frozen on development data, then tested once on 2025 and once more on a separately registered January-October 2026 holdout.

> **Short answer.** On the primary loss (QLIKE), HAR beat persistence in both frozen evaluations. The gain is concentrated in a small number of high-volatility days, does not carry over to volatility MAE in every period, and HAR is not distinguishable from EWMA. These are historical results for one venue and pair, not trading signals.

## For reviewers: two-minute summary

| | |
| --- | --- |
| **Data** | Binance Vision public archives, spot ETHUSDT 5m klines, Dec 2019-Oct 2026, every archive ZIP checked against its published SHA-256. Raw data are not in Git ([terms](#data-source-and-terms)). |
| **Target** | Realized variance of the next UTC calendar day: sum of 288 squared five-minute log returns. Displayed volatility is `100 * sqrt(variance)`, unannualized. |
| **Information set** | Forecast for day D uses only bars that closed before D 00:00 UTC; training labels must be fully observed before each refit. ([timing rules](docs/methodology.md#3-forecast-timing-and-predictor-alignment)) |
| **Models** | Persistence (`RV[D-1]`), daily EWMA (decay 0.80), HAR in variance levels (OLS), one `HistGradientBoostingRegressor` with eight backward-looking features. |
| **Primary metric** | QLIKE `log(h) + y/h` on variance (negative values are valid; lower is better). Secondary: volatility MAE in percentage points. |
| **Uncertainty** | Paired moving-block bootstrap of daily loss differences, 7-day blocks, 2,000 replicates, seed 42. 14/30-day blocks as sensitivity. |
| **Decision rule** | Replace the simpler model only if the mean paired QLIKE difference is below -0.01 **and** the 95% interval lies entirely below zero. Fixed before any test data were read. |

```text
target dates   2019-12 | 2020 ---------- 2022 | 2023 -------- 2024 | 2025             | 2026-01 ---- 2026-10
role           warm-up | initial training     | development        | locked final test | registered extra holdout
used for       lags    | EDA; EWMA & tree     | sequential model   | one frozen run    | one frozen run
                       | tuning on 2021-22    | choice -> HAR       | (protocol M5)     | (registered 2026-11-17)
```

### Headline results

Differences are **HAR minus persistence**, so negative favors HAR.

| Evaluation | Dates (full / supported) | QLIKE difference | Primary 95% interval | Volatility MAE, HAR / persistence (pp) | Report |
| --- | ---: | ---: | --- | --- | --- |
| 2025 final evaluation, Jan 1-Dec 31 | 365 / 365 | -0.125484 | [-0.181799, -0.076448] | 0.975247 / 1.056913 | [M5 report](docs/m5-results.md) |
| Additional 2026 historical holdout, Jan 1-Oct 31 | 304 / 304 | -0.135542 | [-0.243094, -0.046098] | 0.811552 / 0.730129 | [2026 report](docs/2026-holdout-results.md) |

What these results do and do not show:

- **Primary claim supported twice.** Both frozen evaluations meet the pre-declared QLIKE rule against persistence.
- **MAE varies by period.** HAR has lower annual MAE in 2025 but higher MAE in 2025 Q3, in the fixed extreme-volatility subgroup and over January-October 2026. QLIKE success does not establish superiority on every metric or day.
- **The gain is concentrated.** In 2026, removing the ten most influential dates (a pre-specified sensitivity) gives an interval that includes zero: [-0.064412, +0.001392] on 294 full / 292 supported dates. All valid dates remain in the headline.
- **HAR vs EWMA is inconclusive** in development (interval [-0.309154, +0.070452]) and in 2026 (QLIKE difference -0.024263, exploratory interval [-0.126851, +0.044853]). This does not establish equivalence.
- **The tree was not promoted.** It had lower point losses in development and descriptively in 2025, but its development interval against HAR included zero, so the frozen rule kept HAR; test results were not used to switch models.
- **HAR over-forecasts.** On the 700 development dates HAR's mean signed volatility error is +0.604060 pp, over-forecasting on 79.8571% of days ([M4](docs/m4-results.md)); in 2025 it is +0.225669 pp on 66.5753% of days ([M5](docs/m5-results.md)). *Untested interpretation:* QLIKE penalizes under-prediction more than over-prediction, so an upward-biased forecast can gain on QLIKE while losing on MAE. This project has not tested whether that explains the metric disagreement.

Secondary comparisons and sensitivities are exploratory and unadjusted for multiplicity. Both periods are now opened and cannot be reused as unseen tests. [Compact aggregate summary](docs/results-summary.json) · [Methodology](docs/methodology.md) · [Original M5 protocol](docs/final-test-protocol.md) · [2026 protocol](docs/next-evaluation-protocol.md).

![Actual Linux dashboard capture, 2025 final evaluation view](docs/images/original-cell-ci-20261123/final-evaluation.png)

### What is verified, and how

| Claim | Evidence | Current status | Who can check it |
| --- | --- | --- | --- |
| The M5 protocol and 2026 registration snapshots are unchanged | `python -m audit` compares every registered snapshot byte and the original registration Git object ([details](docs/auditability.md)) | Passes | Anyone with a full clone; no market data needed |
| Tests pass without market data | `pytest` on a source-only checkout | 214 passed / 35 explicit skips in the [clean-checkout CI record](docs/ci-results.json) | Anyone with a clone |
| M4/M5 predictions and scores reproduce from raw archives | Linux CI rebuild compared cell-by-cell with authenticated original Parquet files ([diagnosis](docs/original-cell-diagnosis.md#completed-corrected-execution-2026-11-23), [full JSON](docs/original-cell-linux-results-20261123.json)) | **Numerical agreement: yes** (49,308 cells within pre-declared tolerances; largest variance-forecast difference 1.7e-17). **Byte identity: no** (0/11 legacy canonical digests match; first differing floating-point operation not isolated) | Committed JSON is readable by anyone; the CI run and reference release are inside the private repository |
| Rankings and inference conclusions are unchanged by the reconstruction | Same CI run | All rankings and 72 interval zero-crossing conclusions match; M5 success decision unchanged | As above |
| 2026 registration preceded data access | Private GitHub release time 10:44:53 UTC vs first-access marker 10:45:32 UTC on 2026-11-17 ([record](docs/2026-holdout-results.md#registration-before-access)) | Recorded; GitHub releases are editable service records, not an independent third-party timestamp | Repository collaborators |
| 2026 results reproduce | Cached replay on the original machine: 35 Parquet tables exact | **Not independently reproduced** on another machine or in CI ([why and what is needed](docs/reproduction-status.md#level-5-the-2026-holdout)) | Local only |

## Data source and terms

Market data come from [Binance Vision](https://data.binance.vision/) public archives. The applicable [Binance Vision dataset terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md) (version dated 2026-08-26, reviewed in [`ci/terms-review.json`](ci/terms-review.json)) apply **CC BY-NC-SA 4.0** to the data and require attribution and share-alike for redistributed derivative works; commercial use needs a separate agreement. This project's use is non-commercial historical research. Aggregate metrics, figures and screenshots in this repository are derived from that data and carry the [data notice](ci/DATA_NOTICE.md). Binance does not endorse this project.

Raw archives, daily series, prediction tables and fitted models are **not** committed. Public hosting of the dashboard has not been assessed as permitted ([requirements, B2 and clauses 4.3/8.3](docs/requirements.md)). **No software license has been chosen** for the code. ETH/USDT is not ETH/USD.

## Known limitations and open issues

- **Byte-level reproduction is not achieved.** M4/M5 outputs agree numerically within tolerances fixed before the cell-level comparison, but not byte-for-byte; the exact platform-level rounding source is unidentified.
- **The 2026 holdout has no independent reproduction** outside the machine that produced it. Adding it to CI first needs an owner decision on packaging the 2026 original outputs as a private reference.
- Details for both: [reproduction status](docs/reproduction-status.md).
- **Visibility.** The repository, its CI runs and its releases are private; links to them only work for authorized collaborators. A later public copy would not establish a pre-outcome timestamp ([publication inventory](docs/publication-inventory.md)).
- **Scope.** One venue, one USDT-quoted pair, daily horizon, four pre-declared models. Common alternatives such as log-HAR or GARCH-family models were not evaluated.
- **Inference.** Intervals are pointwise, unadjusted for multiple comparisons, and cover the saved loss sequence only, not every model-selection or data-revision uncertainty.
- **Idealized timing.** Midnight availability is assumed, not demonstrated; this is a historical backtest, not a production forecast.

## Quickstart

With [uv](https://docs.astral.sh/uv/) installed, the research-only checks need no market data and are the same on Windows, macOS and Linux:

```sh
uv sync --locked --python 3.12.12
uv run --locked python -m audit
uv run --locked python -m pytest -q -ra
```

Source-only checkouts skip empirical checks explicitly when local accepted artifacts are absent; they never substitute synthetic performance results. Keep the configured pytest `--basetemp` inside the clone: some audit and frozen registration tests resolve Git objects from the enclosing repository. Dashboard UI tests skip unless the separate dashboard environment is installed. Rebuilding results from market data and opening the dashboard are described [below](#reproduce-numerical-results-and-open-the-dashboard) and in the [exact reproduction guide](docs/reproduction.md). All documents are indexed in [docs/README.md](docs/README.md).

---

# Detailed record

The sections below are the full milestone and verification record, kept for auditability.

## Real dashboard capture

The normal Linux dashboard now reads **original-cell verified numerical reconstructions**. [Final evaluation](docs/images/original-cell-ci-20261123/final-evaluation.png), [Q3 forecast explorer](docs/images/original-cell-ci-20261123/forecast-explorer.png), [training correlations](docs/images/original-cell-ci-20261123/correlations.png) and [capture provenance/data notice](docs/images/original-cell-ci-20261123/README.md).

![Actual Linux dashboard, forecast explorer for 2025 Q3](docs/images/original-cell-ci-20261123/forecast-explorer.png)

## Verify the evidence without downloading market data

**Verified on 2026-11-23:** [M4/M5 Linux numerical CI](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45084381060) passes: **74/74 archive checksums**, **49,308 finite numeric cells**, zero cell-tolerance violations; **236 tests passed / 13 explicit skips / zero failures or errors**. The [same-source clean control](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45084383389) passes audit and **214 tests / 35 explicit skips**. Both test source `c64ad8042aeefce63b89f193d462d5920c6236f8`. All rankings, 72 interval conclusions and M5's registered success decision are unchanged. **Numerical agreement is established; byte identity is not**, and all 11 legacy canonical digests still differ. The active loader verifies authenticated originals by explicit keys/cells; strict canonical mode remains available. [Full diagnosis and provenance](docs/original-cell-diagnosis.md#completed-corrected-execution-2026-11-23), [every column/discrepancy](docs/original-cell-linux-results-20261123.json), [commands](docs/reproduction.md#authenticated-original-cell-reproduction).

Earlier failed exact-only runs and blocked Windows attempts remain historical records, not current failures. Frozen protocols, original hashes and the 2026 registered release are unchanged. The separately authorized [original-reference release](https://github.com/lidonmiguel/eth-volatility-lab/releases/tag/numerical-reference-20261122) is published **inside this private repository**, with only the checksum-pinned derived ZIP; workflow permissions remain read-only.

With uv and an approved Python runtime, the research-only quickstart is the same on Windows, macOS and Linux:

```sh
uv sync --locked --python 3.12.12
uv run --locked python -m audit
uv run --locked python -m pytest -q -ra
```

For the dashboard, add `uv sync --project dashboard --extra app --locked --python 3.12.12`, then launch with `uv run --project dashboard --extra app --locked python dashboard/run.py`. Research-only tests can skip optional UI tests; the linked two-environment setup shows how to expose both locked environments for the full UI test mode. The documented local Python runtime now executes; earlier execution-policy failures remain in the historical verification record.

Use a full clone with the original registration commit. The standard-library audit checks every registered snapshot byte, compares the original registration Git object and diagnoses the live checksum manifest separately:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
& $projectPython -m audit
```

The registered checksum JSON uses CRLF; the historical pre-fix Git blob used LF. Their JSON values agree, but their byte hashes differ. This auditability commit preserves the original CRLF bytes for that specific live file in future clones. The audit never replaces the frozen hash with a normalized hash. [Exact checks, checkout states and limitations](docs/auditability.md).

For a fresh Windows checkout with `uv`, create the locked research environment and run tests:

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache/uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.python'
uv python install 3.12.12 --no-bin --no-registry
uv sync --locked
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
& $projectPython -m pytest -q
& $projectPython -m audit
```

The active root test harness isolates the frozen registration tests from real caches and uses only synthetic hash fixtures. It leaves the original tests and real access guards unchanged. Source-only checkouts explicitly skip empirical checks when their local accepted artifacts are absent; they never substitute synthetic performance results. No data download or actual registration is performed by the tests or audit.

The original 2026 registration is in the [existing private GitHub release](https://github.com/lidonmiguel/eth-volatility-lab/releases/tag/additional-holdout-2026-20261117T104405965421Z). Authorized reviewers can inspect its server metadata, resolved tag and bundle hashes. A later public copy would establish later availability, not a new pre-outcome timestamp. [File-by-file publication inventory and owner decisions](docs/publication-inventory.md). No public release or licensing decision is made here.

## Reproduce numerical results and open the dashboard

The tracked reports above are readable on GitHub. Paths such as `reports/m5-final/`, `reports/holdout-2026-registered/` and `data/processed/` refer to **local generated outputs**, deliberately absent from Git. Recover accepted data/provenance and regenerate results outside the viewer using the [exact reproduction guide](docs/reproduction.md). The registered 2026 runner additionally requires its verified receipt, pinned history and access provenance; a source-only clone is sufficient for snapshot verification, not complete empirical replay.

For M4/M5 reconstruction after the locked setup:

```powershell
& $projectPython scripts/rebuild_dashboard_artifacts.py
```

It verifies the accepted source checksums and frozen numerical evidence, refuses overwrites and creates local ignored outputs. Add `--offline` only with an accepted cache. It does not issue a new protocol freeze or retune models. [Portable reconstruction details](docs/reproduction.md#portable-reconstruction-from-a-clean-checkout).

Install the separate optional dashboard environment and launch:

```powershell
uv sync --project dashboard --extra app --locked --python $projectPython
& $projectPython dashboard/run.py
```

Open **http://127.0.0.1:8501**. The five read-only views are **2025 final evaluation** (the unchanged default), **2026 historical holdout**, **Forecast explorer** (2025), **Training correlations** (2020-2022 only), and **Methodology & provenance**. The app never fits models, downloads data or produces trading signals. Missing artifacts show external reproduction commands. [Dashboard setup and five-file 2026 artifact contract](dashboard/README.md).

Real Linux dashboard screenshots and interactions are now verified above. Public screenshot/data-display rights and author/privacy choices remain for owner review. [Publication inventory](docs/publication-inventory.md).

## Recommended design

- Market: Binance spot **ETH/USDT**, subject to the access and data-use conditions in the requirements. These are USDT-quoted results, not ETH/USD results.
- Full-study target dates: **2020-01-01 through 2025-12-31**, with December 2019 warm-up and its preceding close. M1 stops at 2024-12-31; M5 separately acquires 2025 after freezing.
- One forecast per UTC day, using only information through the preceding completed day. Model daily realized variance; display `100 * sqrt(variance)` as unannualized daily volatility in percent.
- Compare persistence, daily EWMA, HAR with 1/7/30-calendar-day windows, and one histogram gradient boosting regressor.
- Initial training: 2020-2022; chronological development validation: 2023-2024; locked final evaluation: 2025, opened only after the protocol freeze. Use daily predictions and monthly expanding-window refits.
- Primary metric: QLIKE on variance. Complementary metric: MAE of daily volatility in percentage points. Quantify paired comparison uncertainty with temporal blocks; favor simpler models when improvement is negligible or uncertain.

This is historical research with a local interactive application reading saved predictions. It excludes news analysis, price-direction prediction, trading recommendations, and live trading. The methodology specifies exact timing, availability assumptions, missing-data policies, and scoring.

## Plan documents

- [Roadmap](docs/roadmap.md): ordered milestones, dependencies, meaningful tests, acceptance criteria, and the exact next implementation task.
- [Requirements and feasibility](docs/requirements.md): official sources checked on 2026-11-04, source comparison, recommended stack, resource estimates, and unresolved access conditions.
- [Methodology](docs/methodology.md): UTC returns/target alignment, leakage prevention, model definitions, temporal evaluation, metrics, and uncertainty.
- [Exact reproduction commands](docs/reproduction.md) and [M1 implementation record](docs/m1-results.md).
- [M2 findings](docs/m2-results.md): training exploration, train-only decay selection, QLIKE audit, paired validation and uncertainty.
- [M3 findings](docs/m3-results.md): fixed HAR specification, monthly fit audits, model-specific eligibility, common-date results, uncertainty and largest errors.
- [M4 findings](docs/m4-results.md): training-only 12-configuration search, four-model comparison, bias/error/influence diagnostics and proposed candidate.
- [Accepted final-test protocol](docs/final-test-protocol.md): exact 2025 dates, frozen settings, primary contrast, exclusions, uncertainty and no-retuning rule, with immutable pre-access snapshots.
- [M5 final results](docs/m5-results.md): primary effect/interval, secondary MAE, complete coverage, descriptive stability, offline verification and application scope.
- [M6 dashboard](docs/m6-results.md): original three read-only views, optional environment, artifact integrity and review history.
- [First improvement](docs/improvement-1-results.md): training-only HAR correlations, sample/exclusions, offline tests and commands.
- [Additional holdout protocol](docs/next-evaluation-protocol.md): frozen 304-date design with unchanged M5 primary criterion; pre-access wording is preserved as registration evidence.
- [Registration procedure](docs/next-evaluation-registration.md) and [configuration](configs/next-evaluation.toml): frozen preflight, snapshot/hash, timestamped registration and access-gate steps, executed on 2026-11-17.
- [Separate holdout runner](docs/holdout-runner.md): receipt-gated execution, full/support metrics, influence diagnostics and the historical readiness record.
- [Registered 2026 results](docs/2026-holdout-results.md): actual private registration/receipt, coverage, primary and secondary findings, sensitivities, M5 integrity and cached replay.

## Locked 2025 final evidence

Protocol **`m5-20261105T095723703934Z`** was timestamped and hashed before the first final-year request. All twelve microsecond archives pass checksum/quality checks: **105,120 candles, 365 complete days and zero exclusions**; the preceding millisecond close and development history supply January features.

| Primary comparison, 365 identical dates | Mean QLIKE | Volatility MAE (pp) |
| --- | ---: | ---: |
| Persistence | -5.485742 | 1.056913 |
| Preselected HAR | -5.611226 | 0.975247 |

HAR-minus-persistence QLIKE is **-0.125484**, primary seven-day paired 95% interval **[-0.181799, -0.076448]**. This passes the frozen 0.01 practical-margin/uncertainty rule. MAE difference is **-0.081666 pp**, secondary interval **[-0.153228, -0.022731]**. Secondary/additional comparisons and sensitivities are exploratory and unadjusted. HAR's Q3 MAE and extreme-subgroup MAE are worse, despite the better annual mean. The tree has lower descriptive final point losses but **does not replace HAR after test access**.

All 12 HAR monthly fits succeed without clipping. A verified offline replay reproduces **51 Parquet tables exactly**, with zero requests. The full suite passes **125 tests**. The final year is now unavailable for tuning; redesign needs a new future evaluation period. See [M5 results](docs/m5-results.md) for all units, uncertainty, errors and limitations.

## M1 validation result

For **2023-01-01 through 2024-12-31**, persistence scores on 700 common eligible dates are **QLIKE -5.967267** and **volatility MAE 0.834162 percentage points**. Persistence-only eligibility scores 729 dates, with QLIKE -5.978719 and MAE 0.828553 percentage points. QLIKE is `log(h) + y/h` in squared decimal-return units and may be negative. These are benchmark results, not a comparison with an implemented alternative model.

The 62 verified source ZIPs contain 462 missing grid bars and eight invalid close timestamps across the development input; 16 study days are invalid and remain excluded rather than filled. The common-date rule also excludes the following 30 calendar days. Both yearly validation gates pass. Pilot metrics are labeled pipeline checks, not model-performance evidence. Details, exclusions, units and immutable input hashes are retained in ignored run artifacts.

## M2 development evidence

Exploration uses only 2020-2022: 1,081 valid days, descriptive volatility persistence, heavy tails, weekday/UTC-hour patterns and volume association. These findings do not add features or establish a seasonal forecasting edge. The fixed five-candidate daily EWMA grid selects **decay 0.80** using 523 common targets entirely within **2021-2022**, frozen before comparing 2023-2024.

On the same **700 validation dates (2023-01-01 to 2024-12-31, excluding March 24-April 23, 2023)**, EWMA QLIKE is **-6.041777** versus persistence **-5.967267**; volatility MAE is **0.802428** versus **0.834162 percentage points**. The paired QLIKE difference, EWMA minus persistence, is **-0.074510**, with primary seven-day-block 95% interval **[-0.159374, +0.024566]** (2,000 replicates, seed 42). The interval spans zero; 14/30-day checks agree on uncertainty. MAE is slightly worse for EWMA in 2024. These are development results, not final-test evidence.

The original negative-valued `log(h)+y/h` score remains unchanged. A separately named normalized QLIKE diagnostic verifies identical rankings/paired differences on positive targets; it does not replace M1 metrics. See [M2 results](docs/m2-results.md) for per-year scores, excluded dates and limitations.

## M3 development evidence

HAR uses an intercept and OLS in variance levels with prior **1/7/30 actual UTC calendar-day** RV components. Its fixed specification is frozen using only 2020-2022; 24 expanding monthly fits use only already-completed target days. Training-only predictor scaling improves numerical conditioning without changing the OLS model. There is no log target or retransformation and no additional dependency.

On the identical **700 dates in 2023-2024**, HAR QLIKE is **-6.108887** and volatility MAE is **0.996984 percentage points**. HAR-minus-persistence QLIKE is **-0.141620**, with seven-day-block 95% interval **[-0.315294, -0.030804]**. HAR-minus-EWMA is **-0.067110**, interval **[-0.309154, +0.070452]**. Fourteen-/30-day sensitivity checks preserve these uncertainty conclusions. These are pointwise development intervals, without adjustment for multiple comparisons. HAR's worse overall MAE prevents an all-metric improvement claim.

All 24 fits succeed with full rank, standardized condition numbers 2.33-2.57 and zero floored forecasts. Persistence has **729 own scorable dates**, versus 700 for EWMA/HAR; persistence itself requires one preceding complete day, not 30. The shared comparison excludes **2023-03-24 through 2023-04-23** inclusive. M3 reproduces the prior baseline metrics and exclusions exactly; all bootstrap blocks stay within contiguous UTC date runs, so no sample correction was needed. See [M3 results](docs/m3-results.md) for annual tables, error analysis and limitations.

## M4 development evidence

The fixed eight-feature tree grid is selected using monthly expanding fits on **2021-2022 targets only**, inside initial training, with 523 identical eligible dates. The selected `HistGradientBoostingRegressor` has **3 maximum leaves, 200 iterations and L2=0**, with learning rate 0.05, minimum leaf size 30, seed 42 and early stopping disabled. Each fit learns its target mean scale and histogram bins from past training rows only; no log target or additional feature search is used.

On the unchanged **700 common 2023-2024 dates**, the tree scores **QLIKE -6.158031**, volatility **MAE 0.808655 pp**. Tree-minus-HAR QLIKE is **-0.049144**, primary seven-day-block 95% interval **[-0.092159, +0.008398]**. The tree improves point losses but does not pass the primary uncertainty rule against the simpler HAR. The 30-day sensitivity interval is below zero; it cannot replace the fixed primary design. All six paired comparisons and annual metrics are in [M4 results](docs/m4-results.md), with intervals explicitly exploratory and unadjusted for selection/multiplicity.

HAR's overall signed volatility bias is **+0.604060 pp** and it overforecasts on **79.8571%** of common days. Its QLIKE advantage is concentrated in a few valid shock dates; August 17, 2023 alone contributes -0.105774 to HAR-minus-EWMA's overall mean difference -0.067110. All dates remain in the reported scores and bootstrap; influence diagnostics do not retune or remove observations. The primary QLIKE/secondary MAE disagreement remains a material limitation of the proposed HAR candidate.

## Run M1 (Windows PowerShell)

From the project root, with `uv` installed:

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache\uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.python'
uv python install 3.12.12 --no-bin --no-registry
uv sync --locked
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m eth_volatility_lab --mode pilot --run-id pilot
.\.venv\Scripts\python.exe -m eth_volatility_lab --mode development --run-id development
```

Choose new run IDs when repeating; existing outputs are preserved. Add `--offline` to reuse verified cached inputs without network access. Development expansion requires a passed pilot matching the current code/configuration. The suite contains the original 125 research tests, five reconstruction tests, fifteen optional dashboard tests, seventeen correlation/exclusion contracts and 34 holdout-runner/registration tests. On the original development machine the `.venv` launcher was blocked; use the permitted same-version managed interpreter and locked-package path below. Substitute `& $projectPython` for the earlier milestone entry points when needed.

## Run M2 from accepted M1 artifacts

```powershell
.\.venv\Scripts\python.exe -m eth_volatility_lab.m2 --stage training --source-run m1-development --run-id m2-training-new
.\.venv\Scripts\python.exe -m eth_volatility_lab.m2 --stage validation --source-run m1-development --selection reports/m2-training-new/selection.json --run-id m2-validation-new
```

If your M1 run ID is `development`, use `--source-run development`. M2 is offline, verifies the input snapshot, and requires a hashed training selection before validation. Choose fresh output IDs; existing artifacts are preserved. See [reproduction](docs/reproduction.md) for exact stage contracts and artifact paths.

## Run M3 from accepted M1/M2 artifacts

```powershell
.\.venv\Scripts\python.exe -m eth_volatility_lab.m3 --stage freeze --run-id m3-freeze-new
.\.venv\Scripts\python.exe -m eth_volatility_lab.m3 --stage validation --specification reports/m3-freeze-new/specification.json --run-id m3-validation-new
```

Defaults reuse `m1-development`, `reports/m2-training-final/selection.json` and `reports/m2-validation-final/report.json`. M3 is offline, rehashes the source snapshot and verifies the frozen M2 decay/code before freezing HAR. Use fresh output IDs; the validation stage requires matching code/configuration/input hashes. See [reproduction](docs/reproduction.md) for overrides when rebuilding M1/M2 under different run IDs.

## Run M4 from accepted M1-M3 artifacts

```powershell
uv sync --locked
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m eth_volatility_lab.m4 --stage training --run-id m4-training-new
.\.venv\Scripts\python.exe -m eth_volatility_lab.m4 --stage validation --selection reports/m4-training-new/selection.json --run-id m4-validation-new
```

Reuse the project-local uv environment variables from the setup section. Defaults use the accepted M1 snapshot, M2 decay and M3 reviewed freeze/comparison. Training and validation are separate offline stages with hash checks; fresh run IDs preserve outputs. See [reproduction](docs/reproduction.md) for all input-path overrides and artifact locations. M5 provides a separate protocol-gated final replay.

## Replay the frozen M5 evaluation

With the accepted local snapshots/cache and a fresh output ID, from the project root:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
& $projectPython -m eth_volatility_lab.m5 --stage execute --protocol protocols/m5-20261105T095723703934Z/protocol.json --run-id m5-final-replay-new --offline
& $projectPython -m pytest -q
```

Reuse the **original protocol**; a new freeze after final access is rejected. Exact replay requires the original accepted development metadata and verified input bytes. [Reproduction](docs/reproduction.md) documents the initial freeze/execution order and output contracts. No final-data redesign or model reselection is authorized by a replay.

## Repository layout

```text
docs/                     Design, protocols, results records and reproduction status (index: docs/README.md)
dashboard/                Local read-only Streamlit app, optional configuration/lock and evidence digests
src/eth_volatility_lab/    Acquisition, quality, targets, baselines, HAR, tree, EDA and evaluation
configs/                  Development-only M1 and frozen M2-M5 configurations
protocols/                Frozen M5 protocol and 2026 registration snapshots with hashes (do not edit)
scripts/                  Environment setup, pilot gap audit, 2026 registration/holdout runner, dashboard rebuild
audit/                    Read-only registered-snapshot and Git-byte verification
ci/                       Numerical-reproduction tooling, checksum-pinned references, terms review and data notice
.github/workflows/        Manually dispatched, read-only clean-checkout and numerical-reproduction workflows
notebooks/                Future development-only exploration
tests/                    Synthetic fixtures, temporal contracts and pipeline checks
conftest.py               Active isolated paths for unchanged frozen registration tests
data/                     Local data and derived tables; ignored by Git
reports/                  Generated outputs; ignored by Git
```

The tested environment uses **CPython 3.12.12** and `uv.lock`. Managed Python, `.venv`, caches, raw data and generated reports/plots are ignored by Git. No API secrets are needed, so no `.env.example` is required.

## Next step

The registered **2026-01-01–2026-10-31 historical holdout is complete**. Review its [QLIKE/MAE disagreement and influence sensitivity](docs/2026-holdout-results.md) before choosing a later improvement; this period is now opened and cannot be reused as unseen evaluation. Ablation, cumulative-error diagnostics, position-sizing simulation, dashboard extensions and hosting remain separate tasks. No model/settings change is made from these results. See the [roadmap](docs/roadmap.md).
