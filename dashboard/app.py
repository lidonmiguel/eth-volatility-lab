"""Local read-only portfolio dashboard. Launch through Streamlit; no research jobs run here."""

import base64
from datetime import date
from functools import lru_cache
from html import escape
import os
from pathlib import Path
import re

import pandas as pd
import streamlit as st

from artifacts import (ArtifactError, BLOCK_DAYS, COMPARATORS, DOCS, DEVELOPMENT_RUN, FINAL_RUN, PROTOCOL_ID, ROOT,
    artifact_key, inspect_day, load_evidence, read_document, window, window_summary)
from charts import correlation_chart, forecast_chart, interval_chart
from correlations import (CORRELATION_RUN, LABELS, CorrelationArtifactError, correlation_key,
    exclusion_tables, load_correlations, strongest)
from holdout import (HOLDOUT_RUN, REGISTRATION_ID, REGISTRATION_URL, HoldoutArtifactError,
    holdout_key, load_holdout)

VIEWS = dict(final="2025 final evaluation", holdout="2026 historical holdout", explorer="Forecast explorer",
    correlations="Training correlations", methodology="Methodology & provenance")
CASES = dict(all="Full year", q3="Q3: higher HAR MAE", extreme="Extreme days: higher HAR MAE")
BLOCK_LABELS = {7: "7-day blocks (primary)", 14: "14-day (sensitivity)", 30: "30-day (sensitivity)"}
COMPARATOR_LABELS = dict(persistence="Persistence (primary)", ewma="EWMA (secondary)", tree="Tree (descriptive only)")
MODEL_NAMES = dict(har="HAR", persistence="Persistence", ewma="EWMA")
DASHBOARD = Path(__file__).parent
FONTS = [("Host Grotesk", 400, "host-grotesk-400.woff2"), ("Host Grotesk", 500, "host-grotesk-500.woff2"),
    ("Atkinson Hyperlegible Mono", 400, "atkinson-hyperlegible-mono-400.woff2"),
    ("Atkinson Hyperlegible Mono", 500, "atkinson-hyperlegible-mono-500.woff2")]


@lru_cache(maxsize=1)
def stylesheet():
    """Bundled OFL fonts as data URIs plus the local stylesheets; no request leaves the machine."""
    faces = []
    for family, weight, name in FONTS:
        path = DASHBOARD / "fonts" / name
        if path.is_file():
            data = base64.b64encode(path.read_bytes()).decode("ascii")
            faces.append(f'@font-face {{ font-family: "{family}"; font-style: normal; font-weight: {weight}; '
                f'font-display: swap; src: url(data:font/woff2;base64,{data}) format("woff2"); }}')
    sheets = [(DASHBOARD / name).read_text(encoding="utf-8") for name in ("tokens.css", "base.css", "style.css")]
    return re.sub(r"^@import [^\n]*\n", "", "\n".join(faces + sheets), flags=re.M)


