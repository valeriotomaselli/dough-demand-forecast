"""Domain and consistency tests for the synthetic sample data (M2).

Expected values are the owner's rules (CLAUDE.md): takeaway 5-10%, rain and big matches
-30% dine-in / +25% takeaway, bridge days and city events -20/30%, 2-3 blocking events a
year, New Year's Eve and Ferragosto quiet, Valentine's Day busy.
"""

from datetime import date
from types import SimpleNamespace

import pandas as pd
import pytest

from dough_forecast import generate_sample as gs


@pytest.fixture(scope="module")
def data():
    return gs.build_all()


@pytest.fixture(scope="module")
def calendar(data):
    return data["calendar"].assign(date=lambda df: pd.to_datetime(df["date"]))


def normal_row(**changes):
    row = dict(
        is_rainy=False, evening_match=False, is_bridge_day=False, city_event=False,
        is_very_cold=False, special_day_factor=1.0,
    )  # fmt: skip
    return SimpleNamespace(**{**row, **changes})


A_TUESDAY = pd.Timestamp("2026-03-03")


# --- Reproducibility and shape -----------------------------------------------------------


def test_data_is_reproducible(data):
    again = gs.build_all()
    for name, df in data.items():
        pd.testing.assert_frame_equal(df, again[name], obj=name)


def test_three_years_of_days(calendar):
    assert len(calendar) == 1096  # Dec 2023 - Nov 2026, 2024 is a leap year
    assert calendar["date"].min() == pd.Timestamp("2023-12-01")
    assert calendar["date"].max() == pd.Timestamp("2026-11-30")


# --- Demand drivers: exact factors -----------------------------------------------------------


@pytest.mark.parametrize(
    ("driver", "dine_in_factor", "takeaway_factor"),
    [
        ("is_rainy", 0.70, 1.25),
        ("evening_match", 0.70, 1.25),
        ("is_bridge_day", 0.75, 0.75),
        ("city_event", 0.75, 0.75),
    ],
)
def test_driver_factors(driver, dine_in_factor, takeaway_factor):
    dine_normal, take_normal = gs.expected_demand(A_TUESDAY, normal_row())
    dine, take = gs.expected_demand(A_TUESDAY, normal_row(**{driver: True}))
    assert dine / dine_normal == pytest.approx(dine_in_factor)
    assert take / take_normal == pytest.approx(takeaway_factor)


@pytest.mark.parametrize(
    ("day", "factor"),
    [
        (pd.Timestamp("2026-01-13"), 0.80),  # Tuesday: working day, -20%
        (pd.Timestamp("2026-01-17"), 0.90),  # Saturday: -10%
    ],
)
def test_very_cold_evenings(day, factor):
    dine_normal, take_normal = gs.expected_demand(day, normal_row())
    dine, take = gs.expected_demand(day, normal_row(is_very_cold=True))
    assert dine / dine_normal == pytest.approx(factor)
    assert take / take_normal == pytest.approx(factor)


def test_an_afternoon_match_changes_nothing(calendar):
    # owner: an 18:00 match moves almost nothing, only evening matches count
    early = calendar[calendar["match_kickoff"].isin(["15:00", "18:00"])]
    late = calendar[calendar["match_kickoff"].isin(["20:45", "21:00"])]
    assert len(early) > 0 and len(late) > 0
    assert not early["evening_match"].any()
    assert late["evening_match"].all()


def test_about_ten_very_cold_days_a_year(calendar):
    assert 5 <= calendar["is_very_cold"].sum() / 3 <= 15
    assert not calendar.loc[calendar["date"].dt.month.isin([6, 7, 8]), "is_very_cold"].any()


def test_takeaway_share_on_a_normal_day():
    dine, take = gs.expected_demand(A_TUESDAY, normal_row())
    assert 0.05 <= take / (dine + take) <= 0.10


