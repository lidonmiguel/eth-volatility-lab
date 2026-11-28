# Draft publication inventory - owner review required

Prepared locally on **2026-11-17**, with subsequent owner authorization to commit/push the auditability materials to the existing private repository. **Nothing is approved for public publication, redistribution, monetization or licensing by this inventory.** The repository stays private and the registered release/visibility remain unchanged. The owner has not supplied an author-identity preference or selected a code/data license. The conservative default is to hold personal/account details and data-derived display until reviewed.

## Timing and what a reviewer can verify

An authorized reviewer with access to the **original private GitHub repository** can inspect registration commit `eaf54bce09f56f55ef10e90189821be5114159b6`, its tag/release metadata, the published bundle, manifest/companion and receipt. They can independently compare asset bytes/hashes with the 53-file snapshot and query GitHub's publication/asset-update times. The effective recorded registration time is **2026-11-17 10:44:53 UTC**. `python -m audit` checks local snapshot/Git-object identity; it does not itself query GitHub or prove an independent timestamp.

The local first-access marker is later than registration, but is a locally authored record. The registration and owner's declaration cannot prove that no person inspected performance elsewhere. This was a January-October **historical** holdout, registered after its market period ended, not prospective forecasting. GitHub releases can be mutable; unchanged hashes/tag/receipt and asset timestamps are evidence to verify, not an immutable-deposit claim.

A later public copy would establish **public availability of those bytes at that later publication time**. A copied local hash, receipt or document date would not retroactively establish a public preregistration or pre-outcome timestamp. Granting reviewers access to the original private registration, or providing independently verifiable archived evidence, is a separate owner decision. If privacy requires a new sanitized repository without original history, identify it as a later copy; do not imply it contains original Git-object/timing proof. The default full `python -m audit` requires the original registration Git object; a history-free public copy can support checksum comparisons but cannot supply that missing original-object verification.

## Privacy and sharing decisions still open

- **Author/committer identity:** original Git history may disclose names, email addresses, timestamps and signatures, even when working files are sanitized. Do not publish `.git`, a mirror or original history without owner review. Redacting history changes commit IDs; preserve the private original and explain any public-copy relationship.
- **Account links:** exact files flagged below reveal the current GitHub owner/repository. These may be necessary for registration provenance, but are an identity decision. Do not redact original frozen evidence in place; any sanitized excerpt must be a separately labeled derivative with its own hash.
- **Local paths/secrets:** the initial tracked-text scan found owner-account links but no matching personal Windows user paths or email-address patterns. This limited pattern scan is not a complete secret/privacy certification. Ignored diagnostics, receipts/access copies, JUnit, caches and Git metadata require separate review and are not proposed for direct publication.
- **Code license:** no license file/grant is chosen. Review ownership and third-party dependencies/notices before selecting one. Dependency locks identify packages; they do not grant rights to market datasets or generated output.
- **Derived market output:** aggregate metrics, figures, correlations, fitted coefficients/thresholds and dashboard screenshots are derived from Binance data. Their non-commercial/public-display, attribution, notice and redistribution conditions **still require verification** against the applicable captured/current source terms. Technical availability and this inventory are not permission. No raw candle archive or daily time series is proposed.
- **Screenshot:** the original M6/source-only review found no existing capture; that historical record remains unchanged. The later owner-authorized private numerical CI produced three [actual preview captures](images/numerical-ci/README.md), visually checked for identity/path/browser details and carrying the data notice. This does not authorize public/commercial release. Saved forecast plots are not substituted for dashboard screenshots.

## Git history identity audit, 2026-11-20

An actual `git log --all` inspection of the local repository at **`d8a2556f9ef0d9916428490d0f75310e82172113`** covers **eight reachable commits**. It finds **one distinct author name, one distinct author email, one distinct committer name and one distinct committer email**. The author and committer identities match in all eight commits. The address is neither classified as a GitHub `users.noreply.github.com` address nor an example-domain placeholder by this check. The underlying name/address is intentionally not repeated here.

This is material exposure: public original-history publication would reveal both author and committer fields and their timestamps, even if every current Markdown/code file is sanitized. A source ZIP excludes `.git` but original GitHub commit pages/links can still disclose identities to anyone given access. Frozen snapshot bytes do not themselves include Git-object author headers; original commit/timing verification and privacy are distinct decisions.

The owner must review consent for the actual identity, commit messages/trailers, signatures, notes and any remote PR/release metadata before history is made public. The counts above cover the author/committer headers, not a claim that every possible metadata channel is sanitized. Options remain private-original reviewer access or a clearly labeled later public copy with separately reviewed history. No author rewriting, force push, email replacement or public exposure is performed. Rewriting identities would change commit IDs and must never be passed off as the original registered commit.