st.set_page_config(page_title="ETH Volatility Lab", page_icon=str(DASHBOARD / "favicon.svg"), layout="wide", initial_sidebar_state="collapsed")
st.markdown("<style>" + stylesheet() + "</style>", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def cached_evidence(final_run, development_run, signature, preview=False, preview_signature=None):
    if preview:
        from reconstructed import load_reconstructed_preview
        return load_reconstructed_preview(ROOT)
    return load_evidence(ROOT, final_run, development_run)


@st.cache_data(show_spinner=False)
def cached_correlations(run, signature):
    return load_correlations(ROOT, run)


@st.cache_data(show_spinner=False)
def cached_holdout(run, signature):
    return load_holdout(ROOT, run)


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


def lead(text):
    html(f'<p class="lead">{text}</p>')


def verdict(met, state, text):
    """A state chip (amber: a pre-registered decision people made) beside the plain finding."""
    chip = "chip chip--met" if met else "chip"
    html(f'<div class="verdict"><span class="{chip}">{escape(state)}</span><p>{text}</p></div>')


def stat(column, label, value, caption):
    with column:
        st.metric(label, value)
        st.caption(caption)


def block_choice(key):
    return st.radio("Bootstrap block length", list(BLOCK_DAYS), format_func=BLOCK_LABELS.get, key=key, horizontal=True,
        help="Seven-day blocks are the pre-declared primary setting. 14 and 30 days are the saved sensitivity runs; "
        "they never replace the frozen decision.")


def holdout_view(data):
    st.title("January–October 2026 historical holdout")
    lead("A replication of the fixed <strong>HAR versus persistence</strong> comparison on <strong>304 UTC target dates</strong>, "
        "1 January to 31 October 2026. This is an additional historical holdout, not prospective forecasting or a replacement for the 2025 final evaluation.")
    metrics = data.metrics()
    primary = data.interval()
    with st.container(key="stats-holdout"):
        columns = st.columns([1, 1, 1.25, .8])
        stat(columns[0], "HAR · primary QLIKE", f"{metrics.loc['har', 'full_qlike']:.6f}", "Registered candidate; lower is better")
        stat(columns[1], "Persistence · primary QLIKE", f"{metrics.loc['persistence', 'full_qlike']:.6f}", "Primary comparator")
        stat(columns[2], "Paired QLIKE difference", f"{primary['full_mean']:+.6f}", "HAR minus persistence")
        stat(columns[3], "Paired dates", str(int(primary["common_n"])), "304 of 304 valid and common, zero exclusions")
    left, right = st.columns([1.12, 1], gap="medium")
    with left, st.container(key="panel-holdout-primary"):
        st.subheader("Registered primary result")
        block = block_choice("holdout_block")
        shown = data.interval(block_days=block)
        st.caption(f"95% paired interval [{shown['ci_low']:+.6f}, {shown['ci_high']:+.6f}], {block}-day blocks")
        margin = data.config["practical_qlike_reduction"]
        st.altair_chart(interval_chart(shown, margin), width="stretch", key="holdout-primary-interval")
        st.markdown(f"**Full mean:** {primary['full_mean']:+.6f} on **{int(primary['common_n'])} dates**.  \n"
            f"**Bootstrap-supported mean:** {primary['covered_mean']:+.6f} on **{int(primary['covered_n'])} dates**.")
        st.caption(f"Original M5 criterion: both means strictly below -{margin:.2f} QLIKE units and an available "
            "seven-day interval with upper bound below zero. Full and supported samples coincide here because every date has block support.")
        if block != 7:
            st.caption(f"The {block}-day interval is a saved sensitivity. The registered decision uses seven-day blocks only.")
    with right, st.container(key="panel-holdout-secondary"):
        st.subheader("Secondary: persistence has lower MAE")
        h, p = st.columns(2)
        h.metric("HAR · MAE (pp)", f"{metrics.loc['har', 'full_mae_pp']:.6f}")
        p.metric("Persistence · MAE (pp)", f"{metrics.loc['persistence', 'full_mae_pp']:.6f}")
        mae = data.interval(loss="delta_mae_pp", block_days=block)
        st.markdown(f"HAR minus persistence: **{mae['full_mean']:+.6f} pp**.  \n"
            f"Exploratory 95% interval, {block}-day blocks: **[{mae['ci_low']:+.6f}, {mae['ci_high']:+.6f}] pp**.")
        st.caption("Percentage points of unannualized daily volatility. HAR's QLIKE improvement does not extend to volatility MAE.")
    st.success("HAR met the registered primary QLIKE criterion against persistence on all 304 dates. "
        "This does not establish superiority on every metric or every day.")
    secondary = data.interval("ewma")
    st.subheader("Secondary: HAR versus frozen EWMA (lambda = 0.80)")
    st.markdown(f"Paired QLIKE difference: **{secondary['full_mean']:+.6f}** (full and supported: **304 dates**); "
        f"95% interval **[{secondary['ci_low']:+.6f}, {secondary['ci_high']:+.6f}]**. "
        "The interval includes zero: the comparison is **inconclusive**, which does not establish equivalence.")
    st.caption("Secondary comparisons and MAE intervals are exploratory and unadjusted for multiple comparisons.")
    score_table = metrics.reset_index()[["model", "full_qlike", "supported_qlike", "full_mae_pp"]].rename(columns={
        "model": "Model", "full_qlike": "Full QLIKE", "supported_qlike": "Supported QLIKE", "full_mae_pp": "Volatility MAE (pp)"})
    score_table["Model"] = score_table["Model"].map({"har": "HAR", "persistence": "Persistence", "ewma": "Frozen EWMA (0.80)"})
    st.dataframe(score_table, hide_index=True, width="stretch", column_config={
        key: st.column_config.NumberColumn(format="%.6f") for key in score_table.columns if key != "Model"})
    st.subheader("Prespecified influential-date sensitivity")
    rows = []
    for count in [5, 10]:
        row = data.interval(scenario=f"exclude_{count}")
        rows.append({"Excluded influential dates": count, "Full dates": int(row["common_n"]),
            "Supported dates": int(row["covered_n"]), "Full QLIKE difference": row["full_mean"],
            "Supported QLIKE difference": row["covered_mean"], "95% lower": row["ci_low"], "95% upper": row["ci_high"]})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", column_config={
        key: st.column_config.NumberColumn(format="%+.6f") for key in rows[0] if "difference" in key or "95%" in key})
    ten = data.interval(scenario="exclude_10")
    st.warning(f"After excluding the ten most influential dates, the interval includes zero "
        f"[{ten['ci_low']:+.6f}, {ten['ci_high']:+.6f}]. The favorable uncertainty conclusion is sensitive to valid influential observations.")
    st.caption("Rank each scenario independently from the original sample by absolute HAR-minus-persistence QLIKE difference, "
        "ties by UTC date; exclude five or ten total without refitting. Rebuilt blocks never bridge gaps. "
        "January 1 is unsupported after five deletions; January 1 and August 18 after ten, explaining 299/298 and 294/292. "
        "These outcome-selected sensitivities are descriptive and cannot replace the headline test.")
    st.markdown("[2026 report](?view=methodology&doc=2026-results), "
        "[reproduction guide](?view=methodology&doc=reproduction), "
        f"[private registration]({REGISTRATION_URL}) and the [2025 final evaluation](?view=final).")
    with st.expander("2026 coverage & registration provenance"):
        st.markdown("**Market:** Binance spot ETH/USDT, not ETH/USD.  \n"
            "**Targets:** 2026-01-01 through 2026-10-31 UTC.  \n"
            "**Timing:** target-day 00:00 UTC information cutoff, nominal 00:05 processing delay.  \n"
            f"**Monthly expanding HAR refits:** {data.report['monthly_refits']}; settings fixed before access.  \n"
            "**Data quality:** checksum-verified archives, 304 valid/common targets, zero exclusions.")
        st.code(REGISTRATION_ID, language=None)
        st.caption(f"Saved verified receipt: {data.receipt['registered_at_utc']}. Registration commit: {data.receipt['registration_commit']}.")
        st.caption(f"Saved run: {data.run}. The app validates local numerical evidence and saved registration hashes; "
            "it does not contact GitHub to reverify publication, download data, fit models or produce trading signals.")
    st.caption("QLIKE = log(h) + y/h on daily variance; negative scores are valid. Paired gap-aware bootstrap: "
        "seven calendar days, 2,000 replicates, seed 42. This historical period is now opened; no retuning claim is made.")


