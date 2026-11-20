# M6: Local read-only portfolio dashboard

Implemented **2026-11-05**. The dashboard reads accepted M4/M5 reports and forecasts; it does not train models, acquire market data, change results or produce trading signals. **Automated validation passes; the original browser review is completed, as confirmed by the owner in the subsequent improvement request.** The earlier pending status is superseded. This document retains the original M6 automated test counts; [publication checks](publication-check.md) and [the first improvement](improvement-1-results.md) record later verification. No commit or push is included in the first improvement.

## Delivered views

**Final evaluation** leads with the frozen **HAR versus persistence, 2025** comparison on all **365 identical paired dates**. Both QLIKE values and both daily-volatility MAEs are displayed, with MAE explicitly secondary and in percentage points. The primary paired effect, saved seven-day 95% interval and predeclared 0.01 QLIKE margin appear together. A local chart shows the interval, zero and negative-margin reference lines. The interval is a mean-loss comparison, not a daily prediction interval. Filters elsewhere never change this annual result.

| Displayed item | Accepted saved value |
| --- | ---: |
| HAR QLIKE | -5.611225738469585 |
| Persistence QLIKE | -5.485741722609852 |
| HAR minus persistence QLIKE | -0.1254840158597332 |
| Primary 95% interval | [-0.18179949674884874, -0.07644793609685221] |
| Practical margin | 0.01 QLIKE units |
| HAR daily-volatility MAE | 0.9752470761000925 pp |
| Persistence daily-volatility MAE | 1.0569129495352243 pp |
| Paired dates | 365 |

Values are read at full precision from saved tables and rounded to six decimals for display. Negative QLIKE is explained. The secondary interval and overall MAE difference are also read from saved results, labeled exploratory/unadjusted.

**Forecast explorer** provides inclusive start/end dates, a target-day inspector and a chart of observed volatility, HAR and persistence. Temporal axes explicitly use UTC; tooltip dates are literal UTC calendar labels. The inspector shows the saved logical issue timestamp, target date, preceding feature date, observed/predicted percent volatility, signed and absolute errors in percentage points, and individual saved QLIKE. The logical target-day midnight issue is distinguished from the actual retrospective November-2026 run; no historical publication time is fabricated.

The **Q3** preset resets the range to July 1-September 30 and shows the saved 92-day MAEs: HAR **0.735429 pp**, persistence **0.720074 pp**. The **extreme-day** preset uses the eleven dates identified by the pre-access training RV 90th-percentile threshold, with saved MAEs **4.606929 pp** versus **4.352996 pp**. It highlights those observations on the actual calendar without compressing surrounding days and limits the day inspector to that subgroup. Both diagnostics explicitly show where HAR is worse and are descriptive/unadjusted. Invalid ranges and windows containing no extreme targets have clear states.

**Methodology and provenance** explains five-minute log-return RV, displayed daily-volatility units, the 1/7/30 consecutive-calendar-day HAR components and expanding monthly OLS refitting. It shows Binance spot ETH/USDT, UTC timing, 105,120 final candles, 365 complete dates, zero exclusions, source units, protocol ID and hashes. An allowlisted local reader provides working in-app links to repository documentation without requiring public GitHub publication.

The separate **2023-2024 development** expander uses saved M4 results on 700 dates; it is not presented as final evaluation. Optional 2025 four-model results are labeled **descriptive, not reselection**. The lower tree point losses do not replace the preselected HAR comparison. Limitations and data-display conditions remain visible.

## Environment and frozen-result preservation

The root research configuration/lock is part of M5's frozen fingerprint. Rather than invalidating it, M6 uses **`dashboard/pyproject.toml` and `dashboard/uv.lock`**, with an explicit optional `app` extra and local `dashboard/.venv`. NumPy **2.3.5**, pandas **2.3.3** and PyArrow **24.0.0** match the existing research versions. Streamlit **1.66.1** and Altair **6.3.0** provide the UI/local charts; no separate frontend/service/database is introduced. The actual environment is locked, not an unbounded install.

The existing permitted CPython 3.12.12 launches this optional environment; the blocked `.venv` launcher does not require a Windows-policy change. The app binds to **127.0.0.1**, runs headlessly, uses bundled assets/system fonts and disables usage telemetry/file watching. Normal launch can be entirely offline once packages and evidence are present.

All **222 protected research/configuration/protocol/M4/M5 files** retain their pre-M6 hashes. The original M5 protocol verifier still accepts fingerprint **`e9209686d4b4aefaf35a3ac5ba9a71e85b608cef8e719782eea6b9fe2b34abf8`**. No frozen JSON, forecast table, report, research source, root dependency file or configuration was edited. [Preservation check](../reports/m6-verification.json) records the final verification.

The reader additionally checks exact frozen protocol/model SHA-256 values and versioned numerical digests in `dashboard/evidence.json`. Accepted replay timestamps/durations may differ; numerical evidence may not. It verifies the 365 UTC targets, forecast cutoffs/source availability, positive forecasts, RV-to-percent conversion, saved losses/summary means, paired intervals and the saved extreme-day diagnostic. It imports no research pipeline or estimator. All view transformations occur in memory; no evidence writes or replacements occur in the UI.

