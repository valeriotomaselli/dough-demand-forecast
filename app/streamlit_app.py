"""Streamlit dashboard: tonight's dough decision, one year in euros, risk trade-off (M7).

Run it with::

    uv run streamlit run app/streamlit_app.py

This file is only the user interface. It reads the saved honest forecasts and simulates
the kitchen (ADR 0012): no model is fitted here, so statsmodels is never imported.
"""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from texts import day_label, eur, integer, month_label, pct, signed, t

try:
    import dough_forecast  # noqa: F401  (installed by `uv sync`)
except ModuleNotFoundError:
    # Safety net for hosts that install only the dependencies, not this project
    # (e.g. Streamlit Community Cloud): import the package straight from src/.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dough_forecast import dashboard, data, decision, evaluation  # noqa: E402
from dough_forecast.features import calendar_features  # noqa: E402

RULE_COLOR = "#1C64F2"
TRADITIONAL_COLOR = "#9CA3AF"

st.set_page_config(page_title="Dough demand forecast", page_icon="🍕", layout="wide")


# --- Data: read once, shared by all visitors (read-only) ----------------------------------


@st.cache_resource(show_spinner=False)
def inputs() -> tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    table = decision.load_forecast_table()
    ratios = decision.forecast_ratios(table["forecast"])
    features = calendar_features(data.load_calendar(), weather="forecast")
    return table, ratios, features


@st.cache_resource(show_spinner=False)
def kitchen(timing: str) -> dict:
    """Every simulated kitchen for one timing: the rule at each coverage on the test
    year and on the training period, and the traditional method."""
    table, ratios, _ = inputs()
    forecasts = table["forecast"]
    return {
        "test": evaluation.coverage_logs(forecasts, ratios, timing),
        "training": decision.training_logs(forecasts, ratios, timing),
        "traditional": decision.simulate_by_eye(timing),
    }


table, ratios, features = inputs()


# --- Sidebar: language and the restaurant's habits ---------------------------------------

lang = st.sidebar.radio(
    "Lingua / Language",
    ["it", "en"],
    format_func={"it": "Italiano", "en": "English"}.get,
    horizontal=True,
)
st.sidebar.header(t(lang, "sidebar_header"))
timing = st.sidebar.radio(
    t(lang, "timing"),
    ["after", "before"],
    format_func=lambda value: t(lang, f"timing_{value}"),
    help=t(lang, "timing_help"),
)
mode = st.sidebar.radio(
    t(lang, "mode"),
    list(decision.MODES),
    format_func=lambda value: t(lang, f"mode_{value}"),
    help=t(lang, "mode_help"),
)
extra_cost = 0.0
if mode == "bin":
    extra_cost = st.sidebar.number_input(
        t(lang, "extra_cost"), min_value=0.0, max_value=2.0, value=0.0, step=0.05
    )
costs = decision.mode_costs(mode, extra_cost)

with st.spinner():
    logs = kitchen(timing)
curve = evaluation.curve_from_logs(logs["test"], costs)
chosen = decision.cheapest_on_training(logs["training"], costs)
days = st.sidebar.slider(
    t(lang, "days"),
    min_value=0,
    max_value=int(curve["sold_out_days"].max()),
    value=int(curve.loc[chosen, "sold_out_days"]),
    help=t(lang, "days_help"),
    # a new slider (with the rule's choice) when the habits change
    key=f"days_{timing}_{mode}_{extra_cost}",
)
coverage = evaluation.coverage_for_slider(curve, days, chosen)
st.sidebar.caption(t(lang, "coverage_caption", coverage=pct(coverage, lang)))

rule_log = logs["test"][coverage]
traditional_log = logs["traditional"]


# --- Page --------------------------------------------------------------------------------

st.title(t(lang, "title"))
st.caption(t(lang, "subtitle"))
tab_tonight, tab_year, tab_risk = st.tabs(
    [t(lang, "tab_tonight"), t(lang, "tab_year"), t(lang, "tab_risk")]
)


def forecast_metric(column, forecast: float, takeaway: float) -> None:
    column.metric(t(lang, "pizzas_expected"), integer(forecast, lang))
    column.caption(t(lang, "takeaway_part", n=integer(takeaway, lang)))


# --- 1. Tonight: relive an evening of the test year --------------------------------------

