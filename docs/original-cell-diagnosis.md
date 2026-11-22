# Original-artifact diagnosis (2026-11-22)

**Direct original-versus-Linux verification completed on 2026-11-23.** The owner authorized publishing only the prepared reference ZIP inside the still-private repository, resolving the draft-access block without increasing workflow permissions. All numerical cell comparisons pass. After diagnosis the active verification path separates numerical agreement from exact canonical/byte identity. No original file, saved hash, model/protocol setting or registered release was modified. See the current results below; earlier blocked attempts remain recorded as history.

## Located originals and provenance

The original directories are `reports/m4-validation-reviewed/` and `reports/m5-final/`. Each contains `persistence_predictions.parquet`, `ewma_predictions.parquet`, `har_predictions.parquet` and `tree_predictions.parquet`. All eight files match the historical local M6 byte-preservation inventory `.cache/m6-protected.json`. All nine tables named in `dashboard/evidence.json`, plus both original report projections, also match their preexisting tracked canonical digests in the current Windows environment. This includes both primary M5 prediction tables and the all-model final loss ledger.

The additional M4 prediction files/ledger and final EWMA/tree prediction files have the preexisting **local preservation-hash** basis; no earlier independently timestamped direct digest is claimed for them. The [metadata-only inventory](../ci/original-reference.json) lists all 16 table paths, raw/canonical SHA-256 values, Arrow schemas, pandas dtypes, explicit keys and row counts, plus both report paths/hashes. It binds to the unchanged saved evidence manifest. This new inventory does not backdate a registration.

The live Windows `dashboard/evidence.json` uses different newline bytes from its committed Git blob, while their parsed objects are identical. Both byte hashes are pinned explicitly: local `b7b7f564b30271e175c062c32f9e5b59b4a9091267a2e912cdf2344bb2f1bf3f`, committed `73b7e6976a90427a154dbe00606e4b4d6aaf7dcedc17121882593421777d677a`. The reference tool accepts only these two exact hashes and cross-checks the existing canonical values; it does not normalize or replace any frozen artifact hash. This is a newly diagnosed reference-manifest transport issue, **not** an explanation of the earlier 370 floating score differences. Synthetic tests cover both explicit encodings and reject changed semantic content.