## Missing or changed artifacts

The original default evidence roots are `reports/m5-final/` and `reports/m4-validation-reviewed/`. Missing files show their exact repository-relative path and a copyable PowerShell reproduction sequence, run **outside** the app. The publication helper `scripts/rebuild_dashboard_artifacts.py` now reconstructs both numerical artifacts from pinned sources and frozen settings with fresh IDs; it requires no new freeze or original ignored run metadata. The corresponding `ETH_VOLATILITY_FINAL_RUN` / `ETH_VOLATILITY_DEVELOPMENT_RUN` setting selects the externally rebuilt run. The digest contract must still match accepted numerical evidence.

Integrity failures stop the display instead of showing stale/fabricated fallback values. Missing versioned protocol files must be restored from the repository. The stricter historical replay still needs original run metadata; the portable helper uses pinned raw sources. Neither can turn the already-opened final year into a fresh holdout. There are no data upload/editing, training, download or execution controls in the app. The later training-correlation view has its own independent local artifact and command, documented in [reproduction](reproduction.md).

## Launch and tests

From the repository root, install the optional environment once:

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache/uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.python'
uv sync --project dashboard --extra app --locked --python .python/cpython-3.12.12-windows-x86_64-none/python.exe
```

Launch locally:

```powershell
.\.python\cpython-3.12.12-windows-x86_64-none\python.exe dashboard/run.py
```

Open **http://127.0.0.1:8501**. The server is running locally at delivery. Use `--port 8502` if another foreground instance is needed; Ctrl+C stops a foreground server. The launcher sets only process-local paths/options, then runs Streamlit against `dashboard/app.py`.

Run all tests with the dashboard and research packages available:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'dashboard/.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'dashboard') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = 'false'
.\.python\cpython-3.12.12-windows-x86_64-none\python.exe -m pytest -q
```

**140 tests pass**, including all previous 125 tests and fifteen new dashboard/evidence contracts. The final run takes **8.54 seconds**; [JUnit output](../reports/m6-tests.xml) is saved locally. New checks cover:

- Displayed metrics, primary interval and margin agree with saved M5 values; error units and January's prior-year feature/issue/target alignment are correct.
- Inclusive ranges, individual-day changes, Q3's 92 dates, eleven extreme dates, invalid/empty selections and unchanged annual headlines.
- All three Streamlit views and local documentation deep links render without exceptions through `AppTest`; charts emit valid local Vega-Lite specifications with UTC axes/literal-date tooltips.
- Missing files render errors/exact reproduction commands and no fake metric cards. Tampered tables/protocols and unsafe run/document paths are rejected. Accepted offline M5 replays load with identical numerical evidence.
- The three-view test blocks external socket connections and external DNS. Loopback remains allowed because Windows asyncio uses a local socket pair.

The launched server's health endpoint and main HTML return **HTTP 200**, as do **60 bundled local static assets**. The served HTML contains no external script/style URL. These are server/runtime and automated UI checks, not a claim that a browser's rendered chart was visually inspected. The app cache is memory-only and invalidates when saved evidence changes.

Official [Streamlit app testing](https://docs.streamlit.io/develop/api-reference/app-testing), [date inputs](https://docs.streamlit.io/develop/api-reference/widgets/st.date_input), [Altair charts](https://docs.streamlit.io/develop/api-reference/charts/st.altair_chart) and [configuration](https://docs.streamlit.io/develop/api-reference/configuration/config.toml) documentation were checked **2026-11-05**.

## Completed original browser review: status correction

The first automated browser attempt was blocked by a browser-URL policy check, which explains the original pending entry. The owner subsequently confirmed that the original dashboard review was completed. This supersedes the current-status blocker; it does not change or backdate the original automated-check record.

No new native-browser review or screenshot is claimed by the first improvement. Its new correlation view is verified separately through offline Streamlit rendering, saved matrices, chart specifications and alignment tests. No screenshot file is linked here because one is not present in the repository; the review completion is recorded from the owner's update rather than invented browser actions.

Original browser acceptance is no longer the next milestone. The owner selected the additional 2026-01-01–2026-10-31 historical holdout; its separate runner is verified as of 2026-11-17 and awaits review/registration, not another design choice. Hosting remains separate and subject to dataset/display rights.

## Subsequent Linux numerical CI captures (2026-11-20)

The later [M4/M5 numerical reproduction](ci/numerical-reproduction.md#latest-execution) launched the real app on Linux and captured [final evaluation, Q3 explorer and training correlations](images/numerical-ci/README.md), with chart and basic interaction checks. These are explicitly labeled **independent reconstruction previews**. All report values agree within the existing numeric tolerance, but exact output hashes still fail and the unchanged ordinary dashboard fixture produces 14 setup errors. The historical M6 test record above is not replaced or backdated; these new screenshots are not proof of exact original-evidence replay. The additional 2026 historical evaluation has separately been registered/completed; its results are not recomputed by this CI.
