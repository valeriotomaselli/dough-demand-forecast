"""Tests for the evaluation in euros (M6, ADR 0011-0012).

Domain expectations are the owner's: a missing pizza costs 3.08 €; a leftover dough ball
costs half its cost if it becomes staff bread, its full cost (plus optional work and
disposal) if it is thrown away. In both cases the rule must beat "by eye".
"""

import pandas as pd
import pytest

from dough_forecast import data, decision, evaluation
from dough_forecast import generate_sample as gs


@pytest.fixture(scope="module")
def forecasts_and_ratios():
    forecasts = decision.load_forecasts()
    return forecasts, decision.forecast_ratios(forecasts)


@pytest.fixture(scope="module")
def logs(forecasts_and_ratios):
    forecasts, ratios = forecasts_and_ratios
    rule = decision.simulate(decision.forecast_policy(forecasts, ratios))
    return rule, decision.simulate(gs.by_eye_policy)


# --- Costs by mode, on a log done by hand --------------------------------------------------


def tiny_log():
    """One day: 50 pizzas wanted, 48 served (2 missing), 10 dough balls to leftover."""
    day = pd.Timestamp("2026-03-14")
    return pd.DataFrame(
        {"demand": [50], "used": [48], "salvaged": [10], "sold_out": [True]}, index=[day]
    )


@pytest.mark.parametrize(
    ("mode", "extra", "expected"),
    [
        ("bread", 0.0, 2 * 3.08 + 10 * 0.137 / 2),  # 6.16 + 0.685
        ("bin", 0.0, 2 * 3.08 + 10 * 0.137),  # 6.16 + 1.37
        ("bin", 0.10, 2 * 3.08 + 10 * 0.237),  # + 10 cents of work and disposal each
    ],
)
def test_euros_on_a_log_done_by_hand(mode, extra, expected):
    log = tiny_log()
    day = log.index[0]
    costs = decision.kitchen_costs(log, day, day, decision.mode_costs(mode, extra))
    assert costs["total_cost_eur"] == pytest.approx(expected)
    assert costs["missing_pizzas"] == 2
    assert costs["leftover_balls"] == 10


def test_unknown_mode_is_refused():
    with pytest.raises(ValueError):
        decision.mode_costs("compost")


# --- Acceptance on the test year, both modes -----------------------------------------------


@pytest.mark.parametrize("mode", decision.MODES)
def test_the_rule_beats_by_eye_in_both_modes(logs, mode):
    rule_log, by_eye_log = logs
    costs = decision.mode_costs(mode)
    rule = decision.kitchen_costs(rule_log, costs=costs)
    by_eye = decision.kitchen_costs(by_eye_log, costs=costs)
    assert rule["total_cost_eur"] < by_eye["total_cost_eur"]
    assert rule["sold_out_days"] <= by_eye["sold_out_days"]


def test_months_add_up_to_the_year(logs):
    report = evaluation.monthly_report(*logs)
    months = report.drop(index="year")
    assert len(months) == 12
    pd.testing.assert_series_equal(months.sum(), report.loc["year"], check_names=False)


# --- The coverage curve (for the slider) ---------------------------------------------------


@pytest.fixture(scope="module")
def curve(forecasts_and_ratios):
    return evaluation.coverage_curve(*forecasts_and_ratios, coverages=[0.90, 0.95, 0.995, 1.0])


def test_more_coverage_fewer_sold_out_days_more_leftover(curve):
    assert curve.loc[1.0, "sold_out_days"] <= curve.loc[0.90, "sold_out_days"]
    assert curve.loc[1.0, "leftover_balls"] >= curve.loc[0.90, "leftover_balls"]


def test_coverage_for_the_days_accepted():
    curve = pd.DataFrame(
        {"sold_out_days": [20, 8, 3, 0], "total_cost_eur": [300, 120, 90, 150]},
        index=[0.90, 0.98, 0.995, 1.0],
    )
    assert evaluation.coverage_for_days(curve, 10) == 0.995  # cheapest with ≤ 10 days
    assert evaluation.coverage_for_days(curve, 0) == 1.0  # "zero days" has its price
    assert evaluation.coverage_for_days(curve.iloc[:2], 0) == 0.98  # none: fewest days


# --- The fridge in the kitchen log ----------------------------------------------------------


def test_fridge_columns_are_consistent():
    log = pd.read_csv(data.SAMPLE_DIR / "dough_log.csv", parse_dates=["date"]).set_index("date")
    assert (log["expiring_next_day"] <= log["good_left_for_next_day"]).all()
    # what expires tomorrow and is not used tomorrow becomes staff bread the day after
    assert (log["salvaged"].shift(-2).dropna() <= log["expiring_next_day"].iloc[:-2]).all()


def test_the_slider_starts_at_the_rules_choice():
    # the chosen coverage (training period) ran out 3 days; at 3 days the slider keeps it
    # even if another coverage was cheaper on the test year
    curve = pd.DataFrame(
        {"sold_out_days": [8, 3, 3, 0], "total_cost_eur": [120, 95, 90, 150]},
        index=[0.98, 0.99, 0.995, 1.0],
    )
    assert evaluation.coverage_for_slider(curve, 3, chosen=0.99) == 0.99
    assert evaluation.coverage_for_slider(curve, 0, chosen=0.99) == 1.0
    assert evaluation.coverage_for_slider(curve, 5, chosen=0.99) == 0.995