def correlation_view(data):
    st.title("How much do HAR inputs overlap?")
    lead("Descriptive evidence from 2020–2022 training targets only. The <strong>1-day window is inside both longer windows</strong>, "
        "and all seven daily observations in the 7-day mean also appear in the 30-day mean.")
    report = data.report
    with st.container(key="stats-correlations"):
        left, middle, right = st.columns(3)
        left.metric("Complete rows, both matrices", str(report["included_n"]))
        middle.metric("Excluded target dates", str(report["excluded_n"]))
        right.metric("Requested calendar dates", str(report["calendar_n"]))
    st.caption(f"Included target dates: {report['first_included_target']} through {report['last_included_target']} UTC. "
        f"Requested targets: {report['target_start']} through {report['target_end']}. Excluded dates remain gaps; no zero fill or pairwise deletion.")
    st.markdown("Each row forecasts target day **D** at **D 00:00 UTC**, after D−1 completes. "
        "The inputs use RV through D−1; **Next-day RV (target)** means RV[D], the following day relative to that last completed input day. "
        "The target is known only after D ends. All four variables are variance levels in squared decimal-return units.")
    columns = st.columns(2, gap="medium")
    for column, method in zip(columns, ["pearson", "spearman"], strict=True):
        matrix = data.matrix(method)
        finding = strongest(matrix)
        pair, target = finding["predictor_pair"], finding["target_association"]
        with column, st.container(key=f"panel-correlation-{method}"):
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
    st.markdown("[Findings and reproduction](?view=methodology&doc=improvement-1) and the "
        "[additional historical holdout protocol (finalized, not registered)](?view=methodology&doc=next-protocol).")


