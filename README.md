# ETH Volatility Lab

A planned reproducible study of **next UTC calendar-day ETH volatility** using five-minute price and volume data from one spot exchange.

**Research question:** Can we forecast next-day ETH volatility more accurately than simple recent-volatility baselines?

## Current status

**Planning and feasibility research only, updated 2026-11-04.** This repository contains a minimal Python package scaffold and an implementation plan. Acquisition, quality checks, features, models, evaluation, and the application are not implemented. There are no market datasets, predictions, or performance results. The package configuration intentionally has no research dependencies yet.

## Recommended design

- Market: Binance spot **ETH/USDT**, subject to the access and data-use conditions in the requirements. These are USDT-quoted results, not ETH/USD results.
- Target dates: **2020-01-01 through 2025-12-31**, with December 2019 warm-up and its preceding close.
- One forecast per UTC day, using only information through the preceding completed day. Model daily realized variance; display `100 * sqrt(variance)` as unannualized daily volatility in percent.
- Compare persistence, daily EWMA, HAR with 1/7/30-calendar-day windows, and one histogram gradient boosting regressor.
- Initial training: 2020-2022; chronological development validation: 2023-2024; final untouched evaluation: 2025. Use daily predictions and monthly expanding-window refits.
- Primary metric: QLIKE on variance. Complementary metric: MAE of daily volatility in percentage points. Quantify paired comparison uncertainty with temporal blocks; favor simpler models when improvement is negligible or uncertain.

This is historical research, with a future interactive application reading saved predictions. It excludes news analysis, price-direction prediction, trading recommendations, and live trading. The methodology specifies exact timing, availability assumptions, missing-data policies, and scoring.

## Plan documents

- [Roadmap](docs/roadmap.md): ordered milestones, dependencies, meaningful tests, acceptance criteria, and the exact first implementation task.
- [Requirements and feasibility](docs/requirements.md): official sources checked on 2026-11-04, source comparison, recommended stack, resource estimates, and unresolved access conditions.
- [Methodology](docs/methodology.md): UTC returns/target alignment, leakage prevention, model definitions, temporal evaluation, metrics, and uncertainty.

## Repository layout

```text
docs/                     Research design and implementation plan
src/eth_volatility_lab/    Python package scaffold
notebooks/                Future development-only exploration
tests/                    Future synthetic fixtures and pipeline checks
data/                     Local data and derived tables; ignored by Git
reports/                  Generated outputs; ignored by Git
```

The scaffold requires Python >=3.11. Dependency selection is a plan, not an installed environment. Installation and execution instructions will be added and verified in M1. No API secrets are needed for the recommended public archive workflow, so no `.env.example` is required.

## Next step

Implement **M1: acquisition, quality checks, realized variance, and persistence**, starting with synthetic boundary/gap fixtures and a small historical pilot. Do not add EWMA, HAR, the tree model, or the application until this pipeline passes its acceptance criteria. See the [M1 specification](docs/roadmap.md#m1-acquisition-quality-realized-variance-and-persistence).
