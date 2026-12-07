"""Tests for the demand models (M4).

Domain expectations are the owner's rules (CLAUDE.md): the Poisson model must
recognise them in the data, and the chosen model must beat the best baseline.
"""

import numpy as np
import pandas as pd
import pytest

from dough_forecast import backtest, baselines, data, models
from dough_forecast.features import RAIN_FORECAST_ACCURACY, calendar_features


@pytest.fixture(scope="module")
def effects():
    return models.effects()


@pytest.fixture(scope="module")
def comparison():
    forecasters = {
        "mean_of_3_weeks": baselines.mean_of_3_weeks,
        "poisson": models.poisson_forecaster(),
        "boosting": models.boosting_forecaster(),
    }
    return backtest.compare(forecasters)


# --- The Poisson model recognises the owner's rules --------------------------------------


@pytest.mark.parametrize(
    ("driver", "channel", "expected", "tolerance"),
    [
        ("rain", "dine_in", 0.70, 0.05),
        ("rain", "takeaway", 1.25, 0.20),  # takeaway: small numbers, less precise
        ("evening_match", "dine_in", 0.70, 0.06),
        ("is_bridge_day", "dine_in", 0.75, 0.10),
        ("city_event", "dine_in", 0.75, 0.15),  # only ~5 events in two years
        ("very_cold", "dine_in", 0.80, 0.07),  # working days
        ("new_years_eve", "dine_in", 0.50, 0.15),
        ("valentines_day", "dine_in", 1.30, 0.15),
        ("is_holiday", "dine_in", 1.00, 0.10),  # holidays: no general effect
    ],
)
def test_poisson_effects_match_the_owners_rules(effects, driver, channel, expected, tolerance):
    assert effects.loc[driver, channel] == pytest.approx(expected, abs=tolerance)


def test_rain_and_evening_matches_move_takeaway_up(effects):
    assert effects.loc["rain", "takeaway"] > 1
    assert effects.loc["evening_match", "takeaway"] > 1


def test_very_cold_weekend_hurts_less_than_weekdays(effects):
    weekday = effects.loc["very_cold", "dine_in"]
    weekend = weekday * effects.loc["very_cold_weekend", "dine_in"]
    assert weekday == pytest.approx(0.80, abs=0.07)
    assert weekend == pytest.approx(0.90, abs=0.10)
    assert weekend > weekday


# --- Acceptance: the model beats the baselines -------------------------------------------


def test_poisson_beats_the_best_baseline_by_at_least_20_percent(comparison):
    baseline = comparison.loc["mean_of_3_weeks", "mae_vs_demand"]
    assert comparison.loc["poisson", "mae_vs_demand"] <= 0.8 * baseline


def test_poisson_is_the_best_and_unbiased(comparison):
    assert comparison["mae_vs_demand"].idxmin() == "poisson"
    assert abs(comparison.loc["poisson", "bias_vs_demand"]) < 2


def test_boosting_beats_the_baseline_too(comparison):
    baseline = comparison.loc["mean_of_3_weeks", "mae_vs_demand"]
    assert comparison.loc["boosting", "mae_vs_demand"] < baseline


# --- No look-ahead ---------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["poisson", "boosting"])
def test_forecast_ignores_the_day_itself_and_the_future(kind):
    day = pd.Timestamp("2026-03-14")
    sales = data.daily_sales()
    history = sales[sales.index < day]

    honest = models.MonthlyRefitForecaster(kind)
    tampered = models.MonthlyRefitForecaster(kind)
    # make the future absurd, in the data the forecaster reads itself
    future = tampered.channel_sales.index >= day
    tampered.channel_sales.loc[future] = 10_000
    tampered.sold_out.loc[tampered.sold_out.index >= day] = True

    assert tampered(history, None, day) == pytest.approx(honest(history, None, day))


# --- Training choices (ADR 0009) ----------------------------------------------------------


def test_sold_out_days_are_left_out_of_training():
    features = calendar_features(data.load_calendar())
    sold_out = data.sold_out_days()
    frame = models.training_frame(
        features, data.daily_sales_by_channel()["dine_in"], sold_out, data.TEST_START
    )
    assert not sold_out.reindex(frame.index).any()
    assert (
        len(frame)
        == (features.index <= data.TEST_START).sum()
        - sold_out[sold_out.index <= data.TEST_START].sum()
    )


def test_weather_forecast_is_right_about_85_percent_of_the_time():
    calendar = data.load_calendar()
    forecast = calendar_features(calendar, weather="forecast")["rain"]
    actual = calendar_features(calendar, weather="actual")["rain"]
    assert (forecast == actual).mean() == pytest.approx(RAIN_FORECAST_ACCURACY, abs=0.03)
    assert np.array_equal(actual, calendar["is_rainy"].astype(int))
