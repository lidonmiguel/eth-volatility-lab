# Register the additional 2026 historical holdout before access

Updated **2026-11-17**. The [finalized protocol](next-evaluation-protocol.md) fixes **2026-01-01 through 2026-10-31 UTC**, 304 targets, primary HAR/persistence and secondary HAR/EWMA (0.80). The owner's statement remains **"I have not inspected forecast performance for this period."** This is an additional historical holdout, not prospective forecasting.

The separate runner and registration utility are implemented. **Registration, commit, push and real evaluation remain pending.** This guide supersedes the earlier handwritten preparation commands: the utility now produces/verifies the exact package schema. No publication command below is executed in the readiness milestone.

## 1. Review source and run offline preflight

Review `scripts/evaluate_2026_holdout.py`, `scripts/holdout_registration.py`, `tests/test_holdout_runner.py`, the [runner contract](holdout-runner.md), protocol and [configuration](../configs/next-evaluation.toml). Original M5 source/configuration/locks/snapshots/results must be unchanged. Audit local metadata for prior 2026 data/results without opening observations; an empty local cache does not prove that market events were unknown.

From the repository root with the existing locked environments:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) 'dashboard/.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
& $projectPython -m pytest -q tests/test_holdout_runner.py tests/test_har.py tests/test_quality.py tests/test_ewma.py tests/test_forecasts.py tests/test_comparison.py tests/test_acquisition.py tests/test_gates.py --junitxml=reports/holdout-runner-preflight.xml
if ($LASTEXITCODE -ne 0) { throw 'Preflight failed; do not register or access the holdout.' }
& $projectPython scripts/holdout_registration.py prepare --preflight reports/holdout-runner-preflight.xml --output .cache/holdout-registration-review-new
```

Choose fresh output directories. This candidate is **review-only**, not an independently timestamped registration, and cannot unlock real access. No commit/push/release/data acquisition occurs. The utility requires passing preflight, no executable edit after that test report, unchanged M5 integrity and no existing 2026 archive metadata. [Package contents](holdout-runner.md#registration-barrier-and-package-contents) include snapshots and accepted-history hashes, never market observations. All candidates/ZIPs remain ignored in `.cache`.

## 2. Prepare a publishable freeze after source approval

In a later explicitly authorized registration task, review and commit approved source changes in English first; preserve unrelated work. Run preflight again after the last executable edit. Publishable preparation requires clean committed source and does not commit/discard anything automatically:

```powershell
& $projectPython scripts/holdout_registration.py prepare --for-registration --preflight reports/holdout-runner-preflight.xml --output .cache/holdout-registration
if ($LASTEXITCODE -ne 0) { throw 'Publishable preparation failed; do not access evaluation data.' }
$package = Join-Path (Get-Location) '.cache/holdout-registration'
$manifest = Get-Content -LiteralPath (Join-Path $package 'registration.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$registrationId = $manifest.registration_id
$bundle = Join-Path $package ($registrationId + '.zip')
```

The manifest captures the exact protocol/configuration/source/helpers/tests/locks, source commit/worktree, preflight counts/hash and hashes of accepted pre-2026 history. Its checksum companion covers the manifest; `bundle.sha256` covers the ZIP. `review_only` must be false and the captured worktree empty. A plain local receipt JSON cannot establish independent publication.

## 3. Publish the exact bundle and capture independent evidence

These are **future mutations**, requiring the later registration instruction. Preserve M5 and keep generated ZIPs outside Git. Review the staged snapshot before the English commit; publish in the existing private repository without force:

```powershell
$snapshot = Join-Path (Get-Location) ('protocols/' + $registrationId)
if (Test-Path -LiteralPath $snapshot) { throw 'Registration ID exists; never overwrite it.' }
New-Item -ItemType Directory -Path $snapshot | Out-Null
Copy-Item -LiteralPath (Join-Path $package 'files') -Destination (Join-Path $snapshot 'files') -Recurse
Copy-Item -LiteralPath (Join-Path $package 'registration.json'),(Join-Path $package 'registration.sha256') -Destination $snapshot
git add -- ('protocols/' + $registrationId)
git diff --cached --stat
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Review staged files before registration.' }
git commit -m "Register additional 2026 historical holdout protocol"
if ($LASTEXITCODE -ne 0) { throw 'Registration commit failed.' }
$registrationCommit = (git rev-parse HEAD).Trim()
git push origin main
if ($LASTEXITCODE -ne 0) { throw 'Push failed; do not access evaluation data.' }
gh release create $registrationId $bundle --repo lidonmiguel/eth-volatility-lab --target $registrationCommit --title 'Additional 2026 historical holdout protocol' --notes-file (Join-Path $package 'registration-notes.md') --latest=false
if ($LASTEXITCODE -ne 0) { throw 'Publication failed; do not access evaluation data.' }
$release = gh api ('repos/lidonmiguel/eth-volatility-lab/releases/tags/' + $registrationId) | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Cannot read independent release identity.' }
& $projectPython scripts/holdout_registration.py capture-receipt --manifest (Join-Path $package 'registration.json') --release-id $release.id --registration-commit $registrationCommit --output .cache/holdout-registration-receipt.json
if ($LASTEXITCODE -ne 0) { throw 'Receipt verification failed; do not access evaluation data.' }
```

The utility authenticates against `github.com` and verifies published/non-draft release metadata, repository/tag/resolved commit, downloaded bundle bytes and every frozen file inside it. The receipt binds the manifest/config/runner and uses the later of publication and asset update as the effective registration timestamp. Real execution repeats the server check; stale/replaced evidence fails. Do not edit bound files after publication: frozen text records preparation state; the separate receipt records actual registration.

GitHub releases can be editable unless immutable-release protection is enabled. Retain independent copies of the exact receipt/bundle and never silently replace the registration. Byte/time checks do not make an editable service an immutable deposit; use an immutable deposit additionally if that stronger guarantee is required.

## 4. Keep real execution gated until explicitly requested

Registration does not itself execute the evaluation. The future command is:

```powershell
& $projectPython scripts/evaluate_2026_holdout.py --mode real --manifest .cache/holdout-registration/registration.json --receipt .cache/holdout-registration-receipt.json --run-id holdout-2026-registered
```

Missing, review-only, changed or mismatched evidence stops before a 2026 file read, cache initialization or market request. A first-access marker binds the verified registration before even checksum requests; an unmarked existing cache needs an audit rather than a backdated marker. The marker cannot predate registration or be rebound. Only then acquire ten explicit microsecond archives in a separate cache, apply quality/common gates, save causal forecasts and release the locked analyses. Genuine defects stop scoring and are recorded before correction/replay.

For an authorized cached real replay, add `--offline` and choose a fresh run ID. This prevents market downloads **but still verifies registration on GitHub**. Fully network-free replay is available in synthetic mode; unsigned cached receipt JSON cannot independently authenticate a timestamp. Current readiness work runs synthetic replay and mocked-receipt tests only, not sections 2–4.
