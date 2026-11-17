"""Variance QLIKE, volatility MAE, coverage gates, and observed-outcome joins."""

import numpy as np
import pandas as pd


def score_arrays(observed, forecast):
    """M1 contract: log(h)+y/h, and volatility MAE in percentage points."""
    y, h = np.asarray(observed, dtype=float), np.asarray(forecast, dtype=float)
    if y.shape != h.shape or y.size == 0 or not np.isfinite(y).all() or not np.isfinite(h).all():
        raise ValueError("Scores require nonempty, equally shaped, finite arrays.")
    if (y < 0).any() or (h <= 0).any():
        raise ValueError("Realized variance must be nonnegative and forecasts strictly positive.")
    return np.log(h) + y / h, np.abs(100 * np.sqrt(y) - 100 * np.sqrt(h))


def normalized_qlike(observed, forecast):
    """Secondary diagnostic y/h-log(y/h)-1, defined only for positive y and h.

    M1's score equals this score plus log(y)+1. Thus paired loss differences
    and model rankings agree on identical strictly positive targets/forecasts.
    Do not replace or relabel the existing M1 score, or floor observed targets.
    """
    y, h = np.asarray(observed, dtype=float), np.asarray(forecast, dtype=float)
    score_arrays(y, h)
    if (y <= 0).any():
        raise ValueError("Normalized QLIKE requires strictly positive observed variance.")
    return y / h - (np.log(y) - np.log(h)) - 1


def join_outcomes(predictions, daily):
    if predictions["target_date"].duplicated().any() or daily["date"].duplicated().any():
        raise ValueError("Outcome joins require unique target dates.")
    result = predictions.merge(daily[["date", "rv", "valid_day", "reasons"]],
                               left_on="target_date", right_on="date", how="left", validate="one_to_one")
    result["valid_day"] = result["valid_day"].eq(True)
    result["persistence_scored"] = result["origin_eligible"] & result["valid_day"]
    result["common_scored"] = result["common_origin_eligible"] & result["persistence_scored"]
    result["qlike"] = np.nan
    result["absolute_volatility_error_pp"] = np.nan
    eligible = result["persistence_scored"]
    if eligible.any():
        qlike, mae = score_arrays(result.loc[eligible, "rv"], result.loc[eligible, "variance_forecast"])
        result.loc[eligible, "qlike"] = qlike
        result.loc[eligible, "absolute_volatility_error_pp"] = mae
    return result


def coverage_gates(daily, scored, config):
    period = config.period
    study = daily[daily["date"].between(pd.Timestamp(period.start, tz="UTC"), pd.Timestamp(period.end, tz="UTC"))]
    annual = []
    for year, group in study.groupby(study["date"].dt.year):
        fraction = float(group["valid_day"].mean())
        annual.append({"year": int(year), "calendar_days": len(group), "valid_days": int(group["valid_day"].sum()),
                       "valid_fraction": fraction, "passed": fraction >= config.minimum_valid_day_fraction})
    evaluation = []
    for year, group in scored.groupby(scored["target_date"].dt.year):
        fraction = float(group["common_scored"].mean())
        technical_pilot = config.mode == "pilot"
        passed = (int(group["common_scored"].sum()) >= config.pilot_minimum_scored_days
                  if technical_pilot else fraction >= config.minimum_common_fraction)
        evaluation.append({"year": int(year), "calendar_days": len(group),
                           "common_scored_days": int(group["common_scored"].sum()), "common_fraction": fraction,
                           "gate_kind": "pilot_technical_minimum" if technical_pilot else "annual_validation_fraction",
                           "required": config.pilot_minimum_scored_days if technical_pilot else config.minimum_common_fraction,
                           "passed": passed})
    return {"annual_data": annual, "evaluation_common": evaluation,
            "passed": bool(annual and evaluation and all(row["passed"] for row in annual + evaluation))}


def metrics(scored):
    result = {}
    for name, selector in (("persistence_only", "persistence_scored"), ("common_30_day", "common_scored")):
        group = scored.loc[scored[selector]]
        if group.empty:
            raise ValueError("No eligible observations to score.")
        result[name] = {"n": len(group), "first_scored_date": group["target_date"].min().date().isoformat(),
                        "last_scored_date": group["target_date"].max().date().isoformat(),
                        "mean_qlike": float(group["qlike"].mean()),
                        "mae_volatility_percentage_points": float(group["absolute_volatility_error_pp"].mean()),
                        "forecast_floor_count": int(group["raw_variance_forecast"].lt(group["variance_forecast"]).sum())}
    result["by_year_common"] = [dict(year=int(year), **metrics_for_group(group))
                                for year, group in scored.loc[scored["common_scored"]].groupby(scored["target_date"].dt.year)]
    return result


def metrics_for_group(group):
    return {"n": len(group), "mean_qlike": float(group["qlike"].mean()),
            "mae_volatility_percentage_points": float(group["absolute_volatility_error_pp"].mean())}
