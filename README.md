# ETH Volatility Lab

A reproducible study of **next UTC calendar-day ETH volatility** using five-minute price and volume data from one spot exchange.

**Research question:** Can we forecast next-day ETH volatility more accurately than simple recent-volatility baselines?

## Current status

**M1-M5 implemented and exercised, 2026-11-05.** The project has an isolated locked Python environment, checksum-verified Binance acquisition/cache, explicit schemas/UTC units, conservative quality checks, daily RV, persistence, training-only exploration, frozen EWMA, monthly expanding-window HAR, one training-selected histogram boosting model and the completed locked 2025 final evaluation. All empirical outputs use verified real data; synthetic data are confined to tests.

The **2025 final test is now opened and evaluated**. The pre-access simplicity/uncertainty rule selected **HAR versus persistence**; an inconclusive tree-versus-HAR development comparison does not establish equivalence. On all 365 final dates HAR improves primary QLIKE under the frozen rule, and overall secondary volatility MAE also favors HAR. Results are limited to this historical market/year and locked adaptive procedure; they do not establish an optimal model or guaranteed future gains. See [M5 findings](docs/m5-results.md) and the [accepted frozen protocol](docs/final-test-protocol.md).

**M6 local dashboard is implemented**, with passing automated UI/evidence tests. The original browser review is completed, as confirmed in the subsequent improvement request; its earlier pending status is superseded. The first improvement adds a fourth, training-only correlation view. The **2026-01-01 through 2026-10-31 additional historical holdout is registered and evaluated**, with 304 valid/common dates. HAR meets the frozen primary QLIKE criterion against persistence (difference -0.135542, 95% interval [-0.243094, -0.046098]) but has worse secondary volatility MAE. The ten-date influence interval crosses zero; HAR versus frozen EWMA is inconclusive. See [registered results and provenance](docs/2026-holdout-results.md), [M6 checks](docs/m6-results.md) and [improvement findings](docs/improvement-1-results.md). Original M5 files/results remain unchanged, and the dashboard keeps its frozen 2025 headline.

## Local dashboard

From the repository root, after the [one-time optional installation](dashboard/README.md):

```powershell
.\.python\cpython-3.12.12-windows-x86_64-none\python.exe dashboard/run.py
```

Open **http://127.0.0.1:8501**. The five views are **2025 final evaluation**, **2026 historical holdout**, **Forecast explorer**, **Training correlations**, and **Methodology & provenance**. The default 2025 view always shows its frozen 365-date result; the separately labeled 2026 view shows the registered 304-date replication. Explorer date/day controls and saved Q3/extreme-day examples refer to 2025 and are descriptive. The app does not train, acquire market data, edit evidence or produce trading signals. Repository documentation opens locally inside the app. Missing evidence shows the exact external reproduction command.

Open the additional holdout directly at **http://127.0.0.1:8501/?view=holdout**. It reads `reports/holdout-2026-registered/report.json` and four saved summary tables, verified against versioned numerical digests and the saved registration receipt. It loads independently of the M4/M5 report artifacts. For an identical registered replay, set `ETH_VOLATILITY_HOLDOUT_RUN` to its fresh run ID. See [artifact prerequisites and reproduction](docs/reproduction.md#2026-dashboard-view-saved-artifacts-and-verification); the app never runs recovery or evaluation commands itself.

The **2026-01-01 through 2026-10-31 additional historical holdout** met the registered HAR-versus-persistence QLIKE criterion on **304 full / 304 bootstrap-supported dates**, with both paired means **-0.135542** and the seven-day 95% interval **[-0.243094, -0.046098]**. The frozen rule requires both means below -0.01 and the interval below zero. This is historical replication evidence, not prospective forecasting.

- **HAR versus frozen EWMA (0.80): inconclusive**, difference -0.024263, 95% interval [-0.126851, +0.044853]; not evidence of equivalence.
- **Persistence has lower secondary volatility MAE:** 0.730129 versus HAR 0.811552 percentage points.
- **Ten-date influence sensitivity includes zero:** difference -0.013577, interval [-0.064412, +0.001392], with 294 full / 292 supported dates. These valid influential dates remain in the headline; sensitivity intervals are exploratory and unadjusted.