A copy-only reference ZIP was prepared locally: **932,397 bytes**, SHA-256 **`71584323291fdc534312cf4763079a73a81e54073f23e37c86fe100b28e1e293`**. It contains the 16 derived tables, two reports, original canonical JSON bytes and attribution notice; no raw candles, credentials or models. It remains ignored under `.cache/`. The first upload attempt was rejected before execution. After explicit approval, an unchanged copy was deposited in [a separate private draft release](https://github.com/lidonmiguel/eth-volatility-lab/releases/tag/untagged-13e91a241e07683b82b3), asset **779893452**, on **2026-11-22 at 17:39:43 UTC**. GitHub reports the identical SHA-256. This new deposit is not a backdated registration. The existing registered release is untouched.

## Actual local comparison

The documented Python 3.12.12 runtime now executes in the workspace after directing uv to the project-local cache. No security-policy change/bypass or dependency update was made. NumPy 2.3.5, pandas 2.3.3, PyArrow 24.0.0 and scikit-learn 1.9.1 match the locks. A separate fresh Windows reconstruction used the original 74 cached archives with `--offline`: **74 cache hits, zero network requests**, original canonical acceptance passed. New outputs are under `reports/diagnostic-windows-all-development-20261122/` and `reports/diagnostic-windows-all-final-20261122/`; original directories were not overwritten.

The [cell-level local report](original-cell-windows-results-20261122.json) aligns explicit keys before comparing values, after exact Arrow/pandas schema, uniqueness, calendar/model-key, eligibility, status/timing and missing-value checks. It covers:

- **16 tables, 125 numeric columns and 49,308 finite numeric cells:** zero changed cells; maximum absolute and relative differences are **zero in every column**. No nonzero discrepancy has a largest date; those lists are empty rather than presenting an arbitrary tied date as influential.
- **Eight prediction files, 4,384 target/model rows:** 25,944 finite prediction/feature cells and 360 matching NaNs, **no infinities**, no schema/key/eligibility/missing-pattern change.
- **Eight of 16 files are byte-identical.** The eight prediction files have changed retrospective `executed_at` values; these execution fields are the preexisting declared value-comparison exceptions. All nonexecution prediction values match exactly. Byte identity is therefore not claimed for the complete reconstruction.
- Original JSON serialization re-encodes identically on Windows for all 16 tables. Score recalculation on the stored inputs is checked separately. All model rankings, 72 paired-interval zero-crossing conclusions and the frozen M5 success decision are unchanged in this Windows comparison.

The first full local suite gave **242 passed, 1 skipped**, total 243. Adding a per-date clipping/floor boundary check gives **243 passed, 1 skipped**, total 244; the skip requires a completed `reports/numerical-ci/result.json` for a preview test. The 16 new synthetic checks cover key alignment, duplicate/missing keys, dtypes/column order/timezone, eligibility, NaN/infinity patterns, variance-scale tolerance, zero-reference relative errors, exact large integer/decay handling, original-byte/evidence-manifest provenance failure, and floor classifications. `python -m audit` passes on all 53 registered snapshot files; the 222 protected originals remain intact.

After adding two download-scope/checksum guards, the final local suite on code `47d1868f769b757a31be3ce928590876dfeca868` gives **245 passed, 1 skipped** (246 collected), and all **18** new synthetic guards pass. The [fresh same-SHA source-only run 45051542608](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45051542608) passes audit with **214 passed, 32 explicit empirical-prerequisite skips, zero failures/errors**. These passing local/clean checks do not resolve the draft-asset HTTP 403 or establish Linux cell agreement. Subsequent documentation-only commits are not relabeled as the tested source.

An additional in-memory diagnostic restores **only** each prediction table's original `executed_at` column and re-encodes it with the original Zstandard Parquet writer settings. All **eight resulting byte SHA-256 hashes equal the original files exactly** ([record](original-byte-metadata-check-20261122.json)). This establishes the sole byte difference in the Windows prediction replay as execution-time metadata. The diagnostic does not overwrite any original/reconstructed file, replace a stored hash or assert Linux equality.

## Linux gap and proposed policy

Previous Linux reconstructions repeat their 11 canonical output digests while differing from original references. Their 370 report-score differences are all below `1e-12`. The exact Windows reproduction above strengthens the platform/wheel-roundoff hypothesis, but **does not prove the first differing Linux operation or any Linux prediction cell bound**. Earlier Linux jobs deliberately did not retain/upload prediction tables. The originals are therefore absent from that comparison environment, not missing from the owner's workspace. Every missing runner path is listed in the new numerical summary's `original_cell_comparison.missing_files` and in the inventory above.

The reusable comparator now reports maxima/relative maxima/date keys for every numeric column and traces fixed-input metric recomputation and canonical serialization. The optional capture wrapper saves the otherwise transient four M4 predictions and common loss ledger while calling the frozen forecast functions unchanged. The CI helper records a hard unresolved original-reference gate when the reference directory is absent; it does not manufacture agreement from aggregate values. The active `dashboard/artifacts.py` acceptance remains unchanged until the Linux originals can be compared and the cause established. [The proposed tolerance policy](numerical-comparison.md) is documented by units/computation scale, not tuned from current Linux discrepancies.

## Exact local commands

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.cache/uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.python'
$env:PYTHONPATH = (Join-Path (Get-Location) 'dashboard') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
uv run --locked --no-sync python ci/rebuild_capture.py --offline --development-run diagnostic-windows-all-development-20261122 --final-run diagnostic-windows-all-final-20261122
uv run --locked --no-sync python ci/compare_originals.py --original-root .cache/original-reference --development-run diagnostic-windows-all-development-20261122 --final-run diagnostic-windows-all-final-20261122 --output reports/original-cell-comparison-windows-20261122.json
uv run --locked --no-sync python -m pytest -q tests/numerical_ci/test_cells.py
uv run --locked --no-sync python -m audit
```

The reconstruction commands require fresh run IDs; existing outputs are preserved. The `.cache/original-reference` directory is a locally extracted, checksum-verified copy of the prepared ZIP, not a repository-provided download. Bundle creation refuses to overwrite its outputs; the initial command was `uv run --locked --no-sync python ci/build_original_bundle.py --output .cache/original-reference-20261122.zip --manifest ci/original-reference.json`. Do not regenerate the tracked manifest from reconstructed outputs.

## Approval history

On **2026-11-23** the owner explicitly selected publication of only the existing reference ZIP inside the private repository, while retaining the workflow permissions. Before publication the remote release had exactly one asset; the downloaded ZIP, all 35 members and every pinned member hash were rechecked. The reference release was published at **2026-11-22 23:27:16 UTC / 2026-11-23 00:27:16 Europe/Madrid**. Repository visibility stayed private and `contents: read` was retained. The new [reference release](https://github.com/lidonmiguel/eth-volatility-lab/releases/tag/numerical-reference-20261122) has the same single asset, byte size and SHA-256. The original registered release's asset digest remains `08b219ef95ac8690b7e8d2d279613003b3d9071b7ab2b33c7e2d320287280984` and its original publication/update timestamps are unchanged.

The automatic approval reviewer rejected uploading the 16 derived Parquet tables and two reports to a private draft release because the previous upload authorization covered only summaries, sanitized logs and screenshots. The flagged risk was sensitive-data egress despite the private destination. Work continued locally and the initial CI runs explicitly reported the missing references. The owner subsequently answered **"Autorizar la copia privada para CI"** to the exact payload/destination question. Only then was the private draft asset uploaded. No indirect transfer, public destination, history rewrite or substituted reference was used to evade the rejection. Downloading now requires the authorized repository to remain private, the exact ZIP/member hashes and a safe fixed archive inventory. Temporary runner copies are removed; the original bundle is excluded from Git and job uploads.

The first approved dispatch was rejected with HTTP 422 because `runner.temp` is unavailable in job-level `env`; the path is now set at step runtime through `GITHUB_ENV`. [Attempt 45050981791](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45050981791) then stopped before market access with HTTP 403 fetching the draft asset under `contents: read`. GitHub restricts draft-release visibility to push-capable callers ([official documentation](https://docs.github.com/en/rest/releases/releases#list-releases)). A proposed `contents: write` job permission was rejected by automatic approval review because the owner's ZIP-transfer approval did not explicitly cover persistent token-write permission. That change was not committed or pushed; the workflow remains read-only. The owner is choosing between publishing only the new reference release inside the still-private repository (allowing read-only access) and explicitly authorizing the manual job's write permission. The registered release is untouched. Browser capture now skips absent reports and always closes its socket on error.

That access decision is now resolved by the publication above; no write-token change was used.

## CI execution before approval

[Numerical run 45047091962](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45047091962), source **`f2eeedd400d9d5235020c1bf3c3a7bc8ded61670`**, completed with **217 passed, 12 skipped, 14 original-evidence fixture errors, zero assertion failures**. Audit/source checks, capture of the additional development outputs, three preview views, upload allowlist and cleanup all ran; no original table was uploaded. The [saved summary](original-cell-linux-status-20261122.json) reports `blocked_originals_not_staged` and lists all 34 missing reference paths (16 tables, 16 saved canonical JSON copies, two reports). It contains no Linux cell maxima because those comparisons have not executed.

The [same-SHA source-only run 45047094577](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45047094577) passed. This source predates the final clipping and explicit dual-newline-pinning additions; subsequent verification is recorded separately. A successful source-only run or preview does not establish original-versus-Linux cell agreement or justify changing the active guard.

## Conclusions recoverable without transferring tables

Using only the already approved aggregate summaries, every changed score leaf was applied to the original canonical report projection. Both reconstructed complete report hashes exactly match the hashes observed by Linux. The [result](original-cell-linux-conclusions-20261122.json) therefore verifies that **all model rankings, all 72 interval zero-crossing conclusions and the registered M5 success decision are unchanged** in the Linux reports. Aggregate eligibility counts also match. This is not evidence that every original prediction cell or per-date development eligibility flag matches; those checks still require both sets of tables.

Reproduce this independent aggregate check without market data or original-table access:

```sh
uv run --locked --no-sync python ci/check_summary_conclusions.py --summary docs/original-cell-linux-status-20261122.json --output reports/linux-conclusions-check.json
```

## First completed Linux cell comparison (2026-11-23)

[Run 45083337271](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45083337271), source **`b01c6c80717494649c5ffb8a29299d82ff4b15ea`**, successfully fetched the published private reference using the unchanged read-only token. [Full diagnostic, with every numeric column and maximum-date key](original-cell-linux-diagnostic-20261123.json):

- All 16 original table byte hashes and canonical-source bytes verified; all 74 source archives verified. All Arrow/pandas schemas, explicit unique keys, row counts, nonexecution timestamps, statuses, eligibility/clipping masks and NaN patterns match. No infinities were present.
- **49,308 finite numeric cells** compared across 125 columns; **10,371** differ numerically, all inside the policy defined before comparison. All eight prediction files (4,384 target/model rows) and all aggregate/paired-loss tables pass. The 360 prediction NaNs match exactly.
- Every original table re-serializes to its saved original canonical hash on Linux (**16/16**). Thus the observed mismatch is **not** a Linux serialization change applied to identical values. Daily RV differs on eight development and nine final days; differences propagate through rolling components, EWMA state and fitted predictions. Recomputing stored losses using identical original inputs on Linux reproduces those losses exactly. The evidence localizes the observed differences to construction/prediction floating arithmetic before metric aggregation, not changed source archives, date alignment, metric formulas or serialization. The exact low-level operation/instruction causing the initial RV rounding is not isolated; this does not alter the established numerical bound.
- All model rankings, 72 paired-interval conclusions and the original registered M5 success decision are unchanged. All complete report structure/settings/count/inference labels match; 370 numeric report changes remain within `1e-12` absolute.
- Maximum daily-ledger discrepancy is **`4.440892098500626e-14`** (score units); maximum prediction-volatility discrepancy is **`2.220446049250313e-14` percentage points**. The largest prediction-variance discrepancy is **`1.3877787807814457e-17`** for HAR on **2025-02-04**; the largest relative variance discrepancy is **`2.4868101522520524e-14`** for persistence on **2024-03-31**. The detailed artifact reports each file/column separately, with keys of absolute and relative maxima.

This diagnostic run correctly remained failed under the **previous** canonical-only active guard: 220 passed / 12 skipped / 14 fixture errors. It established the cause before changing the active path. The correction uses original-bound per-cell verification instead of interpreting a cryptographic digest as a floating tolerance; `require_canonical=True` still enforces the original canonical digests. All hashes and frozen research code remain unchanged. The corrected full execution is recorded after completion below.
