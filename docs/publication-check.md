# Publication verification

Checked on **2026-11-05**, before the project publication commit. Historical milestone records retain their original test counts and execution metadata.

## Clean checkout

An independent local clone checked out the staged release candidate into an empty working tree. Neither historical reports nor processed data were copied into that checkout. Both `uv sync --locked --offline` and `uv sync --project dashboard --extra app --locked --offline --python <managed-python>` created new environments from the respective committed locks.

The check reused the existing permitted **CPython 3.12.12** installation and the package cache. Windows Application Control blocks the virtual-environment launcher on this machine, so tests used that managed interpreter with the clean checkout's own environment package paths and `src`. No security settings changed. The original research environment was not used as a dependency path.

| Verification stage | Result |
| --- | --- |
| Research environment, source only | 130 passed, 15 explicitly skipped |
| Optional dashboard environment, source only | 131 passed, 14 explicitly skipped |
| Reconstructed default evidence and second final replay | 145 passed, no skips, 8.35 seconds |
| Local dashboard launch on port 8503 | Health and HTML endpoints HTTP 200 |
| Tracked checkout after setup, reconstruction and tests | Clean |

The source-only skips require empirical report artifacts or optional dashboard dependencies; they are not substituted with synthetic market results. The missing-artifact UI test runs without empirical reports when optional packages are installed. Test setup now creates the parent of pytest's configured scratch directory, including when a shared package cache leaves no initial project-local `.cache` directory.

## Reconstructing the dashboard evidence

The root README documents the clean setup. In that environment, these commands were executed with the shared verified archive cache:

```powershell
& $projectPython scripts/rebuild_dashboard_artifacts.py --offline --cache-root <accepted-cache>
& $projectPython scripts/rebuild_dashboard_artifacts.py --offline --cache-root <accepted-cache> --development-run reconstructed-development-repeat --final-run m5-final-replay
$env:PYTHONPATH = (Join-Path (Get-Location) 'dashboard/.venv/Lib/site-packages') + ';' + $env:PYTHONPATH
& $projectPython -m pytest -q --junitxml=reports/publication-clean-checkout-tests.xml
```

`<accepted-cache>` is the directory containing the 62 development ZIPs and the `final-2025/` subdirectory with twelve final ZIPs. Each independent reconstruction reported **74 cache hits, zero network requests, 365 paired final dates**, and `accepted_evidence_reproduced`. Every numerical digest required by the dashboard matched the original accepted M4/M5 artifacts. Reconstruction used only raw verified sources, the committed source-checksum configuration and frozen research settings; it did not read original report metadata or retune models.

The helper is separate from the historical stage-by-stage archival workflow. It reproduces the viewer's evidence, not every historical plot, search ledger or execution timestamp. Report metadata explicitly identifies the new run as an independent reproduction of an already-opened test. It never issues a new preregistration. Existing run directories are preserved. To download sources into an empty cache instead, omit `--offline --cache-root <accepted-cache>`; all 74 source SHA-256 values remain enforced.

## Publication integrity

- The complete Git index was inspected for excluded paths/file types and common secret-token/private-key patterns. No downloaded candles, generated reports, caches, environments or secret matches were found. `data/.gitkeep` and `reports/.gitkeep` are empty directory markers.
- Ignore checks cover root/dashboard environments, Python/package caches, downloaded data, generated reports, `.env`, secrets and bytecode.
- The **19 files** in the frozen M5 code/configuration fingerprint match their pre-access SHA-256 values. Frozen snapshots and both JSON/checksum pairs also match. The publication changes only support reproduction, test setup, dashboard error instructions, documentation and checkout attributes outside that fingerprint.
- Protocol ID: **`m5-20261105T095723703934Z`**.
- Protocol SHA-256: `68a44d1938dd9ade329f6301ef44bb87093c58785609d50664ce322b93ae99ff`.
- Model specification SHA-256: `43c7365d6065f5639c1e03c6329d0e2274b2da1ff8650414b244a2ae85a3ad5a`.
- `.gitattributes` preserves original frozen bytes on Windows. Frozen JSON's original CRLF endings are retained rather than normalized to pass whitespace checks.

## Limits

This verification uses a shared package cache, an already-installed pinned interpreter and the accepted raw-data cache; it does not establish a new cold-network installation/download or continued upstream availability. Numerical reproducibility does not recreate historical execution metadata or reopen 2025 as a holdout. A heuristic secret scan cannot guarantee detection of every possible credential format.

At publication, automated UI/evidence/offline tests passed and the reader launched locally, while native-browser acceptance was recorded as pending under a browser-URL policy block. **Subsequent status correction:** the owner confirmed the original review completed in the first improvement request. That review is no longer a current blocker. This historical publication record does not claim a new screenshot or new native-browser check; see [M6 review history](m6-results.md) and [separate new-view verification](improvement-1-results.md).
