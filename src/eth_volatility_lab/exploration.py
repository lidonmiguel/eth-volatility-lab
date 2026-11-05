"""Training-only descriptive analysis; gaps retain their UTC calendar positions."""

import os

import numpy as np
import pandas as pd

from .schemas import save_table

TRAIN_START = pd.Timestamp("2020-01-01", tz="UTC")
TRAIN_END = pd.Timestamp("2022-12-31", tz="UTC")


def training_only(daily):
    result = daily.loc[daily["date"].between(TRAIN_START, TRAIN_END)].copy().sort_values("date")
    expected = pd.date_range(TRAIN_START, TRAIN_END, tz="UTC")
    if not pd.DatetimeIndex(result["date"]).equals(expected):
        raise ValueError("Exploration requires the complete 2020-2022 daily calendar, with invalid dates retained.")
    return result


def calendar_autocorrelations(training, max_lag=30):
    frame = training_only(training).set_index("date")
    columns = {
        "daily_log_return": frame["daily_log_return"], "realized_variance": frame["rv"],
        "log_realized_variance": np.log(frame["rv"].where(frame["rv"].gt(0))),
        "base_volume_eth": frame["base_volume"],
    }
    rows = []
    for name, values in columns.items():
        values = values.where(frame["valid_day"])
        for lag in range(1, max_lag + 1):
            pairs = pd.concat([values.rename("current"), values.shift(lag).rename("lagged")], axis=1).dropna()
            rows.append({"series": name, "lag_calendar_days": lag, "n_pairs": len(pairs),
                         "correlation": float(pairs["current"].corr(pairs["lagged"]))})
    return pd.DataFrame(rows)