@pytest.mark.parametrize(
    ("day", "factor"),
    [(date(2025, 12, 31), 0.5), (date(2026, 8, 15), 0.5), (date(2026, 2, 14), 1.3)],
)
def test_special_days(calendar, day, factor):
    row = calendar.loc[calendar["date"] == pd.Timestamp(day)].iloc[0]
    assert row["special_day_factor"] == factor


# --- Calendar ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "day",
    [
        date(2024, 4, 26),  # Friday after Liberation Day (Thursday)
        date(2026, 6, 1),  # Monday before Republic Day (Tuesday)
    ],
)
def test_bridge_days(calendar, day):
    assert calendar.loc[calendar["date"] == pd.Timestamp(day), "is_bridge_day"].item()


def test_no_bridge_when_the_holiday_is_on_friday(calendar):
    # 25 April 2025 is a Friday: no bridge on Thursday 24
    assert not calendar.loc[calendar["date"] == pd.Timestamp("2025-04-24"), "is_bridge_day"].item()


def per_year(calendar, column):
    year = (calendar["date"] >= "2024-12-01").astype(int) + (calendar["date"] >= "2025-12-01")
    return calendar.groupby(year)[column].sum().tolist()


def test_about_25_big_matches_a_year_outside_summer(calendar):
    assert all(15 <= n <= 35 for n in per_year(calendar, "big_match"))
    summer = calendar["date"].dt.month.isin([6, 7, 8])
    assert not calendar.loc[summer, "big_match"].any()


def test_two_or_three_blocking_city_events_a_year(calendar):
    assert all(2 <= n <= 3 for n in per_year(calendar, "city_event"))


def test_weather_is_real_and_complete(calendar):
    assert calendar["precipitation_mm"].notna().all()
    rainy_days_a_year = calendar["is_rainy"].sum() / 3
    assert 60 <= rainy_days_a_year <= 110  # Rome: about 80 rainy days a year


# --- Volumes (same pizzeria as restaurant-food-cost) ------------------------------------------


def test_last_year_matches_restaurant_food_cost(data):
    demand = data["daily_demand"].assign(date=lambda df: pd.to_datetime(df["date"]))
    last_year = demand[demand["date"] >= gs.LAST_YEAR_START]["demand"].sum()
    assert last_year == pytest.approx(19_385, rel=0.03)


def test_rain_lowers_dine_in_and_raises_takeaway_in_the_data(data, calendar):
    demand = data["daily_demand"].assign(date=lambda df: pd.to_datetime(df["date"]))
    demand = demand.merge(calendar, on="date")
    normal = ~(
        demand["evening_match"]
        | demand["is_bridge_day"]
        | demand["city_event"]
        | demand["is_very_cold"]
    )
    normal &= demand["special_day_factor"] == 1.0
    demand = demand[normal].copy()
    # remove weekday, month and growth: demand relative to the base of that day
    demand["relative"] = demand["demand"] / demand["date"].map(gs.base_pizzas)
    means = demand.groupby(["channel", "is_rainy"])["relative"].mean()
    assert means["dine_in", True] / means["dine_in", False] == pytest.approx(0.70, abs=0.06)
    assert means["takeaway", True] / means["takeaway", False] == pytest.approx(1.25, abs=0.15)


# --- Dough: the "by eye" rule and the kitchen simulation ---------------------------------


def test_by_eye_rule_takes_the_best_same_weekday_plus_twenty():
    # owner's example: the last three Mondays sold 28, 35 and 31 -> 35 + 20 = 55
    # history ends on a Sunday, so tomorrow is a Monday (days 0, 7 and 14 are Mondays)
    week = [None, 30, 35, 45, 75, 95, 70]  # Monday filled in below
    history = []
    for monday in (28, 35, 31):
        history += [monday, *week[1:]]
    assert gs.by_eye_target(history, fallback=50) == 55


def test_by_eye_rule_uses_a_safe_default_at_the_start():
    assert gs.by_eye_target([40] * 5, fallback=50) == 55  # 50 + 10%