## Small summary and verification candidates

`docs/results-summary.json` contains only aggregate 2025/2026 metrics, sample counts, intervals and caution labels, derived from accepted local outputs. It includes neither prices nor per-day losses/forecasts and carries owner-review status. Its sharing terms remain pending. `docs/auditability.md` is the compact verification record; full JUnit/logs remain local to avoid accidental machine/user-path disclosure. Dashboard digest manifests contain hashes, not raw observations, but can fingerprint private evidence and require provenance/identity review.

## File-by-file proposed inventory

This table enumerates every current tracked file and local candidate source/document file. **Candidate** means suitable to consider, never permission or a publication instruction. Original frozen copies must retain exact bytes/hashes. Generated/ignored exclusions follow the table.

| File | Proposed handling | Required review / limits |
| --- | --- | --- |
| `.github/workflows/clean-checkout.yml` | Owner-authorized private manual CI | Explicit checkout ref, full history, source-only tests; no public release or deployment |
| `.gitattributes` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `.gitignore` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `.python-version` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `README.md` | Documentation candidate | Code/content license, source attribution and identity review; owner account link |
| `audit/__init__.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `audit/__main__.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `audit/verification.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `configs/m1.toml` | Configuration/checksum metadata candidate | Preserve registered copies; metadata/notice review |
| `configs/m2.toml` | Configuration/checksum metadata candidate | Preserve registered copies; metadata/notice review |
| `configs/m3.toml` | Configuration/checksum metadata candidate | Preserve registered copies; metadata/notice review |
| `configs/m4.toml` | Configuration/checksum metadata candidate | Preserve registered copies; metadata/notice review |
| `configs/m5.toml` | Configuration/checksum metadata candidate | Preserve registered copies; metadata/notice review |
| `configs/next-evaluation.toml` | Configuration/checksum metadata candidate | Preserve registered copies; metadata/notice review |
| `configs/source-checksums.json` | Configuration/checksum metadata candidate | Preserve registered copies; metadata/notice review |
| `conftest.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `dashboard/.streamlit/config.toml` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `dashboard/README.md` | Documentation candidate | Code/content license, source attribution and identity review; owner account link |
| `dashboard/app.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `dashboard/artifacts.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `dashboard/charts.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `dashboard/correlations.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `dashboard/evidence.json` | Small summary/hash candidate | Derived-output sharing terms and provenance/identity review |
| `dashboard/holdout-evidence.json` | Small summary/hash candidate | Derived-output sharing terms and provenance/identity review |
| `dashboard/holdout.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied; owner account link |
| `dashboard/pyproject.toml` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `dashboard/run.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `dashboard/style.css` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `dashboard/uv.lock` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `data/.gitkeep` | Empty placeholder candidate | No observations included |
| `docs/2026-holdout-results.md` | Written findings candidate | Derived-result/display terms, attribution and privacy; owner account link |
| `docs/auditability.md` | Documentation candidate | Code/content license, source attribution and identity review |
| `docs/ci/README.md` | Private manual CI instructions | Workflow definition and source ref distinguished; actual runs recorded separately |
| `docs/ci/clean-checkout.yml.example` | Inactive workflow example | Outside .github/workflows; enabling requires separate approval |
| `docs/ci-results.json` | Small CI verification record | Actual run URLs, source/workflow SHAs and non-personal runner metadata; private repository identity links |
| `docs/final-test-protocol.md` | Documentation candidate | Code/content license, source attribution and identity review |
| `docs/holdout-runner.md` | Documentation candidate | Code/content license, source attribution and identity review |
| `docs/improvement-1-results.md` | Written findings candidate | Derived-result/display terms, attribution and privacy |
| `docs/m1-results.md` | Written findings candidate | Derived-result/display terms, attribution and privacy |
| `docs/m2-results.md` | Written findings candidate | Derived-result/display terms, attribution and privacy |
| `docs/m3-results.md` | Written findings candidate | Derived-result/display terms, attribution and privacy |
| `docs/m4-results.md` | Written findings candidate | Derived-result/display terms, attribution and privacy |
| `docs/m5-results.md` | Written findings candidate | Derived-result/display terms, attribution and privacy |
| `docs/m6-results.md` | Written findings candidate | Derived-result/display terms, attribution and privacy |
| `docs/methodology.md` | Documentation candidate | Code/content license, source attribution and identity review |
| `docs/next-evaluation-protocol.md` | Documentation candidate | Code/content license, source attribution and identity review |
| `docs/next-evaluation-registration.md` | Documentation candidate | Code/content license, source attribution and identity review; owner account link |
| `docs/publication-check.md` | Documentation candidate | Code/content license, source attribution and identity review |
| `docs/publication-inventory.md` | Documentation candidate | Code/content license, source attribution and identity review |
| `docs/reproduction.md` | Documentation candidate | Code/content license, source attribution and identity review; owner account link |
| `docs/review3-verification.md` | Verification attempt and gaps | Exact-commit installation blocked; do not present historical passes as a new execution |
| `docs/requirements.md` | Documentation candidate | Code/content license, source attribution and identity review |
| `docs/results-summary.json` | Small summary/hash candidate | Derived-output sharing terms and provenance/identity review |
| `docs/roadmap.md` | Documentation candidate | Code/content license, source attribution and identity review |
| `notebooks/.gitkeep` | Empty placeholder candidate | No observations included |
| `protocols/additional-holdout-2026-20261117T104405965421Z/bundle.sha256` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/configs/m5.toml` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/configs/next-evaluation.toml` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/configs/source-checksums.json` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/docs/holdout-runner.md` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/docs/next-evaluation-protocol.md` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/docs/next-evaluation-registration.md` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place; owner account link |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/protocols/m5-20261105T095723703934Z/final-test-protocol.md` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/protocols/m5-20261105T095723703934Z/m5.toml` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/protocols/m5-20261105T095723703934Z/methodology.md` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/protocols/m5-20261105T095723703934Z/models.json` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/protocols/m5-20261105T095723703934Z/models.sha256` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/protocols/m5-20261105T095723703934Z/protocol.json` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/protocols/m5-20261105T095723703934Z/protocol.sha256` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/pyproject.toml` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/scripts/build_training_correlations.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/scripts/evaluate_2026_holdout.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/scripts/holdout_registration.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place; owner account link |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/scripts/probe_pilot_gaps.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/scripts/rebuild_dashboard_artifacts.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/__init__.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/__main__.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/acquisition.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/baselines.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/comparison.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/config.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/evaluation.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/exploration.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/har.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/m2.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/m3.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/m4.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/m5.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/pipeline.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/quality.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/schemas.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/src/eth_volatility_lab/tree.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/conftest.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_acquisition.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_comparison.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_correlations.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_dashboard.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_ewma.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_forecasts.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_gates.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_har.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_holdout_runner.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_m3_contract.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_m4_contract.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_m5.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_quality.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_reconstruction.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/tests/test_tree.py` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/files/uv.lock` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/receipt.json` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place; owner account link |
| `protocols/additional-holdout-2026-20261117T104405965421Z/registration.json` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/additional-holdout-2026-20261117T104405965421Z/registration.sha256` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/m5-20261105T095723703934Z/final-test-protocol.md` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/m5-20261105T095723703934Z/m5.toml` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/m5-20261105T095723703934Z/methodology.md` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/m5-20261105T095723703934Z/models.json` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/m5-20261105T095723703934Z/models.sha256` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/m5-20261105T095723703934Z/protocol.json` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `protocols/m5-20261105T095723703934Z/protocol.sha256` | Original evidence candidate; preserve bytes | Protocol/derived metadata, privacy and notices; never redact in place |
| `pyproject.toml` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `reports/.gitkeep` | Empty placeholder candidate | No observations included |
| `scripts/bootstrap.ps1` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `scripts/build_training_correlations.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `scripts/evaluate_2026_holdout.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `scripts/holdout_registration.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied; owner account link |
| `scripts/probe_pilot_gaps.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `scripts/rebuild_dashboard_artifacts.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/__init__.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/__main__.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/acquisition.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/baselines.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/comparison.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/config.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/evaluation.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/exploration.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/har.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/m2.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/m3.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/m4.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/m5.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/pipeline.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/quality.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/schemas.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `src/eth_volatility_lab/tree.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/.gitkeep` | Empty placeholder candidate | No observations included |
| `tests/audit/test_verification.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/conftest.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/dashboard_holdout/test_holdout_view.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_acquisition.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_comparison.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_correlations.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_dashboard.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_ewma.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_forecasts.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_gates.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_har.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_holdout_runner.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_m3_contract.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_m4_contract.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_m5.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_quality.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_reconstruction.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `tests/test_tree.py` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |
| `uv.lock` | Code/configuration/test candidate | Code license, ownership and dependency notices; no data grant implied |


