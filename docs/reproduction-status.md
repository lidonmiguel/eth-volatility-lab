# Reproduction status

A one-page answer to "what has been reproduced, how closely, and what is still open". It summarizes existing records and adds no new empirical result. Status as of **2026-11-28**.

## Levels of verification

| Level | What it shows | Status | Evidence | Who can run it |
| --- | --- | --- | --- | --- |
| 1. Snapshot audit | Registered M5 protocol and 2026 registration files are byte-identical to their frozen hashes; original registration Git object present | **Passes** | `python -m audit`; [auditability record](auditability.md) | Anyone with a full clone; standard library only, no market data |
| 2. Source-only tests | Temporal contracts, leakage guards, scoring, bootstrap, registration gates and dashboard loaders on synthetic fixtures | **Passes**: 214 passed / 35 explicit skips in clean-checkout CI | [CI records](ci-results.json) | Anyone with a clone |
| 3. Full local tests | Same suite against accepted local data and reports | **Passes**: 248 passed / 1 skip on the original Windows machine (rechecked 2026-11-28) | [diagnosis record](original-cell-diagnosis.md#tests-browser-and-remaining-limits) | Original machine only (needs ignored local artifacts) |
| 4. M4/M5 numerical reproduction | Rebuild 2023-2024 development and 2025 final predictions from the 74 checksum-pinned raw archives on Linux, compare cell by cell with authenticated originals | **Numerical agreement: yes. Byte identity: no.** | [diagnosis](original-cell-diagnosis.md#completed-corrected-execution-2026-11-23), [full JSON summary](original-cell-linux-results-20261123.json) | Ran in manually dispatched CI on 2026-11-23, while the repository was private; rerunning needs the private original copies |
| 5. 2026 holdout reproduction | Rebuild the registered January-October 2026 evaluation independently | **Not done.** Only a cached replay on the original machine | [2026 report](2026-holdout-results.md#verification-and-saved-evidence) | Original machine only |

## Level 4 in detail: what "numerical agreement" means

- **Inputs:** the same 74 Binance Vision archives, each matched to its published SHA-256, and the frozen code, settings and lockfiles.
- **Comparison:** 16 tables (eight prediction files, loss ledgers, metrics, paired differences and block intervals), 125 columns, 49,308 finite numeric cells. Schemas, keys, row counts, NaN placement, eligibility, clipping and non-numeric values match exactly. 10,459 floating cells differ, all within tolerance.
- **Tolerances** ([policy](numerical-comparison.md)): scores and percentage-point quantities use absolute `1e-12`, relative 0. Variance quantities use absolute `1e-18` plus relative `1e-12`. The policy was written on 2026-11-22, before the first cell-level comparison but after earlier CI runs had already shown aggregate differences of order `1e-16`. It is a computation tolerance, not a change to the statistical success rule.
- **Largest observed differences:** variance forecast `1.73e-17` (HAR, 2025-02-04); daily loss ledger `3.55e-14` pp.
- **Conclusions unchanged:** all model rankings, all 72 interval zero-crossing classifications and the M5 success decision match the originals.

### What is not established

- **Byte identity.** 0 of 11 legacy canonical digests match. Re-encoding the original values on Linux reproduces the original bytes (16/16), so serialization is not the cause. The differences arise upstream in floating-point construction or prediction arithmetic; the first differing CPU/libm operation has **not been isolated**. Separate Linux runs also differ from each other in the last bits (10,371 and 10,459 changed cells), both within tolerance.
- **Independent provenance for every original file.** Some original prediction files rely on a local preservation-hash inventory rather than an earlier independent registration.
- **Public verifiability.** The repository is now public. The published aggregate results, the committed JSON summary and the CI run record can be read by anyone. The cell-level comparison needs the private copies of the original outputs, which are not published (their release is a draft). `ci/fetch_originals.py` refuses to transfer them while the repository is public, so the job cannot be rerun from the public repository.

## Level 5: the 2026 holdout

The 2026 evaluation was registered before data access and executed once on 2026-11-17. A cached replay on the same machine reproduced all 35 result tables exactly, apart from execution timestamps. That is a determinism check on one machine, not an independent reproduction.

The numerical CI workflow was scoped to M4/M5 from the start ([workflow notes](ci/numerical-reproduction.md)); 2026 was never attempted there, so there is no failed attempt to report. Extending it would need:

1. **Owner approval** to package the original 2026 output tables as a second private, checksum-pinned reference, as was done for M4/M5. This is a data-handling decision under the Binance Vision terms, not a technical change.
2. A CI job that downloads the ten 2026 archives, reruns the frozen runner in an offline-replay mode and applies the same cell-level policy. The registered protocol, receipt and runner would stay unchanged.

Until then, the 2026 results should be read as registered, single-machine evidence.

## Practical notes for running the checks

- Keep pytest's configured `--basetemp` (`.cache/pytest`, set in `pyproject.toml`). Some audit and frozen registration tests resolve Git objects from the enclosing repository, so a temporary directory outside the clone causes spurious failures. The frozen tests are not edited to remove this dependency.
- Dashboard UI tests skip unless the separate `dashboard` environment is installed and on `PYTHONPATH`; see the [dashboard README](../dashboard/README.md).
- On Windows, application-control policies can block native extension DLLs (for example scikit-learn) in an existing virtual environment. Recreating the locked environment with `uv sync --locked`, using the project's managed CPython 3.12.12 interpreter, resolved this on the original machine; it is an environment issue, not a project failure.
