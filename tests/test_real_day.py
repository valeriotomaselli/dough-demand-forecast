"""Tests for "tomorrow for real" (M7, ADR 0014-0015), with the owner's domain cases."""

import numpy as np
import pandas as pd
import pytest

from dough_forecast import data, decision, fetch_weather, models, real_day
from dough_forecast import generate_sample as gs
from dough_forecast.features import calendar_features

MONDAY = pd.Timestamp("2026-12-07")
TUESDAY = pd.Timestamp("2026-12-08")  # Immacolata


@pytest.fixture(scope="module")
def coefficients():
    return real_day.load_coefficients()


@pytest.fixture(scope="module")
def ratios():
    return decision.forecast_ratios(decision.load_forecasts())


def facts(**tomorrow) -> dict:
    return {MONDAY: real_day.DayFacts(), TUESDAY: real_day.DayFacts(**tomorrow)}


# --- 1. The calendar of a real day --------------------------------------------------------


def test_immacolata_is_a_holiday_and_the_monday_before_a_bridge_day():
    features = real_day.real_features(facts())
    assert features.loc[TUESDAY, "is_holiday"] == 1
    assert features.loc[MONDAY, "is_bridge_day"] == 1
    assert features.loc[MONDAY, "is_holiday"] == 0


def test_the_owner_answers_go_into_the_features():
    features = real_day.real_features(facts(rain=True, evening_match=True))
    assert features.loc[TUESDAY, ["rain", "evening_match", "very_cold"]].tolist() == [1, 1, 0]


# --- 2. Rain and cold with the training thresholds ----------------------------------------


@pytest.mark.parametrize(
    ("mm", "temp", "expected"),
    [
        (1.9, 10.0, (False, False)),
        (2.0, 10.0, (True, False)),
        (0.0, 2.0, (False, True)),
        (0.0, 2.1, (False, False)),
    ],
)
def test_weather_flags(mm, temp, expected):
    assert real_day.weather_flags(mm, temp) == expected


def test_open_meteo_days_with_a_missing_value_are_left_out():
    payload = {
        "daily": {
            "time": ["2026-12-07", "2026-12-08"],
            "precipitation_sum": [5.0, None],
            "temperature_2m_min": [1.0, 4.0],
        }
    }
    table = real_day.weather_table(payload)
    assert table.index.tolist() == [MONDAY]
    assert table.loc[MONDAY, ["rain", "very_cold"]].tolist() == [True, True]


def test_no_weather_without_the_network(monkeypatch):
    def offline():
        raise OSError("no network")

    monkeypatch.delenv(real_day.OFFLINE_ENV, raising=False)
    monkeypatch.setattr(fetch_weather, "fetch_forecast", offline)
    assert real_day.forecast_weather() is None


def test_offline_mode_does_not_call_open_meteo(monkeypatch):
    def fail():
        raise AssertionError("Open-Meteo called")

    monkeypatch.setenv(real_day.OFFLINE_ENV, "1")
    monkeypatch.setattr(fetch_weather, "fetch_forecast", fail)
    assert real_day.forecast_weather() is None


# --- 3. The saved coefficients forecast like statsmodels ----------------------------------


@pytest.fixture(scope="module")
def fitted():
    return models.final_models()


def test_saved_coefficients_are_up_to_date(fitted, coefficients):
    # rerun `uv run python -m dough_forecast.models` after changing the data or the model
    fresh = models.coefficient_table(fitted)
    pd.testing.assert_frame_equal(coefficients, fresh, check_exact=False, rtol=1e-9)


def test_saved_coefficients_forecast_like_statsmodels(fitted, coefficients):
    features = calendar_features(data.load_calendar(), weather="forecast")
    test_year = features.loc[data.TEST_START : data.TEST_END]
    ours = real_day.predict(test_year, coefficients)
    for channel, model in fitted.items():
        theirs = np.asarray(model.predict(test_year))
        assert np.abs(ours[channel].to_numpy() - theirs).max() < 0.01  # pizzas


# --- 4. The dough to make -----------------------------------------------------------------


def test_make_what_is_missing_never_less_than_zero():
    assert decision.dough_to_make(131, 29) == 102
    assert decision.dough_to_make(131, 150) == 0


@pytest.mark.parametrize("good_left", [0, 29, 500])
def test_after_the_service_the_counted_fridge_is_used(coefficients, ratios, good_left):
    evening = real_day.real_evening(
        MONDAY, facts(), coefficients, ratios, decision.COVERAGE, good_left=good_left
    )
    assert evening.good_left == good_left
    assert evening.to_make == max(evening.target - good_left, 0)
    assert evening.tonight_counted is None


def test_before_the_service_tonight_is_counted_busy(coefficients, ratios):
    coverage = decision.CHOSEN_COVERAGE[("bread", "before")]
    evening = real_day.real_evening(
        MONDAY,
        facts(),
        coefficients,
        ratios,
        coverage,
        timing="before",
        fridge_now=120,
        fridge_now_last_day=40,
    )
    assert evening.tonight_counted > evening.tonight_forecast  # a busy night
    expected = gs.left_after_service([[0, 40], [1, 80]], day=2, used=evening.tonight_counted)
    assert evening.good_left == expected


def test_an_evening_match_empties_the_room_and_fills_the_takeaway(coefficients, ratios):
    # sample data (ADR 0005): dine-in -30%, takeaway +25% on a big evening match
    plain = real_day.real_evening(MONDAY, facts(), coefficients, ratios, 0.995, good_left=0)
    match = real_day.real_evening(
        MONDAY, facts(evening_match=True), coefficients, ratios, 0.995, good_left=0
    )
    assert match.tomorrow_takeaway > plain.tomorrow_takeaway
    plain_room = plain.tomorrow_forecast - plain.tomorrow_takeaway
    match_room = match.tomorrow_forecast - match.tomorrow_takeaway
    assert match_room < plain_room


@pytest.mark.parametrize(
    ("timing", "fridge"),
    [
        ("after", {}),
        ("before", {"fridge_now": 50}),
        ("before", {"fridge_now": 10, "fridge_now_last_day": 20}),
        ("lunch", {"good_left": 0}),
    ],
)
def test_missing_or_impossible_fridge_is_refused(coefficients, ratios, timing, fridge):
    with pytest.raises(ValueError):
        real_day.real_evening(MONDAY, facts(), coefficients, ratios, 0.995, timing, **fridge)
