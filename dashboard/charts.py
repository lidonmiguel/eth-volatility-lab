"""Local Vega-Lite charts with explicit UTC scales and saved-data tooltips."""

import altair as alt
import pandas as pd

COLORS = ["#243b53", "#13766b", "#c87938"]


def correlation_chart(matrix, labels):
    """Use the saved four-variable matrix; do not calculate a filtered correlation."""
    rows = [dict(left=labels[left], right=labels[right], correlation=float(matrix.loc[left, right]))
            for left in matrix.index for right in matrix.columns]
    order = [labels[column] for column in matrix.columns]
    base = alt.Chart(pd.DataFrame(rows)).encode(
        x=alt.X("right:N", title=None, sort=order, axis=alt.Axis(labelAngle=-30, labelLimit=180)),
        y=alt.Y("left:N", title=None, sort=order, axis=alt.Axis(labelLimit=180)),
        tooltip=[alt.Tooltip("left:N", title="Variable"), alt.Tooltip("right:N", title="Variable"),
                 alt.Tooltip("correlation:Q", title="Correlation", format=".6f")])
    cells = base.mark_rect(stroke="white", strokeWidth=2).encode(
        color=alt.Color("correlation:Q", title="Correlation", scale=alt.Scale(domain=[-1, 1], scheme="blueorange", reverse=True)))
    text = base.mark_text(fontSize=13).encode(text=alt.Text("correlation:Q", format=".3f"),
        color=alt.condition("abs(datum.correlation) > 0.65", alt.value("white"), alt.value("#243b53")))
    return alt.layer(cells, text).properties(height=285).configure_view(stroke=None)


def interval_chart(interval, margin):
    data = pd.DataFrame([dict(low=interval["ci_low"], high=interval["ci_high"], estimate=interval["full_mean"], y=0)])
    axis = alt.Axis(title="HAR minus persistence · QLIKE", format=".2f", grid=True, tickCount=6)
    scale = alt.Scale(domain=[min(interval["ci_low"] - .025, -.03), .025])
    base = alt.Chart(data)
    line = base.mark_rule(strokeWidth=6, color="#13766b").encode(
        x=alt.X("low:Q", scale=scale, axis=axis), x2="high:Q", y=alt.Y("y:Q", axis=None, scale=alt.Scale(domain=[-1, 1])),
        tooltip=[alt.Tooltip("low:Q", title="95% lower bound", format=".6f"), alt.Tooltip("high:Q", title="95% upper bound", format=".6f")])
    point = base.mark_point(filled=True, size=130, color="#13766b", stroke="white", strokeWidth=2).encode(
        x=alt.X("estimate:Q", scale=scale), y="y:Q", tooltip=[alt.Tooltip("estimate:Q", title="Mean paired difference", format=".6f")])
    reference = alt.Chart(pd.DataFrame([dict(value=0, label="Zero"), dict(value=-margin, label="Margin")]))
    rules = reference.mark_rule(color="#8995a4", strokeDash=[4, 4]).encode(x=alt.X("value:Q", scale=scale))
    zero_label = reference.transform_filter(alt.datum.label == "Zero").mark_text(dx=4, align="left", color="#637186", fontSize=11).encode(
        x="value:Q", y=alt.value(17), text="label:N")
    margin_label = reference.transform_filter(alt.datum.label == "Margin").mark_text(dx=-4, align="right", color="#637186", fontSize=11).encode(
        x="value:Q", y=alt.value(17), text="label:N")
    return alt.layer(rules, line, point, zero_label, margin_label).properties(height=128).configure_view(stroke=None).configure_axis(
        labelColor="#526173", titleColor="#526173", gridColor="#e9eef2", domain=False, labelFontSize=11, titleFontSize=11)


def forecast_chart(frame, selected, highlight_extremes=False):
    long = frame.melt(id_vars=["target_date", "date_label", "extreme"], value_vars=["observed", "har", "persistence"],
        var_name="series", value_name="volatility")
    long["series"] = long["series"].map(dict(observed="Observed", har="HAR", persistence="Persistence"))
    base = alt.Chart(long).encode(
        x=alt.X("target_date:T", title="Target date (UTC)", scale=alt.Scale(type="utc"), axis=alt.Axis(format="%b %d", labelAngle=0, tickCount=7)),
        y=alt.Y("volatility:Q", title="Daily volatility (%)", scale=alt.Scale(zero=True)),
        color=alt.Color("series:N", title=None, sort=["Observed", "HAR", "Persistence"],
            scale=alt.Scale(domain=["Observed", "HAR", "Persistence"], range=COLORS),
            legend=alt.Legend(orient="top", symbolType="stroke")),
        tooltip=[alt.Tooltip("date_label:N", title="Target date (UTC)"), alt.Tooltip("series:N", title="Series"),
            alt.Tooltip("volatility:Q", title="Daily volatility (%)", format=".4f")])
    lines = base.mark_line(strokeWidth=1.9)
    selected_date = pd.Timestamp(selected, tz="UTC")
    selected_points = base.transform_filter(alt.FieldEqualPredicate(field="date_label", equal=str(selected_date.date()))).mark_point(filled=True, size=65)
    guide = alt.Chart(pd.DataFrame(dict(target_date=[selected_date]))).mark_rule(color="#a5aeb9", strokeDash=[3, 4]).encode(
        x=alt.X("target_date:T", scale=alt.Scale(type="utc")))
    layers = [lines, guide, selected_points]
    if highlight_extremes:
        extreme = alt.Chart(frame.loc[frame["extreme"]]).mark_point(filled=True, color="#b86927", size=85, shape="diamond").encode(
            x=alt.X("target_date:T", scale=alt.Scale(type="utc")), y="observed:Q",
            tooltip=[alt.Tooltip("date_label:N", title="Extreme target date (UTC)"), alt.Tooltip("observed:Q", title="Observed volatility (%)", format=".4f")])
        layers.append(extreme)
    return alt.layer(*layers).properties(height=300).configure_view(stroke=None).configure_axis(
        labelColor="#526173", titleColor="#526173", gridColor="#e7ecf2", labelFontSize=11, titleFontSize=12)
