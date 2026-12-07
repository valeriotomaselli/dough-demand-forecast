"""Tests for the dough decision (M5-M7, ADR 0010-0013).

Domain expectations are the owner's: a missing dough ball costs ~3 € (40% of a 7.70 €
margin), a salvaged one half its cost; dough at 48 h is as good as at 24 h; the rule
must not run out more often than "by eye" and must cost less in euros, whether the
dough is made after or before the service.
"""

import numpy as np
import pandas as pd
import pytest

from dough_forecast import data, decision
from dough_forecast import generate_sample as gs

DAY = pd.Timestamp("2026-03-14")


def known_ratios(values, until=DAY):
    """Ratios (sales / forecast) on the days before `until`, the last one first."""
    days = pd.date_range(end=until - pd.Timedelta(days=1), periods=len(values))
    return pd.Series(values[::-1], index=days, dtype=float)


@pytest.fixture(scope="module")
def forecasts_and_ratios():
    forecasts = decision.load_forecasts()  # saved honest forecasts (ADR 0012)
    return forecasts, decision.forecast_ratios(forecasts)


@pytest.fixture(scope="module")
def test_year(forecasts_and_ratios):
    forecasts, ratios = forecasts_and_ratios
    by_eye = decision.kitchen_costs(decision.simulate(gs.by_eye_policy))
    rule = decision.kitchen_costs(decision.simulate(decision.forecast_policy(forecasts, ratios)))
    return by_eye, rule


# --- 1. The rule on numbers done by hand ------------------------------------------------


@pytest.mark.parametrize(("target", "good_left", "expected"), [(60, 12, 48), (60, 70, 0)])
def test_dough_to_make(target, good_left, expected):
    assert decision.dough_to_make(target, good_left) == expected


def test_target_is_forecast_times_the_quantile_of_past_errors():
    ratios = known_ratios(np.linspace(0.8, 1.2, 100))  # 100 known days, evenly spread
    # the 90% quantile of 0.80 ... 1.20 is 1.16: 50 × 1.16 = 58
    assert decision.target_for(DAY, 50, ratios, coverage=0.90) == 58


def test_not_enough_known_errors_gives_no_target():
    with pytest.raises(ValueError):
        decision.target_for(DAY, 50, known_ratios([1.0] * 10))


def test_only_the_last_12_months_of_errors_count():
    recent = known_ratios([1.0] * 365)
    old = pd.Series(
        3.0, index=pd.date_range(end=recent.index.min() - pd.Timedelta(days=1), periods=50)
    )
    assert decision.target_for(DAY, 50, pd.concat([old, recent]), coverage=1.0) == 50


# --- 2. No look-ahead -------------------------------------------------------------------


def test_target_ignores_the_day_itself_and_the_future():
    rng = np.random.default_rng(0)
    past = known_ratios(rng.uniform(0.8, 1.2, 200))
    future = pd.Series(10.0, index=pd.date_range(DAY, periods=30))  # absurd errors
    # coverage 100% = the worst known error: even one peeked day would change it
    for coverage in (decision.COVERAGE, 1.0):
        honest = decision.target_for(DAY, 50, past, coverage)
        assert decision.target_for(DAY, 50, pd.concat([past, future]), coverage) == honest


def test_before_the_service_todays_error_is_not_known_yet():
    rng = np.random.default_rng(1)
    past = known_ratios(rng.uniform(0.8, 1.2, 200), until=DAY - pd.Timedelta(days=1))
    today = pd.Series(10.0, index=[DAY - pd.Timedelta(days=1)])  # tonight: not served yet
    ratios = pd.concat([past, today])
    honest = decision.target_for(DAY, 50, past, 1.0)
    assert decision.target_for(DAY, 50, ratios, 1.0, known_before=DAY - pd.Timedelta(days=1)) == (
        honest
    )
    assert decision.target_for(DAY, 50, ratios, 1.0) > honest  # after the service it counts


# --- 3-4. Costs and coverage ------------------------------------------------------------


def test_costs_follow_the_owners_answers():
    assert decision.COST_SHORT == pytest.approx(3.08)  # 40% of 7.70 €
    assert decision.COST_OVER == pytest.approx(0.137 / 2)  # staff bread: half the cost
    assert decision.NEWSVENDOR_COVERAGE == pytest.approx(0.978, abs=0.001)


def test_a_dearer_shortage_never_lowers_the_target():
    ratios = known_ratios(np.linspace(0.7, 1.4, 300))
    targets = [
        decision.target_for(DAY, 50, ratios, decision.critical_ratio(cost_short, 0.07))
        for cost_short in [0.5, 1, 2, 3, 5, 10]
    ]
    assert targets == sorted(targets)
    assert targets[-1] > targets[0]


