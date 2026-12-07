"""Tests for the dough decision (M5, ADR 0010).

Domain expectations are the owner's: a missing dough ball costs ~3 € (40% of a 7.70 €
margin), a salvaged one half its cost; dough at 48 h is as good as at 24 h; the rule
must not run out more often than "by eye" and must cost less in euros.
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


@pytest.mark.parametrize("mode", decision.MODES)
def test_chosen_coverage_is_the_cheapest_on_the_training_period(forecasts_and_ratios, mode):
    # ADR 0011: the same rule in both modes, each with its own leftover cost
    forecasts, ratios = forecasts_and_ratios
    assert decision.choose_coverage(forecasts, ratios, decision.mode_costs(mode)) == (
        decision.COVERAGE
    )
    assert decision.CHECK_END < data.TEST_START


# --- The saved forecasts are up to date (ADR 0012) --------------------------------------


def test_saved_forecasts_match_the_model():
    saved = decision.load_forecasts()
    fresh = decision.honest_forecasts()
    pd.testing.assert_series_equal(saved, fresh.rename_axis("date"), atol=1e-5, check_freq=False)
