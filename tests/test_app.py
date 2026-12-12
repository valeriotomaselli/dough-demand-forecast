"""Tests for the Streamlit app (M7): it runs in both languages, and its numbers are the
simulated kitchen's (relive an evening) or the saved model's (tomorrow for real). The
weather forecast is replaced by fixed values: the tests never use the network."""

import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from dough_forecast import decision, fetch_weather, real_day

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app" / "streamlit_app.py"

sys.path.insert(0, str(APP.parent))  # so that "import texts" works here too
from texts import TEXTS  # noqa: E402

TODAY = pd.Timestamp("2026-12-07")  # a Monday, bridge day before the Immacolata
TOMORROW = pd.Timestamp("2026-12-08")
# Open-Meteo's answer: a mild Monday, then a rainy and very cold holiday
WEATHER = {
    "daily": {
        "time": ["2026-12-07", "2026-12-08", "2026-12-09"],
        "precipitation_sum": [0.0, 3.0, 0.0],
        "temperature_2m_min": [8.0, 1.5, 5.0],
    }
}


@pytest.fixture(autouse=True)
def fixed_day_and_weather(monkeypatch):
    monkeypatch.setattr(real_day, "today_in_rome", lambda: TODAY)
    monkeypatch.setattr(fetch_weather, "fetch_forecast", lambda: WEATHER)
    monkeypatch.delenv(real_day.OFFLINE_ENV, raising=False)
    st.cache_data.clear()  # the weather is cached for an hour
    yield
    st.cache_data.clear()


def run_app(lang: str = "it", view: str = "relive") -> AppTest:
    app = AppTest.from_file(str(APP), default_timeout=120).run()
    if lang != "it":
        app.sidebar.radio[0].set_value(lang).run()
    if view != "real":
        app.radio(key=f"view_{lang}").set_value(view).run()
    return app


def checked(app: AppTest, name: str, day: pd.Timestamp, lang: str = "it") -> bool:
    return app.checkbox(key=f"{name}_{day.date()}_{lang}").value


def year_metrics(app: AppTest) -> dict[str, str]:
    return {m.label: m.value for m in app.tabs[1].metric}


@pytest.mark.parametrize("lang", ["it", "en"])
@pytest.mark.parametrize("view", ["real", "relive"])
def test_app_runs_without_errors(lang, view):
    app = run_app(lang, view)
    assert not app.exception
    assert len(app.tabs) == 3
    assert app.title[0].value == TEXTS[lang]["title"]


def test_tomorrow_for_real_opens_first():
    app = AppTest.from_file(str(APP), default_timeout=120).run()
    assert app.radio(key="view_it").value == "real"


def test_the_weather_forecast_fills_rain_and_cold():
    app = run_app(view="real")
    assert not checked(app, "rain", TODAY) and not checked(app, "very_cold", TODAY)
    assert checked(app, "rain", TOMORROW) and checked(app, "very_cold", TOMORROW)
    # matches and events are the owner's answers
    assert not checked(app, "evening_match", TOMORROW)
    assert not checked(app, "city_event", TOMORROW)


def test_the_calendar_knows_holidays_and_bridge_days():
    captions = [c.value for c in run_app(view="real").tabs[0].caption]
    assert "Calendario: è un ponte." in captions  # Monday 7 December
    assert "Calendario: è festivo." in captions  # Tuesday 8 December, Immacolata


def test_tomorrow_for_real_matches_the_saved_model():
    app = run_app(view="real")
    app.number_input[0].set_value(10).run()  # good dough left after the service
    facts = {
        TODAY: real_day.DayFacts(),
        TOMORROW: real_day.DayFacts(rain=True, very_cold=True),
    }
    table = decision.load_forecast_table()
    evening = real_day.real_evening(
        TODAY,
        facts,
        real_day.load_coefficients(),
        decision.forecast_ratios(table["forecast"]),
        decision.COVERAGE,
        good_left=10,
    )
    assert evening.to_make > 0
    assert f"**{evening.to_make} panetti**" in app.success[0].value


def test_an_evening_match_changes_tomorrow_s_forecast():
    # dine-in -30%, takeaway +25%: the answer reaches the model
    app = run_app(view="real")
    before = app.tabs[0].metric[1].value
    app.checkbox(key=f"evening_match_{TOMORROW.date()}_it").check().run()
    assert app.tabs[0].metric[1].value != before


def test_without_the_weather_the_owner_answers(monkeypatch):
    def offline():
        raise OSError("no network")

    monkeypatch.setattr(fetch_weather, "fetch_forecast", offline)
    app = run_app(view="real")
    assert not app.exception
    assert app.warning[0].value == TEXTS["it"]["weather_missing"]
    assert not checked(app, "rain", TOMORROW) and not checked(app, "very_cold", TOMORROW)