def update_view():
    st.query_params["view"] = st.session_state["view"]
    if "doc" in st.query_params:
        del st.query_params["doc"]


def set_case():
    case = st.session_state["case"]
    st.session_state["start"] = date(2025, 7, 1) if case == "q3" else date(2025, 1, 1)
    st.session_state["end"] = date(2025, 9, 30) if case == "q3" else date(2025, 12, 31)
    st.session_state.pop("inspect", None)


def final_view(data):
    st.title("HAR versus persistence")
    lead("Next-day ETH/USDT volatility forecasts, scored on the same 365 UTC calendar days of 2025 "
        "under a protocol frozen before any test data were read.")
    metrics = data.metrics()
    with st.container(key="stats-final"):
        cols = st.columns([1, 1, 1.25, .8])
        stat(cols[0], "HAR · primary QLIKE", f"{metrics.loc['har', 'mean_qlike']:.6f}", "Preselected candidate; lower is better")
        stat(cols[1], "Persistence · primary QLIKE", f"{metrics.loc['persistence', 'mean_qlike']:.6f}", "Yesterday's realized variance")
        stat(cols[2], "Paired QLIKE difference", f"{data.interval['full_mean']:+.6f}", "HAR minus persistence; negative favors HAR")
        stat(cols[3], "Paired dates", str(int(data.interval["common_n"])), "365 of 365 complete, zero exclusions")
    margin = data.protocol["config"]["practical_qlike_reduction"]
    left, right = st.columns([1.12, 1], gap="medium")
    with left, st.container(key="panel-final-primary"):
        st.subheader("Primary effect and uncertainty")
        block = block_choice("final_block")
        shown = data.block_interval(block)
        st.caption(f"Mean paired QLIKE difference, 95% interval [{shown['ci_low']:+.6f}, {shown['ci_high']:+.6f}], {block}-day blocks")
        st.altair_chart(interval_chart(shown, margin), width="stretch", key="primary-interval")
        st.caption(f"Prespecified practical margin: {margin:.2f} QLIKE units. The difference must be below −{margin:.2f}, with the interval below zero.")
        if block != 7:
            st.caption(f"The {block}-day interval is a saved sensitivity. The frozen decision uses seven-day blocks only.")
    with right, st.container(key="panel-final-secondary"):
        st.subheader("Secondary: volatility MAE")
        h, p = st.columns(2)
        h.metric("HAR · MAE (pp)", f"{metrics.loc['har', 'mae_volatility_pp']:.6f}")
        p.metric("Persistence · MAE (pp)", f"{metrics.loc['persistence', 'mae_volatility_pp']:.6f}")
        mae = data.block_interval(block, "delta_mae_pp")
        st.markdown(f"Paired difference **{mae['full_mean']:+.6f} pp**  \n95% interval, {block}-day blocks: **[{mae['ci_low']:+.6f}, {mae['ci_high']:+.6f}] pp**")
        st.caption("Percentage points of daily volatility. Secondary and exploratory; no multiplicity adjustment.")
    primary = data.interval
    met = primary["full_mean"] < -margin and primary["ci_high"] < 0
    verdict(met, "Frozen rule met" if met else "Frozen rule not met",
        "<strong>The frozen primary rule is met for this 2025 sample.</strong> HAR improves QLIKE over persistence; "
        "the annual secondary MAE also favors HAR. This is historical evidence for one market and year, not a guarantee about future forecasts."
        if met else "The saved seven-day interval does not satisfy the frozen rule.")
    st.markdown("The improvement is **not uniform**: HAR had higher MAE in Q3 and in the prespecified extreme-day subgroup. "
        "[Explore those dates](?view=explorer) or [read the M5 findings](?view=methodology&doc=m5-results).")
    with st.container(key="panel-final-periods"):
        st.subheader("Where the 2025 result holds")
        comparator = st.radio("Compare HAR with", list(COMPARATORS), format_func=COMPARATOR_LABELS.get, key="final_comparator", horizontal=True)
        table = data.period_comparison(comparator)
        st.dataframe(table, hide_index=True, width="stretch", column_config={
            key: st.column_config.NumberColumn(format="%+.6f" if "difference" in key else "%.6f")
            for key in table.columns if key not in {"Period", "Dates"}})
        st.caption("Differences of saved common-sample means, HAR minus the comparator; negative favors HAR on that metric. "
            "Quarters were not separate pre-registered tests and carry no intervals. "
            + ("The tree was not selected before the test; its 2025 losses are descriptive and do not reopen model choice."
                if comparator == "tree" else "EWMA is a secondary comparator; its full-year interval is in the M5 findings."
                if comparator == "ewma" else "Q3 is where HAR's MAE was higher despite a lower QLIKE."))
    html('<p class="footnote">QLIKE = log(h) + y/h on daily variance; scores can be negative. '
        'Paired moving-block bootstrap: 7 consecutive calendar days, 2,000 replicates, seed 42. '
        'These intervals compare mean losses; they are not daily prediction intervals.</p>')


