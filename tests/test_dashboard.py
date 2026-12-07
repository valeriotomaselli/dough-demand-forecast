"""Tests for the dashboard numbers (M7): what the chef sees on an evening must be what
the simulated kitchen did."""

import pandas as pd
import pytest

from dough_forecast import dashboard, data, decision
from dough_forecast.features import calendar_features

FRIDAY = dashboard.DEFAULT_EVENING  # 2026-03-13


@pytest.fixture(scope="module")
def inputs():
    table = decision.load_forecast_table()
    return table, decision.forecast_ratios(table["forecast"])


@pytest.mark.parametrize("timing", ["after", "before"])
def test_an_evening_matches_the_simulated_kitchen(inputs, timing):
    table, ratios = inputs
    coverage = decision.chosen_coverage("bread", timing)
    log = decision.simulate_rule(table["forecast"], ratios, coverage, timing)
    evening = dashboard.evening(FRIDAY, log, table, ratios, coverage, timing)
    today, tomorrow = log.loc[FRIDAY], log.loc[FRIDAY + pd.Timedelta(days=1)]
    assert evening.tomorrow == pd.Timestamp("2026-03-14")
    assert evening.to_make == today["made_for_next_day"]
    assert evening.target == today["target_for_next_day"]
    assert evening.to_make == max(evening.target - evening.good_left, 0)
    # the dough made tonight is in tomorrow's fridge, next to what was left
    assert evening.available_tomorrow == tomorrow["available"]
    assert evening.tomorrow_forecast == pytest.approx(table.at[evening.tomorrow, "forecast"])
    assert 0 < evening.tomorrow_takeaway < evening.tomorrow_forecast
    if timing == "after":
        assert evening.good_left == today["good_left_for_next_day"]  # counted
        assert evening.tonight_counted is None
    else:
        assert evening.tonight_counted > evening.tonight_forecast  # a busy night
        assert evening.to_bread_tomorrow is None  # not known before the service


def test_valentines_day_is_announced_the_evening_before():
    features = calendar_features(data.load_calendar(), weather="forecast")
    notes = dashboard.tomorrow_notes(features, pd.Timestamp("2026-02-14"))
    assert "valentines_day" in notes
