"""Local Vega-Lite charts with explicit UTC scales and saved-data tooltips.

Colours are the sRGB equivalents of the Console tokens in tokens.css (Vega cannot read OKLCH).
Meaning is fixed: ink is what was observed, cool is the HAR instrument, muted greys are the
comparators, and amber marks what a person decided (the margin, a chosen day, a fixed threshold).
"""

import altair as alt
import pandas as pd

INK, INK_2, MUTED = "#eceff2", "#c3c8cc", "#9da2a8"
RULE, RULE_2, PAPER_2 = "#2d3135", "#484e54", "#15191c"
COOL, AMBER = "#6ebcfc", "#f7b83d"
FONT, MONO = "Host Grotesk", "Atkinson Hyperlegible Mono"
SERIES = ["Observed", "HAR", "Persistence", "EWMA"]
SERIES_COLOURS = [INK, COOL, MUTED, MUTED]
SERIES_DASH = [[1, 0], [1, 0], [1, 0], [5, 4]]


def themed(chart):
    return chart.configure(font=FONT, background="transparent").configure_view(stroke=None).configure_axis(
        labelColor=MUTED, titleColor=MUTED, gridColor=RULE, domainColor=RULE_2, tickColor=RULE_2,
        labelFont=MONO, labelFontSize=11, titleFont=FONT, titleFontSize=12, titleFontWeight=400).configure_legend(
        labelColor=INK_2, labelFont=FONT, labelFontSize=12, titleColor=MUTED)


def correlation_chart(matrix, labels):
    """Use the saved four-variable matrix; do not calculate a filtered correlation."""
    rows = [dict(left=labels[left], right=labels[right], correlation=float(matrix.loc[left, right]))
            for left in matrix.index for right in matrix.columns]
    order = [labels[column] for column in matrix.columns]
    base = alt.Chart(pd.DataFrame(rows)).encode(
        x=alt.X("right:N", title=None, sort=order, axis=alt.Axis(labelAngle=-30, labelLimit=180, labelFont=FONT, labelOverlap=False)),
        y=alt.Y("left:N", title=None, sort=order, axis=alt.Axis(labelLimit=180, labelFont=FONT)),
        tooltip=[alt.Tooltip("left:N", title="Variable"), alt.Tooltip("right:N", title="Variable"),
                 alt.Tooltip("correlation:Q", title="Correlation", format=".6f")])
    cells = base.mark_rect(stroke=PAPER_2, strokeWidth=2).encode(
        color=alt.Color("correlation:Q", title="Correlation",
            scale=alt.Scale(domain=[-1, 0, 1], range=[MUTED, PAPER_2, COOL]), legend=alt.Legend(gradientLength=200)))
    text = base.mark_text(fontSize=13, font=MONO).encode(text=alt.Text("correlation:Q", format=".3f"),
        color=alt.condition("abs(datum.correlation) > 0.65", alt.value(PAPER_2), alt.value(INK)))
    return themed(alt.layer(cells, text).properties(height=285))