def explorer_view(data):
    st.title("Forecast explorer")
    st.caption("Inspect saved 2025 forecasts and outcomes. Date filters are descriptive and do not change the frozen annual comparison or its interval.")
    if "case" not in st.session_state:
        st.session_state["case"] = "all"
    with st.container(key="panel-explorer-controls"):
        st.radio("Saved diagnostic", list(CASES), format_func=CASES.get, key="case", horizontal=True, on_change=set_case)
        if "start" not in st.session_state:
            st.session_state["start"], st.session_state["end"] = date(2025, 1, 1), date(2025, 12, 31)
        start_column, end_column, toggle_column = st.columns([1, 1, 1.2])
        start = start_column.date_input("Start date (UTC)", min_value=date(2025, 1, 1), max_value=date(2025, 12, 31), key="start", format="YYYY-MM-DD")
        end = end_column.date_input("End date (UTC)", min_value=date(2025, 1, 1), max_value=date(2025, 12, 31), key="end", format="YYYY-MM-DD")
        with toggle_column:
            st.toggle("Show frozen EWMA (secondary)", key="show_ewma",
                help="The daily EWMA forecast (decay 0.80) from the same saved 2025 loss ledger.")
    show_ewma = st.session_state.get("show_ewma", False)
    try:
        selected = window(data.daily, start, end)
    except ValueError as error:
        st.warning(str(error))
        return
    case = st.session_state["case"]
    if case == "q3":
        metrics = data.metrics("2025-Q3")
        h, p = metrics.loc["har", "mae_volatility_pp"], metrics.loc["persistence", "mae_volatility_pp"]
        st.info(f"Saved Q3 diagnostic, 92 paired dates: HAR MAE {h:.6f} pp versus persistence {p:.6f} pp "
            f"(HAR minus persistence {h-p:+.6f} pp). HAR was worse on this secondary metric. Descriptive, unadjusted.")
    if case == "extreme":
        metrics = data.final["extreme_subgroup_metrics"]
        metrics = metrics.loc[metrics["period"].eq("overall")].set_index("model")
        h, p = metrics.loc["har", "mae_volatility_pp"], metrics.loc["persistence", "mae_volatility_pp"]
        st.info(f"Saved extreme-day diagnostic, {data.report['extreme_common_n']} dates: HAR MAE {h:.6f} pp versus persistence "
            f"{p:.6f} pp ({h-p:+.6f} pp). Threshold: 2020–2022 training RV 90th percentile, fixed before the test. Descriptive, unadjusted.")
    choices = selected.loc[selected["extreme"]] if case == "extreme" else selected
    if choices.empty:
        st.info("No saved extreme target falls in this window. Expand the date range or choose Full year.")
        st.altair_chart(forecast_chart(selected, selected["target_date"].iloc[0].date(), True, show_ewma), width="stretch")
        return
    options = choices["target_date"].dt.date.tolist()
    if st.session_state.get("inspect") not in options:
        st.session_state["inspect"] = options[0]
    inspect = st.selectbox("Inspect a target day (UTC)", options, format_func=lambda value: value.isoformat(), key="inspect")
    st.altair_chart(forecast_chart(selected, inspect, case == "extreme", show_ewma), width="stretch", key="forecast-series")
    if case == "extreme":
        st.caption("Amber diamonds mark the fixed extreme-day subgroup. The chart keeps the actual calendar and surrounding observations.")
    summary = window_summary(selected)
    models = ["har", "persistence"] + (["ewma"] if show_ewma else [])
    cells = "".join(f'<div><dt>{MODEL_NAMES[m]}</dt><dd class="measured">{summary[m]["mae_pp"]:.4f}&nbsp;pp</dd>'
        f'<dd class="note">bias {summary[m]["bias_pp"]:+.4f}&nbsp;pp, QLIKE {summary[m]["qlike"]:.4f}</dd></div>' for m in models)
    closer = int((selected["har_absolute_error_pp"] < selected["persistence_absolute_error_pp"]).sum())
    html(f'<section class="window" aria-label="Selected window summary"><h3>Selected window: {len(selected)} paired dates, '
        f'{escape(selected["date_label"].iloc[0])} to {escape(selected["date_label"].iloc[-1])}</h3>'
        f'<dl class="window-stats">{cells}</dl><p class="note">Mean absolute error of daily volatility, mean signed error and mean QLIKE '
        f'over these saved days. HAR was closer than persistence on {closer} of {len(selected)} days. '
        'Descriptive only: a chosen window is not a test and has no interval.</p></section>')
    day = inspect_day(data, inspect)
    st.subheader(f"Day detail, {inspect.isoformat()}")
    timing, values = st.columns([1, 1.45], gap="medium")
    with timing:
        st.markdown(f"**Logical forecast issue:** {day['logical_cutoff'].strftime('%Y-%m-%d %H:%M UTC')}  \n"
            f"**Target date:** {day['target_date'].strftime('%Y-%m-%d')} UTC  \n"
            f"**Information through:** {day['feature_date'].strftime('%Y-%m-%d')} UTC")
        st.metric("Observed daily volatility (%)", f"{day['observed']:.6f}")
        st.caption("Logical historical issue time after the preceding day completed. Actual retrospective execution was in November 2026; this was not a live publication.")
    with values:
        table = pd.DataFrame([dict(Model=name, **{"Forecast (%)": day[model], "Signed error (pp)": day[model + "_signed_error_pp"],
            "Absolute error (pp)": day[model + "_absolute_error_pp"], "QLIKE": day[model + "_qlike"]})
            for model, name in [("har", "HAR"), ("persistence", "Persistence"), ("ewma", "EWMA (secondary)")]])
        st.dataframe(table, column_config={column: st.column_config.NumberColumn(format="%.6f")
            for column in table.columns if column != "Model"}, hide_index=True, width="stretch")
        st.caption("Signed error = forecast minus observed volatility. Positive means overprediction; absolute errors are percentage points, not percent returns.")
        st.markdown(f"HAR minus persistence absolute error: **{day['mae_disadvantage_pp']:+.6f} pp**.")


