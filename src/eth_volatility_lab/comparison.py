"""Paired, calendar-aligned model comparison and dependence-aware uncertainty."""

import numpy as np
import pandas as pd

from .baselines import ewma
from .evaluation import normalized_qlike, score_arrays


def pair_forecasts(daily, persistence_forecasts, ewma_forecasts):
    left, right = persistence_forecasts, ewma_forecasts
    if left["target_date"].duplicated().any() or not left["target_date"].equals(right["target_date"]):
        raise ValueError("Both models must forecast the same unique target calendar.")
    if not left["common_origin_eligible"].equals(right["common_origin_eligible"]):
        raise ValueError("Models must share the declared calendar eligibility rule.")
    if daily["date"].duplicated().any():
        raise ValueError("Observed daily dates must be unique.")
    outcomes = daily.set_index("date").reindex(pd.DatetimeIndex(left["target_date"]))
    result = pd.DataFrame({
        "target_date": left["target_date"], "rv": outcomes["rv"].to_numpy(),
        "valid_target": outcomes["valid_day"].eq(True).to_numpy(),
        "common_origin_eligible": left["common_origin_eligible"],
        "persistence_forecast": left["variance_forecast"], "ewma_forecast": right["variance_forecast"],
    })
    common = result["common_origin_eligible"]
    for forecasts in (left, right):
        if not forecasts.loc[common, "origin_eligible"].all():
            raise ValueError("A model failed on an otherwise common eligible origin.")
        if not forecasts.loc[forecasts["origin_eligible"], "max_source_bar_end"].le(
            forecasts.loc[forecasts["origin_eligible"], "logical_cutoff"]
        ).all():
            raise ValueError("Future information detected in a forecast.")
    result["scored"] = common & result["valid_target"]
    result["exclusion"] = np.where(~result["valid_target"], "invalid_target_day",
        np.where(~common, "incomplete_preceding_30_calendar_days", ""))
    mask = result["scored"]
    if not mask.any():
        raise ValueError("The common sample is empty.")
    for model in ("persistence", "ewma"):
        result[f"{model}_qlike"] = np.nan
        result[f"{model}_mae_pp"] = np.nan
        result[f"{model}_normalized_qlike"] = np.nan
        qlike, mae = score_arrays(result.loc[mask, "rv"], result.loc[mask, f"{model}_forecast"])
        result.loc[mask, f"{model}_qlike"] = qlike
        result.loc[mask, f"{model}_mae_pp"] = mae
        positive = mask & result["rv"].gt(0)
        if positive.any():
            result.loc[positive, f"{model}_normalized_qlike"] = normalized_qlike(
                result.loc[positive, "rv"], result.loc[positive, f"{model}_forecast"])
    result["delta_qlike"] = result["ewma_qlike"] - result["persistence_qlike"]
    result["delta_mae_pp"] = result["ewma_mae_pp"] - result["persistence_mae_pp"]
    positive = mask & result["rv"].gt(0)
    if positive.any():
        np.testing.assert_allclose(result.loc[positive, "delta_qlike"],
            result.loc[positive, "ewma_normalized_qlike"] - result.loc[positive, "persistence_normalized_qlike"], atol=1e-12, rtol=1e-12)
    return result


def comparison_summary(paired):
    valid = paired.loc[paired["scored"]]
    rows = []
    groups = [("overall", valid), *[(str(year), group) for year, group in valid.groupby(valid["target_date"].dt.year)]]
    for period, group in groups:
        row = {"period": period, "n": len(group), "first_date": str(group["target_date"].min().date()),
               "last_date": str(group["target_date"].max().date()), "positive_target_n": int(group["rv"].gt(0).sum())}
        for column in ("persistence_qlike", "ewma_qlike", "persistence_mae_pp", "ewma_mae_pp",
                       "persistence_normalized_qlike", "ewma_normalized_qlike", "delta_qlike", "delta_mae_pp"):
            row[column] = float(group[column].mean()) if group[column].notna().any() else None
        rows.append(row)
    return pd.DataFrame(rows)


def select_training_decay(daily, candidates, start, end, floor, tolerance=1e-10):
    """Use only chronological 2021-2022 targets, with earlier causal history."""
    from .baselines import persistence

    start, end = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    if start != pd.Timestamp("2021-01-01", tz="UTC") or end != pd.Timestamp("2022-12-31", tz="UTC"):
        raise ValueError("Decay selection is confined to the predeclared 2021-2022 training subperiod.")
    history = daily.loc[daily["date"].le(end)].copy()
    benchmark = persistence(history, start, end, floor)
    rows = []
    for decay in candidates:
        predicted = ewma(history, start, end, decay, floor)
        paired = pair_forecasts(history, benchmark, predicted)
        summary = comparison_summary(paired).iloc[0]
        rows.append({"decay": decay, "n": int(summary["n"]),
                     "mean_qlike_logh_y_over_h": float(summary["ewma_qlike"]),
                     "mae_volatility_percentage_points": float(summary["ewma_mae_pp"])})
    table = pd.DataFrame(rows)
    if table["n"].nunique() != 1:
        raise ValueError("All decay candidates must use identical eligible dates.")
    minimum = table["mean_qlike_logh_y_over_h"].min()
    chosen = table.loc[table["mean_qlike_logh_y_over_h"].le(minimum + tolerance)].iloc[0]
    return float(chosen["decay"]), table


def calendar_blocks(dates, length):
    dates = pd.DatetimeIndex(dates)
    if length < 1 or dates.has_duplicates or not dates.is_monotonic_increasing:
        raise ValueError("Blocks require positive length and unique sorted dates.")
    starts, positions = [], []
    for start in range(len(dates) - length + 1):
        end = start + length - 1
        if dates[end] - dates[start] == pd.Timedelta(days=length - 1):
            starts.append(dates[start])
            positions.append(np.arange(start, start + length))
    return pd.DatetimeIndex(starts), np.asarray(positions, dtype=int).reshape(-1, length)


def paired_block_bootstrap(paired, length=7, replicates=2000, seed=42):
    valid = paired.loc[paired["scored"]].sort_values("target_date").reset_index(drop=True)
    if replicates < 2:
        raise ValueError("At least two bootstrap replicates are required.")
    starts, positions = calendar_blocks(valid["target_date"], length)
    if len(positions) < 20:
        raise ValueError("Fewer than 20 distinct contiguous blocks; interval unavailable.")
    covered = np.unique(positions)
    n = len(covered)
    rng = np.random.default_rng(seed)
    sampled_blocks = rng.integers(len(positions), size=(replicates, int(np.ceil(n / length))))
    indices = positions[sampled_blocks].reshape(replicates, -1)[:, :n]
    rows, draws = [], {}
    for column in ("delta_qlike", "delta_mae_pp"):
        values = valid[column].to_numpy()
        if not np.isfinite(values).all():
            raise ValueError("Paired loss differences must be finite.")
        means = values[indices].mean(axis=1)
        low, high = np.quantile(means, [0.025, 0.975])
        rows.append({"loss_difference": column, "block_days": length, "seed": seed, "replicates": replicates,
                     "candidate_blocks": len(positions), "covered_n": n, "common_n": len(valid),
                     "covered_mean": float(values[covered].mean()), "full_mean": float(values.mean()),
                     "ci_low": float(low), "ci_high": float(high)})
        draws[column] = means
    return pd.DataFrame(rows), pd.DataFrame(draws), pd.DataFrame({"block_start": starts, "block_days": length}), valid.loc[covered, ["target_date"]]