## Explicitly not proposed for direct publication

| Local path / material | Handling | Reason |
| --- | --- | --- |
| `data/raw/**` (including all ten 2026 monthly ZIPs) | Exclude | Raw market observations; no redistribution decision |
| `data/processed/**` | Exclude | Candle/RV/features and accepted-history artifacts; data-derived series |
| `reports/**` except empty `.gitkeep` | Exclude bulk originals | Per-day predictions/losses, numerical draws, logs and machine-specific metadata; select sanitized aggregates only after terms review |
| `reports/m5-final/final_forecasts_and_losses.png` and other research plots | Hold for separate review | Derived time-series/display terms; not a dashboard screenshot |
| `reports/holdout-access/**` and ignored registration-receipt copies | Hold for separate review | Local provenance/paths; use versioned original receipt selectively, with identity review |
| `.cache/**`, `.venv/**`, `.python/**`, package caches | Exclude | Environment/generated bulk and potential host details |
| `.env*`, credentials, tokens, private keys | Exclude | Secrets; only placeholder-only examples could be considered if introduced |
| `.git/**` / original history export | Hold | Author/committer/email/signature/privacy review; do not make private history public by accident |
| Public release of dashboard screenshots | Not approved | Three private preview captures are now available; public/commercial rights and owner review remain separate |

