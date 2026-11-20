# Auditability and checkout-independent verification

**Independent follow-up, 2026-11-20:** the local fresh-clone attempt was blocked by Windows Application Control and remains documented as such. Subsequently authorized GitHub Actions runs installed both locks from scratch and verified the exact historical `d8a2556f9ef0d9916428490d0f75310e82172113` and candidate `7c630d97a07c53be64e571918b19adf6a68aabf6` separately: audit passed for all 53 frozen files; each suite gave **190 passed, 27 skipped, zero failures/errors** without empirical artifacts. These new CI results are separate from the historical local records below. [Actual runs, environments and remaining screenshot gap](review3-verification.md#completed-independent-github-actions-verification-2026-11-20) · [Machine-readable results](ci-results.json).

Local improvement prepared on **2026-11-17**, followed by owner-authorized commit and push to the existing private repository. This does not authorize a public release, license grant, new registration or evaluation. Original M5/2026 snapshots, hashes, registered release and real market cache remain unchanged.

## Active test isolation

The failure was reproduced with the existing 2026 raw cache present: **22 passed, one failed and 11 setup errors** in the 34 frozen holdout-runner tests. Their registration fixtures used the actual project root, where the access guard correctly rejects preparing another pre-access package after data have been opened.

The new active **root `conftest.py`** changes only the test roots for `tests/test_holdout_runner.py`, temporarily restoring them after each test. A session-scoped temporary source fixture copies the exact 53 registered source files and creates four explicitly labeled synthetic **hash-only** history files. Those dummy bytes are not parsed as Parquet, used as market observations or exposed to empirical scoring. No real cache/history is copied. The original test file, original `tests/conftest.py`, frozen helpers, checksum checks, mocked-service tests and real access guards remain unchanged. Tests exercising an existing unmarked cache still create their own synthetic cache and assert rejection.

Ordinary `python -m pytest` loads this harness automatically; no full-project relocation, manual cache deletion or test-selection exclusion is needed. Full-checkout and source-only results are recorded below after verification. Optional empirical tests explicitly skip when local accepted data are absent; synthetic values never replace empirical outputs.

Use the locked setup in the README, adding the existing optional dashboard packages when installed:

```powershell
$projectPython = Join-Path (Get-Location) '.python/cpython-3.12.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Join-Path (Get-Location) 'dashboard/.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) '.venv/Lib/site-packages') + ';' + (Join-Path (Get-Location) 'dashboard') + ';' + (Join-Path (Get-Location) 'src')
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = 'false'
& $projectPython -m pytest -q --basetemp=.cache/pytest-audit-new -o cache_dir=.cache/pytest-audit-cache-new
& $projectPython -m audit
```

Use fresh user-owned scratch paths when switching Windows accounts. The host-user warm-up for existing native/UI packages is unchanged from the earlier verification records; no package installation or security-policy change was required here.

## Checksum discrepancy: exact bytes, not different data

For `configs/source-checksums.json`:

| Copy inspected | Bytes | CRLF lines | SHA-256 |
| --- | ---: | ---: | --- |
| Original registered snapshot | 22,806 | 525 | `41d4749d24276a34bddacea85a40c8f042f9c1ee3c3e889954221e74786634f6` |
| Existing live working file | 22,806 | 525 | `41d4749d24276a34bddacea85a40c8f042f9c1ee3c3e889954221e74786634f6` |
| Historical pre-fix Git blob | 22,281 | 0 | `03c1178507e3f7a5c69a08be39a274371f94a462d1f06e3505f031d6cf1c9264` |

All three parse to identical JSON. Replacing only CRLF with LF produces identical bytes, so the 525-byte difference is entirely explained by line endings. This does **not** make the two SHA-256 values equal or permit changing the registration digest. The snapshot's original Git blob at registration commit `eaf54bce09f56f55ef10e90189821be5114159b6` also matches the frozen bytes exactly.

The new standard-library command **`python -m audit`**:

1. Checks the pinned manifest/companion, then every original registered file against its exact SHA-256. No normalization occurs in this step.
2. Verifies the registered checksum snapshot against its original registration-commit Git object; a full original clone is required for that object.
3. Separately labels each live source as exact, line-endings-only, missing or content-different. Other edits cannot masquerade as line endings. It reports live/frozen/HEAD byte counts and hashes for the checksum JSON.
4. Links the saved receipt to the original manifest, while explicitly **not claiming a new online GitHub timestamp verification**. It reads no market/history data and performs no mutation.

A source-only checkout with LF in the live JSON can therefore pass the **snapshot audit** with a disclosed live-byte difference. The frozen real-execution helper remains stricter and unchanged: empirical replay still requires its exact accepted input/source bytes and live independent receipt verification. This distinction is intentional, not a weakened execution gate.

The only additional Git rule is **`/configs/source-checksums.json -text whitespace=cr-at-eol`**. Existing frozen-path rules remain unchanged; no blanket JSON/binary rule is added. Tests use a disposable Git index and checkout with `core.autocrlf=true` to show that this path retains CRLF while an unrelated JSON uses the normal LF policy. The owner-authorized private commit includes both this rule and the already-existing CRLF working bytes. Its checksum-manifest Git blob therefore matches the registered `41d4749d...` digest in future clones; only line endings change from the historical blob above. No JSON values, registered hashes or historical commits are rewritten. The whitespace attribute recognizes the intentionally preserved CRLF ending for this specific path.

If strict replay in a future checkout needs the CRLF live copy, first inspect `python -m audit`; restore the original frozen file only after confirming the sole difference is line endings. Do not regenerate archive checksums or amend the original manifest. This milestone leaves the current exact live file untouched.

## Reviewable materials and privacy

[Publication inventory](publication-inventory.md) lists every versioned/candidate file separately, distinguishes original evidence from derived summaries and flags account links and pending sharing terms. [Compact results](results-summary.json) contains aggregate scores/intervals only, with owner-review status. The README links tracked reports for GitHub readers and labels `reports/`/`data/` as local generated inputs/outputs.

No existing dashboard capture was found in the project capture audit; the original M6 capture field is null. Research plots and package icons are not dashboard screenshots and are not substituted. No screenshot is added or presumed cleared for public display.

## Verification results

| Checkout state | Result | Scope / record |
| --- | --- | --- |
| Regular checkout, original real 2026 cache present | **217 passed**, zero skipped/failures, 19.00 seconds | `reports/audit-regular-verified.xml` (local generated JUnit) |
| Fresh source-only clone with the uncommitted candidate changes overlaid | **190 passed, 27 skipped**, zero failures, 14.85 seconds | `reports/audit-clean-verified.xml` (local generated JUnit) |

These preparation runs preceded the private commit: the clone was initially Git-clean at `e4c04f65e7001f8840381e9857afb6ebb035e189`, with only candidate source/document changes overlaid. No real data, generated report, registration cache or environment was copied into it. Both runs reused the existing locked research/optional-dashboard packages and managed interpreter, with source imports pointed to the checkout under test. The 27 source-only skips are explicit empirical/saved-dashboard-artifact checks, including the aggregate-summary comparison with real outputs; all frozen registration unit tests run and pass in both states. No dependency installation or fabricated empirical fallback was used. One benign pytest already-imported-plugin warning accompanies each warmed UI run.

The initial clean run exposed two failures in the **new audit tests**, caused by Windows `git show` probing a long revision/path as a filename inside deeply nested fixtures. The final audit uses direct `git cat-file blob` lookup instead; the tests pass without changing frozen code, accepted data, Git security policy or registration checks. The initial failure record remains local as `reports/audit-clean-final.xml` rather than being overwritten. This implementation-only correction has no effect on empirical findings or original test integrity.

The audit verifies all **53 original registered snapshots** and the original snapshot Git object in both preparation checkouts. In the regular checkout, the live checksum file exactly matches the CRLF snapshot. In that earlier source-only clone, it was correctly disclosed as LF-only with the old `HEAD` hash; JSON values agree. The private commit additionally records the original CRLF live bytes, resolving future checkout byte identity. Narrow attribute tests confirm exact CRLF preservation only for the checksum path and normal LF handling for an unrelated JSON. All **222 protected original research/M4/M5 files**, every frozen test/helper and all ten verified real 2026 archive hashes remain unchanged. The original registered release/tag and all registration bytes are preserved; the only authorized remote update is the private main branch.

No existing dashboard screenshot was available. The [159-file inventory](publication-inventory.md) lists candidate source/docs/protocol/verification/summary materials and pending identity/license/derived-output decisions. This is a preparation record, not a new independent timestamp, license grant or publication. Full JUnit and machine-specific diagnostics stay local under `reports/`; this tracked draft carries only counts, scopes and limitations for owner review.
