"""Numbers for the Streamlit dashboard (M7): no model fitting, only saved forecasts and
the simulated kitchen (ADR 0012-0013).

The app in ``app/`` only lays these numbers out, so they can be tested here.
"""

from dataclasses import dataclass

import pandas as pd

from dough_forecast import data, decision

# A Friday in March: a busy evening, an ordinary month (the default "relive an evening")
DEFAULT_EVENING = pd.Timestamp("2026-03-13")
LAST_EVENING = data.TEST_END - pd.Timedelta(days=1)  # tomorrow must be in the test year


@dataclass(frozen=True)
class Evening:
    """One evening of the test year, as the chef sees it, and what happened next."""

    day: pd.Timestamp
    tomorrow: pd.Timestamp
    timing: str
    # 1-2. forecasts (pizzas), with their takeaway part
    tonight_forecast: float
    tonight_takeaway: float
    tomorrow_forecast: float
    tomorrow_takeaway: float
    # 3. fridge: before the service (now) and the good dough left for tomorrow
    fridge_now: int
    fridge_now_last_day: int  # made 2 days ago: tonight is its last service
    tonight_counted: int | None  # dough made before the service: tonight counted as busy
    good_left: int  # counted after the service, estimated before it
    to_bread_tomorrow: int | None  # after the service: too old for tomorrow
    # 4. the decision
    target: int
    to_make: int
    # what really happened tomorrow (synthetic data: the true demand is known)
    demand_tomorrow: int
    available_tomorrow: int
    served_tomorrow: int
    sold_out_tomorrow: bool


def evening(
    day: pd.Timestamp,
    rule_log: pd.DataFrame,
    forecasts: pd.DataFrame,
    ratios: pd.Series,
    coverage: float,
    timing: str = "after",
) -> Evening:
    """The evening `day` with the rule at `coverage`; `rule_log` must be the kitchen
    simulated with that coverage and timing, `forecasts` the saved forecast table."""
    tomorrow = day + pd.Timedelta(days=1)
    today, next_day = rule_log.loc[day], rule_log.loc[tomorrow]
    before = timing == "before"
    return Evening(
        day=day,
        tomorrow=tomorrow,
        timing=timing,
        tonight_forecast=float(forecasts.at[day, "forecast"]),
        tonight_takeaway=float(forecasts.at[day, "takeaway"]),
        tomorrow_forecast=float(forecasts.at[tomorrow, "forecast"]),
        tomorrow_takeaway=float(forecasts.at[tomorrow, "takeaway"]),
        fridge_now=int(today["available"]),
        fridge_now_last_day=int(today["available_last_day"]),
        tonight_counted=(
            decision.tonight_for(day, forecasts["forecast"], ratios, coverage) if before else None
        ),
        good_left=int(today["assumed_left_for_next_day"]),
        to_bread_tomorrow=None if before else int(next_day["salvaged"]),
        target=int(today["target_for_next_day"]),
        to_make=int(today["made_for_next_day"]),
        demand_tomorrow=int(next_day["demand"]),
        available_tomorrow=int(next_day["available"]),
        served_tomorrow=int(next_day["used"]),
        sold_out_tomorrow=bool(next_day["sold_out"]),
    )


def tomorrow_notes(features: pd.DataFrame, tomorrow: pd.Timestamp) -> list[str]:
    """What the model knows about tomorrow besides weekday and month, from the features
    known the evening before (`calendar_features(..., weather="forecast")`): keys of
    the dashboard texts ("note_<key>")."""
    row = features.loc[tomorrow]
    keys = [
        "is_holiday",
        "is_bridge_day",
        "evening_match",
        "city_event",
        "new_years_eve",
        "ferragosto",
        "valentines_day",
        "rain",
        "very_cold",
    ]
    return [key for key in keys if row[key]]
