"""Fixed-budget histogram boosting on causal, complete UTC calendar features."""

from dataclasses import dataclass
from itertools import product
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from .har import daily_calendar, har_features, positive_forecast, training_rows, utc_day

FEATURES = ["rv_1d", "rv_lag_1d", "rv_lag_6d", "rv_7d", "rv_30d", "daily_log_return",
            "log1p_base_volume", "log1p_volume_7d"]
FIXED = dict(loss="squared_error", learning_rate=0.05, min_samples_leaf=30,
             random_state=42, early_stopping=False, max_bins=255,
             max_depth=None, max_features=1.0, categorical_features=None,
             monotonic_cst=None, interaction_cst=None, warm_start=False)


def candidate_grid():
    """Exactly twelve settings, ordered by the documented simplicity tie break."""
    return [dict(max_leaf_nodes=leaves, max_iter=iterations, l2_regularization=l2)
            for leaves, iterations, l2 in product([3, 7, 15], [100, 200], [1, 0])]


def tree_features(daily):
    calendar = daily_calendar(daily)
    valid = calendar["valid_day"]
    for name in ["daily_log_return", "base_volume"]:
        if not np.isfinite(calendar.loc[valid, name]).all():
            raise ValueError(f"A valid day must have finite {name}; do not silently impute or exclude it.")
    if calendar.loc[valid, "base_volume"].lt(0).any():
        raise ValueError("Base volume must be nonnegative.")
    result = har_features(daily).set_index("target_date")
    result["rv_lag_1d"] = calendar["rv"].shift(2)
    result["rv_lag_6d"] = calendar["rv"].shift(7)
    result["daily_log_return"] = calendar["daily_log_return"].where(valid).shift(1)
    volume = calendar["base_volume"].where(valid)
    result["log1p_base_volume"] = np.log1p(volume).shift(1)
    result["log1p_volume_7d"] = np.log1p(volume.rolling(7, min_periods=7).mean()).shift(1)
    available = np.isfinite(result[FEATURES]).all(axis=1)
    if not available.equals(result["origin_eligible"]):
        raise ValueError("Tree features change the declared 30-day origin calendar; investigate input quality.")
    return result.reset_index()


@dataclass
class TreeFit:
    estimator: HistGradientBoostingRegressor
    target_scale: float
    fit_seconds: float

    def predict_raw(self, values):
        values = np.asarray(values, dtype=float)
        if values.ndim != 2 or values.shape[1] != len(FEATURES) or not np.isfinite(values).all():
            raise ValueError("Tree prediction requires eight finite features; no native missing routing is used.")
        if not len(values):
            return np.empty(0)
        with threadpool_limits(limits=1):
            result = self.estimator.predict(values) * self.target_scale
        if not np.isfinite(result).all():
            raise FloatingPointError("Nonfinite tree forecast.")
        return result


def fit_tree(rows, parameters, minimum_rows=60, floor=1e-12):
    if parameters not in candidate_grid():
        raise ValueError("Tree parameters must belong to the fixed twelve-configuration budget.")
    if len(rows) < minimum_rows:
        raise ValueError(f"Tree requires at least {minimum_rows} complete labeled rows.")
    x, y = rows[FEATURES].to_numpy(dtype=float), rows["rv"].to_numpy(dtype=float)
    if not np.isfinite(x).all() or not np.isfinite(y).all() or (y < 0).any():
        raise ValueError("Tree fits require finite features and nonnegative variance labels.")
    if not np.isfinite(floor) or floor <= 0:
        raise ValueError("The variance floor must be positive and finite.")
    scale = max(float(y.mean()), floor)
    estimator = HistGradientBoostingRegressor(**FIXED, **parameters)
    before = perf_counter()
    with threadpool_limits(limits=1):
        estimator.fit(x, y / scale)
    elapsed = perf_counter() - before
    if estimator.do_early_stopping_ or estimator.n_iter_ != parameters["max_iter"]:
        raise ValueError("Unexpected early stopping or incomplete tree fit.")
    return TreeFit(estimator, scale, elapsed)


