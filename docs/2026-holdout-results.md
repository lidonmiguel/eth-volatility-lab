# Registered January-October 2026 historical holdout

Executed **2026-11-17** under the unchanged [finalized protocol](next-evaluation-protocol.md). This is an **additional historical holdout**, not prospective forecasting or a replacement for the original 2025 M5 test. HAR meets the prespecified primary QLIKE replication criterion against persistence. Secondary volatility MAE is worse, and the ten-date influence sensitivity has an interval crossing zero. No model, setting, exclusion threshold or inference rule changed after registration.

## Registration before access

- Registration ID: `additional-holdout-2026-20261117T104405965421Z`.
- [Private GitHub registration release](https://github.com/lidonmiguel/eth-volatility-lab/releases/tag/additional-holdout-2026-20261117T104405965421Z).
- [Registration commit](https://github.com/lidonmiguel/eth-volatility-lab/commit/eaf54bce09f56f55ef10e90189821be5114159b6): `eaf54bce09f56f55ef10e90189821be5114159b6`.
- Reviewed source commit: `1ab32eda5b5727accd9d3c9f074995d5b86e4558`.
- [Versioned manifest](../protocols/additional-holdout-2026-20261117T104405965421Z/registration.json) and [verified receipt](../protocols/additional-holdout-2026-20261117T104405965421Z/receipt.json).
- Manifest SHA-256: `0a4e3d5a53e424167e85fd7610f54fc28bd461a0a27893859730f26b92f1ac8b`.
- Published ZIP SHA-256: `08b219ef95ac8690b7e8d2d279613003b3d9071b7ab2b33c7e2d320287280984`.

The source was committed cleanly before preparing the publishable package. All **53 snapshot files**, the manifest and its companion were reviewed against the Git index byte for byte. Accepted pre-2026 data were represented by four hashes only. Raw observations, generated reports/ZIPs, caches, environments and secrets were excluded from Git. The package was published exclusively in the existing private repository; no public destination was used.

Live authenticated verification resolved the registration tag to the registration commit, downloaded the release asset and checked its ZIP/manifest/file hashes. GitHub's independent publication timestamp is **2026-11-17 10:44:53 UTC**; asset update was 10:44:52 UTC, so publication determines the effective registration time. The first-access marker is **10:45:32.853063 UTC**, after registration. Real mode repeated receipt verification before market access. GitHub releases remain editable service records, not an immutable third-party deposit; replacing the bytes/time would invalidate this receipt. The frozen protocol/configuration/execution files and original registration tag remain unchanged.

## Coverage, quality and temporal audit

Targets are **2026-01-01 through 2026-10-31 inclusive**, 304 UTC days. All ten monthly Binance spot ETHUSDT five-minute archives match their published SHA-256 checksums. Explicit **microsecond** parsing maps the first raw open `1767225600000000` to 2026-01-01 00:00 UTC and the last `1793490900000000` to 2026-10-31 23:55 UTC. The unit ledger records every archive's raw and normalized bounds.

- **87,552 new candles**, plus the accepted 2025-12-31 23:55 UTC anchor: 87,553 checked rows.
- **304 valid targets and 304 common scored dates**, exceeding the frozen 289-valid/274-common requirements; **zero exclusions**.
- Zero missing slots, exact/conflicting duplicates, invalid source rows, invalid observed slots or zero-volume slots; the saved issue table is empty. Each target has 288 adjacent five-minute returns.
- Each model issues 304 forecasts and has 304 own-scorable dates. Persistence's intrinsic eligibility remains one prior valid day; the comparison uses the shared 30-calendar-day requirement.
- Accepted December observations supply initial returns/features and causal EWMA state. Every forecast obeys the logical **00:00 UTC cutoff**; the documented nominal 00:05 processing delay and actual retrospective execution time are distinct.
- Exactly **ten expanding monthly HAR refits**, January 1 through October 1. Completed training labels end no later than each origin. Training rows increase from 1,805 to 2,078; first/last targets are December 31, 2025 / September 30, 2026. All standardized designs have rank four, condition numbers 2.464196-2.498561, zero fitting failures and zero forecast clipping. Persistence/EWMA also need no clipping.

Acquisition used 21 market/terms requests (ten ZIP/checksum pairs and one terms snapshot). Data/cache paths are separate from M5. Full provenance is in `data/processed/holdout-2026-registered/inputs.json`, `timestamp_units.parquet`, `daily_quality.parquet` and `bar_issues.parquet`.

## Primary and secondary results

QLIKE is **`log(h) + y/h`** on daily variance, lower is better; negative levels are valid. Daily-volatility MAE is in **percentage points**, not percent relative error. All rows below use the same **304 full / 304 bootstrap-supported dates**. All common dates belong to complete seven-day blocks, so full and supported values coincide; there is no hidden sample loss. There are 298 admissible overlapping seven-day blocks.

| Model | Full QLIKE | Supported QLIKE | Full volatility MAE (pp) | Supported MAE (pp) |
| --- | ---: | ---: | ---: | ---: |
| Persistence | -5.982354226 | -5.982354226 | 0.730128691 | 0.730128691 |
| Frozen EWMA (0.80) | -6.093633103 | -6.093633103 | 0.727216304 | 0.727216304 |
| HAR | -6.117896146 | -6.117896146 | 0.811552098 | 0.811552098 |

Paired differences are **HAR minus comparator**; negative favors HAR. Intervals use the frozen gap-aware seven-calendar-day moving-block percentile bootstrap, **2,000 replicates, seed 42**, common sampled indices and at least 20 candidate blocks.

| Contrast / metric | Full mean | Supported mean | 95% interval | Role |
| --- | ---: | ---: | --- | --- |
| HAR - persistence, QLIKE | -0.135541920 | -0.135541920 | [-0.243093724, -0.046097897] | Primary replication |
| HAR - persistence, volatility MAE (pp) | +0.081423407 | +0.081423407 | [+0.014355552, +0.161988214] | Secondary, exploratory |
| HAR - EWMA, QLIKE | -0.024263043 | -0.024263043 | [-0.126851216, +0.044853071] | Secondary, exploratory |
| HAR - EWMA, volatility MAE (pp) | +0.084335794 | +0.084335794 | [-0.006897492, +0.172153395] | Secondary, exploratory |

**Frozen primary criterion met:** both primary means are strictly below **-0.01**, and the available primary interval's upper bound is strictly below zero. This is the original M5 rule, including its supported-mean requirement; no additional sample-equality condition was imposed. The evidence supports replication of HAR's QLIKE improvement over persistence in this period. It **does not support a volatility-MAE improvement**: HAR's MAE is higher. The HAR/EWMA QLIKE interval spans zero, so that secondary comparison is inconclusive, not equivalence. Secondary intervals are exploratory and unadjusted for multiple comparisons.

## Prespecified influence sensitivities

Each scenario independently ranks the original 304 paired dates by descending absolute HAR-minus-persistence QLIKE difference, with ascending date breaking exact ties. It excludes five or ten total dates without refitting or changing forecasts. Blocks are rebuilt after deletion and never cross the resulting gaps. These outcome-selected analyses cannot replace or rescue the headline test.

| Deletion | Full / supported dates | Seven-day blocks | Contrast | Full QLIKE difference | Supported difference | Exploratory 95% interval |
| --- | --- | ---: | --- | ---: | ---: | --- |
| Top 5 | 299 / 298 | 268 | HAR - persistence | -0.037723954 | -0.040560158 | [-0.084505008, -0.008223695] |
| Top 5 | 299 / 298 | 268 | HAR - EWMA | +0.020299027 | +0.019164464 | [-0.022741173, +0.056137749] |
| Top 10 | 294 / 292 | 238 | HAR - persistence | -0.013577050 | -0.018080406 | [-0.064411968, +0.001391553] |
| Top 10 | 294 / 292 | 238 | HAR - EWMA | +0.023376832 | +0.020468500 | [-0.027646872, +0.051062168] |

The top five dates in rank order are **2026-08-19, 2026-01-02, 2026-01-25, 2026-08-30, 2026-02-23**. The next five are **2026-09-28, 2026-08-17, 2026-09-11, 2026-04-05, 2026-04-26**. All ten have negative primary differences and are retained in the headline. August 19 alone contributes -14.273670 to the sum of paired QLIKE differences; the improvement is concentrated in influential dates, rather than uniform daily superiority.

After top-five deletion, January 1 is retained in the full sample but unsupported because January 2 was removed. After top-ten deletion, August 18 is also unsupported between the August 17/19 removals. These one-day runs explain **299 versus 298** and **294 versus 292**, not new quality failures. All other retained dates have complete seven-day block support. The ten-date primary-contrast interval includes zero; a favorable uncertainty conclusion is therefore sensitive to these valid influential observations. MAE remains worse for HAR: full HAR-minus-persistence differences are +0.106604891 and +0.116828229 pp after five/ten deletion, respectively. Complete model MAE and secondary intervals remain in the saved tables.

## Verification and saved evidence

- Pre-registration full suite: **196 passed**, one benign already-imported-plugin warning, 18.20 seconds; JUnit `reports/holdout-runner-full-tests.xml`. Receipt rejection, cutoff, December/January alignment, gaps, monthly fitting and future-data invariance are covered by existing synthetic tests.
- Cached registered replay passed with **zero market requests and ten cache hits**. All **35 real-run Parquet tables** reproduce exactly except actual forecast execution timestamps. Independent GitHub receipt verification still requires network; `--offline` does not claim network-free provenance.
- Audited every fit label/cutoff, recalculated scores, verified source checksums, ranking and all block memberships/support sets. No implementation defect, protocol deviation or selective exclusion occurred during execution.
- All **222 original protected research/configuration/M4/M5 files** retain their hashes. M5 protocol SHA-256 remains `68a44d1938dd9ade329f6301ef44bb87093c58785609d50664ce322b93ae99ff`; its code fingerprint remains `e9209686d4b4aefaf35a3ac5ba9a71e85b608cef8e719782eea6b9fe2b34abf8`.

Generated evidence remains outside Git:

- `reports/holdout-2026-registered/report.json` (SHA-256 `fa873f105064d8dab8aaf230200d87c503bd3c35dd2e8683b04e19533b40356c`): coverage, decision, metrics and intervals.
- `sample_metrics.parquet`, `paired_intervals.parquet`, `paired_daily_losses.parquet`: full/support scores and daily contrasts.
- `influence_metrics.parquet`, `influence_intervals.parquet`, `exclude_*_{ranking,removed_dates}.parquet`, block/support/draw ledgers: exact sensitivities and sample differences.
- Three prediction tables plus `har_monthly_fits.parquet` and `har_training_rows.parquet`: saved causal forecasts and fitting audit.
- `reports/holdout-2026-registered-replay/`: independent cached replay.
- `reports/holdout-2026-verification.json`: post-run integrity/replay audit; `reports/holdout-access/<registration_id>.json`: first-access marker.

See [exact executed and replay commands](reproduction.md#registered-january-october-2026-historical-holdout). The original M5 dashboard headline remains the frozen 2025 result; the additional 2026 evaluation now has its own read-only view, described below. Findings concern one historical ETH/USDT venue/period, the fixed adaptive procedure and dependent saved losses. Intervals do not cover every model-selection, source-revision or estimation uncertainty. The 2026 period is now opened and cannot be presented as unseen again. No trading claim is made.

## Dashboard publication, 2026-11-17

The dashboard now has separately labeled **2025 final evaluation** (unchanged default) and **2026 historical holdout** views. The latter reads the existing registered report and four summary tables, validates numerical digests plus registration/receipt/configuration hashes, and presents the unchanged primary result, secondary MAE/EWMA caveats and five-/ten-date sensitivities. It does not calculate a new empirical result, refit models or contact external services. The original M5 numerical evidence manifest, root research files, frozen registration package/tag and release are preserved. Only a small new dashboard digest manifest is versioned; observations and bulk numerical outputs stay ignored.

Verification on the actual repository: **13 new tests passed in 2.60 seconds**, including exact source-score/interval comparisons, UTC dates, pp units, accepted cached replay, altered/missing artifacts, unsafe paths, both evaluation views under external socket/DNS blocking, independent 2026 loading and M5/registered-package integrity. The broader relevant dashboard/correlation/M5 checks also gave **65 passed in 8.19 seconds** (`reports/dashboard-2026-relevant-tests.xml`), with the benign warmed-plugin warning. Launch smoke on loopback port 18501 returned HTTP 200 for health and the holdout route; the temporary server was stopped. This is automated offline rendering/launch verification, not a new native-browser review or screenshot.

The expanded full-suite attempt in the opened working repository had **197 passed, one failed and 11 fixture errors**: the frozen registration tests call `prepare` against the real project root, and its existing 2026 raw cache now correctly blocks preparation of a new pre-access registration. No dashboard numerical/UI failure caused these errors. Instead of editing frozen tests, removing accepted data or bypassing the access guard, the unchanged full suite was run in an ignored isolated fixture workspace with the same source/dashboard bytes, accepted report summaries and required pre-2026 inputs, **without copying any raw market archive cache**. There **209 tests passed in 19.52 seconds**, with one benign already-imported-plugin warning. The new tests also pass directly against the real accepted outputs; copying fixture inputs does not claim a second unseen evaluation or independent registration.

JUnit/log artifacts remain ignored: `reports/dashboard-2026-tests.xml`, `reports/dashboard-2026-full-tests.xml` (the disclosed initial failure), `reports/dashboard-2026-isolated-full-tests.xml` and `reports/dashboard-2026-server-smoke.json`. [Artifact requirements and exact relevant test commands](reproduction.md#2026-dashboard-view-saved-artifacts-and-verification) explain the cache-dependent full-suite limitation. No model, setting, protocol, receipt or source observation was changed to make these presentation checks pass.


**Subsequent local auditability update:** the historical cache-dependent test limitation above is resolved by an active root test harness that supplies synthetic isolated paths to the unchanged frozen registration tests. The real cache and frozen source remain untouched. [Current regular/source-only results and byte-level checksum audit](auditability.md) supersede the workaround, without changing any empirical finding or original registration claim. [Publication inventory](publication-inventory.md) leaves sharing/license/privacy choices for owner review.
