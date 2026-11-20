# Third-review verification and presentation follow-up

Initial local attempt checked **2026-11-20**. The owner subsequently authorized commit/push and a manual GitHub Actions verification in the existing private repository. The Windows attempt below remains historical; actual remote runs are recorded separately after completion. No public release, visibility change, new market acquisition or model/evaluation change is authorized.

## Exact-commit reproduction attempt

A fresh clone was obtained from the existing private origin and checked out detached at **`d8a2556f9ef0d9916428490d0f75310e82172113`**. Its Git worktree is clean. No empirical artifacts, prior environments, accepted history or caches were copied into it. Local location: `.cache/review3-d8a2556/`.

| Environment item | Observed value |
| --- | --- |
| OS | Windows NT 10.0.26300.0, 64-bit |
| uv | 0.11.24 (`5e04460c0`, x86_64-pc-windows-msvc) |
| Python requested by the documented setup | CPython 3.12.12 |
| New interpreter download | Succeeded, 20.8 MiB |
| Interpreter execution | Blocked by Windows Application Control, error 4551 |
| Locked dependency installation | Stopped before package/environment installation |
| Root `uv.lock` SHA-256 | `f95e3418eb7308979f3ff89a5130e68a68ac1e12f89a874084e1537f93bff742` |
| Dashboard `uv.lock` SHA-256 | `4672c7ff60d3b13cf858325c1b136314d2f3b8e11d482adf2aef273d5d4a3e4c` |

Commands actually attempted, with the project root as the initial working directory:

```powershell
git clone https://github.com/lidonmiguel/eth-volatility-lab.git .cache/review3-d8a2556
git -C .cache/review3-d8a2556 checkout --detach d8a2556f9ef0d9916428490d0f75310e82172113
Set-Location .cache/review3-d8a2556
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache/uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.python'
uv python install 3.12.12 --no-bin --no-registry
uv sync --locked
```

The download succeeds, but `uv sync --locked` cannot query the downloaded interpreter because Windows blocks its execution. A second attempt with `uv sync --locked --python <existing-project-CPython-3.12.12-path>` also fails with error 4551; even `--version` on that previously used interpreter is now blocked. The same block occurs under the normal execution context and the host user. No security setting is changed and no alternate host is used to bypass the policy. An approved Python 3.12 installation/path is required from the owner/system administrator.

| Requested execution | New result on 2026-11-20 | Passed / skipped / failed / errors |
| --- | --- | --- |
| `python -m audit` in the fresh clone | **Not executed: interpreter blocked** | Not applicable |
| Full `python -m pytest -q -ra` without empirical artifacts | **Not executed: dependency installation blocked** | Unavailable (`null`), not zero |
| Independent PowerShell SHA-256 check of the registered snapshots | **53 of 53 match** | Byte comparison only; not a Python audit/test pass |

Local machine-readable attempt record: `reports/review3-d8a2556/environment.json`. It contains `null` test counts and the exact blocker. There is no newly generated JUnit because pytest did not execute. Once an approved interpreter is available, install both locks and execute the audit/full tests, retaining the JUnit skip reasons and package inventory before claiming a fresh pass.

### Reconciliation with earlier clean-clone claims

The earlier **217 passed with local artifacts** and **190 passed / 27 skipped without empirical artifacts** remain historical results, not this review's execution. Their runs reused already installed locked research/dashboard packages, exposed the optional dashboard site-packages and warmed optional UI imports. This attempt deliberately starts with freshly installed dependencies and is stopped before tests by a different execution-policy state. It establishes an environment/reproducibility blocker, not a measured change in test pass counts. No numerical discrepancy can honestly be resolved until the new run executes.

