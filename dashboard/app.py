"""Local read-only portfolio dashboard. Launch through Streamlit; no research jobs run here."""

from datetime import date
from html import escape
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from artifacts import (ArtifactError, DOCS, DEVELOPMENT_RUN, FINAL_RUN, PROTOCOL_ID, ROOT,
    artifact_key, inspect_day, load_evidence, read_document, window)
from charts import correlation_chart, forecast_chart, interval_chart
from correlations import (CORRELATION_RUN, LABELS, CorrelationArtifactError, correlation_key,
    exclusion_tables, load_correlations, strongest)

VIEWS = dict(final="Final evaluation", explorer="Forecast explorer", correlations="Training correlations", methodology="Methodology & provenance")
CASES = dict(all="Full year", q3="Q3 · higher HAR MAE", extreme="Extreme days · higher HAR MAE")

st.set_page_config(page_title="ETH Volatility Lab", page_icon="◈", layout="wide", initial_sidebar_state="collapsed")
st.markdown("<style>" + (Path(__file__).parent / "style.css").read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def cached_evidence(final_run, development_run, signature):
    return load_evidence(ROOT, final_run, development_run)


@st.cache_data(show_spinner=False)
def cached_correlations(run, signature):
    return load_correlations(ROOT, run)


def correlation_view(data):
    st.markdown('<div class="eyebrow">2020–2022 training targets only · descriptive evidence</div>', unsafe_allow_html=True)
    st.title("How much do HAR inputs overlap?")
    st.markdown("The **1-day window is inside both longer windows**, and all seven daily observations in the "
        "7-day mean also appear in the 30-day mean. These inputs share observations and describe related volatility history.")
    report = data.report
    left, middle, right = st.columns(3)
    left.metric("Complete rows · both matrices", str(report["included_n"]))
    middle.metric("Excluded target dates", str(report["excluded_n"]))
    right.metric("Requested calendar dates", str(report["calendar_n"]))
    st.caption(f"Included target dates: {report['first_included_target']} through {report['last_included_target']} UTC. "
        f"Requested targets: {report['target_start']} through {report['target_end']}. Excluded dates remain gaps; no zero fill or pairwise deletion.")
    st.markdown("Each row forecasts target day **D** at **D 00:00 UTC**, after D−1 completes. "
        "The inputs use RV through D−1; **Next-day RV (target)** means RV[D], the following day relative to that last completed input day. "
        "The target is known only after D ends. All four variables are variance levels in squared decimal-return units.")
    columns = st.columns(2)
    for column, method in zip(columns, ["pearson", "spearman"], strict=True):
        matrix = data.matrix(method)
        finding = strongest(matrix)
        pair, target = finding["predictor_pair"], finding["target_association"]
        with column:
            st.subheader(method.title())
            st.caption("Linear association in variance levels." if method == "pearson" else "Rank association with average ranks for ties.")
            st.altair_chart(correlation_chart(matrix, LABELS), width="stretch", key=f"training-{method}")
            st.markdown(f"**Strongest input pair:** {LABELS[pair[0]]} and {LABELS[pair[1]]}: **{pair[2]:+.6f}**.  \n"
                f"**Strongest association with next-day RV:** {LABELS[target[0]]}: **{target[2]:+.6f}**.")
            st.dataframe(matrix.rename(index=LABELS, columns=LABELS).style.format("{:.6f}"), width="stretch")
    st.info("The windows overlap by construction. A high marginal correlation does not show that an input adds forecast value "
        "after the other inputs are included. This view does not select features, fit an ablation or establish causality; "
        "it uses no validation, 2025 or new-period outcomes.")
    st.caption(f"Quality exclusions: {report['invalid_target_n']} invalid target days; "
        f"{report['incomplete_origin_n']} dates without 30 complete prior days. Reasons can overlap; "
        f"the union is {report['excluded_n']} excluded dates. No inferential p-values are reported for these dependent rows.")
    st.subheader("Why were dates excluded?")
    categories, annual = exclusion_tables(data.eligibility)
    invalid_only, history_only, both = categories["Dates"].tolist()
    st.markdown(f"**{invalid_only} invalid-target-only + {history_only} history-only + {both} both = {report['excluded_n']} excluded dates.** "
        "An invalid target fails the existing requirement for 288 valid adjacent returns and the preceding close. "
        "A history-only date may have a fully valid target, but an invalid day in its previous 30 calendar days prevents a complete HAR window. "
        "Each invalid day can affect the following 30 origins; overlapping affected windows are counted once, not added repeatedly.")
    st.dataframe(categories, hide_index=True, width="stretch")
    st.dataframe(annual, hide_index=True, width="stretch")
    for row in annual.to_dict("records"):
        if row["Invalid targets"] == 0 and row["Excluded"] > 0:
            st.caption(f"{row['Target year']}: {row['Excluded']} dates are excluded despite no invalid target days in that year; "
                "the missing history carries over from the preceding year. This is an eligibility effect, not deletion of valid volatility observations.")
    with st.expander("Excluded dates and artifact provenance"):
        excluded = data.eligibility.loc[~data.eligibility["included"], ["target_date", "exclusion_reason"]].copy()
        excluded["target_date"] = excluded["target_date"].dt.strftime("%Y-%m-%d")
        st.dataframe(excluded, hide_index=True, width="stretch")
        st.markdown(f"Saved source: `{report['source']['source_run']}`. Both methods use the same complete four-variable rows. "
            "Existing HAR calendar construction and accepted M1 source checks are reused outside the viewer.")
        st.code(report["source"]["daily_sha256"], language=None)
        st.caption("Source daily-table SHA-256. Report and saved sample checksums are verified locally on load.")
    st.markdown("[Findings and reproduction](?view=methodology&doc=improvement-1) · "
        "[Additional historical holdout protocol · finalized, not registered](?view=methodology&doc=next-protocol)")


def update_view():
    st.query_params["view"] = st.session_state["view"]
    if "doc" in st.query_params:
        del st.query_params["doc"]


def set_case():
    case = st.session_state["case"]
    st.session_state["start"] = date(2025, 7, 1) if case == "q3" else date(2025, 1, 1)
    st.session_state["end"] = date(2025, 9, 30) if case == "q3" else date(2025, 12, 31)
    st.session_state.pop("inspect", None)


def metric_card(label, value, caption):
    with st.container(border=True):
        st.metric(label, value)
        st.caption(caption)


def final_view(data):
    st.markdown('<div class="eyebrow">Frozen primary comparison · 01 Jan–31 Dec 2025</div>', unsafe_allow_html=True)
    st.title("HAR versus persistence")
    st.markdown('<div class="subtitle">A next-day volatility forecast, tested on the same 365 UTC calendar days.</div>', unsafe_allow_html=True)
    metrics = data.metrics()
    cols = st.columns([1, 1, 1.15, .85], gap="medium")
    with cols[0]:
        metric_card("HAR · primary QLIKE", f"{metrics.loc['har', 'mean_qlike']:.6f}", "Preselected candidate · lower is better")
    with cols[1]:
        metric_card("Persistence · primary QLIKE", f"{metrics.loc['persistence', 'mean_qlike']:.6f}", "Yesterday's realized variance")
    with cols[2]:
        metric_card("Paired QLIKE difference", f"{data.interval['full_mean']:+.6f}", "HAR minus persistence · lower favors HAR")
    with cols[3]:
        metric_card("Paired dates", str(int(data.interval["common_n"])), "365 / 365 complete · zero exclusions")
    left, right = st.columns([1.12, 1], gap="medium")
    with left, st.container(border=True):
        st.subheader("Primary effect & uncertainty")
        st.caption(f"Mean paired QLIKE difference · 95% interval [{data.interval['ci_low']:+.6f}, {data.interval['ci_high']:+.6f}]")
        margin = data.protocol["config"]["practical_qlike_reduction"]
        st.altair_chart(interval_chart(data.interval, margin), width="stretch", key="primary-interval")
        st.caption(f"Prespecified practical margin: {margin:.2f} QLIKE units. The difference must be below −{margin:.2f}, with the interval below zero.")
    with right, st.container(border=True):
        st.subheader("Secondary: volatility MAE")
        h, p = st.columns(2)
        h.metric("HAR · MAE (pp)", f"{metrics.loc['har', 'mae_volatility_pp']:.6f}")
        p.metric("Persistence · MAE (pp)", f"{metrics.loc['persistence', 'mae_volatility_pp']:.6f}")
        st.markdown(f"Paired difference **{data.mae_interval['full_mean']:+.6f} pp**  \n95% interval **[{data.mae_interval['ci_low']:+.6f}, {data.mae_interval['ci_high']:+.6f}] pp**")
        st.caption("Percentage points of daily volatility. Secondary and exploratory; no multiplicity adjustment.")
    st.markdown('<div class="finding"><strong>The frozen primary rule is met for this 2025 sample.</strong> '
        'HAR improves QLIKE over persistence; the annual secondary MAE also favors HAR. '
        'This is historical evidence for one market and year, not a guarantee about future forecasts.</div>', unsafe_allow_html=True)
    st.markdown("The improvement is **not uniform**: HAR had higher MAE in Q3 and in the prespecified extreme-day subgroup. "
        "[Explore those dates](?view=explorer) · [Read the M5 findings](?view=methodology&doc=m5-results)")
    st.markdown('<div class="footnote divider">QLIKE = log(h) + y/h on daily variance; scores can be negative. '
        'Paired moving-block bootstrap: 7 consecutive calendar days, 2,000 replicates, seed 42. '
        'These intervals compare mean losses; they are not daily prediction intervals.</div>', unsafe_allow_html=True)


def explorer_view(data):
    st.markdown('<div class="eyebrow">2025 final test · descriptive exploration</div>', unsafe_allow_html=True)
    st.title("Forecast explorer")
    st.caption("Inspect saved forecasts and outcomes. Date filters do not change the frozen annual comparison or its interval.")
    if "case" not in st.session_state:
        st.session_state["case"] = "all"
    st.radio("Saved diagnostic", list(CASES), format_func=CASES.get, key="case", horizontal=True, on_change=set_case)
    if "start" not in st.session_state:
        st.session_state["start"], st.session_state["end"] = date(2025, 1, 1), date(2025, 12, 31)
    start_column, end_column, note = st.columns([1, 1, 2])
    start = start_column.date_input("Start date (UTC)", min_value=date(2025, 1, 1), max_value=date(2025, 12, 31), key="start", format="YYYY-MM-DD")
    end = end_column.date_input("End date (UTC)", min_value=date(2025, 1, 1), max_value=date(2025, 12, 31), key="end", format="YYYY-MM-DD")
    try:
        selected = window(data.daily, start, end)
    except ValueError as error:
        st.warning(str(error))
        return
    case = st.session_state["case"]
    if case == "q3":
        metrics = data.metrics("2025-Q3")
        h, p = metrics.loc["har", "mae_volatility_pp"], metrics.loc["persistence", "mae_volatility_pp"]
        st.info(f"Saved Q3 diagnostic · 92 paired dates: HAR MAE {h:.6f} pp versus persistence {p:.6f} pp "
            f"(HAR minus persistence {h-p:+.6f} pp). HAR was worse on this secondary metric. Descriptive, unadjusted.")
    if case == "extreme":
        metrics = data.final["extreme_subgroup_metrics"]
        metrics = metrics.loc[metrics["period"].eq("overall")].set_index("model")
        h, p = metrics.loc["har", "mae_volatility_pp"], metrics.loc["persistence", "mae_volatility_pp"]
        st.info(f"Saved extreme-day diagnostic · {data.report['extreme_common_n']} dates: HAR MAE {h:.6f} pp versus persistence "
            f"{p:.6f} pp ({h-p:+.6f} pp). Threshold: 2020–2022 training RV 90th percentile, fixed before the test. Descriptive, unadjusted.")
    choices = selected.loc[selected["extreme"]] if case == "extreme" else selected
    note.caption(f"Selected window: {len(selected)} paired dates · daily volatility in % · all dates in UTC")
    if choices.empty:
        st.info("No saved extreme target falls in this window. Expand the date range or choose Full year.")
        st.altair_chart(forecast_chart(selected, selected["target_date"].iloc[0].date(), True), width="stretch")
        return
    options = choices["target_date"].dt.date.tolist()
    if st.session_state.get("inspect") not in options:
        st.session_state["inspect"] = options[0]
    inspect = st.selectbox("Inspect a target day (UTC)", options, format_func=lambda value: value.isoformat(), key="inspect")
    st.altair_chart(forecast_chart(selected, inspect, case == "extreme"), width="stretch", key="forecast-series")
    if case == "extreme":
        st.caption("Amber diamonds mark the fixed extreme-day subgroup. The chart keeps the actual calendar and surrounding observations.")
    day = inspect_day(data, inspect)
    st.subheader(f"Day detail · {inspect.isoformat()}")
    timing, values = st.columns([1, 1.45])
    with timing:
        st.markdown(f"**Logical forecast issue:** {day['logical_cutoff'].strftime('%Y-%m-%d %H:%M UTC')}  \n"
            f"**Target date:** {day['target_date'].strftime('%Y-%m-%d')} UTC  \n"
            f"**Information through:** {day['feature_date'].strftime('%Y-%m-%d')} UTC")
        st.metric("Observed daily volatility (%)", f"{day['observed']:.6f}")
        st.caption("Logical historical issue time after the preceding day completed. Actual retrospective execution was in November 2026; this was not a live publication.")
    with values:
        table = pd.DataFrame([dict(Model=name, **{"Forecast (%)": day[model], "Signed error (pp)": day[model + "_signed_error_pp"],
            "Absolute error (pp)": day[model + "_absolute_error_pp"], "QLIKE": day[model + "_qlike"]})
            for model, name in [("har", "HAR"), ("persistence", "Persistence")]])
        st.dataframe(table, column_config={column: st.column_config.NumberColumn(format="%.6f")
            for column in table.columns if column != "Model"}, hide_index=True, width="stretch")
        st.caption("Signed error = forecast minus observed volatility. Positive means overprediction; absolute errors are percentage points, not percent returns.")
        st.markdown(f"HAR minus persistence absolute error: **{day['mae_disadvantage_pp']:+.6f} pp**.")


def methodology_view(data):
    st.markdown('<div class="eyebrow">Design, lineage & limitations</div>', unsafe_allow_html=True)
    st.title("Methodology & provenance")
    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("What is being forecast?")
        st.markdown("Five-minute close-to-close **log returns** are squared and summed within a complete UTC day. "
            "This daily realized variance is the target. The displayed daily volatility is its square root, multiplied by 100; it is not annualized.")
        st.code("r[d,k] = log(close[d,k] / preceding_close)\nRV[d] = sum(r[d,k]²), 288 adjacent returns\nDaily volatility (%) = 100 × sqrt(RV[d])", language="text")
        st.markdown("The first return requires the preceding day's final close. It belongs to the current bar's UTC open date. Missing returns are not filled with zero.")
        st.subheader("Why 1, 7 and 30 days?")
        st.markdown("HAR combines yesterday's variance with arithmetic means over the preceding **7 and 30 consecutive calendar days**. "
            "These are calendar windows for a 24/7 market. No invalid day is compressed out of the history.")
        st.code("forecast RV[D] = intercept\n  + β1 × RV[D−1]\n  + β7 × mean(RV[D−7 … D−1])\n  + β30 × mean(RV[D−30 … D−1])", language="text")
        st.markdown("An expanding OLS fit is updated on the **first UTC date of each month**, using only targets completed by that origin. "
            "Coefficients stay fixed within each month; daily components update. January uses development observations, and later fits may use earlier completed test days. "
            "Predictor scaling is learned within each training window. Targets remain variance levels; finite forecasts have a 1e-12 floor, with no log retransformation.")
    with right, st.container(border=True):
        st.subheader("Evidence record")
        st.markdown("**Market:** Binance spot ETH/USDT  \n**Source:** Binance Vision monthly archives  \n"
            "**Target dates:** 2025-01-01–2025-12-31 UTC  \n**Coverage:** 105,120 five-minute candles; 365 complete days  \n"
            "**Exclusions:** 0 final dates  \n**Source units:** 2025 microseconds; preceding 2024 close in milliseconds  \n"
            "**Issue convention:** target-day 00:00 UTC, after the preceding day completes")
        st.caption("The idealized information cutoff allows a nominal 00:05 processing delay. Archives do not prove historical delivery at midnight.")
        st.markdown("**Frozen protocol ID**")
        st.code(PROTOCOL_ID, language=None)
        st.markdown("[Accepted protocol](?view=methodology&doc=final-protocol) · [Full final results](?view=methodology&doc=m5-results)")
        with st.expander("Protocol & model SHA-256"):
            st.code(data.report["protocol_sha256"], language=None)
            st.code(data.protocol["models_sha256"], language=None)
        st.caption(f"Saved final run: {escape(data.final_run)}. All values are read locally; the viewer does not train, download market data or provide trading signals.")
    with st.expander("2023–2024 development comparison · not the final test"):
        st.markdown("The bounded 12-setting tree search used 2021–2022 training targets. The table below is the separate "
            "**2023–2024 development validation** on 700 common dates. The fixed simplicity/uncertainty rule retained HAR; an inconclusive tree-versus-HAR interval does not establish equivalence.")
        frame = data.development["common_metrics"]
        frame = frame.loc[frame["period"].eq("overall"), ["model", "n", "mean_qlike", "mae_volatility_pp"]].rename(
            columns=dict(model="Model", n="Paired dates", mean_qlike="QLIKE", mae_volatility_pp="Volatility MAE (pp)"))
        st.dataframe(frame, column_config={column: st.column_config.NumberColumn(format="%.6f")
            for column in ["QLIKE", "Volatility MAE (pp)"]}, hide_index=True, width="stretch")
        st.markdown("[M4 development findings](?view=methodology&doc=m4-results)")
    with st.expander("2025 supplementary four-model results · descriptive, not reselection"):
        st.caption("HAR was selected before the final test. Lower descriptive tree losses do not replace it or create an additional confirmatory claim.")
        frame = data.final["common_metrics"]
        frame = frame.loc[frame["period"].eq("overall"), ["model", "n", "mean_qlike", "mae_volatility_pp"]].rename(
            columns=dict(model="Model", n="Paired dates", mean_qlike="QLIKE", mae_volatility_pp="Volatility MAE (pp)"))
        st.dataframe(frame, column_config={column: st.column_config.NumberColumn(format="%.6f")
            for column in ["QLIKE", "Volatility MAE (pp)"]}, hide_index=True, width="stretch")
    st.markdown("**Limits.** One venue and final year; realized variance is a proxy; the block bootstrap describes a saved loss sequence. "
        "MAE, quarter/subgroup and additional model comparisons are secondary or exploratory and unadjusted. "
        "The test is now opened and cannot be reused to tune models. Public hosting remains subject to the recorded dataset/display rights.")
    doc_key = st.query_params.get("doc", "m5-results")
    if doc_key not in DOCS:
        doc_key = "m5-results"
    with st.expander("Read repository documentation", expanded="doc" in st.query_params):
        selected = st.selectbox("Repository document", list(DOCS), index=list(DOCS).index(doc_key), format_func=lambda key: DOCS[key][0], key="document")
        st.caption(DOCS[selected][1])
        st.markdown(read_document(selected))


st.markdown('<div class="brand"><span class="brand-symbol">◈</span> ETH VOLATILITY LAB '
    '<span class="brand-right">BINANCE SPOT · ETH/USDT · HISTORICAL RESEARCH</span></div>', unsafe_allow_html=True)
initial = st.query_params.get("view", "final")
if "view" not in st.session_state:
    st.session_state["view"] = initial if initial in VIEWS else "final"
st.radio("View", list(VIEWS), format_func=VIEWS.get, key="view", horizontal=True, label_visibility="collapsed", on_change=update_view)
try:
    if st.session_state["view"] == "correlations":
        correlation_run = os.environ.get("ETH_VOLATILITY_CORRELATION_RUN", CORRELATION_RUN)
        data = cached_correlations(correlation_run, correlation_key(ROOT, correlation_run))
    else:
        final_run = os.environ.get("ETH_VOLATILITY_FINAL_RUN", FINAL_RUN)
        development_run = os.environ.get("ETH_VOLATILITY_DEVELOPMENT_RUN", DEVELOPMENT_RUN)
        data = cached_evidence(final_run, development_run, artifact_key(ROOT, final_run, development_run))
except (ArtifactError, ValueError) as error:
    st.error(str(error))
    if isinstance(error, ArtifactError):
        st.markdown("Reproduce the missing or mismatched saved run **outside this app**, from the repository root, then restart the dashboard with the shown run setting. Choose a fresh output ID if the shown rebuilt directory already exists:")
        st.code(error.command, language="powershell")
        if isinstance(error, CorrelationArtifactError):
            st.caption("Correlation generation requires the accepted local M1 development snapshot. It reads only 2020–2022 targets and prior warm-up, performs no download or fit, and leaves M5 unchanged. See docs/reproduction.md for source setup.")
        else:
            st.caption("The external reconstruction uses the original protocol and accepted source checksums; it downloads only missing inputs. Versioned protocol files must be restored from the repository if absent; do not create a new freeze after final access.")
    st.stop()
if st.session_state["view"] == "final":
    final_view(data)
elif st.session_state["view"] == "explorer":
    explorer_view(data)
elif st.session_state["view"] == "correlations":
    correlation_view(data)
else:
    methodology_view(data)
st.markdown('<div class="footnote divider">ETH/USDT, not ETH/USD · UTC calendar days · Daily volatility in %, errors in percentage points · '
    f'Frozen protocol {PROTOCOL_ID} · Local saved-artifact viewer</div>', unsafe_allow_html=True)