# --- 5. Acceptance on the test year -----------------------------------------------------


def test_the_rule_runs_out_less_often_than_by_eye(test_year):
    by_eye, rule = test_year
    assert rule["sold_out_days"] <= by_eye["sold_out_days"]


def test_the_rule_costs_less_than_by_eye(test_year):
    by_eye, rule = test_year
    assert rule["total_cost_eur"] < by_eye["total_cost_eur"]


def test_the_by_eye_simulation_reproduces_the_sample_data():
    # plugging the policy in changed nothing: same kitchen, same dough log
    log = decision.simulate(gs.by_eye_policy)
    sample = data.sold_out_days()
    assert (log["sold_out"] == sample.reindex(log.index)).all()


# --- 6. The coverage was chosen on the training period, not on the test year ------------


@pytest.fixture(scope="module")
def training_logs(forecasts_and_ratios):
    return {timing: decision.training_logs(*forecasts_and_ratios, timing) for timing in gs.TIMINGS}


@pytest.mark.parametrize("timing", gs.TIMINGS)
@pytest.mark.parametrize("mode", decision.MODES)
def test_chosen_coverage_is_the_cheapest_on_the_training_period(training_logs, mode, timing):
    # ADR 0011 and 0013: the same rule for each mode and timing, each with its own costs
    logs = training_logs[timing]
    chosen = decision.cheapest_on_training(logs, decision.mode_costs(mode))
    assert chosen == decision.chosen_coverage(mode, timing)
    assert decision.CHECK_END < data.TEST_START


def test_chosen_coverage_after_the_service_is_the_m5_one(forecasts_and_ratios):
    forecasts, ratios = forecasts_and_ratios
    assert decision.choose_coverage(forecasts, ratios) == decision.COVERAGE


# --- 7. Dough made before the service (ADR 0013) -----------------------------------------


@pytest.fixture(scope="module")
def before_the_service(forecasts_and_ratios):
    forecasts, ratios = forecasts_and_ratios
    coverage = decision.chosen_coverage("bread", "before")
    rule = decision.simulate_rule(forecasts, ratios, coverage, "before")
    return rule, decision.simulate_by_eye("before")


@pytest.mark.parametrize("mode", decision.MODES)
def test_before_the_service_the_rule_still_beats_by_eye(before_the_service, mode):
    rule_log, by_eye_log = before_the_service
    costs = decision.mode_costs(mode)
    rule = decision.kitchen_costs(rule_log, costs=costs)
    by_eye = decision.kitchen_costs(by_eye_log, costs=costs)
    assert rule["total_cost_eur"] < by_eye["total_cost_eur"]
    assert rule["sold_out_days"] <= by_eye["sold_out_days"]


def test_before_the_service_the_fridge_is_estimated_with_a_busy_night(
    forecasts_and_ratios, before_the_service
):
    forecasts, ratios = forecasts_and_ratios
    rule_log, _ = before_the_service
    coverage = decision.chosen_coverage("bread", "before")
    day = pd.Timestamp("2026-03-13")
    row = rule_log.loc[day]
    tonight = decision.tonight_for(day, forecasts, ratios, coverage)
    assert tonight > forecasts[day]  # a busy night, not the plain forecast
    # oldest dough first: tonight's last-day balls, then those made yesterday
    from_yesterday = row["available"] - row["available_last_day"]
    used_from_yesterday = max(tonight - row["available_last_day"], 0)
    assert row["assumed_left_for_next_day"] == max(from_yesterday - used_from_yesterday, 0)
    made = decision.dough_to_make(row["target_for_next_day"], row["assumed_left_for_next_day"])
    assert row["made_for_next_day"] == made


def test_after_the_service_nothing_changes(test_year):
    # ADR 0013: the M6 numbers, for restaurants that make the dough after the service
    by_eye, rule = test_year
    assert rule["total_cost_eur"] == pytest.approx(90.5, abs=0.05)
    assert by_eye["total_cost_eur"] == pytest.approx(136.5, abs=0.05)
    assert (rule["sold_out_days"], by_eye["sold_out_days"]) == (3, 6)


# --- The saved forecasts are up to date (ADR 0012) --------------------------------------


def test_saved_forecasts_match_the_model():
    saved = decision.load_forecast_table()
    fresh = decision.honest_forecast_table()
    pd.testing.assert_frame_equal(saved, fresh, atol=1e-5, check_freq=False)


def test_takeaway_is_a_small_part_of_the_forecast():
    table = decision.load_forecast_table()
    share = table["takeaway"] / table["forecast"]
    assert ((share > 0) & (share < 0.30)).all()  # 5-10% on a normal day, more when it rains