def methodology_view(data):
    st.title("Methodology & provenance")
    lead("Design, data lineage and limitations of the frozen 2025 comparison.")
    left, right = st.columns([1.25, 1], gap="large")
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
    with right, st.container(key="panel-evidence"):
        st.subheader("Evidence record")
        st.markdown("**Market:** Binance spot ETH/USDT  \n**Source:** Binance Vision monthly archives  \n"
            "**Target dates:** 2025-01-01–2025-12-31 UTC  \n**Coverage:** 105,120 five-minute candles; 365 complete days  \n"
            "**Exclusions:** 0 final dates  \n**Source units:** 2025 microseconds; preceding 2024 close in milliseconds  \n"
            "**Issue convention:** target-day 00:00 UTC, after the preceding day completes")
        st.caption("The idealized information cutoff allows a nominal 00:05 processing delay. Archives do not prove historical delivery at midnight.")
        st.markdown("**Frozen protocol ID**")
        st.code(PROTOCOL_ID, language=None)
        st.markdown("[Accepted protocol](?view=methodology&doc=final-protocol) and [full final results](?view=methodology&doc=m5-results)")
        with st.expander("Protocol & model SHA-256"):
            st.code(data.report["protocol_sha256"], language=None)
            st.code(data.protocol["models_sha256"], language=None)
        st.caption(f"Saved final run: {escape(data.final_run)}. All values are read locally; the viewer does not train, download market data or provide trading signals.")
    with st.expander("2023–2024 development comparison, not the final test"):
        st.markdown("The bounded 12-setting tree search used 2021–2022 training targets. The table below is the separate "
            "**2023–2024 development validation** on 700 common dates. The fixed simplicity/uncertainty rule retained HAR; an inconclusive tree-versus-HAR interval does not establish equivalence.")
        frame = data.development["common_metrics"]
        frame = frame.loc[frame["period"].eq("overall"), ["model", "n", "mean_qlike", "mae_volatility_pp"]].rename(
            columns=dict(model="Model", n="Paired dates", mean_qlike="QLIKE", mae_volatility_pp="Volatility MAE (pp)"))
        st.dataframe(frame, column_config={column: st.column_config.NumberColumn(format="%.6f")
            for column in ["QLIKE", "Volatility MAE (pp)"]}, hide_index=True, width="stretch")
        st.markdown("[M4 development findings](?view=methodology&doc=m4-results)")
    with st.expander("2025 supplementary four-model results: descriptive, not reselection"):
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


