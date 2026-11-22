# Manual numerical reproduction: M4 and M5

This workflow is separate from the source-only clean-checkout audit. It reconstructs the saved 2023–2024 development and 2025 final-test evidence from the original pinned archives and frozen settings. It does not run the 2026 holdout, search models, change protocols or refresh reference evidence.

**Current status, 2026-11-23: numerical reproduction PASSED.** [Run 45084381060](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45084381060), source/workflow `c64ad8042aeefce63b89f193d462d5920c6236f8`: 74/74 archive checksums; all 16 authenticated-original table comparisons pass; 49,308 finite cells, zero violations; 236 passed/13 skipped/zero failures or errors. Three normal dashboard views/interactions pass. Exact byte identity is false; 0/11 legacy canonical digests match. [Completed diagnosis](../original-cell-diagnosis.md#completed-corrected-execution-2026-11-23), [full summary](../original-cell-linux-results-20261123.json), [normal captures](../images/original-cell-ci-20261123/README.md).

The owner published only the fixed reference ZIP inside the still-private repository, resolving the draft HTTP 403 without changing `contents: read`. Original-byte hashes, registered release, frozen protocols/models and tolerances are unchanged. The former failed exact-only runs below are retained as historical evidence, not the current execution status.

## Data-use review

Checked **2026-11-20**: [official Binance public-data terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md), version 1.0, updated 2026-08-26. Reviewed bytes: SHA-256 `99c4921dbe023cd68c1a447775707d621453cc78aec6ac0bfe2e6c06a5114ee0`, Git blob `d47bf55acfd83456d6fe57b31f400b42bda83c19`. Machine-readable source and review: [terms-review.json](../../ci/terms-review.json).

Rechecked **2026-11-21** before the repeat dispatch: the current official raw document has the identical SHA-256 above. The private noncommercial research scope and seven-file upload boundary remain unchanged. This is a new source/byte check, not an assertion that the earlier failed numerical run passed. Commercial/promotional hosting and wider redistribution remain outside this review; the dataset terms also incorporate the Binance Terms of Use (§1.2).

Rechecked **2026-11-22**: the official terms still have the same SHA-256. This terms check did not itself authorize reference transfer. Separate owner approvals subsequently authorized the exact private ZIP and its private-release publication; no public redistribution is authorized.

Sections 3–4 permit personal noncommercial research/evaluation under CC BY-NC-SA 4.0; commercial use requires a separate written agreement. Derived charts, models and indicators are covered, with attribution and share-alike conditions for redistribution. Section 7 requires respecting access limits; blocking must not be circumvented. No endorsement is implied. The repository's MIT notice does not license the dataset. No explicit prohibition of one-off private hosted research CI was identified. **Unresolved outside this run:** public promotional/commercial hosting and broader redistribution require separate review. This private execution does not authorize those uses or select a software license.

The job checks current terms against reviewed bytes before market access and stops if they change. The original downloader verifies published archive checksums and the separately pinned research checksums; changed archives fail rather than updating references. It retains its original pacing/retry/access-denial behavior. See [official archive documentation](https://github.com/binance/binance-public-data) for timestamp units and checksum conventions.

## Reproduce and inspect

Manual dispatch only; minimal `contents: read`, no credentials persisted by checkout, no cache upload. Python **3.12.12**, uv **0.11.24**, both unchanged locks, single-threaded numerical libraries and existing pinned checkout/setup actions are reused. Upload-artifact is pinned to [v7.0.2](https://github.com/actions/upload-artifact/releases/tag/v7.0.2), commit `cf430e030ddbb5b0abf93d22962f4752f3646cd9`.

```sh
gh workflow run numerical-reproduction.yml --repo lidonmiguel/eth-volatility-lab --ref main -f checkout_sha=FULL_40_CHARACTER_SOURCE_SHA
gh run list --repo lidonmiguel/eth-volatility-lab --workflow numerical-reproduction.yml
gh run watch RUN_ID --repo lidonmiguel/eth-volatility-lab --exit-status
gh run download RUN_ID --repo lidonmiguel/eth-volatility-lab --name numerical-evidence-RUN_ID --dir reports/numerical-ci-download
```

The input selects the exact source SHA; the workflow-definition SHA is recorded separately. That source must contain the CI helper. Local Linux execution, after the two-lock setup in [reproduction.md](../reproduction.md):

```sh
export PYTHONPATH="dashboard/.venv/lib/python3.12/site-packages:src"
export REQUESTED_CHECKOUT_SHA="$(git rev-parse HEAD)"
export GITHUB_REPOSITORY=lidonmiguel/eth-volatility-lab GITHUB_RUN_ID=local
uv run --locked --no-sync python -m audit
uv run --locked --no-sync python ci/numerical_reproduction.py run --cache-root /tmp/eth-numerical-cache
uv run --locked --no-sync python -m pytest -q -ra --junitxml=reports/numerical-ci/tests.xml
ETH_VOLATILITY_RECONSTRUCTION_PREVIEW=1 uv run --project dashboard --extra app --locked --no-sync python dashboard/run.py
# In another terminal, with Node supporting built-in WebSocket and installed Chromium:
node ci/capture_dashboard.mjs
```

Use a fresh checkout/output directory: the frozen reconstruction intentionally refuses to overwrite prior reports. The workflow runs `scripts/rebuild_dashboard_artifacts.py` unchanged. Current acceptance verifies all canonical identities separately; on a mismatch it requires authenticated original-byte provenance, exact schemas/keys/masks and the [predeclared cell contract](../numerical-comparison.md). Strict `require_canonical=True` retains the old exact-only behavior. The historical aggregate-only comparison uses the existing score-contract absolute tolerance `1e-12`, relative tolerance zero, **for diagnosis only**. Aggregate agreement alone never establishes cell-level reproduction. The tracked small aggregate references identify their original local source and SHA-256; they contain no daily observations. Every changed aggregate is recorded, including differences within tolerance. Missing prerequisites are reported, not called numerical success.

Training-only correlations reuse the original calendar-aware feature/matrix functions and pinned pre-2023 archives, checking 740 included/356 excluded rows and both matrices with the original `1e-12` absolute/relative tolerance. This is new reconstruction provenance, not fabricated original M1 metadata. Tests requiring absent M3 training ledgers, a second offline replay, or 2026 artifacts remain explicit skips. A live Chromium instance accesses only the loopback app, checks final metrics, selects Q3, opens correlation provenance and captures actual rendered charts. No screenshot is substituted if loading fails.

### Historical explicit reconstruction preview

The following describes the earlier failed runs. The original reference remains unchanged; the active loader now separates provenance, cell agreement and exact identity as described above. Its exact canonical guard can reject cross-platform results even when numeric report comparisons pass. `ETH_VOLATILITY_RECONSTRUCTION_PREVIEW=1` selects a separate, visibly labeled read-only preview for this CI run. It requires all 74 verified archives in the completed run record, binds all 11 current artifact digests to that record, verifies the original protocol/model hashes, and applies the original final date/unit/score contract. It also compares **every field of both complete original report projections**: structure, nonnumeric values, integer counts and settings must match exactly; only score/threshold floating leaves use absolute tolerance `1e-12`, relative zero. [The supplemental projections](../../ci/report-reference.json) retain original numeric lexemes and must themselves reproduce the two unchanged canonical original-report hashes before market access. No reference is refreshed from reconstructed data.

This preview **does not assert per-cell equivalence of prediction tables**, turn failed exact comparisons green, alter ordinary loader behavior or hide strict-suite setup errors. It displays a persistent warning and the browser verifies that warning. It permits reviewing real reconstructed curves despite the separately recorded exact-evidence failure. To launch locally in PowerShell after reconstruction, set `$env:ETH_VOLATILITY_RECONSTRUCTION_PREVIEW = '1'`, then use the normal launch command. Remove the variable to restore original-evidence-only mode. Downloading only the small uploaded summary/screenshots cannot regenerate this preview: run the external reconstruction locally to create its ignored tables and run record.

## Output boundary

Market files live only in the temporary runner cache; processed tables and models remain ephemeral workspace files. The cache is deleted in an always-run cleanup step. No market/cache/environment files are committed or uploaded.

The private, seven-day artifact permits only `NOTICE.md`, `summary.json`, `run.log`, `manifest.json` and the three PNGs under `screenshots/` (`final-evaluation`, `forecast-explorer`, `correlations`). It contains attribution/license conditions, aggregate comparisons, test counts/skip reasons, browser checks and file hashes. Unsanitized subprocess logs, daily tables, predictions, raw archives and fitted models are excluded. The screenshots necessarily display derived values: their notice is [DATA_NOTICE.md](../../ci/DATA_NOTICE.md). Upload approval is limited to this private repository; no public release is implied. Ordinary Actions console logs are separate, private run diagnostics.

The diagnostic steps also run after a reconstruction rejection: the full suite records its real failures/errors, and the browser records any evidence-guard rejection rather than substituting results. Training correlations are independently reconstructible from the checked pre-2023 archives. A screenshot of an evidence error is labeled as blocked, never as a successful evaluation chart. Current acceptance requires original-bound cell verification when canonical digests differ; exact reference digests are preserved and reported separately.

## Initial execution and recovery

[Run 44743311588](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44743311588), source/workflow `c19dcf6dd26ae1242451033fa9a7e6435f64b831`, verified **74/74** accepted archives and passed the pre-access audit. All **11 canonical output digests differed**. The **114 changed aggregate fields** in the supplemental comparison were within the existing `1e-12` absolute score tolerance; maximum absolute difference **3.608224830031759e-16**. Reference evidence was not updated. Tests/browser were initially skipped by the prerequisite gate; their counts are unavailable, not zero.

The first recovery changes diagnostic scheduling: continue tests, reconstruct training correlations independently and capture guard rejection honestly. It does not change model calculations, references, tolerances or the failed exact-match criterion. Identical archive hashes and floating-point-roundoff-scale aggregate drift support a cross-platform numerical explanation; aggregate agreement alone does not establish per-cell equality. Full canonical comparisons still fail.

[Run 44744375466](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44744375466), source `fb29d42`, gives **197 passed, 12 skipped, 14 setup errors, zero assertion failures**. All 14 errors share the unchanged final-report canonical guard; all three new numeric-tolerance/daily-score checks pass. Training correlations reproduce 740 included/356 excluded dates and both matrices within their original tolerance. The 12 skips are ten absent registered 2026 checks, one absent 2026 aggregate presentation check and one absent original M3 training-row ledger. The replay test is a setup error here, not an additional skip, because its shared strict evidence fixture fails first.

Chromium loaded the real final page and captured its evidence-guard error. Navigation to the next page hit a browser harness race (`document.body` absent during navigation), so that run has no completed explorer/correlation interaction. The next recovery waits safely for a new document, retains guard failures, adds the original internal date/unit contract as a distinct test and requires successful upload-whitelist finalization before the upload action can run. No numerical setting is changed.

[Run 44745021199](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44745021199), source `a33a96cf646f3fa42bc904fe2e64f61480dd0986`, gives **198 passed, 12 skipped, 14 setup errors, zero assertion failures**. The original internal date/unit contract passes on all 365 final dates. Browser navigation is fixed: the original final/explorer views accurately show guard rejection, while the real correlation view renders its charts and its provenance interaction passes. This is not a successful accepted-evidence final/explorer chart capture. The subsequent explicit preview keeps that strict failure intact and separately checks/render the independent reconstruction.

## Completed execution (2026-11-20)

**Overall numerical workflow: FAILED, not an exact reproduction pass.** [Run 44746190859](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44746190859) checked out **`daf1984b742ddf479a61c524ed33737e066f7c70`**, also its workflow-definition SHA. Subsequent result-only documentation commits are not relabeled as the tested source. [Machine-readable result, including every discrepancy](../numerical-ci-results.json).

| Check | Actual result |
| --- | --- |
| Frozen snapshot/Git-object audit | Passed, 53 registered files and live content verified; M5 protocol/model/code verification also passed in the unchanged reconstruction |
| Pre-market synthetic/reference guards | 6 passed, 1 real-artifact check deselected |
| Sources | 74/74 archives match published and originally pinned SHA-256 checksums; 62 millisecond development/anchor archives and 12 microsecond 2025 archives; no 2026 request |
| Complete original reports | 164 changed floating score leaves in M4; 206 in M5; **370/370 within absolute `1e-12`, relative zero**, maximum **`8.881784197001252e-16`**; no structure, setting, count or nonnumeric change |
| Exact canonical evidence | **0/11 match**; all four development and seven final checks remain failed |
| Empirical full collection | **202 passed, 12 skipped, 14 setup errors, zero assertion failures**, total 228 |
| Internal date/unit/score contract | Passed on all 365 final dates; daily QLIKE/MAE recalculation, positive forecasts and original protocol timing checks passed |
| Training correlations | Both matrices within original tolerance, 740 included/356 excluded training dates |
| Real browser | Passed all three preview views/charts; Q3 range/92 dates/MAE interaction and correlation provenance expansion passed |
| Upload and cleanup | Seven allowlisted files only; all downloaded artifact hashes match; temporary market-cache cleanup succeeded |

The 14 setup errors all come from the unchanged ordinary loader: `Saved final report differs from the accepted numerical evidence. No results were substituted.` Their frozen tests share that evidence fixture, so they do not reach their assertions. They are **errors, not skips or passes**. The 12 skips consist of ten unavailable registered 2026 artifact tests, one unavailable 2026 presentation-summary source and one unavailable original M3 training-row ledger. The absent second-replay test fails in its shared fixture before its own skip condition; it is counted among the 14 errors. Reproduction does not fabricate historical M1/M3 run metadata to satisfy those optional tests.

The exact failed objects are development `report`, `common_metrics`, `paired_differences`, `paired_block_intervals`; final `report`, `paired_daily_losses`, `common_metrics`, `paired_block_intervals`, `har_predictions`, `persistence_predictions`, `extreme_subgroup_metrics`. Expected and observed hashes for each are retained. The complete projection comparison binds the expected report values to the **unchanged original canonical report hashes** and proves that report mismatches consist only of tiny floating score differences. Even one such bit change alters a cryptographic hash; model/metric choices, sample counts and inference labels have not changed. Identical source bytes, locked versions and passed mathematical contracts support a platform/wheel floating-point explanation. The exact platform operation responsible and a per-cell comparison with original prediction tables remain unverified; do not generalize aggregate agreement into proven per-cell reproduction. No precision was rounded away to obtain a green check.

The M4 common sample remains **700 dates** and the M5 common sample **365 dates**. Six-decimal 2025 display values are unchanged: HAR/persistence QLIKE **-5.611226 / -5.485742**, paired effect **-0.125484**, seven-day interval **[-0.181799, -0.076448]**; secondary volatility MAE **0.975247 / 1.056913 percentage points**. These are reconstruction checks of the already-opened study, not a new evaluation or selection result.

The numerical runner used Python **3.12.12**, uv **0.11.24**, NumPy **2.3.5**, pandas **2.3.3**, PyArrow **24.0.0**, scikit-learn **1.9.1**, pytest **9.2.0**, Streamlit **1.66.1**, Altair **6.3.0**; image **20261111.196.1**, Linux **7.0.0-1019-azure**, glibc **2.43**. Browser: Chrome **157.0.8103.50**, Node **v24.22.2**. Moving runner/browser images and platform-specific wheels remain reproducibility limitations despite locked package versions. [Actual captures with provenance, hashes and notice](../images/numerical-ci/README.md) have been visually reviewed.

### Same-SHA source-only control

[Run 44746195065](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44746195065) checked out the **same full `daf1984` SHA**, freshly installed both locks and passed audit: **196 passed, 32 skipped, zero failures/errors**, total 228. Its image was **20261116.202.1**, Linux **7.0.0-1020-azure**, same Python/locked packages. [Detailed control record and every skip reason](../ci-results.json). The 32 skips are absent empirical prerequisites, including the new optional reconstruction contracts, rather than dependency skips. The earlier 190/27 executions at historical sources and the local Windows execution-policy block remain historical context, not this run's results.

### Remaining gap

An entirely green empirical CI and ordinary original-evidence dashboard replay on Linux have **not** been established. A future portable per-cell comparison/reference policy needs explicit review and tests before replacing any original exact acceptance rule. The opt-in preview is a presentation of independently reconstructed, contract-checked data, not that policy change. The original M5 protocol/checksums/results, registered release and all 222 locally protected original research artifacts remain unchanged. The 2026 empirical checks remain outside this M4/M5 milestone. No public hosting/release or software licensing decision is made.

## Historical repeat execution (2026-11-21)

The owner requested a repeat of this milestone on **2026-11-21**. The existing implementation was reused after reading the workflow, frozen reconstruction/evidence and reproduction guide, confirming a clean worktree and synchronization with the private origin. No applicable `AGENTS.md` was found in the project or ancestors. Only the current terms review date and its explanatory documentation changed before dispatch; source code, both locks, model settings and original references remain unchanged.

**Numerical CI remains FAILED.** [Run 44841171924](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44841171924) checks out **`4892b1509fcadfc7df9954f653b91c7fde0dbd0d`**, also its workflow-definition SHA. [Full current summary and every changed value](../numerical-ci-results-20261121.json) are retained separately from the previous run. Subsequent result-only documentation commits are not the tested source.

| Verification | Repeat outcome |
| --- | --- |
| Frozen audit / pre-market checks | Passed: 53 registered files; 6 synthetic/reference checks passed, 1 real-artifact check deselected |
| Accepted archives | **74/74** verified against published and original SHA-256 checksums; 62 millisecond development/anchor archives, 12 microsecond 2025 archives; no 2026 acquisition |
| Complete original-report projections | **370 changed numeric score leaves** (164 development, 206 final); all within absolute `1e-12`, relative zero; maximum **`8.881784197001252e-16`**; no structure/settings/count/nonnumeric changes |
| Original exact evidence | **0/11 canonical checks match**; no original digest or tolerance changed |
| Full empirical tests | **202 passed, 12 skipped, 14 setup errors, 0 assertion failures**; 228 collected |
| Training correlations | 740 complete rows / 356 exclusions; both matrices pass original tolerance |
| Real Linux browser | All three reconstruction-preview pages/charts loaded; Q3 selection and correlation provenance interactions passed |
| Approved upload / cleanup | Seven allowlisted files, private retention 7 days, downloaded manifest hashes all match; temporary cache cleanup passed |

The 14 errors again share the unchanged original evidence fixture's `Saved final report differs from the accepted numerical evidence` rejection. Assertions in those tests do not execute. The 12 skips are ten missing registered 2026 artifacts, one missing 2026 presentation-summary source and one missing original M3 training-row ledger. They are not dependency skips. The preview's date/unit/score contracts pass on the 365 final target dates and preserve the ordinary loader's rejection. All eleven added CI/preview checks pass separately from those 14 errors.

The [same-SHA source-only control, run 44841175265](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44841175265), passes audit with **196 passed, 32 explicit empirical-prerequisite skips, 0 failures/errors**. [All control environments and skip reasons](../ci-results.json) remain separate from empirical results and historical local tests.

### Repeatability and discrepancy investigation

All **11 reconstructed canonical numeric digests match the prior Linux run 44746190859 exactly**, including both reports and all nine tables. This excludes the same execution-time fields as the original digest functions; it does not assert byte identity of Parquet files. [Machine-readable cross-run comparison](../numerical-ci-repeat-check-20261121.json) binds both source summaries by SHA-256 and records each prior/current/reference digest.

The two independently reconstructed Linux runs therefore repeat their canonical numeric content while both disagree with the original reference. Together with identical 74-archive inputs and complete report changes confined to floating score leaves, this strengthens the platform/wheel numerical explanation. It does not identify the particular floating-point operation or establish original per-cell prediction equality. The unchanged report guard remains failed; no alternate reference, rounding rule or weakened assertion was used to make it pass. The 2025 displayed QLIKE/MAE values and intervals remain the six-decimal values documented above.

This repeat uses Python **3.12.12**, uv **0.11.24**, the same locked numerical/UI package versions, runner image **20261116.202.1**, Linux **7.0.0-1020-azure**, glibc **2.43**. Browser versions are now Chrome **157.0.8103.78** and Node **v24.22.3**. Changes from the previous runner/browser are recorded rather than described as an immutable OS/browser environment. [Three new, visually reviewed captures and their hashes](../images/numerical-ci-20261121/README.md) preserve the explicit independent-preview warning. Earlier screenshots and run summaries are retained unchanged.

Exact dispatch and inspection commands for this source:

```sh
gh workflow run numerical-reproduction.yml --repo lidonmiguel/eth-volatility-lab --ref main -f checkout_sha=4892b1509fcadfc7df9954f653b91c7fde0dbd0d
gh workflow run clean-checkout.yml --repo lidonmiguel/eth-volatility-lab --ref main -f checkout_ref=4892b1509fcadfc7df9954f653b91c7fde0dbd0d
gh run watch 44841171924 --repo lidonmiguel/eth-volatility-lab --exit-status
gh run download 44841171924 --repo lidonmiguel/eth-volatility-lab --name numerical-evidence-44841171924 --dir reports/numerical-ci-runs/44841171924/evidence
```

The watch command correctly exits nonzero because exact reproduction and the strict fixture remain failed. An entirely passing empirical CI and portable original per-cell comparison remain unresolved; do not interpret the successful preview or clean checkout as resolving them. All 222 locally protected research files and original protocol/registered materials remain intact. Public release/commercial hosting and software licensing remain separate owner decisions.

## Latest execution

The successful exact-source run is **45084381060**, documented at the top of this file and in the [completed report](../original-cell-diagnosis.md#completed-corrected-execution-2026-11-23). The same-SHA clean control is **45084383389** (214 passed/35 explicit skips). Audit passes all 53 frozen files. Current full per-column results and skip reasons are preserved in the unchanged [downloaded summary](../original-cell-linux-results-20261123.json). The private reference release contains exactly one ZIP, SHA-256 `71584323291fdc534312cf4763079a73a81e54073f23e37c86fe100b28e1e293`; authenticated read-only access succeeds. No raw market series, original ZIP, models or prediction tables appear in job-output uploads. Both temporary input directories were cleaned. No access blocker remains; exact low-level platform rounding is not isolated, and byte/canonical identity is not asserted.

Re-run the tested source with the [exact commands](../reproduction.md#authenticated-original-cell-reproduction); never overwrite original report directories or regenerate the reference manifest from Linux outputs.
