# Published derived data: notice and licence

The files listed below are the only generated outputs committed to this repository. They let the public, read-only dashboard run without downloading market data. Everything else under `reports/` stays local and ignored by Git.

**Source.** Derived from Binance Vision public archives of Binance spot ETH/USDT five-minute klines (<https://data.binance.vision/>, <https://github.com/binance/binance-public-data>). No raw archive or five-minute candle is included.

**Licence.** These dataset-derived files, and the figures and tables the dashboard draws from them, are licensed under **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International** (<https://creativecommons.org/licenses/by-nc-sa/4.0/>), as required by the [Binance Vision Dataset Terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md) (version 1.0, last updated 2026-08-26).

**Changes made.** Five-minute returns were aggregated by this project into daily realized variance; the files hold that series, model forecasts, losses, bootstrap intervals, correlation matrices and summary metrics computed from it.

**No endorsement.** Binance does not sponsor, endorse or approve this project. Nothing here is financial, investment or trading advice.

**Publication basis.** Publishing these files is the repository owner's own decision for a free, non-monetized portfolio. It is not a permission or confirmed interpretation from Binance; the open points are recorded in [`ci/terms-review.json`](../ci/terms-review.json) under `owner_publication_decision`. The project's software has no licence; this notice covers only the derived data.

## Files

| Run | Files |
| --- | --- |
| `m5-final/` (2025 final evaluation) | `report.json`, `paired_daily_losses.parquet`, `common_metrics.parquet`, `paired_block_intervals.parquet`, `har_predictions.parquet`, `persistence_predictions.parquet`, `extreme_subgroup_metrics.parquet` |
| `m4-validation-reviewed/` (2023–2024 development) | `report.json`, `common_metrics.parquet`, `paired_differences.parquet`, `paired_block_intervals.parquet` |
| `holdout-2026-registered/` (January–October 2026 holdout) | `report.json`, `sample_metrics.parquet`, `paired_intervals.parquet`, `influence_metrics.parquet`, `influence_intervals.parquet` |
| `har-training-correlations/` (2020–2022 training) | `report.json`, `report.sha256`, `sample.parquet`, `eligibility.parquet` |

These are the exact accepted bytes; the dashboard verifies them against `dashboard/evidence.json`, `dashboard/holdout-evidence.json` and the correlation checksums on load.