html('<header class="shell"><p class="wordmark">ETH Volatility Lab</p>'
    '<p class="scope">Binance spot ETH/USDT, historical research. Not investment advice.</p></header>')
initial = st.query_params.get("view", "final")
if "view" not in st.session_state:
    st.session_state["view"] = initial if initial in VIEWS else "final"
st.radio("View", list(VIEWS), format_func=VIEWS.get, key="view", horizontal=True, label_visibility="collapsed", on_change=update_view)
preview = os.environ.get("ETH_VOLATILITY_RECONSTRUCTION_PREVIEW") == "1"
if preview:
    st.warning("Independent numerical reconstruction preview. This does not replace original evidence or its exact hash checks. "
        "Report scores pass the existing absolute tolerance 1e-12; per-cell identity with original predictions is not established. "
        "See Numerical Reproduction CI for exact-check failures.")
try:
    if st.session_state["view"] == "holdout":
        holdout_run = os.environ.get("ETH_VOLATILITY_HOLDOUT_RUN", HOLDOUT_RUN)
        data = cached_holdout(holdout_run, holdout_key(ROOT, holdout_run))
    elif st.session_state["view"] == "correlations":
        correlation_run = os.environ.get("ETH_VOLATILITY_CORRELATION_RUN", CORRELATION_RUN)
        data = cached_correlations(correlation_run, correlation_key(ROOT, correlation_run))
    else:
        final_run = os.environ.get("ETH_VOLATILITY_FINAL_RUN", FINAL_RUN)
        development_run = os.environ.get("ETH_VOLATILITY_DEVELOPMENT_RUN", DEVELOPMENT_RUN)
        preview_paths = [ROOT / "reports/numerical-ci/result.json", ROOT / "ci/report-reference.json"]
        preview_signature = tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size) if path.is_file() else (str(path), None, None)
            for path in preview_paths) if preview else None
        data = cached_evidence(final_run, development_run, artifact_key(ROOT, final_run, development_run), preview, preview_signature)
