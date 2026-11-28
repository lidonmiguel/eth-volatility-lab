# Requirements and feasibility

Status: **M1-M5 implemented**; the application remains planned. Source-comparison evidence below is retained from planning, checked **2026-11-04**; M5 rechecked Binance unit/terms documentation **2026-11-05**. References are official documentation and primary research. Technical access does not establish complete coverage or unrestricted reuse rights. See [reproduction](reproduction.md) for the environment/commands and [M5 results](m5-results.md) for the completed final evaluation. M5 reuses the locked stack, acquires twelve final-year microsecond archives after freezing, and preserves the development source; no new dependency is introduced.

> **Later status (2026-11-28):** this status line is the original planning record. The read-only dashboard (M6) and the registered 2026 historical holdout have since been completed; see the [README](../README.md) and [reproduction status](reproduction-status.md). The terms analysis below is unchanged.

## 1. Market-data comparison

Compare three exchange-specific spot sources. Aggregated prices or futures would change the research question.

| Source / candidate pair | Historical coverage and five-minute resolution | Access, rate limits, and cost | Assessment |
| --- | --- | --- | --- |
| Binance public archives / `ETHUSDT` | Daily/monthly spot kline archives support `5m` and checksums [B1]. Three checksum probes at the proposed endpoints/warm-up succeeded; bars and intervening months remain unverified. | Public downloads need no API key; dataset access is free under its terms [B2]. B1 gives no numeric archive-download quota: one sequential request/second is our conservative policy, not a guaranteed allowance. | Recommended for non-commercial historical research, subject to conditions below. |
| Coinbase Exchange REST / `ETH-USD` | Five-minute candles use `granularity=300`, maximum 300 candles/request. History may be incomplete; no-tick intervals are omitted. No start date or continuous sample coverage is guaranteed [C1]. | Public market-data API [C3]; C1/C3 specify no paid candle subscription. Public limits: 10 requests/second/IP, burst 15 [C2]. | True USD quotes, but current usage restrictions make it unsuitable for this ML/public-application plan without written permission [C4]. |
| Kraken downloadable OHLCVT / ETH/USD | Five-minute history is described from each pair's first trade through 2026-09-30. The current complete multi-pair/interval bundle is about five 2-GB parts. No-trade intervals are omitted [K1]. Pair-level completeness is unverified. | Public download links; K1 states no price or credential requirement. REST advises one public call/second or less [K3]; OHLC returns only the latest 720 entries and includes an unfinished bar [K2]. | USD alternative with a much larger download. REST OHLC cannot backfill years. Reuse rights remain unestablished; review regional terms [K4]. |

These are historical-candle access conditions, not exchange trading fees or commercial-feed prices. M1 acquired only development data and preserved its terms snapshot. M5 subsequently acquired the final 2025 archives only after protocol freezing; [M5 results](m5-results.md) distinguish actual complete coverage from the planning probes below.

### Recommendation and evidence

Use **Binance spot ETH/USDT** throughout, with target dates **2020-01-01 to 2025-12-31 inclusive**. Six completed years allow development and a separate full-year holdout. These dates are design choices, not evidence of completeness or an optimal sample. Exclude 2026 to freeze a completed-year study; never extend dates in response to scores.

