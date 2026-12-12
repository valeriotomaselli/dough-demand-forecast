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
from texts import day_label, decimal, eur, integer, month_label, pct, signed, t

try:
    import dough_forecast  # noqa: F401  (installed by `uv sync`)
except ModuleNotFoundError:
    # Safety net for hosts that install only the dependencies, not this project
    # (e.g. Streamlit Community Cloud): import the package straight from src/.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dough_forecast import dashboard, data, decision, evaluation, real_day  # noqa: E402
from dough_forecast.features import calendar_features  # noqa: E402

RULE_COLOR = "#1C64F2"
TRADITIONAL_COLOR = "#9CA3AF"
# Charts read, not explored: no toolbar, and on a phone a finger scrolls the page
# instead of zooming the chart
CHART_CONFIG = {"displayModeBar": False}
# What the calendar tells about a real day (the other notes are the owner's answers)
CALENDAR_NOTES = ("is_holiday", "is_bridge_day", "new_years_eve", "ferragosto", "valentines_day")
LANGUAGES = ("it", "en")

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
    list(LANGUAGES),
    format_func={"it": "Italiano", "en": "English"}.get,
    horizontal=True,
)


def remembered(widget, name: str, default, *args, **kwargs):
    """`widget(*args, **kwargs)` whose answer survives a change of language.

    A translated label or option makes a new widget for Streamlit, back at its default
    (and a widget with a fixed key keeps its value but shows the old option's text, so
    nothing looks selected). So each language gets its own widget, "<name>_<lang>",
    started from the owner's last answer, which is kept as "chosen_<name>"."""
    key = f"{name}_{lang}"
    for other in LANGUAGES:
        if other != lang:
            st.session_state.pop(f"{name}_{other}", None)
    if key not in st.session_state:
        st.session_state[key] = st.session_state.get(f"chosen_{name}", default)
    answer = widget(*args, key=key, **kwargs)
    st.session_state[f"chosen_{name}"] = answer
    return answer


st.sidebar.header(t(lang, "sidebar_header"))
timing = remembered(
    st.sidebar.radio,
    "timing",
    "after",
    t(lang, "timing"),
    ["after", "before"],
    format_func=lambda value: t(lang, f"timing_{value}"),
    help=t(lang, "timing_help"),
)
mode = remembered(
    st.sidebar.radio,
    "mode",
    decision.MODES[0],
    t(lang, "mode"),
    list(decision.MODES),
    format_func=lambda value: t(lang, f"mode_{value}"),
    help=t(lang, "mode_help"),
)
extra_cost = 0.0
if mode == "bin":
    extra_cost = remembered(
        st.sidebar.number_input,
        "extra_cost",
        0.0,
        t(lang, "extra_cost"),
        min_value=0.0,
        max_value=2.0,
        step=0.05,
    )
costs = decision.mode_costs(mode, extra_cost)

with st.spinner(t(lang, "loading")):
    logs = kitchen(timing)
curve = evaluation.curve_from_logs(logs["test"], costs)
chosen = decision.cheapest_on_training(logs["training"], costs)
days = remembered(
    st.sidebar.slider,
    # a new slider, back at the rule's choice, when the habits change
    f"days_{timing}_{mode}_{extra_cost}",
    int(curve.loc[chosen, "sold_out_days"]),
    t(lang, "days"),
    min_value=0,
    max_value=int(curve["sold_out_days"].max()),
    help=t(lang, "days_help"),
)
coverage = evaluation.coverage_for_slider(curve, days, chosen)
st.sidebar.caption(t(lang, "coverage_caption", coverage=pct(coverage, lang)))

rule_log = logs["test"][coverage]
traditional_log = logs["traditional"]


# --- Page --------------------------------------------------------------------------------

st.title(t(lang, "title"))
st.caption(t(lang, "subtitle"))
st.caption(t(lang, "settings_hint"))
tab_tonight, tab_year, tab_risk = st.tabs(
    [t(lang, "tab_tonight"), t(lang, "tab_year"), t(lang, "tab_risk")]
)


def show_chart(figure: go.Figure) -> None:
    figure.update_xaxes(fixedrange=True)
    figure.update_yaxes(fixedrange=True)
    st.plotly_chart(figure, width="stretch", config=CHART_CONFIG)


def forecast_metric(column, forecast: float, takeaway: float) -> None:
    column.metric(t(lang, "pizzas_expected"), integer(forecast, lang))
    column.caption(t(lang, "takeaway_part", n=integer(takeaway, lang)))


def show_decision(target: int, tomorrow_forecast: float, good_left: int, to_make: int) -> None:
    st.subheader(t(lang, "step_todo"))
    if to_make > 0:
        st.success(t(lang, "make", n=to_make))
    else:
        st.success(t(lang, "make_none"))
    st.caption(
        t(
            lang,
            "make_why",
            target=target,
            forecast=integer(tomorrow_forecast, lang),
            left=good_left,
            n=to_make,
        )
    )


