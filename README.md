# ETH Volatility Lab

Research scaffold for forecasting ETH volatility over the next 24 hours from five-minute price and volume observations on a single exchange.

## Research question

Can a model using only past ETH price and volume improve next-day volatility forecasts over simple persistence and EWMA baselines under chronological out-of-sample evaluation?

## Scope

- One exchange and one liquid ETH spot pair; select and document the exchange, pair, sample dates, and data source before acquisition.
- Five-minute closed bars in UTC, using closing prices and traded volume.
- Forecast horizon: 24 hours (288 five-minute intervals).
- Research only: no trading execution, live service, or cross-exchange aggregation.

This initial repository contains no downloaded market data, implemented models, fitted parameters, or research results. No credentials are needed for the scaffold, so no `.env.example` is included.

## Planned methodology

Compute log returns from consecutive bar closes. Define the target realized variance at forecast time t as the sum of squared returns over the next 288 intervals. Its square root is the corresponding 24-hour realized volatility; do not annualize the primary target. Reject or explicitly handle missing intervals before constructing targets, and never fill gaps with future observations.

Compare four models on identical forecast origins:

| Model | Planned forecast |
| --- | --- |
| Persistence | Use the previous 24-hour realized variance for the next 24 hours. |
| EWMA | Exponentially weight past squared returns and aggregate the conditional variance forecast over 288 intervals. Select decay using past validation data only. |
| HAR | Regress future realized variance on lagged daily, weekly, and monthly realized-variance averages, using 1-, 7-, and 30-day windows for the continuous crypto market. |
| Tree-based model | Use one histogram gradient boosting regressor with lagged returns, realized-variance summaries, and volume summaries. Tune only within chronological training/validation windows. |

Keep forecasts on the variance scale for consistent comparison. Decide transformations and inverse transformations using training data only.

## Evaluation and leakage prevention

- Use chronological walk-forward evaluation with an expanding training window and successive held-out test blocks. Choose window sizes, refit frequency, and tuning budget before scoring. Never shuffle or use random cross-validation.
- At each forecast origin, use only closed bars already available. Features must be backward-looking; training labels must have their entire 24-hour horizon observed before fitting. Purge training origins whose target intervals overlap the next validation or test block, leaving a 24-hour horizon gap at boundaries where needed.
- Fit preprocessing, imputation, feature selection, and hyperparameter selection on training data only. Use chronological inner validation for tuning; keep the final test period untouched until the protocol is fixed.
- Start with daily forecast origins to avoid overlapping 24-hour test targets. If denser origins are explored later, disclose overlap and account for dependence in uncertainty estimates.
- Record source timestamps, bar completeness, duplicates, missing bars, dataset version, split boundaries, and model settings for reproducibility.

Primary metric: **QLIKE**, evaluated on realized variance y and positive variance forecast h as `y / h - log(y / h) - 1`. Predeclare a small positive floor and apply it consistently to targets and forecasts to make zero values well-defined; report the floor and its use. Lower is better.

Secondary metric: **MAE** on 24-hour volatility, `mean(abs(sqrt(y) - sqrt(h)))`, expressed in unannualized return units. Report both metrics for each model by walk-forward block and overall, with equal weighting across shared forecast origins. No performance claims are made at this stage.

## Layout

```text
src/eth_volatility_lab/  Python package
notebooks/          Exploratory notebooks
tests/              Future data and evaluation checks
data/               Local data, excluded from Git
reports/            Generated research outputs, excluded from Git
```

## Development

Requires Python 3.11 or newer. Create a virtual environment and install the package from the project root:

```shell
python -m venv .venv
python -m pip install -e .
```

Activate the environment using your shell's activation command before running the install. Runtime and research dependencies will be added when implementation starts.

## Roadmap

1. Freeze the exchange, pair, sample period, forecast origins, and evaluation protocol.
2. Add reproducible data acquisition and validation with provenance and gap checks.
3. Implement target construction and backward-looking features with leakage checks.
4. Implement persistence, EWMA, HAR, and the single tree-based model.
5. Run walk-forward experiments and report QLIKE and MAE with limitations and reproducible configuration.