def describe_training(daily, bars, output, root):
    training = training_only(daily)
    valid = training.loc[training["valid_day"]].copy()
    valid["daily_log_return_percent"] = 100 * valid["daily_log_return"]
    columns = ["daily_log_return_percent", "rv", "volatility_percent", "base_volume", "quote_volume"]
    summary = valid[columns].describe(percentiles=[0.01, 0.05, 0.5, 0.95, 0.99]).T
    summary["skewness"] = valid[columns].skew()
    summary["excess_kurtosis"] = valid[columns].kurt()
    summary = summary.rename_axis("variable").reset_index()
    acf = calendar_autocorrelations(training)
    calendar = training.assign(weekday=training["date"].dt.dayofweek)
    weekdays = []
    for number, name in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]):
        group = calendar.loc[calendar["weekday"].eq(number)]
        observed = group.loc[group["valid_day"]]
        weekdays.append({"weekday": name, "weekday_number": number, "calendar_days": len(group),
                         "valid_days": len(observed), "excluded_days": int((~group["valid_day"]).sum()),
                         "mean_volatility_percent": float(observed["volatility_percent"].mean()),
                         "median_volatility_percent": float(observed["volatility_percent"].median()),
                         "mean_base_volume_eth": float(observed["base_volume"].mean()),
                         "mean_daily_log_return_percent": float(100 * observed["daily_log_return"].mean())})
    weekdays = pd.DataFrame(weekdays)
    selected_bars = bars.loc[bars["open_time"].ge(TRAIN_START) & bars["open_time"].lt(TRAIN_END + pd.Timedelta(days=1))].copy()
    selected_bars["date"] = selected_bars["open_time"].dt.floor("D")
    selected_bars = selected_bars.loc[selected_bars["date"].isin(valid["date"])]
    selected_bars["hour"] = selected_bars["open_time"].dt.hour
    selected_bars["squared_return"] = selected_bars["log_return"].pow(2)
    intraday = selected_bars.groupby(["date", "hour"]).agg(
        rv_component=("squared_return", "sum"), base_volume_eth=("base_volume", "sum"), bars=("open_time", "size"))
    if not intraday["bars"].eq(12).all():
        raise ValueError("Training intraday analysis requires 12 bars/hour on complete valid days.")
    intraday = intraday.reset_index().merge(valid[["date", "rv", "base_volume"]], on="date", validate="many_to_one")
    intraday["rv_share_percent"] = 100 * intraday["rv_component"] / intraday["rv"].where(intraday["rv"].gt(0))
    intraday["volume_share_percent"] = 100 * intraday["base_volume_eth"] / intraday["base_volume"].where(intraday["base_volume"].gt(0))
    hourly = intraday.groupby("hour").agg(n_days=("date", "size"),
        mean_rv_share_percent=("rv_share_percent", "mean"), mean_volume_share_percent=("volume_share_percent", "mean"),
        mean_base_volume_eth=("base_volume_eth", "mean")).reset_index()
    extreme_vol = valid.nlargest(10, "volatility_percent")[["date", *columns]]
    extreme_return = valid.assign(absolute_return=valid["daily_log_return_percent"].abs()).nlargest(10, "absolute_return")[["date", *columns]]
    association = pd.DataFrame([
        {"description": "same_day_rv_and_base_volume", "pearson": valid["rv"].corr(valid["base_volume"]),
         "spearman": valid["rv"].rank().corr(valid["base_volume"].rank())}
    ])
    # Avoid a SciPy dependency: rank-based correlation is an ordinary Pearson correlation of ranks.
    tables = {"training_summary": summary, "training_acf": acf, "training_weekday": weekdays,
              "training_utc_hour": hourly, "training_extreme_volatility": extreme_vol,
              "training_extreme_returns": extreme_return, "training_volume_association": association,
              "training_excluded_dates": training.loc[~training["valid_day"]]}
    for name, frame in tables.items():
        save_table(frame, output / f"{name}.parquet")
        frame.to_csv(output / f"{name}.csv", index=False, float_format="%.12g")

    os.environ["MPLCONFIGDIR"] = str(root / ".cache" / "matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    series = [valid["daily_log_return_percent"], np.log10(valid["rv"].where(valid["rv"].gt(0))).dropna(),
              valid["volatility_percent"], np.log10(valid["base_volume"].where(valid["base_volume"].gt(0))).dropna()]
    labels = ["Daily log return (100 x log return)", "log10(realized variance)", "Daily volatility (%)", "log10(daily ETH volume)"]
    for axis, values, label in zip(axes.flat, series, labels):
        axis.hist(values, bins=45, alpha=0.8)
        axis.set(xlabel=label, ylabel="Valid training days")
    figure.suptitle("2020-2022 training distributions | complete days only")
    figure.savefig(output / "training_distributions.png", dpi=150)
    plt.close(figure)

    figure, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True, layout="constrained")
    for axis, column, label in zip(axes, ["daily_log_return", "volatility_percent", "base_volume"],
                                   ["Daily log return", "Daily volatility (%)", "Daily ETH volume"]):
        axis.plot(training["date"], training[column], linewidth=0.8)
        axis.set_ylabel(label)
        axis.grid(alpha=0.2)
    axes[2].set_yscale("log")
    axes[2].set_xlabel("UTC date (missing days remain gaps)")
    figure.suptitle("2020-2022 training history; extreme observations retained")
    figure.savefig(output / "training_history.png", dpi=150)
    plt.close(figure)

    figure, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
    for axis, name in zip(axes, ["daily_log_return", "realized_variance", "log_realized_variance"]):
        group = acf.loc[acf["series"].eq(name)]
        axis.bar(group["lag_calendar_days"], group["correlation"])
        axis.axhline(0, color="black", linewidth=0.7)
        axis.set(title=name.replace("_", " "), xlabel="Calendar-day lag", ylabel="Paired correlation")
    figure.suptitle("Training calendar-lag correlations; pair counts saved; no gap compression")
    figure.savefig(output / "training_autocorrelation.png", dpi=150)
    plt.close(figure)

    figure, axes = plt.subplots(1, 2, figsize=(12, 4.5), layout="constrained")
    axes[0].bar(weekdays["weekday"].str[:3], weekdays["mean_volatility_percent"], label="Mean")
    axes[0].plot(weekdays["weekday"].str[:3], weekdays["median_volatility_percent"], "o-", color="black", label="Median")
    axes[0].set(ylabel="Daily volatility (%)", title="UTC day of week (complete days)")
    axes[0].legend()
    axes[1].plot(hourly["hour"], hourly["mean_rv_share_percent"], "o-", label="RV contribution")
    axes[1].plot(hourly["hour"], hourly["mean_volume_share_percent"], "o-", label="ETH volume")
    axes[1].set(xlabel="UTC hour", ylabel="Mean share of daily total (%)", title="Intraday seasonality (same valid days)")
    axes[1].legend()
    figure.suptitle("Descriptive training patterns; no predictive or causal claim")
    figure.savefig(output / "training_seasonality.png", dpi=150)
    plt.close(figure)

    figure, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    lagged = training.set_index("date")["volatility_percent"].shift(1)
    axes[0].scatter(lagged, training.set_index("date")["volatility_percent"], s=8, alpha=0.4)
    axes[0].set(xlabel="Previous calendar-day volatility (%)", ylabel="Daily volatility (%)", title="Training volatility persistence")
    axes[1].scatter(valid["base_volume"], valid["rv"], s=8, alpha=0.4)
    axes[1].set(xscale="log", yscale="log", xlabel="Same-day ETH volume", ylabel="Realized variance", title="Association, not a forecast feature test")
    figure.savefig(output / "training_associations.png", dpi=150)
    plt.close(figure)
    return {"calendar_days": len(training), "valid_days": len(valid), "excluded_days": int((~training["valid_day"]).sum()),
            "zero_rv_days": int(valid["rv"].eq(0).sum()), "zero_volume_days": int(valid["base_volume"].eq(0).sum()),
            "first_date": str(training["date"].min().date()), "last_date": str(training["date"].max().date())}