def test_a_failed_weather_read_is_not_kept_for_an_hour(monkeypatch):
    # 10:00 Open-Meteo is down for a minute; 10:20 it is back and a second visitor comes:
    # they must see the forecast, not the first visitor's failure kept in the cache
    def offline():
        raise OSError("no network")

    monkeypatch.setattr(fetch_weather, "fetch_forecast", offline)
    first = run_app(view="real")
    assert first.warning[0].value == TEXTS["it"]["weather_missing"]

    monkeypatch.setattr(fetch_weather, "fetch_forecast", lambda: WEATHER)
    second = run_app(view="real")
    assert not second.warning
    assert checked(second, "rain", TOMORROW) and checked(second, "very_cold", TOMORROW)


def test_tomorrow_for_real_before_the_service():
    app = run_app(view="real")
    app.sidebar.radio[1].set_value("before").run()
    app.number_input[0].set_value(120).run()  # in the fridge now
    app.number_input[1].set_value(40).run()  # made 2 days ago
    assert not app.exception
    assert app.tabs[0].info[0].value == TEXTS["it"]["fridge_estimated_note"]


def test_friday_evening_matches_the_simulated_kitchen():
    # 13/03/2026, dough made after the service, rule at 99.5% (see test_dashboard.py)
    app = run_app()
    assert "**105 panetti**" in app.success[0].value
    assert "148 panetti buoni" in app.tabs[0].caption[-1].value
    assert app.sidebar.caption[0].value.endswith("99,5% dei giorni.")


def test_the_mode_changes_the_euros_not_the_dough():
    app = run_app()
    euros, dough = year_metrics(app)["Costo totale"], app.success[0].value
    app.sidebar.radio[2].set_value("bin").run()  # leftover dough thrown away
    assert year_metrics(app)["Costo totale"] != euros
    assert app.success[0].value == dough


def test_zero_days_without_dough_at_the_lowest_price():
    app = run_app()
    app.sidebar.slider[0].set_value(0).run()
    assert year_metrics(app)["Giorni senza impasto"] == "0"
    # 99.8% already ran out on no day of the test year, and costs less than 100%
    assert app.sidebar.caption[0].value.endswith("99,8% dei giorni.")


def test_dough_made_before_the_service_shows_an_estimated_fridge():
    app = run_app()
    app.sidebar.radio[1].set_value("before").run()
    assert not app.exception
    assert app.tabs[0].info[0].value == TEXTS["it"]["fridge_estimated_note"]


def test_changing_language_keeps_the_owner_s_choices():
    app = run_app()  # relive an evening
    app.sidebar.radio[1].set_value("before").run()
    app.sidebar.radio[2].set_value("bin").run()
    app.sidebar.number_input[0].set_value(0.30).run()  # extra cost to throw dough away
    app.sidebar.slider[0].set_value(0).run()
    app.date_input[0].set_value(pd.Timestamp("2026-07-17").date()).run()
    choices = ["before", "bin", 0.30, 0, pd.Timestamp("2026-07-17").date()]
    italian = app.success[0].value

    app.sidebar.radio[0].set_value("en").run()
    assert not app.exception
    widgets = [
        app.sidebar.radio[1],
        app.sidebar.radio[2],
        app.sidebar.number_input[0],
        app.sidebar.slider[0],
        app.date_input[0],
    ]
    assert [w.value for w in widgets] == choices
    assert app.radio(key="view_en").value == "relive"
    # the same evening and dough, only in English
    assert italian.split("**")[1].split()[0] == app.success[0].value.split("**")[1].split()[0]


def test_changing_language_keeps_the_owner_s_answers_for_tomorrow():
    app = run_app(view="real")
    app.checkbox(key=f"evening_match_{TOMORROW.date()}_it").check().run()
    app.checkbox(key=f"rain_{TOMORROW.date()}_it").uncheck().run()
    app.number_input[0].set_value(25).run()  # good dough left after the service
    app.sidebar.radio[0].set_value("en").run()
    assert checked(app, "evening_match", TOMORROW, "en")
    assert not checked(app, "rain", TOMORROW, "en")
    assert app.number_input[0].value == 25


def test_every_text_exists_in_both_languages():
    assert set(TEXTS["it"]) == set(TEXTS["en"])


def test_the_app_does_not_load_the_models():
    # ADR 0012: no model fitting online, so statsmodels and scikit-learn stay unloaded
    code = (
        "import sys\n"
        "from streamlit.testing.v1 import AppTest\n"
        f"app = AppTest.from_file({str(APP)!r}, default_timeout=120).run()\n"
        "assert not app.exception, app.exception\n"
        "print(sorted(m for m in ('statsmodels', 'sklearn') if m in sys.modules))\n"
    )
    # the app opens on "tomorrow for real": offline, so the weather is not fetched
    env = {**os.environ, real_day.OFFLINE_ENV: "1"}
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT, check=True, env=env
    )
    assert result.stdout.strip().splitlines()[-1] == "[]"