except (ArtifactError, ValueError) as error:
    st.error(str(error))
    if isinstance(error, ArtifactError):
        st.markdown("Reproduce the missing or mismatched saved run **outside this app**, from the repository root, then restart the dashboard with the shown run setting. Choose a fresh output ID if the shown rebuilt directory already exists:")
        st.code(error.command, language="powershell")
        if isinstance(error, HoldoutArtifactError):
            st.caption("Requires the registered bundle, exact accepted pre-2026 history and verified 2026 cache. "
                "The external runner verifies registration online even with --offline. The app performs no recovery or fitting. "
                "See docs/reproduction.md, Registered January-October 2026 historical holdout, for bundle recovery and input prerequisites.")
        elif isinstance(error, CorrelationArtifactError):
            st.caption("Correlation generation requires the accepted local M1 development snapshot. It reads only 2020–2022 targets and prior warm-up, performs no download or fit, and leaves M5 unchanged. See docs/reproduction.md for source setup.")
        else:
            st.caption("The external reconstruction uses the original protocol and accepted source checksums; it downloads only missing inputs. Versioned protocol files must be restored from the repository if absent; do not create a new freeze after final access.")
    st.stop()
if os.environ.get("ETH_VOLATILITY_ORIGINAL_ROOT") and not preview and st.session_state["view"] not in {"holdout", "correlations"}:
    st.caption("Original-versus-reconstructed cells verified against checksum-pinned references. Numerical agreement does not imply byte identity.")
if st.session_state["view"] == "final":
    final_view(data)
elif st.session_state["view"] == "holdout":
    holdout_view(data)
elif st.session_state["view"] == "explorer":
    explorer_view(data)
elif st.session_state["view"] == "correlations":
    correlation_view(data)
else:
    methodology_view(data)
protocol_label = f"registered holdout {REGISTRATION_ID}" if st.session_state["view"] == "holdout" else f"frozen M5 protocol {PROTOCOL_ID}"
html('<footer class="footnote colophon"><p>ETH/USDT, not ETH/USD. UTC calendar days. Daily volatility in %, errors in percentage points. '
    f'Evidence: {escape(protocol_label)}. A read-only viewer of saved historical artifacts; it gives no trading signals or investment advice.</p>'
    '<p>Code, methodology and reproduction steps are in the '
    '<a href="https://github.com/lidonmiguel/eth-volatility-lab" target="_blank" rel="noopener">GitHub repository</a>.</p>'
    '<p>Derived from <a href="https://data.binance.vision/" target="_blank" rel="noopener">Binance Vision</a> ETH/USDT five-minute archives; '
    'this project aggregated them into daily realized variance, forecasts and metrics. Derived data and figures are licensed '
    '<a href="https://creativecommons.org/licenses/by-nc-sa/4.0/" target="_blank" rel="noopener">CC BY-NC-SA 4.0</a>. '
    'Binance does not sponsor, endorse or approve this project. The project code has no licence.</p></footer>')
