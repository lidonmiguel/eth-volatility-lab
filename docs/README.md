# Documentation index

Start with the [project README](../README.md) for the question, headline results and limitations, then [reproduction status](reproduction-status.md) for what has and has not been reproduced.

**Links to `reports/` and `data/`.** Many milestone records link to generated tables, plots and logs under `reports/` or `data/`. Those paths are local outputs that are deliberately excluded from Git (dataset terms and size), so the links do not resolve on GitHub. They identify the exact files a full local reproduction creates; see [reproduction](reproduction.md).

**Frozen files.** Documents marked *frozen* below are byte-protected by registered hashes and are checked by `python -m audit`. They are never edited, including to fix wording or links.

## Design and protocols

| Document | Purpose |
| --- | --- |
| [methodology.md](methodology.md) | Target, UTC timing, leakage rules, models, metrics, bootstrap. A copy is frozen in the M5 protocol. |
| [requirements.md](requirements.md) | Data-source comparison, access and terms review, resource estimates. |
| [final-test-protocol.md](final-test-protocol.md) | Accepted 2025 final-test protocol (M5). A copy is frozen in the M5 protocol. |
| [next-evaluation-protocol.md](next-evaluation-protocol.md) | 2026 holdout protocol. *Frozen.* |
| [next-evaluation-registration.md](next-evaluation-registration.md) | 2026 registration procedure. *Frozen.* |
| [holdout-runner.md](holdout-runner.md) | Receipt-gated 2026 runner. *Frozen.* |
| [roadmap.md](roadmap.md) | Milestones and acceptance criteria. |

## Results, in chronological order

| Document | Period | Role |
| --- | --- | --- |
| [m1-results.md](m1-results.md) | 2023-2024 | Data pipeline and persistence benchmark |
| [m2-results.md](m2-results.md) | 2020-2024 | Training EDA, EWMA decay selection, validation |
| [m3-results.md](m3-results.md) | 2023-2024 | HAR specification and validation |
| [m4-results.md](m4-results.md) | 2023-2024 | Tree selection, four-model comparison, bias diagnostics |
| [m5-results.md](m5-results.md) | 2025 | Locked final evaluation (primary confirmatory result) |
| [2026-holdout-results.md](2026-holdout-results.md) | Jan-Oct 2026 | Registered additional historical holdout |
| [m6-results.md](m6-results.md), [improvement-1-results.md](improvement-1-results.md) | - | Dashboard and training-only correlation view |
| [results-summary.json](results-summary.json) | 2025, 2026 | Compact aggregate summary (read by tests) |

## Reproducibility and audit

| Document | Purpose |
| --- | --- |
| [reproduction-status.md](reproduction-status.md) | One-page status: what is verified, at what precision, what is open |
| [reproduction.md](reproduction.md) | Exact commands for every stage |
| [auditability.md](auditability.md) | Snapshot/Git-byte audit and checkout states |
| [numerical-comparison.md](numerical-comparison.md) | Cell-level tolerance policy |
| [original-cell-diagnosis.md](original-cell-diagnosis.md) | M4/M5 Linux reproduction record and byte-identity diagnosis |
| [project-history.md](project-history.md) | Detailed milestone, verification and reproduction history formerly kept in the README |
| [ci/README.md](ci/README.md), [ci/numerical-reproduction.md](ci/numerical-reproduction.md) | Manual CI workflows and their run history |
| `*.json` records | Raw CI and diagnostic summaries referenced from the documents above |

## Publication

| Document | Purpose |
| --- | --- |
| [publication-inventory.md](publication-inventory.md) | File-by-file sharing candidates and open owner decisions |
| [publication-check.md](publication-check.md), [review3-verification.md](review3-verification.md) | Earlier publication and review checks |