Acquire December 2019 for calendar lags/EWMA initialization and the bar opening **2019-11-30 23:55 UTC** as its preceding close. Monthly archives from December 2019 to December 2025 plus a preceding-day archive cover the requested scope in principle. Validate all actual artifacts in M1; the anchor-day archive has not been probed. Splits are defined in [methodology](methodology.md#4-chronological-splits-and-walk-forward-protocol).

Small HTTPS metadata probes, with no ZIP dataset download:

| Official checksum URL | Observed on 2026-11-04 |
| --- | --- |
| [December 2019](https://data.binance.vision/data/spot/monthly/klines/ETHUSDT/5m/ETHUSDT-5m-2019-12.zip.CHECKSUM) | HTTP 200; checksum names the requested ZIP |
| [January 2020](https://data.binance.vision/data/spot/monthly/klines/ETHUSDT/5m/ETHUSDT-5m-2020-01.zip.CHECKSUM) | HTTP 200; checksum names the requested ZIP |
| [December 2025](https://data.binance.vision/data/spot/monthly/klines/ETHUSDT/5m/ETHUSDT-5m-2025-12.zip.CHECKSUM) | HTTP 200; checksum names the requested ZIP |

The browser could not retrieve these files; direct HTTPS requests from this machine succeeded. These checks establish small-file availability only, not ZIP integrity, completeness, or historical delivery timing.

### ETH/USD and ETH/USDT are different markets

ETH/USD quotes ETH in dollars; ETH/USDT quotes it in Tether's USD-pegged token. Tether describes USDt as intended to track USD [T1]; that does not make them interchangeable. Algebraically, ignoring cross-venue frictions, `log(ETH/USDT) = log(ETH/USD) - log(USDT/USD)`. USDT deviations and venue liquidity can therefore affect measured returns/variance. Do not relabel the series as USD, assume an exact peg, silently convert it, or combine exchanges. Label the market and quote unit in reports/application. No conversion feed is needed within this scope.

### Data-use conditions

Binance Vision terms dated 2026-08-26 specify **CC BY-NC-SA 4.0**, permitted non-commercial uses, attribution and the same license for redistributed derivative works; commercial use requires a separate agreement [B2]. Plan a non-monetized educational study, exclude raw archives from Git, and carry attribution/license notices with permitted derived outputs. Confirm that the exact portfolio presentation and public hosted display fit the terms before release. A private repository does not resolve reuse obligations.

In particular, clauses 4.3 and 8.3 restrict hosting datasets/derived feeds and brand use in consumer-facing software. Do not infer permission for a public application from the educational-use clause alone. Resolve the display/hosting interpretation or obtain permission before M6 publication. No software license has been selected for this repository; any future code license would not substitute for the separate dataset terms. (Corrected 2026-11-28: earlier wording referred to an MIT label that the tracked README never carried.)

Coinbase terms dated 2026-08-07 restrict third-party display/derived works and prohibit ML training, validation, or benchmarking without express written consent [C4]. It is not an automatic fallback. Kraken's download page establishes availability, not a reuse license; verify applicable EEA terms and derived-display rights before selecting it [K4].

### Downloader and API fallback

Prefer archives. For a missing archive or suspected defect, permit an explicitly logged **same-exchange** REST recovery, never substitution from another venue. Binance's market-data-only endpoint requires no authentication [B3]. Klines allow 1,000 bars/request, have weight 2, and default to UTC [B4]. Inspect current `exchangeInfo.rateLimits` and usage headers; respect `Retry-After` and back off on 429 [B5]. Access denial stops acquisition, rather than prompting a bypass. Preserve hashes/reasons when reconciling API and archive values; unresolved conflicts invalidate bars.

Plan connection/read timeouts; at most five attempts for transient network/5xx failures, exponential backoff, atomic temporary-file replacement, and resume from verified manifest entries. A longer Retry-After takes precedence. Report 404 as an availability problem instead of retrying indefinitely. Repeated runs reuse verified files. Historical archives do not establish a production freshness guarantee.

## 2. Minimal Python stack

M1 selects CPython 3.12.12, restricts the project to the tested 3.12 minor series, and resolves dependencies in `uv.lock`. The isolated `.venv`, managed `.python` interpreter and `.cache` are project-local and ignored. NumPy is bounded below 2.4 for the tested pandas 2.x combination. M4 adds only the planned tree stack and thread control; application packages are not installed.

| Dependency | Milestone | Purpose and official documentation |
| --- | --- | --- |
| Python standard library | M1 | `argparse`, `pathlib`, `hashlib`, `zipfile`, `json`, `tomllib`, `logging`, and UTC datetime handling cover CLI/configuration, checksums, manifests, and files. |
| Requests | M1 | Synchronous sessions and explicit timeouts suffice for sequential downloads. [Sessions/timeouts](https://requests.readthedocs.io/en/stable/user/advanced/). |
| NumPy | M1 | Log returns, variance/scoring, and later seeded block resampling. [Random generator reference](https://numpy.org/doc/stable/reference/random/). |
| pandas | M1 | Timezone-aware tables, UTC grids, calendar-aligned windows, grouping and quality summaries. [Time-series guide](https://pandas.pydata.org/docs/user_guide/timeseries.html). |
| PyArrow | M1 | Typed compressed Parquet and column-selective reads for bars/daily targets/predictions. [Parquet guide](https://arrow.apache.org/docs/python/parquet/parquet.html). |
| pytest, development only | M1 | Synthetic fixtures, temporary files, parametrization, and mocked HTTP failures; ordinary tests require no network. [Mocking guide](https://docs.pytest.org/en/stable/how-to/monkeypatch.html). |
| Matplotlib | M1 | Required pilot/validation forecast-versus-observed plot; also supports later development/report figures. [Quick start](https://matplotlib.org/stable/users/explain/quick_start.html). |
| NumPy least squares | M3, already installed | The small HAR OLS/intercept fit reuses `linalg.lstsq`, with train-only predictor scaling and explicit rank/condition diagnostics. [Least squares](https://numpy.org/doc/2.3/reference/generated/numpy.linalg.lstsq.html), [condition number](https://numpy.org/doc/2.3/reference/generated/numpy.linalg.cond.html). This replaces the planned scikit-learn OLS wrapper without changing the statistical model. |
| scikit-learn | M4, locked 1.9.1 | One `HistGradientBoostingRegressor`; no separate boosting library. [Histogram boosting](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html). SciPy/joblib/narwhals/cloudpickle are locked transitive requirements. |
| threadpoolctl | M4, locked 3.7.0 | Explicit direct dependency controlling existing numeric/OpenMP pools at one thread during fitting/prediction; also required by scikit-learn. This avoids machine-dependent thread oversubscription. [Parallelism guidance](https://scikit-learn.org/stable/computing/parallelism.html). |
| Streamlit, optional application extra | M6 | Small local UI with tables/charts and cached saved-artifact reads. [Dataframes](https://docs.streamlit.io/develop/api-reference/data/st.dataframe), [caching](https://docs.streamlit.io/develop/concepts/architecture/caching). |

Use `uv sync --locked`; uv is a development tool, not a runtime library. No database, cloud platform, exchange SDK, CCXT, GPU dependency, experiment server, or separate frontend is justified. Notebooks may illustrate analysis but are not a required execution dependency; reusable logic belongs in the package. No secrets or `.env.example` are required for public archives.

## 3. Planned local architecture and contracts

One package, small milestone configuration files, ordinary functions and command-line stages. M1 has `config.py`, `schemas.py`, `acquisition.py`, `quality.py` (including target construction), `baselines.py`, `evaluation.py` and `pipeline.py`. M2 adds `exploration.py`, `comparison.py` and `m2.py`; M3 adds calendar HAR features/fits in `har.py` and an offline freeze/evaluation runner in `m3.py`. M4 adds calendar tree features/fits in `tree.py` and training-selection/four-model comparison in `m4.py`. M5 adds the original-protocol-gated final runner `m5.py`, reusing the same quality/models/losses and a separate exact-2025 archive type. Actual processed paths include the run ID as documented in [reproduction](reproduction.md); the contracts below describe logical products. The later application will only read saved artifacts.

| Planned artifact | Minimum contract |
| --- | --- |
| `data/raw/` and acquisition manifest | Original ZIP/checksum; URL, exchange/pair/interval, requested coverage, retrieval UTC, bytes, published/computed SHA-256, timestamp unit, parser version, terms version/link, success/failure. |
| `data/processed/bars.parquet` | Unique exchange/pair/bar-open UTC, interval, OHLC, ETH base volume, USDT quote volume, trade count, source hash and validation flags; preserve original timestamp integer/unit in provenance. |
| `data/processed/daily.parquet` | UTC date, RV in squared decimal-return units, volatility percent, daily log return, volume totals, expected/observed bars, valid-return count, validity/reasons and source version. Invalid dates remain with null targets. |
| `data/processed/features.parquet` | Feature/target dates, logical cutoff, maximum source timestamp, feature values and eligibility reasons; retain calendar gaps. |
| `reports/<run_id>/predictions.parquet` | Unique run/model/target-date key; target interval start/end UTC, logical cutoff, actual run/publication time, maximum source-bar end, training cutoff, fit ID, raw/adjusted variance forecast, volatility percent, eligibility/failure, dataset/config identifiers. Historical actual run time must not be presented as an observed historical publication time. Join outcomes separately after prediction. |
| Evaluation run directory | Paired losses, block/overall scores, intervals, exclusion/repair ledger, configuration, environment/lock, seed, code commit plus dirty-diff hash where applicable, dataset hashes and figures. |

Keep generated data/reports ignored by Git. Version small configuration/manifests or sanitized copies during implementation; do not commit archives. Explicit schema versions, deterministic row ordering, hashes and a local run directory are sufficient; no artifact server is needed.

## 4. Resource estimates, not measurements

Assume complete five-minute bars, one market and decimal MB; no tick downloads. These are planning estimates, not observed sizes or benchmarks.

| Item | Estimate and basis |
| --- | --- |
| Main sample | 2,192 days x 288 = **631,296 bars**, including leap years 2020/2024. |
| Warm-up/anchor | December 2019 adds 8,928 bars; one anchor gives **640,225 retained bars**. At most 2,223 complete daily RV observations including warm-up. Downloads can include unused anchor-day rows. |
| Requests/time | 73 monthly ZIPs + one anchor-day ZIP, each with checksum: about **148 GETs**, before retries/metadata. About 3 minutes minimum at our throttle; budget **5-15 minutes** for overhead/retries. |
| Storage | At 150-220 CSV bytes/row: **96-141 MB** uncompressed; budget **20-70 MB** compressed archives and **25-70 MB** Parquet. Measure actual compression in the pilot. |
| Modeling data | At most 2,192 scored target dates and roughly 10 predictors: comfortably below **5 MB** including ordinary metadata. Saved daily forecasts are also small. |
| Local machine | Budget **2 GB free disk** excluding Python environment; ordinary 2-4-core laptop, **8 GB RAM**. Target peak process memory below **2 GB** using monthly parsing and typed columns. No GPU. |
| Compute | ETL should be a minutes-scale task. Twelve tree candidates x 24 monthly validation refits = **288 fits**, plus 12 final refits for the frozen tree. Budget **under one hour** for the full experiment provisionally; benchmark M1/M4 instead of promising runtime. |

## 5. Outstanding conditions and decision log

- **Coverage/access resolved through M5:** 62 development/warm-up/anchor ZIPs and twelve final-year ZIPs are checksum-verified. Development has the documented gaps; 2025 has 365 complete/common days and zero exclusions. Planning probes alone did not establish this; actual quality ledgers do.
- **Timestamp migration implemented:** Binance spot archives switch milliseconds to microseconds on 2025-01-01 [B1]. M5 explicitly parses microseconds and audits each monthly endpoint, with a tested millisecond preceding-close boundary. No magnitude guessing is used.
- **Point-in-time limits:** archived bars may be revised; historical receipt times are unavailable. Freeze hashes and disclose an idealized availability backtest, without claims of proven midnight deployment.
- **Public display:** record that the chosen non-commercial portfolio/display use and derived-output notices fit B2 before publication. Monetization/incompatible use requires permission or a redesigned source; no fallback is presumed license-compatible.
- **Environment resolved in M1:** CPython 3.12.12 is installed project-locally without registry/global PATH changes; `.venv` uses the locked dependencies. Use the explicit interpreter commands in [reproduction](reproduction.md).
- **Failure policy:** if terms, access or quality gates fail, document the failure and amend the design before examining final performance. Do not silently shift markets/dates to obtain better scores. None of these prevents documenting the plan now.

## 6. Official source register

All checked **2026-11-04**; capture relevant versions again at acquisition.

- **B1:** [Binance public-data README](https://github.com/binance/binance-public-data): format, intervals, publication, timestamp units, checksums and revisions.
- **B2:** [Binance Vision dataset terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md), dated 2026-08-26.
- **B3:** [Binance market-data-only URLs](https://developers.binance.com/en/docs/products/spot/faqs/market_data_only).
- **B4:** [Binance spot market endpoints](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market).
- **B5:** [Binance REST limits/security](https://developers.binance.com/en/docs/products/spot/rest-api).
- **C1:** [Coinbase Exchange candles](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles).
- **C2:** [Coinbase REST rate limits](https://docs.cdp.coinbase.com/exchange/rest-api/rate-limits).
- **C3:** [Coinbase Exchange introduction](https://docs.cdp.coinbase.com/exchange/introduction/welcome).
- **C4:** [Coinbase market-data terms](https://www.coinbase.com/legal/market_data), dated 2026-08-07.
- **K1:** [Kraken historical OHLCVT](https://support.kraken.com/ca/articles/360047124832-downloadable-historical-ohlcvt-open-high-low-close-volume-trades-data), updated 2026-11-02; the refreshed page supersedes the earlier June-2026 coverage entry.
- **K2:** [Kraken OHLC endpoint](https://docs.kraken.com/api-reference/market-data/get-ohlc-data).
- **K3:** [Kraken API rate limits](https://support.kraken.com/gb/articles/206548367-what-are-the-api-rate-limits-), updated 2026-10-01.
- **K4:** [Kraken regional terms index](https://www.kraken.com/legal); this review did not establish a redistribution grant.
- **T1:** [Tether USDt description](https://support.wallet.tether.io/hc/en-us/articles/26232242940316-Tether-USDt-USD).
