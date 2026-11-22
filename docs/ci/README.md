# Manual clean-checkout verification

**Current original-cell verification, 2026-11-23:** [clean run 45084383389](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45084383389) checks source `c64ad8042aeefce63b89f193d462d5920c6236f8`: audit passes 53 frozen files; **214 passed / 35 explicit skips / zero failures/errors**, 249 collected. The [same-source numerical run 45084381060](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45084381060) succeeds separately: **236 passed / 13 skipped**, all 49,308 finite cells within the predeclared tolerances, normal browser views/interactions passed. Exact byte/canonical identity is false and separately reported. The owner-approved private reference publication resolved draft access with unchanged read-only permissions. [Full diagnosis](../original-cell-diagnosis.md#completed-corrected-execution-2026-11-23). Earlier failed/blocked runs below are historical records.

**Original-cell follow-up, 2026-11-22:** [run 45051542608](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/45051542608), source `47d1868f769b757a31be3ce928590876dfeca868`, passes audit and **214 tests / 32 empirical skips / zero failures/errors** after adding 18 cell/provenance/download guards. Direct original-versus-Linux comparison is separately blocked by HTTP 403 reading the owner-approved draft reference asset with a read-only token. [Actual local comparison and access decision](../original-cell-diagnosis.md).

For market-data reconstruction and real dashboard captures, see the separate [manual numerical reproduction](numerical-reproduction.md). Its downloads and derived artifacts are subject to the documented data-use boundary.

The owner subsequently authorized activation of `.github/workflows/clean-checkout.yml` in the existing private repository. It has only a manual `workflow_dispatch` trigger and an explicit `checkout_ref` input. The adjacent `.example` is retained as the historical proposal. There is no push/PR/schedule trigger, public release, deployment, visibility change or market-data acquisition.

One Linux job uses read-only repository permissions, full Git history, Python **3.12.12**, uv **0.11.24** and both existing lockfiles. It asserts the absence of empirical data, executes `python -m audit` and the full pytest collection, and records real counts/skip reasons. Logs and the job summary contain environment/lock hashes, resolved checkout SHA and the workflow-definition SHA separately. The workflow does not upload empirical reports or create a new registration.

Root and optional dashboard packages remain in their separate existing environments. `PYTHONPATH` exposes the Linux dashboard site-packages to root pytest; it does not alter either lock. Data-dependent skips must remain explicit. The job does not hard-code a pass count because later tests and optional dependency state can change counts. A nonzero audit or pytest status fails the job. Inspect skip reasons to distinguish absent empirical artifacts from absent UI packages.

The official action release tags and corresponding commit objects were checked on **2026-11-20**: [checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1) and [setup-uv v10.3.3](https://github.com/astral-sh/setup-uv/releases/tag/v10.3.3). Full commit SHAs are pinned. The exact `ubuntu-latest` image/version, Python, packages and uv used by each execution are recorded, rather than treating the moving runner label as an immutable environment.

## Dispatch a particular source commit

```sh
gh workflow run clean-checkout.yml --repo lidonmiguel/eth-volatility-lab --ref main -f checkout_ref=d8a2556f9ef0d9916428490d0f75310e82172113
```

`--ref main` chooses the workflow definition. The input chooses the source checkout. They are intentionally separate: historical `d8a2556` does not contain this workflow, so dispatching the workflow itself at that ref would fail before checkout. The runner still verifies the full historical SHA and uses that commit's unmodified audit, tests, harness and both locks; no current code is copied into the historical checkout. A full SHA input must resolve exactly to itself.

Then dispatch the same workflow with the full new candidate SHA. Never treat GitHub's run `head_sha` (the workflow definition) as the checked-out source SHA; use the recorded `checked_out_sha`. `CI_RESULT_JSON` in the logs and the job summary provide machine-readable environment, audit result, counts, pytest exit and grouped skip reasons. No test count is invented when installation or collection fails. See [third-review follow-up](../review3-verification.md) for actual execution records and any recovery attempts.

Licensing, public release and author-history exposure remain separate. These source-only runs supplied no empirical screenshot. The later authorized [numerical CI](numerical-reproduction.md#latest-execution) supplies actual, explicitly labeled reconstruction-preview captures while preserving strict evidence failures.

## Actual initial executions

- [Historical full-SHA run 44642710613](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44642710613): source `d8a2556f9ef0d9916428490d0f75310e82172113`; audit passed; **190 passed, 27 skipped, zero failures/errors**.
- [Candidate full-SHA run 44642877189](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44642877189): source `7c630d97a07c53be64e571918b19adf6a68aabf6`; audit passed; **190 passed, 27 skipped, zero failures/errors**.

Both used workflow definition `7c630d97a07c53be64e571918b19adf6a68aabf6`. Both locks were freshly installed. Their runner image/kernel versions differ and are preserved separately in [the CI record](../ci-results.json). Result documentation was recorded after testing; it does not relabel the tested source SHA. The workflow code, research code and locks are unchanged by that result-only documentation update.

## Numerical CI follow-up control

[Run 44746195065](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44746195065) verifies the exact numerical-CI candidate `daf1984b742ddf479a61c524ed33737e066f7c70` without empirical artifacts: audit passed, **196 passed / 32 explicit skips / zero failures or errors**. Eleven new CI/preview tests explain the collection increase from 217 to 228. This successful source-only control does not turn the separate [failed exact numerical reproduction](numerical-reproduction.md#latest-execution) into a pass. Real Linux screenshots are now available as a clearly labeled [independent reconstruction preview](../images/numerical-ci/README.md), with original-evidence guards preserved.

**Repeat on 2026-11-21:** [source-only run 44841175265](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44841175265) verifies `4892b1509fcadfc7df9954f653b91c7fde0dbd0d`, again audit passed and **196 passed / 32 skipped / zero errors or failures**. The [same-SHA numerical run](numerical-reproduction.md#latest-execution) remains failed (202 passed / 12 skipped / 14 exact-evidence setup errors), despite repeatable Linux outputs and three passing browser views. Exact current run/source/environment records and all skip reasons are in [ci-results.json](../ci-results.json).