The short root-only setup can also omit optional dashboard packages; its import-dependent skips need not equal a run exposing both environments. The [cross-platform setup](reproduction.md#concise-cross-platform-setup) distinguishes those modes. The CI proposal installs both locks and exposes the dashboard packages explicitly. Do not silently compare different dependency modes or replace absent empirical tests with synthetic performance results.

For comparison only, the saved **earlier** `reports/audit-push-clean-tests.xml` records the 27 skips as follows. These are historical skip reasons, not results of the blocked new attempt:

| Count | Saved skip reason |
| ---: | --- |
| 1 | Accepted local empirical outputs are absent in a source-only checkout. |
| 10 | Accepted registered 2026 local outputs required. |
| 1 | Accepted saved training quality and correlation artifacts are required. |
| 1 | Saved real training evidence is optional; run the documented correlation command. |
| 14 | Original saved M4/M5 artifacts are required for evidence tests. |

All 27 relate to absent empirical artifacts in that two-environment run. The new attempt has no skip reasons because collection never started. This prevents misreporting unavailable counts as either zero skips or another 190/27 pass.

## Completed empirical-summary follow-up

`docs/results-summary.json` is extended to schema version 2 while retaining legacy fields. It now includes:

- HAR-minus-persistence paired volatility-MAE means and 95% intervals for 2025 and 2026, in percentage points, explicitly secondary/exploratory.
- HAR-minus-frozen-EWMA QLIKE and MAE means, intervals and sample counts for both periods. The 2025 comparison remains additional/exploratory; the prespecified 2026 comparison is secondary and exploratory for inference.
- Both 2026 influence scenarios: excluding five and ten dates, full/support counts, and paired QLIKE/MAE statistics for HAR against persistence and EWMA. All retain exploratory-sensitivity labels.
- Nine source-artifact paths and byte SHA-256 values, row selectors, source collection names and field mappings. Missing intervals would have `available: false`, a null interval and a reason; none of the requested saved values is missing.

No model, forecast, loss or bootstrap was rerun. JSON reports were read directly; a temporary JavaScript Parquet reader extracted existing tables while Python was blocked. The ignored tooling uses `hyparquet` 1.33.1, its registry SHA-512 integrity check, native Node ZSTD and a cross-realm buffer-type compatibility guard; it does not alter project dependencies or source artifacts. **Sixteen paired metric payloads** and their inference labels were checked against selected saved rows, and all **nine source hashes** matched. The M5 interval table agrees with the corresponding saved JSON interval records. Local extraction check: `reports/review3-d8a2556/summary-verification.json`. This is artifact extraction/consistency verification, not pytest execution.

Examples: paired MAE is **-0.081665873 pp** in 2025, interval **[-0.153227592, -0.022730907]**, versus **+0.081423407 pp** in 2026, interval **[+0.014355552, +0.161988214]**. The 2026 five-date scenario has **299 full / 298 supported** dates; ten-date deletion has **294 / 292**. Primary QLIKE findings and their interpretation remain unchanged.

## Screenshot status

A real screenshot was requested, but no dashboard server is running on its documented local port and both Python runtimes needed to start it are blocked. **No screenshot has been produced or substituted.** A rendered mockup, saved research plot or browser error would not meet this requirement. The screenshot remains a genuine gap pending an approved runtime. The computer-use skill was initialized; no browser page, personal tab or review conversation is captured for publication.

After the runtime is available, launch the existing application using its locked dashboard environment, capture the actual evaluation view, verify the displayed values, exclude browser/user details from the image and document the view/date/run provenance. Public display/data-use approval remains separate from adding a local review image.

## History identity and CI proposal

The [publication inventory](publication-inventory.md#git-history-identity-audit-2026-11-20) now records an actual author/committer metadata inspection: eight reachable commits, one distinct author name/address and one distinct committer name/address, with matching author/committer identities in all eight. Contact details are deliberately not repeated. Publishing original history would disclose those fields; editing working files does not remove them.

The initial minimal CI proposal was inactive. The subsequent owner-authorized [manual workflow](ci/README.md) installs the two locks, fetches full history, runs the audit and full source-only tests with skip reasons, and has no publication/deployment step. Action refs are pinned by SHA. Historical and candidate checkout SHAs are verified separately; their actual run records are appended after execution, not inferred from Windows results.