## Owner decisions before any publication

### Private numerical CI addition (2026-11-20)

The owner authorized one-off private M4/M5 reproduction and private CI upload of sanitized summaries/logs and actual screenshots. [The bounded terms review](ci/numerical-reproduction.md#data-use-review) applies CC BY-NC-SA 4.0 attribution/share-alike conditions to these data-derived outputs. This does not authorize public release, promotional/commercial hosting, a software license or exposing original history. Earlier screenshot-pending statements describe the earlier source-only review; the numerical CI execution record supersedes them only when a real capture succeeds.

| Path | Material | Private CI / later-public handling |
| --- | --- | --- |
| `.github/workflows/numerical-reproduction.yml` | Manual exact-SHA workflow | Private execution authorized; owner/account links need public review |
| `ci/__init__.py`, `ci/numerical_reproduction.py`, `ci/capture_dashboard.mjs` | Verification and real-browser code | No market series; software licensing decision remains open |
| `ci/aggregate-reference.json`, `ci/correlation-reference.json` | Small aggregate references with source hashes | Derived summaries; attribution/NC-SA notice applies, no daily series |
| `ci/report-reference.json` | Complete original report projections, retaining numeric lexemes and bound to original report hashes | Aggregate metrics, interval/count/configuration metadata; no raw observations or prediction series; derived-output notice applies |
| `dashboard/reconstructed.py`, updated `dashboard/app.py`, `tests/numerical_ci/test_preview.py` | Explicit reconstruction-preview loader, warning and isolation contracts | Original exact loader/evidence unchanged; software-license decision remains separate |
| `ci/terms-review.json`, `ci/DATA_NOTICE.md` | Terms provenance and notices | Preserve attribution and scope; not a software license |
| `tests/numerical_ci/test_guards.py`, `tests/numerical_ci/test_reconstructed_metrics.py` | Synthetic guards and optional reconstruction contracts | No market observations embedded |
| `docs/ci/numerical-reproduction.md` | Commands, conditions and actual run record | Account/run links; review before public release |
| Private CI `NOTICE.md`, `summary.json`, `run.log`, `manifest.json` | Allowlisted sanitized evidence | Seven-day private retention; no blanket publication authorization |
| Private CI `screenshots/{final-evaluation,forecast-explorer,correlations}.png` | Actual app captures, if successful | Derived display; no browser chrome; inspect before sharing publicly |
| `docs/numerical-ci-results.json` | Sanitized private-run summary, all 370 floating report differences, hashes, counts and browser checks | No raw observations/prediction tables; derived-output notice applies |
| `docs/images/numerical-ci/{final-evaluation,forecast-explorer,correlations}.png` | Visually reviewed real Linux reconstruction-preview captures | Warning retained, no visible personal/browser details; private inclusion authorized; public/commercial use remains separate |
| `docs/images/numerical-ci/README.md`, `docs/images/numerical-ci/NOTICE.md` | Capture/run/byte provenance and attribution conditions | Preserve notices and distinguish preview from original exact acceptance |
| `docs/numerical-ci-results-20261121.json`, `docs/numerical-ci-repeat-check-20261121.json` | New sanitized summary and 11-object canonical cross-run comparison | Original results retained; scalar summaries/hashes only, no daily data |
| `docs/images/numerical-ci-20261121/{final-evaluation,forecast-explorer,correlations}.png` | Three visually reviewed repeat-run screenshots | Independent-preview warning retained; private inclusion only, derived-output conditions apply |
| `docs/images/numerical-ci-20261121/README.md`, `docs/images/numerical-ci-20261121/NOTICE.md` | Fresh capture provenance and attribution conditions | No new public/software-license authorization |
| `ci/original-reference.json` | Original file hashes/schemas/keys and explicit provenance limits | Metadata only; no daily values; no backdated independent registration claim |
| `ci/build_original_bundle.py`, `ci/compare_originals.py`, `ci/rebuild_capture.py`, `dashboard/portable.py`, `tests/numerical_ci/test_cells.py` | Local copy/compare/capture tools and synthetic tests | No market observations embedded; authenticated original-bound numerical acceptance with legacy strict option |
| `docs/original-cell-diagnosis.md`, `docs/numerical-comparison.md`, `docs/original-cell-windows-results-20261122.json` | Historical diagnosis, predeclared policy and summarized actual local comparisons | Windows results separated from the subsequently completed Linux verification below |
| `.cache/original-reference-20261122.zip`, `.cache/original-reference/**` | Original derived tables/reports and copied canonical JSON | Owner approved the fixed private draft copy on 2026-11-22 and publishing only that release inside the private repository on 2026-11-23; never Git-tracked or included in job-output uploads; no public authorization |
| `docs/original-byte-metadata-check-20261122.json` | Eight Boolean byte-identity checks after in-memory execution-time restoration | Diagnostic summary only; no original values/tables or replaced reference hashes |

Choose whether the GitHub identity/original history may be exposed; choose a code/content license after ownership/dependency review; establish the applicable derived-output/display terms and notices; select exact evidence and any later screenshot; decide whether reviewers receive private-original access or a clearly labeled later public copy. No default approval is inferred from this preparation.

## Completed original-cell review additions (private only)

| Path | Included material | Scope and review |
| --- | --- | --- |
| `docs/original-cell-linux-diagnostic-20261123.json` | First full per-column Linux diagnostic, including old strict-guard failure | Aggregated maxima/top-three keys, no full prediction tables; derived-output notice applies |
| `docs/original-cell-linux-results-20261123.json` | Successful original-bound comparison, per-column maxima/counts/limited example date keys, report changes, tests/browser provenance | Private summary authorized; no market archives, original ZIP or series tables; public sharing remains separate |
| `docs/images/original-cell-ci-20261123/{final-evaluation,forecast-explorer,correlations}.png` | Three real normal-app Linux captures, visually reviewed | No visible personal/account details; contains derived displays, subject to NOTICE and separate public/commercial review |
| `docs/images/original-cell-ci-20261123/{README,NOTICE}.md` | Exact source/run/hash provenance, attribution and conditions | Preserve both documents with any approved copies |
| `dashboard/artifacts.py`, `dashboard/portable.py`, `tests/numerical_ci/test_active_verifier.py` | Active provenance/cell checks, cache invalidation and synthetic/temporary-copy tests | No embedded market observations; original evidence manifest and frozen research sources unchanged |
| Private release `numerical-reference-20261122`, asset `original-reference-20261122.zip` | Exactly one separately approved, checksum-pinned ZIP | Published only inside the still-private repository; not a public release or a new pre-outcome registration; do not include in job-output uploads |

Original author/committer identity and broader publication/licensing decisions elsewhere in this inventory remain unchanged. Read-only workflow permissions are retained.

## Tracked files added after the last inventory review (listed 2026-11-28)

These tracked files were not yet listed above. Listing them is **not** an approval to publish them; each needs the same owner review as the rest of this inventory.

| Path | Material | Proposed handling |
| --- | --- | --- |
| `README.md` (current version), `docs/README.md`, `docs/reproduction-status.md`, `docs/project-history.md` | Portfolio overview, documentation index, reproduction-status summary and the milestone history moved out of the README | Authored text quoting aggregate metrics already reported elsewhere; no daily series. Aggregate figures and screenshots are derived from Binance data, so the derived-output notice applies; owner/account links need public review |
| `ci/fetch_originals.py`, `tests/numerical_ci/test_fetch_originals.py` | Fetcher for the owner-approved private original-reference asset, with checksum/scope guard tests | No market data; names the private release and repository, so account/identity review applies; software-license decision remains open |
| `ci/check_summary_conclusions.py` | Checks aggregate Linux conclusions against approved score summaries | No market data; software-license decision remains open |
| `docs/original-cell-linux-status-20261122.json` | Earlier Linux run status: environment, canonical checks, aggregate and report-level differences | Aggregate diagnostic values and run links only, no daily dates or prediction tables; derived-output notice applies |
| `docs/original-cell-linux-conclusions-20261122.json` | Stage-by-stage conclusions of the same run | No numeric market values; run link needs account review |

The repository remains private. No visibility, license, release or hosting decision is made by this listing.