def interval_chart(interval, margin):
    data = pd.DataFrame([dict(low=interval["ci_low"], high=interval["ci_high"], estimate=interval["full_mean"], y=0)])
    axis = alt.Axis(title="HAR minus persistence, QLIKE", format=".2f", grid=True, tickCount=6)
    scale = alt.Scale(domain=[min(interval["ci_low"] - .025, -.03), max(interval["ci_high"] + .02, .025)])
    base = alt.Chart(data)
    reference = alt.Chart(pd.DataFrame([dict(value=0, label="Zero"), dict(value=-margin, label="Margin")]))
    rules = reference.mark_rule(strokeWidth=1.5).encode(x=alt.X("value:Q", scale=scale),
        color=alt.Color("label:N", scale=alt.Scale(domain=["Zero", "Margin"], range=[RULE_2, AMBER]), legend=None),
        strokeDash=alt.StrokeDash("label:N", scale=alt.Scale(domain=["Zero", "Margin"], range=[[1, 0], [4, 3]]), legend=None))
    line = base.mark_rule(strokeWidth=6, color=COOL, strokeCap="round").encode(
        x=alt.X("low:Q", scale=scale, axis=axis), x2="high:Q", y=alt.Y("y:Q", axis=None, scale=alt.Scale(domain=[-1, 1])),
        tooltip=[alt.Tooltip("low:Q", title="95% lower bound", format=".6f"), alt.Tooltip("high:Q", title="95% upper bound", format=".6f")])
    point = base.mark_point(filled=True, size=150, color=INK, stroke=PAPER_2, strokeWidth=2, opacity=1).encode(
        x=alt.X("estimate:Q", scale=scale), y="y:Q", tooltip=[alt.Tooltip("estimate:Q", title="Mean paired difference", format=".6f")])
    zero_label = reference.transform_filter(alt.datum.label == "Zero").mark_text(dx=5, align="left", color=MUTED, fontSize=12).encode(
        x="value:Q", y=alt.value(14), text="label:N")
    margin_label = reference.transform_filter(alt.datum.label == "Margin").mark_text(dx=-5, align="right", color=AMBER, fontSize=12).encode(
        x="value:Q", y=alt.value(14), text=alt.value(f"Margin −{margin:.2f}"))
    return themed(alt.layer(rules, line, point, zero_label, margin_label).properties(height=132))


def forecast_chart(frame, selected, highlight_extremes=False, show_ewma=False):
    series = ["observed", "har", "persistence"] + (["ewma"] if show_ewma else [])
    long = frame.melt(id_vars=["target_date", "date_label", "extreme"], value_vars=series,
        var_name="series", value_name="volatility")
    long["series"] = long["series"].map(dict(observed="Observed", har="HAR", persistence="Persistence", ewma="EWMA"))
    shown = SERIES[:len(series)]
    base = alt.Chart(long).encode(
        x=alt.X("target_date:T", title="Target date (UTC)", scale=alt.Scale(type="utc"), axis=alt.Axis(format="%b %d", labelAngle=0, tickCount=7, grid=False)),
        y=alt.Y("volatility:Q", title="Daily volatility (%)", scale=alt.Scale(zero=True), axis=alt.Axis(tickCount=5)),
        color=alt.Color("series:N", title=None, sort=shown,
            scale=alt.Scale(domain=shown, range=SERIES_COLOURS[:len(shown)]),
            legend=alt.Legend(orient="top", symbolType="stroke", symbolStrokeWidth=2.5)),
        strokeDash=alt.StrokeDash("series:N", sort=shown, scale=alt.Scale(domain=shown, range=SERIES_DASH[:len(shown)]), legend=None),
        tooltip=[alt.Tooltip("date_label:N", title="Target date (UTC)"), alt.Tooltip("series:N", title="Series"),
            alt.Tooltip("volatility:Q", title="Daily volatility (%)", format=".4f")])
    lines = base.mark_line(strokeWidth=1.8)
    selected_date = pd.Timestamp(selected, tz="UTC")
    selected_points = base.transform_filter(alt.FieldEqualPredicate(field="date_label", equal=str(selected_date.date()))).mark_point(
        filled=True, size=70, opacity=1)
    guide = alt.Chart(pd.DataFrame(dict(target_date=[selected_date]))).mark_rule(color=AMBER, strokeDash=[3, 3], strokeWidth=1.5).encode(
        x=alt.X("target_date:T", scale=alt.Scale(type="utc")))
    layers = [lines, guide, selected_points]
    if highlight_extremes:
        extreme = alt.Chart(frame.loc[frame["extreme"]]).mark_point(filled=False, color=AMBER, size=110, shape="diamond", strokeWidth=2).encode(
            x=alt.X("target_date:T", scale=alt.Scale(type="utc")), y="observed:Q",
            tooltip=[alt.Tooltip("date_label:N", title="Extreme target date (UTC)"), alt.Tooltip("observed:Q", title="Observed volatility (%)", format=".4f")])
        layers.append(extreme)
    return themed(alt.layer(*layers).properties(height=320))
