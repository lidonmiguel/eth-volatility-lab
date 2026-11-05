"""Calendar-day HAR in variance levels, with strictly causal monthly OLS fits."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

COMPONENTS = ["rv_1d", "rv_7d", "rv_30d"]


def utc_day(value):
    value = pd.Timestamp(value)
    if value.tzinfo is None:
        value = value.tz_localize("UTC")
    if str(value.tz) != "UTC" or value != value.normalize():
        raise ValueError("HAR dates must be UTC calendar midnights.")
    return value


def daily_calendar(daily):
    frame = daily.copy().set_index("date").sort_index()
    index = pd.DatetimeIndex(frame.index)
    if index.empty or index.has_duplicates or str(index.tz) != "UTC" or not index.equals(index.normalize()):
        raise ValueError("Daily inputs must have unique UTC midnight dates.")
    frame = frame.reindex(pd.date_range(index.min(), index.max(), freq="D", tz="UTC"))
    frame.index.name = "date"
    frame["valid_day"] = frame["valid_day"].eq(True)
    valid = frame["valid_day"]
    if not np.isfinite(frame.loc[valid, "rv"]).all() or frame.loc[valid, "rv"].lt(0).any():
        raise ValueError("Valid daily variance must be finite and nonnegative.")
    frame["rv"] = frame["rv"].where(valid)
    return frame


def har_features(daily):
    """Rows are target dates D; every component ends at completed day D-1."""
    calendar = daily_calendar(daily)
    rv = calendar["rv"]
    result = pd.DataFrame(index=calendar.index)
    for window in (1, 7, 30):
        result[f"rv_{window}d"] = rv.rolling(window, min_periods=window).mean().shift(1)
    result["origin_eligible"] = np.isfinite(result[COMPONENTS]).all(axis=1)
    result["logical_cutoff"] = result.index
    result["feature_date"] = result.index - pd.Timedelta(days=1)
    result["max_source_bar_end"] = result["logical_cutoff"].where(result["origin_eligible"])
    result.index.name = "target_date"
    return result.reset_index()


def training_rows(daily, origin, training_start="2020-01-01", features=None):
    origin, first = utc_day(origin), utc_day(training_start)
    calendar = daily_calendar(daily)
    features = har_features(daily) if features is None else features
    result = features.merge(calendar[["rv", "valid_day"]].reset_index(),
        left_on="target_date", right_on="date", how="left", validate="one_to_one")
    result["label_end"] = result["target_date"] + pd.Timedelta(days=1)
    mask = (result["target_date"].ge(first) & result["label_end"].le(origin)
            & result["origin_eligible"] & result["valid_day"])
    result = result.loc[mask].copy()
    if not result["max_source_bar_end"].le(result["target_date"]).all() or not result["label_end"].le(origin).all():
        raise ValueError("HAR fitting rows contain future features or incomplete labels.")
    return result


@dataclass(frozen=True)
class HARFit:
    coefficients: np.ndarray
    centered_coefficients: np.ndarray
    feature_means: np.ndarray
    feature_scales: np.ndarray
    rank: int
    raw_condition: float
    standardized_condition: float
    residual_sum_squares: float

    def predict_raw(self, values):
        values = np.asarray(values, dtype=float)
        if values.ndim != 2 or values.shape[1] != 3 or not np.isfinite(values).all():
            raise ValueError("HAR prediction requires three finite variance components.")
        design = np.column_stack([np.ones(len(values)), (values - self.feature_means) / self.feature_scales])
        predicted = design @ self.centered_coefficients
        if not np.isfinite(predicted).all():
            raise FloatingPointError("Nonfinite HAR prediction.")
        return predicted


def fit_har(rows, minimum_rows=60, maximum_condition=1e8):
    """Unregularized OLS with intercept; train-only X scaling improves conditioning.

    The dependent variable remains RV in levels. Report equivalent raw-scale
    coefficients; no log target, bias correction, or validation-based choice.
    """
    if len(rows) < minimum_rows:
        raise ValueError(f"HAR requires at least {minimum_rows} complete labeled rows.")
    x, y = rows[COMPONENTS].to_numpy(dtype=float), rows["rv"].to_numpy(dtype=float)
    if not np.isfinite(x).all() or not np.isfinite(y).all() or (y < 0).any():
        raise ValueError("HAR training values must be finite and variance nonnegative.")
    mean, scale = x.mean(axis=0), x.std(axis=0, ddof=0)
    if (scale <= 0).any():
        raise ValueError("HAR design has a constant component; no silent feature removal is allowed.")
    raw_design = np.column_stack([np.ones(len(x)), x])
    design = np.column_stack([np.ones(len(x)), (x - mean) / scale])
    fitted, _, rank, _ = np.linalg.lstsq(design, y, rcond=None)
    condition = float(np.linalg.cond(design))
    if rank != 4 or not np.isfinite(condition) or condition > maximum_condition:
        raise ValueError(f"HAR design is rank deficient or ill-conditioned: rank={rank}, condition={condition}.")
    coefficients = np.r_[fitted[0] - np.dot(fitted[1:] / scale, mean), fitted[1:] / scale]
    return HARFit(coefficients, fitted, mean, scale, int(rank), float(np.linalg.cond(raw_design)), condition,
                  float(np.sum((y - design @ fitted) ** 2)))


def positive_forecast(raw, floor=1e-12):
    values = np.asarray(raw, dtype=float)
    if not np.isfinite(values).all() or not np.isfinite(floor) or floor <= 0:
        raise ValueError("HAR forecasts must be finite and the variance floor positive.")
    return np.maximum(values, floor)


def walk_forward_har(daily, start, end, training_start="2020-01-01", minimum_rows=60,
                     maximum_condition=1e8, floor=1e-12, executed_at=None, *, final_test=False):
    """Monthly expanding fits; failures remain explicit and prevent scored comparison."""
    first, last = utc_day(start), utc_day(end)
    if final_test and (first != utc_day("2025-01-01") or last != utc_day("2025-12-31")):
        raise ValueError("The final HAR replay requires exactly the frozen full 2025 calendar.")
    if first.day != 1 or last < first or (not final_test and last >= utc_day("2025-01-01")):
        raise ValueError("HAR evaluation starts at a month boundary and cannot access 2025.")
    # Discard all later observations before constructing any fitting/prediction data.
    history = daily.loc[daily["date"].le(last)].copy()
    features = har_features(history)
    forecasts = features.loc[features["target_date"].between(first, last)].copy().reset_index(drop=True)
    if not pd.DatetimeIndex(forecasts["target_date"]).equals(pd.date_range(first, last, tz="UTC")):
        raise ValueError("HAR evaluation requires a complete target calendar.")
    forecasts["model"] = "har"
    forecasts["common_origin_eligible"] = forecasts["origin_eligible"]
    forecasts["raw_variance_forecast"] = np.nan
    forecasts["variance_forecast"] = np.nan
    forecasts["volatility_forecast_percent"] = np.nan
    forecasts["target_end"] = forecasts["target_date"] + pd.Timedelta(days=1)
    forecasts["executed_at"] = pd.Timestamp(executed_at or pd.Timestamp.now(tz="UTC"))
    forecasts["fit_id"] = ""
    forecasts["training_cutoff"] = pd.Series(pd.NaT, index=forecasts.index, dtype="datetime64[ns, UTC]")
    forecasts["status"] = np.where(forecasts["origin_eligible"], "awaiting_fit", "incomplete_30_day_history")
    fits, audit_rows = [], []
    for origin in pd.date_range(first, last, freq="MS", tz="UTC"):
        fit_id = origin.strftime("har-%Y-%m")
        month = forecasts["target_date"].ge(origin) & forecasts["target_date"].lt(origin + pd.offsets.MonthBegin(1))
        labeled = training_rows(history, origin, training_start, features)
        record = {"fit_id": fit_id, "origin": origin, "training_rows": len(labeled), "status": "failed"}
        try:
            fitted = fit_har(labeled, minimum_rows, maximum_condition)
            eligible = month & forecasts["origin_eligible"]
            raw = fitted.predict_raw(forecasts.loc[eligible, COMPONENTS].to_numpy())
            forecasts.loc[eligible, "raw_variance_forecast"] = raw
            forecasts.loc[eligible, "variance_forecast"] = positive_forecast(raw, floor)
            forecasts.loc[eligible, "volatility_forecast_percent"] = 100 * np.sqrt(positive_forecast(raw, floor))
            forecasts.loc[eligible, "status"] = "predicted"
            forecasts.loc[month, "fit_id"] = fit_id
            forecasts.loc[month, "training_cutoff"] = labeled["label_end"].max()
            record.update({"status": "fitted", "rank": fitted.rank, "raw_condition": fitted.raw_condition,
                "standardized_condition": fitted.standardized_condition, "training_first_target": labeled["target_date"].min(),
                "training_last_target": labeled["target_date"].max(), "last_label_end": labeled["label_end"].max(),
                "residual_sum_squares": fitted.residual_sum_squares, "forecast_floor_count": int((raw < floor).sum()),
                "raw_prediction_min": float(raw.min()) if len(raw) else None})
            for index, name in enumerate(["intercept", *COMPONENTS]):
                record[f"coefficient_{name}"] = float(fitted.coefficients[index])
            for index, name in enumerate(COMPONENTS):
                record[f"training_mean_{name}"] = float(fitted.feature_means[index])
                record[f"training_scale_{name}"] = float(fitted.feature_scales[index])
            audit = labeled[["target_date", "feature_date", "max_source_bar_end", "label_end"]].copy()
            audit["fit_id"], audit["fit_origin"] = fit_id, origin
            audit_rows.append(audit)
        except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
            record["error"] = str(error)
            forecasts.loc[month & forecasts["origin_eligible"], "status"] = "fit_failed"
            forecasts.loc[month, "fit_id"] = fit_id
            fits.append(record)
            break
        fits.append(record)
    return forecasts, pd.DataFrame(fits), (pd.concat(audit_rows, ignore_index=True) if audit_rows else pd.DataFrame())
