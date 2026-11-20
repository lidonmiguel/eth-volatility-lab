# Manual numerical reproduction: M4 and M5

This workflow is separate from the source-only clean-checkout audit. It reconstructs the saved 2023–2024 development and 2025 final-test evidence from the original pinned archives and frozen settings. It does not run the 2026 holdout, search models, change protocols or refresh reference evidence.

## Data-use review

Checked **2026-11-20**: [official Binance public-data terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md), version 1.0, updated 2026-08-26. Reviewed bytes: SHA-256 `99c4921dbe023cd68c1a447775707d621453cc78aec6ac0bfe2e6c06a5114ee0`, Git blob `d47bf55acfd83456d6fe57b31f400b42bda83c19`. Machine-readable source and review: [terms-review.json](../../ci/terms-review.json).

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

Use a fresh checkout/output directory: the frozen reconstruction intentionally refuses to overwrite prior reports. The workflow runs `scripts/rebuild_dashboard_artifacts.py` unchanged. All 11 canonical evidence digests must match exactly. Supplemental aggregate comparison uses the existing score-contract absolute tolerance `1e-12`, relative tolerance zero, **for diagnosis only**. It never overrides a digest failure. The tracked small aggregate references identify their original local source and SHA-256; they contain no daily observations. Every changed aggregate is recorded, including differences within tolerance. Missing prerequisites are reported, not called numerical success.

Training-only correlations reuse the original calendar-aware feature/matrix functions and pinned pre-2023 archives, checking 740 included/356 excluded rows and both matrices with the original `1e-12` absolute/relative tolerance. This is new reconstruction provenance, not fabricated original M1 metadata. Tests requiring absent M3 training ledgers, a second offline replay, or 2026 artifacts remain explicit skips. A live Chromium instance accesses only the loopback app, checks final metrics, selects Q3, opens correlation provenance and captures actual rendered charts. No screenshot is substituted if loading fails.

### Explicit reconstruction preview

The normal dashboard loader and its original reference are unchanged. Its exact canonical guard can reject cross-platform results even when numeric report comparisons pass. `ETH_VOLATILITY_RECONSTRUCTION_PREVIEW=1` selects a separate, visibly labeled read-only preview for this CI run. It requires all 74 verified archives in the completed run record, binds all 11 current artifact digests to that record, verifies the original protocol/model hashes, and applies the original final date/unit/score contract. It also compares **every field of both complete original report projections**: structure, nonnumeric values, integer counts and settings must match exactly; only score/threshold floating leaves use absolute tolerance `1e-12`, relative zero. [The supplemental projections](../../ci/report-reference.json) retain original numeric lexemes and must themselves reproduce the two unchanged canonical original-report hashes before market access. No reference is refreshed from reconstructed data.

This preview **does not assert per-cell equivalence of prediction tables**, turn failed exact comparisons green, alter ordinary loader behavior or hide strict-suite setup errors. It displays a persistent warning and the browser verifies that warning. It permits reviewing real reconstructed curves despite the separately recorded exact-evidence failure. To launch locally in PowerShell after reconstruction, set `$env:ETH_VOLATILITY_RECONSTRUCTION_PREVIEW = '1'`, then use the normal launch command. Remove the variable to restore original-evidence-only mode. Downloading only the small uploaded summary/screenshots cannot regenerate this preview: run the external reconstruction locally to create its ignored tables and run record.

## Output boundary

Market files live only in the temporary runner cache; processed tables and models remain ephemeral workspace files. The cache is deleted in an always-run cleanup step. No market/cache/environment files are committed or uploaded.

The private, seven-day artifact permits only `NOTICE.md`, `summary.json`, `run.log`, `manifest.json` and the three PNGs under `screenshots/` (`final-evaluation`, `forecast-explorer`, `correlations`). It contains attribution/license conditions, aggregate comparisons, test counts/skip reasons, browser checks and file hashes. Unsanitized subprocess logs, daily tables, predictions, raw archives and fitted models are excluded. The screenshots necessarily display derived values: their notice is [DATA_NOTICE.md](../../ci/DATA_NOTICE.md). Upload approval is limited to this private repository; no public release is implied. Ordinary Actions console logs are separate, private run diagnostics.

The diagnostic steps also run after a reconstruction rejection: the full suite records its real failures/errors, and the browser records any unchanged evidence-guard rejection rather than substituting results. Training correlations are independently reconstructible from the checked pre-2023 archives. A screenshot of an evidence error is labeled as blocked, never as a successful evaluation chart. This preserves strict reference acceptance while exposing the separate numeric-tolerance checks.

## Initial execution and recovery

[Run 44743311588](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44743311588), source/workflow `c19dcf6dd26ae1242451033fa9a7e6435f64b831`, verified **74/74** accepted archives and passed the pre-access audit. All **11 canonical output digests differed**. The **114 changed aggregate fields** in the supplemental comparison were within the existing `1e-12` absolute score tolerance; maximum absolute difference **3.608224830031759e-16**. Reference evidence was not updated. Tests/browser were initially skipped by the prerequisite gate; their counts are unavailable, not zero.

The first recovery changes diagnostic scheduling: continue tests, reconstruct training correlations independently and capture guard rejection honestly. It does not change model calculations, references, tolerances or the failed exact-match criterion. Identical archive hashes and floating-point-roundoff-scale aggregate drift support a cross-platform numerical explanation; aggregate agreement alone does not establish per-cell equality. Full canonical comparisons still fail.

[Run 44744375466](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44744375466), source `fb29d42`, gives **197 passed, 12 skipped, 14 setup errors, zero assertion failures**. All 14 errors share the unchanged final-report canonical guard; all three new numeric-tolerance/daily-score checks pass. Training correlations reproduce 740 included/356 excluded dates and both matrices within their original tolerance. The 12 skips are ten absent registered 2026 checks, one absent 2026 aggregate presentation check and one absent original M3 training-row ledger. The replay test is a setup error here, not an additional skip, because its shared strict evidence fixture fails first.

Chromium loaded the real final page and captured its evidence-guard error. Navigation to the next page hit a browser harness race (`document.body` absent during navigation), so that run has no completed explorer/correlation interaction. The next recovery waits safely for a new document, retains guard failures, adds the original internal date/unit contract as a distinct test and requires successful upload-whitelist finalization before the upload action can run. No numerical setting is changed.

[Run 44745021199](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44745021199), source `a33a96cf646f3fa42bc904fe2e64f61480dd0986`, gives **198 passed, 12 skipped, 14 setup errors, zero assertion failures**. The original internal date/unit contract passes on all 365 final dates. Browser navigation is fixed: the original final/explorer views accurately show guard rejection, while the real correlation view renders its charts and its provenance interaction passes. This is not a successful accepted-evidence final/explorer chart capture. The subsequent explicit preview keeps that strict failure intact and separately checks/render the independent reconstruction.
