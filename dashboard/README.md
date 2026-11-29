# Local portfolio dashboard

Read-only Streamlit views over the accepted M4/M5 artifacts, registered January-October 2026 holdout summaries and a separate training-only correlation artifact. No pipeline, model fitting, acquisition or trading code is imported by the application.

The separate optional environment preserves the frozen root `pyproject.toml`, `uv.lock` and M5 code fingerprint. Research NumPy/pandas/PyArrow versions are reused; Streamlit 1.66.1 and Altair 6.3.0 are locked here. The optional extra must be selected explicitly.

From the repository root, install once:

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache/uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.python'
uv sync --project dashboard --extra app --locked --python .python/cpython-3.12.12-windows-x86_64-none/python.exe
```

Launch:

```powershell
.\.python\cpython-3.12.12-windows-x86_64-none\python.exe dashboard/run.py
```

Open **http://127.0.0.1:8501**. The launcher uses the existing permitted CPython with `dashboard/.venv` packages, reads the dashboard's local configuration, binds only to loopback and disables usage telemetry. It does not change the research environment or Windows policy. Use `--port 8502` for a separate local instance. A foreground server stops with Ctrl+C.

On macOS or Linux, or when uv keeps Python in its default location, the same launcher runs with uv (the Numerical Reproduction workflow starts it this way):

```sh
uv sync --project dashboard --extra app --locked --python 3.12.12
uv run --project dashboard --extra app --locked --no-sync python dashboard/run.py
```

The public copy at https://eth-volatility-lab.streamlit.app/ runs the same `app.py` through `deploy/streamlit_app.py`.

**2025 final evaluation** remains the default and always shows the complete frozen 365-date comparison. **2026 historical holdout** is a separate registered 304-date comparison. Explorer filters are descriptive and cannot replace headline metrics; its Q3/extreme-day diagnostics remain explicitly 2025 M5 outputs. Dates use UTC; volatility is percent per day and errors are percentage points. The 2023-2024 development table is separately labeled; 2025 tree results are descriptive, without reselection.

Defaults read `reports/m5-final/` and `reports/m4-validation-reviewed/`. `evidence.json` pins numerical report/table digests plus exact protocol/model hashes. Execution-time metadata is excluded from numerical digests, allowing verified offline replays. It is not updated by the app. A changed/missing artifact produces a visible error and exact external reproduction commands; the app never executes those commands or silently substitutes data. After an external replay, `ETH_VOLATILITY_FINAL_RUN` / `ETH_VOLATILITY_DEVELOPMENT_RUN` can point to a fresh local report run with identical accepted numerical evidence. Only simple run-directory names are accepted.

A clone already contains these derived files (listed in [`reports/DATA_NOTICE.md`](../reports/DATA_NOTICE.md)). To rebuild them independently into fresh run directories, first use the research setup in the root README, then run:

```powershell
& $projectPython scripts/rebuild_dashboard_artifacts.py
```

This creates the two default report directories from the accepted source archive checksums and frozen model settings, without historical ignored report metadata. Add `--offline --cache-root PATH` when using an existing verified archive cache. It is an independent reproduction of the already-opened study, not a new preregistration. It refuses overwrites, upstream checksum changes and numerical evidence mismatches. The app remains a reader; reconstruction is a separate explicit command.

Documentation links open an allowlisted local document reader. No remote images, remote data feeds, uploads, data editing or training buttons are included. Memory caching invalidates on artifact changes and does not persist evidence to disk. Frozen results and protocol snapshots remain untouched.

## Interface and interactive controls

The viewer uses a dark graphite theme (Hallmark "Console"): `tokens.css` holds every colour and type token, `base.css` the shared base rules and `style.css` the Streamlit-specific layer. In charts, neutral ink is observed volatility, blue is the HAR forecast, greys are the comparators and amber marks what was fixed before testing (the practical margin, the frozen rule, a chosen day, the extreme-day threshold). Host Grotesk and Atkinson Hyperlegible Mono (SIL OFL 1.1, licences in `fonts/`) are bundled and inlined as data URIs, so the app still makes no remote request.

All controls read saved, digest-pinned tables and never change a headline number:

- **Bootstrap block length** (2025 and 2026 views): switches the displayed interval between the primary 7-day blocks and the saved 14/30-day sensitivity runs. The frozen decision always uses 7-day blocks.
- **Where the 2025 result holds**: HAR against persistence, EWMA or the tree for the full year and each quarter, as differences of saved common-sample means. Quarters carry no intervals; tree figures are descriptive only.
- **Show frozen EWMA** (explorer): adds the secondary EWMA forecast from the same saved loss ledger; the day table always lists it.
- **Selected window summary** (explorer): mean absolute error, mean signed error and mean QLIKE over the chosen dates, plus how many days HAR was closer than persistence. Descriptive only.

## Registered 2026 historical holdout

Open **http://127.0.0.1:8501/?view=holdout** or select **2026 historical holdout**. The view reports the registered primary success, full/support means and counts, the HAR/EWMA inconclusive interval, worse HAR volatility MAE and both influence sensitivities. It never merges this historical period with the 2025 final-test headline or describes it as prospective.

Required artifacts, committed as derived files (see [`reports/DATA_NOTICE.md`](../reports/DATA_NOTICE.md)), are in `reports/holdout-2026-registered/`:

- `report.json`.
- `sample_metrics.parquet` and `paired_intervals.parquet`.
- `influence_metrics.parquet` and `influence_intervals.parquet`.

`holdout-evidence.json` versions only small numerical digests and the exact registration/configuration/receipt hashes; it contains no observations. The loader validates the tables, sample consistency, signs, units and saved criterion. Execution timestamps are excluded from the numerical report digest so an identical registered replay is accepted. Original M5 `evidence.json` stays unchanged. The 2026 view loads independently of M4/M5 report artifacts; it still needs the versioned registered manifest, receipt and configuration snapshot under `protocols/additional-holdout-2026-20261117T104405965421Z/`. Saved receipt checks are local; the app does not contact GitHub to reauthenticate publication.

If these five local files are missing, use the [registered replay/recovery instructions](../docs/reproduction.md#registered-january-october-2026-historical-holdout) outside the app. With the exact accepted history, registration package, original access marker and verified cache already present:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
& $projectPython scripts/evaluate_2026_holdout.py --mode real --manifest .cache/holdout-registration/registration.json --receipt protocols/additional-holdout-2026-20261117T104405965421Z/receipt.json --run-id dashboard-holdout-replay-1 --offline
if ($LASTEXITCODE -ne 0) { throw 'Registered replay failed; do not substitute results.' }
$env:ETH_VOLATILITY_HOLDOUT_RUN = 'dashboard-holdout-replay-1'
& $projectPython dashboard/run.py
```