def walk_forward_tree(daily, start, end, parameters, executed_at=None, *, final_test=False):
    first, last = utc_day(start), utc_day(end)
    if final_test and (first != utc_day("2025-01-01") or last != utc_day("2025-12-31")):
        raise ValueError("The final tree replay requires exactly the frozen full 2025 calendar.")
    if first.day != 1 or last < first or (not final_test and last >= utc_day("2025-01-01")):
        raise ValueError("Tree evaluation starts at a month boundary and cannot access 2025.")
    history = daily.loc[daily["date"].le(last)].copy()
    features = tree_features(history)
    forecasts = features.loc[features["target_date"].between(first, last)].copy().reset_index(drop=True)
    if not pd.DatetimeIndex(forecasts["target_date"]).equals(pd.date_range(first, last, tz="UTC")):
        raise ValueError("Tree evaluation requires a complete target calendar.")
    forecasts["model"] = "tree"
    forecasts["common_origin_eligible"] = forecasts["origin_eligible"]
    for name in ["raw_variance_forecast", "variance_forecast", "volatility_forecast_percent"]:
        forecasts[name] = np.nan
    forecasts["target_end"] = forecasts["target_date"] + pd.Timedelta(days=1)
    forecasts["executed_at"] = pd.Timestamp(executed_at or pd.Timestamp.now(tz="UTC"))
    forecasts["fit_id"] = ""
    forecasts["training_cutoff"] = pd.Series(pd.NaT, index=forecasts.index, dtype="datetime64[ns, UTC]")
    forecasts["status"] = np.where(forecasts["origin_eligible"], "awaiting_fit", "incomplete_30_day_history")
    fits, audits = [], []
    for origin in pd.date_range(first, last, freq="MS", tz="UTC"):
        fit_id = origin.strftime("tree-%Y-%m")
        month = forecasts["target_date"].ge(origin) & forecasts["target_date"].lt(origin + pd.offsets.MonthBegin(1))
        rows = training_rows(history, origin, features=features)
        record = {"fit_id": fit_id, "origin": origin, "training_rows": len(rows), "status": "failed", **parameters}
        try:
            fitted = fit_tree(rows, parameters)
            eligible = month & forecasts["origin_eligible"]
            before = perf_counter()
            raw = fitted.predict_raw(forecasts.loc[eligible, FEATURES].to_numpy())
            record["prediction_seconds"] = perf_counter() - before
            forecasts.loc[eligible, "raw_variance_forecast"] = raw
            forecasts.loc[eligible, "variance_forecast"] = positive_forecast(raw)
            forecasts.loc[eligible, "volatility_forecast_percent"] = 100 * np.sqrt(positive_forecast(raw))
            forecasts.loc[eligible, "status"] = "predicted"
            forecasts.loc[month, "fit_id"] = fit_id
            forecasts.loc[month, "training_cutoff"] = rows["label_end"].max()
            record.update(status="fitted", target_scale=fitted.target_scale, fit_seconds=fitted.fit_seconds,
                training_first_target=rows["target_date"].min(), training_last_target=rows["target_date"].max(),
                last_label_end=rows["label_end"].max(), iterations=fitted.estimator.n_iter_,
                forecast_floor_count=int((raw < 1e-12).sum()), raw_prediction_min=float(raw.min()) if len(raw) else None)
            audit = rows[["target_date", "feature_date", "max_source_bar_end", "label_end", *FEATURES, "rv"]].copy()
            audit["fit_id"], audit["fit_origin"] = fit_id, origin
            audits.append(audit)
        except (ValueError, FloatingPointError) as error:
            record["error"] = str(error)
            forecasts.loc[month & forecasts["origin_eligible"], "status"] = "fit_failed"
            fits.append(record)
            break
        fits.append(record)
    return forecasts, pd.DataFrame(fits), pd.concat(audits, ignore_index=True) if audits else pd.DataFrame()