def three_weeks_ending_on_sunday():
    week = [None, 30, 35, 45, 75, 95, 70]
    history = []
    for monday in (28, 35, 31):
        history += [monday, *week[1:]]
    return history


def test_by_eye_rule_before_the_service_looks_at_the_same_weekday():
    # dough made on Sunday afternoon, before the service: Sunday is not sold yet, and the
    # dough is for Monday, two days after the last day known (Saturday)
    history = three_weeks_ending_on_sunday()[:-1]
    assert gs.by_eye_target(history, fallback=50, days_ahead=2) == 55


def test_by_eye_estimate_of_tonight_is_the_best_same_weekday_without_buffer():
    history = three_weeks_ending_on_sunday()[:-1]  # known until Saturday, tonight Sunday
    assert gs.by_eye_tonight(pd.Timestamp("2026-03-15"), history) == 70


@pytest.mark.parametrize(
    ("used", "left"),
    [
        (91, 29),  # 40 old balls first, then 51 of the 80 made yesterday: 29 left
        (30, 80),  # 10 old balls unused go to bread: not good for tomorrow
        (200, 0),  # tonight uses everything
    ],
)
def test_dough_left_after_tonight_oldest_first(used, left):
    # day 2: 40 balls made on day 0 (tonight their last service), 80 made on day 1
    assert gs.left_after_service([[0, 40], [1, 80]], day=2, used=used) == left


def test_dough_timing_must_be_known():
    calendar = pd.DataFrame({"date": [date(2026, 3, 13)]})
    demand = pd.DataFrame(
        {"date": [date(2026, 3, 13)] * 2, "channel": ["dine_in", "takeaway"], "demand": [1, 1]}
    )
    with pytest.raises(ValueError):
        gs.simulate_dough(calendar, demand, timing="lunch")
    with pytest.raises(ValueError):  # before the service, tonight must be estimated
        gs.simulate_dough(calendar, demand, timing="before")


def test_sales_never_exceed_the_dough_or_the_demand(data):
    log = data["dough_log"]
    sales = data["daily_sales"].groupby("date")["pizzas_sold"].sum()
    demand = data["daily_demand"].groupby("date")["demand"].sum()
    log = log.set_index("date")
    assert (sales == log["used"]).all()
    assert (log["used"] <= log["available"]).all()
    assert (sales <= demand).all()


def test_sold_out_days_are_censored(data):
    log = data["dough_log"].set_index("date")
    demand = data["daily_demand"].groupby("date")["demand"].sum()
    sales = data["daily_sales"].groupby("date")["pizzas_sold"].sum()
    sold_out = log["sold_out"]
    assert (sold_out == (demand > log["available"])).all()
    assert (sales[sold_out] < demand[sold_out]).all()  # demand is hidden on those days
    assert (sales[~sold_out] == demand[~sold_out]).all()


def test_every_dough_ball_is_used_or_salvaged(data):
    log = data["dough_log"]
    remaining = log["made_for_next_day"].sum() - log["used"].sum() - log["salvaged"].sum()
    assert 0 <= remaining <= 200  # what is left in the fridge on the last evening


def test_by_eye_rarely_runs_out_mostly_at_weekends(data):
    log = data["dough_log"].assign(weekday=lambda df: pd.to_datetime(df["date"]).dt.day_of_week)
    sold_out = log[log["sold_out"]]
    # with ~30 sold-out days in 3 years, "which weekday is first" is chance:
    # the domain rule is that they happen at weekends (Friday-Sunday)
    assert sold_out["weekday"].isin([4, 5, 6]).mean() >= 0.7
    assert 2 <= len(sold_out) / 3 <= 20  # the +20 buffer makes sold-outs rare


def test_by_eye_salvages_a_small_share_of_the_dough(data):
    # dough is used at 24 h and 48 h; only what would reach 72 h becomes staff bread
    log = data["dough_log"]
    salvaged_share = log["salvaged"].sum() / log["made_for_next_day"].sum()
    assert 0.01 <= salvaged_share <= 0.10