Choose a fresh ID if it exists. `--offline` prevents market downloads but the **external runner still verifies the registration on GitHub**; the dashboard itself is fully offline. A source-only clone cannot recreate pinned local provenance from five summaries alone: recover the accepted inputs/bundle as documented, without fabricating access markers or preparing another registration for this opened period. Missing/mismatched artifacts show a clear error, external replay command and prerequisites, with no substitute metrics.

[2026 findings](../docs/2026-holdout-results.md) · [Reproduction](../docs/reproduction.md#2026-dashboard-view-saved-artifacts-and-verification) · [Registration release](https://github.com/lidonmiguel/eth-volatility-lab/releases/tag/additional-holdout-2026-20261117T104405965421Z).

## Training correlations

After the root research setup and an accepted local M1 development run:

```powershell
& $projectPython scripts/build_training_correlations.py --source-run m1-development --run-id har-training-correlations
```

Open **Training correlations**. It independently reads `reports/har-training-correlations/`, so the new view does not require M4/M5 report artifacts. The two matrices use the same complete 2020–2022 target rows and explicitly label next-day RV as the target. Saved report/sample/eligibility checksums and matrix/count/date alignment are validated on load. The app neither constructs HAR features nor writes this artifact; the external generator reuses the original research feature function.

Existing run directories are preserved. For a repeat, choose a fresh `--run-id`, then set `ETH_VOLATILITY_CORRELATION_RUN` to that ID before launch. Missing/corrupt evidence shows the exact external generation command and no substitute matrices. No validation, 2025 or new-period outcomes enter this view. See [source/reproduction instructions](../docs/reproduction.md#first-improvement-training-correlations-and-next-protocol).

For tests and actual verification results, see [M6 results](../docs/m6-results.md), [first improvement](../docs/improvement-1-results.md) and [reproduction](../docs/reproduction.md). The original browser review is completed as confirmed in the improvement request, superseding its earlier pending status. Automated offline checks cover the new view separately. This is a local research viewer. Public hosting remains subject to the recorded dataset/display conditions.
