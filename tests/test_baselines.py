"""Tests for the baselines, the backtest and the metrics (M3).

Domain expectations are the owner's: his "best same weekday" estimate is above the
demand at least 2 days out of 3; "last week" and "3-week average" are unbiased.
"""

import numpy as np
import pandas as pd
import pytest

from dough_forecast import backtest, baselines, data
from dough_forecast import generate_sample as gs

A_MONDAY = pd.Timestamp("2026-03-30")


def history_with_mondays(values):
    """Daily sales history ending the day before A_MONDAY, with the given Mondays
    (oldest first) and 50 pizzas on every other day."""
    days = pd.date_range(A_MONDAY - pd.Timedelta(days=21), A_MONDAY - pd.Timedelta(days=1))
    sales = pd.Series(50.0, index=days)
    for value, monday in zip(values, days[days.day_of_week == 0], strict=True):
        sales[monday] = value
    return sales


@pytest.fixture(scope="module")
def series():
    return data.daily_sales(), data.daily_demand(), data.load_calendar()


@pytest.fixture(scope="module")
def table(series):
    sales, demand, calendar = series
    return backtest.compare(sales=sales, demand=demand, calendar=calendar)


# --- Baselines on a known history ----------------------------------------------------------


def test_baselines_on_the_owners_example():
    # owner's example: the last three Mondays sold 28, 35 and 31
    sales = history_with_mondays([28, 35, 31])
    assert baselines.last_week(sales, None, A_MONDAY) == 31
    assert baselines.mean_of_3_weeks(sales, None, A_MONDAY) == pytest.approx(31.33, abs=0.01)
    assert baselines.owner_max_of_3_weeks(sales, None, A_MONDAY) == 35


def test_not_enough_history_gives_no_forecast():
    sales = history_with_mondays([28, 35, 31]).iloc[-10:]
    assert np.isnan(baselines.mean_of_3_weeks(sales, None, A_MONDAY))


def test_owner_estimate_plus_twenty_is_the_rule_of_the_kitchen_simulation():
    # same rule in two places: the forecast (+20 buffer) and the M2 kitchen simulation
    sales = history_with_mondays([28, 35, 31])
    estimate = baselines.owner_max_of_3_weeks(sales, None, A_MONDAY)
    assert estimate + gs.EMERGENCY_BUFFER == gs.by_eye_target(list(sales), fallback=50)


# --- Backtest: no peeking at the future ---------------------------------------------------


def test_backtest_only_shows_the_past(series):
    sales, _, calendar = series
    seen = []

    def spy(history, calendar, day):
        seen.append((history.index.max(), day))
        return 0.0

    start = pd.Timestamp("2026-03-01")
    backtest.run(spy, sales, calendar, start, start + pd.Timedelta(days=30))
    assert len(seen) == 31
    assert all(last_known < day for last_known, day in seen)
    assert all(last_known == day - pd.Timedelta(days=1) for last_known, day in seen)


# --- Metrics ---------------------------------------------------------------------------


def test_metrics_on_known_numbers():
    days = pd.date_range("2026-01-01", periods=4)
    forecast = pd.Series([10, 20, 30, 40], index=days, dtype=float)
    actual = pd.Series([12, 20, 25, 40], index=days, dtype=float)
    result = backtest.metrics(forecast, actual)
    assert result["mae"] == pytest.approx(7 / 4)  # errors -2, 0, +5, 0
    assert result["bias"] == pytest.approx(3 / 4)
    assert result["short_days"] == pytest.approx(1 / 4)


def test_metrics_by_weekday_has_seven_rows(series):
    sales, demand, calendar = series
    forecast = backtest.run(baselines.last_week, sales, calendar)
    assert list(backtest.metrics_by_weekday(forecast, demand).index) == list(range(7))


# --- Domain expectations on the test year ------------------------------------------------


def test_owner_estimate_is_above_demand_at_least_two_days_out_of_three(table):
    assert table.loc["owner_max_of_3_weeks", "short_days_vs_demand"] <= 1 / 3
    assert table.loc["owner_max_of_3_weeks", "bias_vs_demand"] > 0


@pytest.mark.parametrize("name", ["last_week", "mean_of_3_weeks"])
def test_simple_baselines_are_unbiased(table, name):
    assert abs(table.loc[name, "bias_vs_demand"]) < 2


def test_the_average_has_the_lowest_error_but_is_short_half_the_time(table):
    # the lowest average error does not mean the best decision: being short costs more
    assert table["mae_vs_demand"].idxmin() == "mean_of_3_weeks"
    assert table.loc["mean_of_3_weeks", "short_days_vs_demand"] > 0.45


def test_censored_sales_flatter_the_errors(table):
    # against sales (lower than demand on sold-out days) every method looks a bit better
    assert (table["mae_vs_sales"] < table["mae_vs_demand"]).all()