[Full 2026 report](docs/2026-holdout-results.md) · [Reproduction guide](docs/reproduction.md#registered-january-october-2026-historical-holdout) · [Private registration](https://github.com/lidonmiguel/eth-volatility-lab/releases/tag/additional-holdout-2026-20261117T104405965421Z). The original M5 protocol/results and the registered release remain unchanged.

Generate the optional correlation view from the accepted local M1 daily data, using the research interpreter/package setup below:

```powershell
& $projectPython scripts/build_training_correlations.py --source-run m1-development --run-id har-training-correlations
```

Both correlation matrices use the same **740 complete 2020–2022 target rows**, with **356 excluded dates**. Pearson/Spearman input-pair maxima are the 1-day/7-day components (**0.581743 / 0.766115**); the strongest target association is the 1-day component (**0.613884 / 0.679561**). Nested-window association does not establish incremental forecast value. This view reads its own local artifact and can open independently of M4/M5 reports. [Source setup and repeat commands](docs/reproduction.md#first-improvement-training-correlations-and-next-protocol).

The saved eligibility audit verifies **9 invalid-target-only + 341 history-only + 6 both = 356** exclusions. The dashboard explains these categories and annual coverage; the 23 excluded dates in 2022 reflect December-2021 history, not invalid 2022 targets. The sample and correlation values are unchanged.

`dashboard/pyproject.toml` has an optional `app` extra and its own lock/environment, preserving the original M5 root lock and code fingerprint. The 2026 presentation adds **13 passing tests in the real repository**; the full **209-test suite passes in an isolated fixture copy without the opened-period raw cache**. Frozen pre-access registration fixtures otherwise reject that cache by design; no guard is weakened. [Launch/install details](dashboard/README.md) · [Current verification and limitations](docs/2026-holdout-results.md#dashboard-publication-2026-11-17) · [Historical M6 record](docs/m6-results.md).

## Clean checkout: setup, tests and dashboard evidence

Market data, generated reports, caches and environments are intentionally absent from Git. Protocol/model specifications, their original checksums, source-archive checksum configuration and both dependency locks are versioned. `.gitattributes` preserves the exact bytes covered by the M5 fingerprints across checkouts.

From a fresh clone on Windows PowerShell, with `uv` available:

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
```

The source-only checkout runs the synthetic research tests. Tests that compare the dashboard against saved empirical evidence are explicitly skipped until that evidence is rebuilt; no synthetic market results replace it. Installing the optional dashboard environment also enables its missing-artifact UI test.

Regenerate the dashboard's required local M4/M5 artifacts from the exact accepted source archives, using the already-frozen models and settings:

```powershell
& $projectPython scripts/rebuild_dashboard_artifacts.py
uv sync --project dashboard --extra app --locked --python $projectPython
& $projectPython dashboard/run.py
```

The reconstruction downloads/checks **74 archives** listed in `configs/source-checksums.json`, applies the original quality rules and fixed models, and verifies every dashboard numerical digest against the accepted evidence. It creates `reports/m4-validation-reviewed/` and `reports/m5-final/` only when absent. It needs no ignored historical run metadata and does **not** issue a new freeze, retune models or claim a fresh holdout. Changed upstream archive bytes or numerical results cause a failure. All regenerated data/reports remain ignored by Git.

For an existing accepted archive cache, add `--offline`; `--cache-root PATH` can read a shared local cache. Existing report directories are never overwritten: choose fresh `--development-run` / `--final-run` values and set `ETH_VOLATILITY_DEVELOPMENT_RUN` / `ETH_VOLATILITY_FINAL_RUN` to view them. This portable reconstruction is separate from the stricter original M5 archival replay, which still requires its historical metadata. [Full reconstruction contract and commands](docs/reproduction.md#portable-reconstruction-from-a-clean-checkout).

At publication, before the correlation improvement, verification in an independent clean checkout with newly created research/dashboard environments gave **130 passed, 15 skipped** before optional installation; **131 passed, 14 skipped** with the optional environment but no reports; **145 passed** after two accepted offline reconstructions. These historical counts remain in the publication record; the current 196-test suite also covers correlation/exclusion and runner/registration guards. To run the suite after reconstruction and optional installation, prepend the dashboard packages:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'dashboard/.venv/Lib/site-packages') + ';' + $env:PYTHONPATH
& $projectPython -m pytest -q
```

See the [publication verification record](docs/publication-check.md) for exact checks and limitations, including the second reconstruction needed by the historical-repeat test.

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

Choose new run IDs when repeating; existing outputs are preserved. Add `--offline` to reuse verified cached inputs without network access. Development expansion requires a passed pilot matching the current code/configuration. The suite contains the original 125 research tests, five reconstruction tests, fifteen optional dashboard tests, seventeen correlation/exclusion contracts and 34 holdout-runner/registration tests. On this machine the `.venv` launcher is blocked; use the permitted same-version managed interpreter and locked-package path below. Substitute `& $projectPython` for the earlier milestone entry points when needed.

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
docs/                     Research design and implementation plan
dashboard/                Local read-only Streamlit app, optional configuration/lock and evidence digests
src/eth_volatility_lab/    Acquisition, quality, targets, baselines, HAR, tree, EDA and evaluation
configs/                  Development-only M1 and frozen M2-M5 configurations
protocols/                Versionable timestamped M5 protocol/model specifications and hashes
scripts/                  Local environment setup and optional pilot gap audit
notebooks/                Future development-only exploration
tests/                    Synthetic fixtures, temporal contracts and pipeline checks
data/                     Local data and derived tables; ignored by Git
reports/                  Generated outputs; ignored by Git
```

The tested environment uses **CPython 3.12.12** and `uv.lock`. Managed Python, `.venv`, caches, raw data and generated reports/plots are ignored by Git. No API secrets are needed, so no `.env.example` is required.

## Next step

The registered **2026-01-01–2026-10-31 historical holdout is complete**. Review its [QLIKE/MAE disagreement and influence sensitivity](docs/2026-holdout-results.md) before choosing a later improvement; this period is now opened and cannot be reused as unseen evaluation. Ablation, cumulative-error diagnostics, position-sizing simulation, dashboard extensions and hosting remain separate tasks. No model/settings change is made from these results. See the [roadmap](docs/roadmap.md).
