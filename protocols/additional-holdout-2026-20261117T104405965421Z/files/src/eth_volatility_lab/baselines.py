"""Causal daily persistence and EWMA forecasts, before joining future outcomes."""

import numpy as np
import pandas as pd


def persistence(daily, start, end, floor=1e-12, executed_at=None):
    indexed = daily.set_index("date").sort_index()
    if indexed.index.has_duplicates or not indexed.index.equals(pd.date_range(
        indexed.index.min(), indexed.index.max(), freq="D", tz="UTC"
    )):
        raise ValueError("Persistence requires a unique, complete daily calendar (invalid dates retained).")
    dates = pd.date_range(start, end, freq="D", tz="UTC")
    previous = indexed["rv"].shift(1).reindex(dates)
    available = indexed["valid_day"].shift(1, fill_value=False).reindex(dates, fill_value=False)
    common = indexed["valid_day"].rolling(30, min_periods=30).sum().shift(1).reindex(dates).eq(30)
    forecasts = pd.DataFrame({"target_date": dates, "raw_variance_forecast": previous.to_numpy()})
    forecasts["origin_eligible"] = available.to_numpy(dtype=bool)
    forecasts["common_origin_eligible"] = common.to_numpy(dtype=bool)
    forecasts.loc[~forecasts["origin_eligible"], "raw_variance_forecast"] = np.nan
    forecasts["variance_forecast"] = forecasts["raw_variance_forecast"].clip(lower=floor)
    forecasts["volatility_forecast_percent"] = 100 * np.sqrt(forecasts["variance_forecast"])
    forecasts["model"] = "persistence"
    forecasts["logical_cutoff"] = dates
    forecasts["target_end"] = dates + pd.Timedelta(days=1)
    forecasts["max_source_bar_end"] = forecasts["target_date"].where(forecasts["origin_eligible"])
    forecasts["executed_at"] = pd.Timestamp(executed_at or pd.Timestamp.now(tz="UTC"))
    forecasts["status"] = np.where(forecasts["origin_eligible"], "predicted", "invalid_preceding_day")
    if not forecasts["max_source_bar_end"].dropna().le(forecasts.loc[forecasts["origin_eligible"], "logical_cutoff"]).all():
        raise ValueError("Forecast uses information after its logical cutoff.")
    return forecasts


def ewma(daily, start, end, decay, floor=1e-12, executed_at=None):
    """Forecast day D before observing RV[D], with a 30-calendar-day gap reset.

    Initialize the next forecast with the mean of the first 30 consecutive valid
    days. Thereafter update h[d+1] = decay*h[d] + (1-decay)*RV[d]. An invalid
    calendar day clears state; missing days are never dropped or assigned zero.
    """
    if not np.isfinite(decay) or not 0 <= decay < 1:
        raise ValueError("Daily EWMA decay must be finite and in [0, 1).")
    if not np.isfinite(floor) or floor <= 0:
        raise ValueError("The forecast floor must be finite and positive.")
    forecasts = persistence(daily, start, end, floor, executed_at)
    indexed = daily.set_index("date").sort_index()
    state, consecutive = np.nan, []
    states = {}
    for day, row in indexed.iterrows():
        states[day] = state
        if not row["valid_day"]:
            state, consecutive = np.nan, []
            continue
        value = float(row["rv"])
        if not np.isfinite(value) or value < 0:
            raise ValueError("A valid day must contain finite nonnegative realized variance.")
        if np.isfinite(state):
            state = decay * state + (1 - decay) * value
        else:
            consecutive.append(value)
            if len(consecutive) == 30:
                state = float(np.mean(consecutive))
    forecasts["raw_variance_forecast"] = forecasts["target_date"].map(states)
    forecasts["origin_eligible"] = np.isfinite(forecasts["raw_variance_forecast"])
    if not forecasts["origin_eligible"].equals(forecasts["common_origin_eligible"]):
        raise ValueError("EWMA availability disagrees with the complete 30-calendar-day history rule.")
    forecasts["variance_forecast"] = forecasts["raw_variance_forecast"].clip(lower=floor)
    forecasts["volatility_forecast_percent"] = 100 * np.sqrt(forecasts["variance_forecast"])
    forecasts["max_source_bar_end"] = forecasts["target_date"].where(forecasts["origin_eligible"])
    forecasts["status"] = np.where(forecasts["origin_eligible"], "predicted", "incomplete_30_day_history")
    forecasts["model"] = "ewma"
    forecasts["decay"] = decay
    return forecasts
