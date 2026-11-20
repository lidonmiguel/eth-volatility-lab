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
uv run --project dashboard --extra app --locked --no-sync python dashboard/run.py
# In another terminal, with Node supporting built-in WebSocket and installed Chromium:
node ci/capture_dashboard.mjs
```

Use a fresh checkout/output directory: the frozen reconstruction intentionally refuses to overwrite prior reports. The workflow runs `scripts/rebuild_dashboard_artifacts.py` unchanged. All 11 canonical evidence digests must match exactly. Supplemental aggregate comparison uses the existing score-contract absolute tolerance `1e-12`, relative tolerance zero, **for diagnosis only**. It never overrides a digest failure. The tracked small aggregate references identify their original local source and SHA-256; they contain no daily observations. Every changed aggregate is recorded, including differences within tolerance. Missing prerequisites are reported, not called numerical success.

Training-only correlations reuse the original calendar-aware feature/matrix functions and pinned pre-2023 archives, checking 740 included/356 excluded rows and both matrices with the original `1e-12` absolute/relative tolerance. This is new reconstruction provenance, not fabricated original M1 metadata. Tests requiring absent M3 training ledgers, a second offline replay, or 2026 artifacts remain explicit skips. A live Chromium instance accesses only the loopback app, checks final metrics, selects Q3, opens correlation provenance and captures actual rendered charts. No screenshot is substituted if loading fails.

## Output boundary

Market files live only in the temporary runner cache; processed tables and models remain ephemeral workspace files. The cache is deleted in an always-run cleanup step. No market/cache/environment files are committed or uploaded.

The private, seven-day artifact permits only `NOTICE.md`, `summary.json`, `run.log`, `manifest.json` and the three PNGs under `screenshots/` (`final-evaluation`, `forecast-explorer`, `correlations`). It contains attribution/license conditions, aggregate comparisons, test counts/skip reasons, browser checks and file hashes. Unsanitized subprocess logs, daily tables, predictions, raw archives and fitted models are excluded. The screenshots necessarily display derived values: their notice is [DATA_NOTICE.md](../../ci/DATA_NOTICE.md). Upload approval is limited to this private repository; no public release is implied. Ordinary Actions console logs are separate, private run diagnostics.

Actual executions and discrepancies are recorded below after execution; an implemented workflow is not evidence of a successful numerical reproduction.