@st.cache_resource(show_spinner=False)
def coefficients() -> pd.DataFrame:
    return real_day.load_coefficients()


@st.cache_data(ttl=3600, show_spinner=False)
def weather() -> pd.DataFrame | None:
    """Open-Meteo's forecast, read at most once an hour for all visitors (ADR 0014)."""
    return real_day.forecast_weather()


def day_facts(column, day: pd.Timestamp, forecast: pd.DataFrame | None) -> real_day.DayFacts:
    """The four answers for one day: weather prefilled from the forecast, events by hand."""
    known = forecast is not None and day in forecast.index
    if known:
        row = forecast.loc[day]
        column.caption(
            t(
                lang,
                "weather_forecast",
                mm=decimal(row["precipitation_mm"], lang),
                temp=decimal(row["temp_min_c"], lang),
            )
        )
    answers = {}
    for name in ("rain", "very_cold", "evening_match", "city_event"):
        prefilled = bool(row[name]) if known and name in ("rain", "very_cold") else False
        answers[name] = remembered(
            column.checkbox, f"{name}_{day.date()}", prefilled, t(lang, f"ask_{name}")
        )
    return real_day.DayFacts(**answers)


def real_view() -> None:
    """Tomorrow for real (ADR 0014-0015): today's date, forecast weather, the owner's
    answers and fridge."""
    st.caption(t(lang, "real_intro"))
    today = real_day.today_in_rome()
    tomorrow = today + pd.Timedelta(days=1)
    forecast = weather()
    if forecast is None:
        weather.clear()  # a failed read is not kept for an hour: the next visitor retries
        st.warning(t(lang, "weather_missing"))

    columns = dict(zip((today, tomorrow), st.columns(2), strict=True))
    slots, facts = {}, {}
    for (day, column), step in zip(columns.items(), ("step_tonight", "step_tomorrow"), strict=True):
        column.subheader(t(lang, step, date=day_label(day, lang)))
        slots[day] = column.container()  # the forecast goes above the answers
        facts[day] = day_facts(column, day, forecast)

    st.subheader(t(lang, "step_fridge"))
    if timing == "after":
        good_left = remembered(
            st.number_input, "good_left", 0, t(lang, "fridge_good_input"), 0, 2000
        )
        fridge = {"good_left": int(good_left)}
    else:
        now = remembered(st.number_input, "fridge_now", 0, t(lang, "fridge_now_input"), 0, 2000)
        # its maximum is the dough now: a new box, back at 0, when that changes
        last = remembered(
            st.number_input, f"fridge_last_{now}", 0, t(lang, "fridge_last_input"), 0, int(now)
        )
        fridge = {"fridge_now": int(now), "fridge_now_last_day": int(last)}
    evening = real_day.real_evening(
        today, facts, coefficients(), ratios, coverage, timing, **fridge
    )

    features = real_day.real_features(facts)
    for day, takeaway, total in (
        (today, evening.tonight_takeaway, evening.tonight_forecast),
        (tomorrow, evening.tomorrow_takeaway, evening.tomorrow_forecast),
    ):
        forecast_metric(slots[day], total, takeaway)
        notes = [k for k in dashboard.tomorrow_notes(features, day) if k in CALENDAR_NOTES]
        if notes:
            text = ", ".join(t(lang, f"note_{key}") for key in notes)
            slots[day].caption(t(lang, "calendar_knows", notes=text))

    if timing == "before":
        st.markdown(t(lang, "fridge_tonight", n=evening.tonight_counted))
        st.markdown(t(lang, "fridge_estimated", left=evening.good_left))
        st.info(t(lang, "fridge_estimated_note"))
    show_decision(evening.target, evening.tomorrow_forecast, evening.good_left, evening.to_make)
    if forecast is not None:
        st.caption(t(lang, "weather_credit"))


def relive_view() -> None:
    """An evening of the test year, and what happened the day after."""
    day = remembered(
        st.date_input,
        "relive",
        dashboard.DEFAULT_EVENING.date(),
        t(lang, "relive"),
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

    show_decision(evening.target, evening.tomorrow_forecast, evening.good_left, evening.to_make)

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


# --- 1. Tonight: tomorrow for real, or relive an evening of the test year ----------------

with tab_tonight:
    view = remembered(
        st.radio,
        "view",
        "real",
        t(lang, "view"),
        ["real", "relive"],
        format_func=lambda value: t(lang, f"view_{value}"),
        horizontal=True,
        label_visibility="collapsed",
    )
    if view == "real":
        real_view()
    else:
        relive_view()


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
    show_chart(figure)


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
    show_chart(figure)
    st.caption(t(lang, "risk_caption"))