with tab_tonight:
    day = st.date_input(
        t(lang, "relive"),
        value=dashboard.DEFAULT_EVENING.date(),
        min_value=data.TEST_START.date(),
        max_value=dashboard.LAST_EVENING.date(),
        help=t(lang, "relive_help"),
        format="DD/MM/YYYY" if lang == "it" else "YYYY-MM-DD",
    )
    evening = dashboard.evening(pd.Timestamp(day), rule_log, table, ratios, coverage, timing)

    col_tonight, col_tomorrow = st.columns(2)
    col_tonight.subheader(t(lang, "step_tonight", date=day_label(evening.day, lang)))
    forecast_metric(col_tonight, evening.tonight_forecast, evening.tonight_takeaway)
    col_tomorrow.subheader(t(lang, "step_tomorrow", date=day_label(evening.tomorrow, lang)))
    forecast_metric(col_tomorrow, evening.tomorrow_forecast, evening.tomorrow_takeaway)
    notes = dashboard.tomorrow_notes(features, evening.tomorrow)
    if notes:
        notes_text = ", ".join(t(lang, f"note_{key}") for key in notes)
        col_tomorrow.caption(t(lang, "model_knows", notes=notes_text))
    else:
        col_tomorrow.caption(t(lang, "model_knows_nothing"))

    st.subheader(t(lang, "step_fridge"))
    if timing == "after":
        st.markdown(t(lang, "fridge_after", left=evening.good_left))
        st.markdown(t(lang, f"fridge_to_{mode}", n=evening.to_bread_tomorrow))
    else:
        st.markdown(t(lang, "fridge_now", now=evening.fridge_now, last=evening.fridge_now_last_day))
        st.markdown(t(lang, "fridge_tonight", n=evening.tonight_counted))
        st.markdown(t(lang, "fridge_estimated", left=evening.good_left))
        st.info(t(lang, "fridge_estimated_note"))

    st.subheader(t(lang, "step_todo"))
    if evening.to_make > 0:
        st.success(t(lang, "make", n=evening.to_make))
    else:
        st.success(t(lang, "make_none"))
    st.caption(
        t(
            lang,
            "make_why",
            target=evening.target,
            forecast=integer(evening.tomorrow_forecast, lang),
            left=evening.good_left,
            n=evening.to_make,
        )
    )

    with st.expander(t(lang, "what_happened")):
        if evening.sold_out_tomorrow:
            missing = evening.demand_tomorrow - evening.served_tomorrow
            st.warning(
                t(
                    lang,
                    "happened_short",
                    demand=evening.demand_tomorrow,
                    available=evening.available_tomorrow,
                    missing=missing,
                )
            )
        else:
            st.markdown(
                t(
                    lang,
                    "happened_ok",
                    demand=evening.demand_tomorrow,
                    available=evening.available_tomorrow,
                )
            )


# --- 2. One year in euros: the rule against the traditional method -----------------------

with tab_year:
    st.caption(t(lang, "year_caption"))
    report = evaluation.monthly_report(rule_log, traditional_log, costs)
    rule_year, traditional_year = report.loc["year", "rule"], report.loc["year", "by_eye"]

    kpis = [
        ("kpi_sold_out_days", "sold_out_days", False),
        ("kpi_missing", "missing_pizzas", False),
        ("kpi_leftover", "leftover_balls", False),
        ("kpi_cost", "total_cost_eur", True),
    ]
    columns = st.columns(2) + st.columns(2)  # two rows of two: readable on a phone
    for column, (label, metric, money) in zip(columns, kpis, strict=True):
        value, before = rule_year[metric], traditional_year[metric]
        column.metric(
            t(lang, label),
            eur(value, lang) if money else integer(value, lang),
            delta=t(lang, "vs_traditional", delta=signed(value - before, lang, money)),
            delta_color="inverse",  # fewer days, pizzas, leftovers and euros are better
            help=t(lang, "kpi_cost_help") if money else None,
        )

    st.subheader(t(lang, "monthly_title"))
    months = report.drop(index="year")
    month_labels = [month_label(month, lang) for month in months.index]
    figure = go.Figure(
        [
            go.Bar(
                name=t(lang, "rule"),
                x=month_labels,
                y=months[("rule", "total_cost_eur")],
                marker_color=RULE_COLOR,
            ),
            go.Bar(
                name=t(lang, "traditional"),
                x=month_labels,
                y=months[("by_eye", "total_cost_eur")],
                marker_color=TRADITIONAL_COLOR,
            ),
        ]
    )
    figure.update_layout(
        barmode="group",
        xaxis_title=t(lang, "month"),
        yaxis_title=t(lang, "cost_eur"),
        legend={"orientation": "h", "y": -0.25},
        margin={"t": 30},
    )
    st.plotly_chart(figure, width="stretch")


# --- 3. How much risk: the trade-off behind the slider ------------------------------------

with tab_risk:
    st.markdown(t(lang, "risk_intro"))
    hover = [t(lang, "coverage") + f": {pct(c, lang)}" for c in curve.index]
    figure = go.Figure(
        [
            go.Scatter(
                name=t(lang, "risk_points"),
                x=curve["sold_out_days"],
                y=curve["total_cost_eur"],
                mode="markers",
                text=hover,
                hovertemplate="%{text}<br>%{x} · %{y:.0f} €<extra></extra>",
                marker={"size": 9, "color": RULE_COLOR},
            ),
            go.Scatter(
                name=t(lang, "risk_choice"),
                x=[curve.loc[coverage, "sold_out_days"]],
                y=[curve.loc[coverage, "total_cost_eur"]],
                mode="markers",
                marker={"size": 16, "color": RULE_COLOR, "line": {"width": 3, "color": "white"}},
                hoverinfo="skip",
            ),
            go.Scatter(
                name=t(lang, "traditional"),
                x=[traditional_year["sold_out_days"]],
                y=[traditional_year["total_cost_eur"]],
                mode="markers",
                marker={"size": 14, "color": TRADITIONAL_COLOR, "symbol": "diamond"},
                hovertemplate="%{x} · %{y:.0f} €<extra></extra>",
            ),
        ]
    )
    figure.update_layout(
        xaxis_title=t(lang, "risk_x"),
        yaxis_title=t(lang, "risk_y"),
        legend={"orientation": "h", "y": -0.25},
        margin={"t": 30},
    )
    st.plotly_chart(figure, width="stretch")
    st.caption(t(lang, "risk_caption"))
