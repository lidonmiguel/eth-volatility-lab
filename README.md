# ETH Volatility Lab

**Can next-day ETH volatility be forecast more accurately than simple recent-volatility baselines?**

A pre-registered, chronologically evaluated forecasting study of daily realized variance for Binance spot **ETH/USDT**, built from five-minute candles. A HAR model (1/7/30-day realized-variance components, monthly expanding refits) is compared with persistence, a daily EWMA and one gradient-boosted tree. The model choice and decision rule were frozen on development data, then tested once on 2025 and once more on a separately registered January-October 2026 holdout.

> **Short answer.** On the primary loss (QLIKE), HAR beat persistence in both frozen evaluations. The gain is concentrated in a small number of high-volatility days, does not carry over to volatility MAE in every period, and HAR is not distinguishable from EWMA. These are historical results for one venue and pair, not trading signals.

**Live dashboard:** [eth-volatility-lab.streamlit.app](https://eth-volatility-lab.streamlit.app/), five read-only views of the saved results. It is hosted on Streamlit Community Cloud, which adds its own badges and analytics; the app itself loads nothing from third parties. To run it locally, see [Run the dashboard](#run-the-dashboard).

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
- **HAR over-forecasts on average.** Mean signed volatility error is +0.604060 pp on the 700 development dates and +0.225669 pp in 2025; see the [M4](docs/m4-results.md) and [M5](docs/m5-results.md) diagnostics.

Secondary comparisons and sensitivities are exploratory and unadjusted for multiplicity. Both periods are now opened and cannot be reused as unseen tests. [Compact aggregate summary](docs/results-summary.json) · [Methodology](docs/methodology.md) · [Original M5 protocol](docs/final-test-protocol.md) · [2026 protocol](docs/next-evaluation-protocol.md).

<img width="1267" height="844" alt="image" src="https://github.com/user-attachments/assets/054a5478-63ff-4f40-bcc3-014ad133ff56" />


### What is verified, and how

| Claim | Evidence | Current status | Who can check it |
| --- | --- | --- | --- |
| The M5 protocol and 2026 registration snapshots are unchanged | `python -m audit` compares every registered snapshot byte and the original registration Git object ([details](docs/auditability.md)) | Passes | Anyone with a full clone; no market data needed |
| Tests pass without market data | `pytest` on a source-only checkout, then again on a clone with the committed derived reports | 214 passed / 35 explicit skips at the commit in the [clean-checkout CI record](docs/ci-results.json) | Anyone with a clone |
| M4/M5 predictions and scores reproduce from raw archives | Linux CI rebuild compared cell-by-cell with authenticated original Parquet files ([diagnosis](docs/original-cell-diagnosis.md#completed-corrected-execution-2026-11-23), [full JSON](docs/original-cell-linux-results-20261123.json)) | **Numerical agreement: yes** (49,308 cells within pre-declared tolerances; largest variance-forecast difference 1.7e-17). **Byte identity: no** (0/11 legacy canonical digests match; first differing floating-point operation not isolated) | Anyone can read the committed JSON and the CI run. The reference copies of the original outputs are not public, so the cell-level comparison cannot be rerun from public material |
| Rankings and inference conclusions are unchanged by the reconstruction | Same CI run | All rankings and 72 interval zero-crossing conclusions match; M5 success decision unchanged | As above |
| 2026 registration preceded data access | Private GitHub release time 10:44:53 UTC vs first-access marker 10:45:32 UTC on 2026-11-17 ([record](docs/2026-holdout-results.md#registration-before-access)) | Recorded; GitHub releases are editable service records, not an independent third-party timestamp | Anyone, from the public release and the committed record |
| 2026 results reproduce | Cached replay on the original machine: 35 Parquet tables exact | **Not independently reproduced** on another machine or in CI ([why and what is needed](docs/reproduction-status.md#level-5-the-2026-holdout)) | Local only |

## Data source and terms

Market data come from [Binance Vision](https://data.binance.vision/) public archives. The applicable [Binance Vision dataset terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md) (version dated 2026-08-26, reviewed in [`ci/terms-review.json`](ci/terms-review.json)) apply **CC BY-NC-SA 4.0** to the data and require attribution and share-alike for redistributed derivative works; commercial use needs a separate agreement. This project's use is non-commercial historical research. Aggregate metrics, figures and screenshots in this repository are derived from that data and carry the [data notice](ci/DATA_NOTICE.md). Binance does not endorse this project.

Raw archives, five-minute candles and fitted models are **not** committed. The 20 derived files the public dashboard reads (daily realized variance, forecasts, losses, intervals, correlation matrices and summaries) are committed under `reports/` and listed with their licence in the [published data notice](reports/DATA_NOTICE.md); they are **CC BY-NC-SA 4.0**. Publishing them and hosting the dashboard publicly is the **repository owner's own decision** for a free, non-monetized portfolio, recorded in [`ci/terms-review.json`](ci/terms-review.json). It is not a permission or confirmed interpretation from Binance: how dataset clauses 4.3 and 8.3 apply to a public non-commercial dashboard remains unconfirmed in writing ([requirements](docs/requirements.md)). **No software license has been chosen** for the code. ETH/USDT is not ETH/USD.

## Known limitations and open issues

- **Byte-level reproduction is not achieved.** M4/M5 outputs agree numerically within tolerances fixed before the cell-level comparison, but not byte-for-byte; the exact platform-level rounding source is unidentified.
- **The detailed numerical check cannot be rerun publicly.** The cell-level comparison needs private copies of the original outputs, which are not published; the safeguard in `ci/fetch_originals.py` refuses to transfer them from a public repository. The published aggregate results, the derived files in `reports/` and the [committed comparison summary](docs/original-cell-linux-results-20261123.json) remain open to anyone.
- **The 2026 holdout has no independent reproduction** outside the machine that produced it. Adding it to CI first needs an owner decision on packaging the 2026 original outputs as a private reference.
- Details for both: [reproduction status](docs/reproduction-status.md).
- **Visibility.** The repository was private while the study ran and is now public. Its registration and protocol releases were created during the private period; their present public availability does not by itself establish an independent pre-outcome timestamp ([publication inventory](docs/publication-inventory.md)).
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

A clone includes the 20 committed derived files in `reports/`, so the evidence and dashboard tests run against them. Checks that need raw archives, the local-only 2026 daily-loss ledger, offline replays or Numerical Reproduction CI outputs skip with an explicit reason (nine on a fresh clone); no check substitutes synthetic performance results. Keep pytest’s configured `--basetemp` inside the clone: some audit and frozen-registration checks read Git objects from the repository. Dashboard UI tests skip unless the separate dashboard environment is installed. The [reproduction guide](docs/reproduction.md) covers rebuilding results and opening the dashboard; [reproduction status](docs/reproduction-status.md) distinguishes what is and is not independently verified. The [documentation index](docs/README.md) links to the full [development and verification history](docs/project-history.md).

### Run the dashboard

The read-only dashboard (five views, saved artifacts only, no model fitting or data download) reads the committed derived files in `reports/`. It has its own lockfile, so it does not change the research environment. From the repository root:

```sh
uv sync --project dashboard --extra app --locked --python 3.12.12
uv run --project dashboard --extra app --locked --no-sync python dashboard/run.py
```

Then open http://127.0.0.1:8501. The launcher binds to loopback only and turns off usage statistics; `--port 8502` starts a second instance. The Numerical Reproduction workflow starts the dashboard the same way on Linux. The [dashboard README](dashboard/README.md) covers the Windows setup with a project-local Python, the views and the artifact checks.

The public deployment on Streamlit Community Cloud runs `deploy/streamlit_app.py` from branch `main`, with `deploy/requirements.txt` (exact versions from `dashboard/uv.lock`) and the root `.streamlit/config.toml`. Each push to `main` redeploys it.

## Repository map

```text
src/eth_volatility_lab/   Acquisition, quality checks, targets, persistence/EWMA, HAR, tree, evaluation (M1-M5)
scripts/                  2026 registration/holdout runner, dashboard-artifact rebuild, training correlations, setup and gap probe
protocols/                Frozen M5 protocol and 2026 registration snapshots with hashes (never edited)
configs/                  M1 development and frozen M2-M5 / 2026 configurations, source checksums
audit/                    Read-only snapshot and Git-byte verification (python -m audit)
ci/                       Numerical-reproduction tooling, checksum-pinned aggregate references, terms review
dashboard/                Optional Streamlit viewer with its own lockfile
deploy/                   Streamlit Community Cloud entrypoint and pinned requirements
tests/                    Synthetic temporal, leakage, scoring, registration and dashboard contracts
docs/                     Methodology, protocols, results, reproduction status and history (index: docs/README.md)
.github/workflows/        Manual clean-checkout and numerical-reproduction workflows
reports/                  The 20 derived files the dashboard reads (reports/DATA_NOTICE.md); other outputs stay local
data/                     Local market data; excluded from Git
```
