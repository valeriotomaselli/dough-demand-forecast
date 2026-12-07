"""Tomorrow for real (M7, ADR 0014-0015): the example pizzeria on today's real date.

The calendar (holidays, bridge days, special days) is computed from the date; rain and
cold come from Open-Meteo's forecast, and the owner can change them; the evening match
and the city event are the owner's answers. The forecast uses the saved Poisson
coefficients: no model is fitted here, so statsmodels is never imported.
"""

import os
import re
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from dough_forecast import data, decision, fetch_weather
from dough_forecast import generate_sample as gs
from dough_forecast.features import calendar_features

COEFFICIENTS_CSV = data.SAMPLE_DIR / "poisson_coefficients.csv"
ROME_TIME = ZoneInfo("Europe/Rome")
# Set it to skip Open-Meteo (tests, offline demos): the owner answers by hand
OFFLINE_ENV = "DOUGH_FORECAST_OFFLINE"


def today_in_rome() -> pd.Timestamp:
    """Today's date in Rome (the server may run in another time zone)."""
    return pd.Timestamp(datetime.now(ROME_TIME).date())


# --- What the chef knows about a day ------------------------------------------------------


@dataclass(frozen=True)
class DayFacts:
    """The answers the calendar cannot give: weather forecast and events."""

    rain: bool = False
    very_cold: bool = False
    evening_match: bool = False  # kick-off from 20:00
    city_event: bool = False


def real_calendar(facts: dict[pd.Timestamp, DayFacts]) -> pd.DataFrame:
    """The same columns as the sample calendar, for real days: holidays and bridge days
    from the date, everything else from `facts`."""
    days = pd.DatetimeIndex(sorted(facts))
    # one year around: a bridge day looks at the day before or after
    holidays = gs.italian_holidays(range(days.min().year - 1, days.max().year + 2))
    bridges = gs.bridge_days(days, set(holidays))
    calendar = pd.DataFrame(index=days)
    calendar["is_holiday"] = [day.date() in holidays for day in days]
    calendar["is_bridge_day"] = [day.date() in bridges for day in days]
    for column in ("evening_match", "city_event"):
        calendar[column] = [getattr(facts[day], column) for day in days]
    calendar["is_rainy"] = [facts[day].rain for day in days]
    calendar["is_very_cold"] = [facts[day].very_cold for day in days]
    return calendar


def real_features(facts: dict[pd.Timestamp, DayFacts]) -> pd.DataFrame:
    """The model's features for real days. The weather given is the forecast the chef
    sees, so it goes in as it is (``weather="actual"`` adds no forecast error)."""
    return calendar_features(real_calendar(facts), weather="actual")


# --- Weather forecast (ADR 0014) ----------------------------------------------------------


def weather_flags(precipitation_mm: float, temp_min_c: float) -> tuple[bool, bool]:
    """Rain and very cold with the thresholds the model was trained on."""
    return precipitation_mm >= gs.RAIN_MM, temp_min_c <= gs.COLD_MIN_C


def weather_table(payload: dict) -> pd.DataFrame:
    """Open-Meteo's daily forecast: one row per day with its rain and cold flags.
    Days with a missing value are left out (the owner answers by hand)."""
    daily = payload["daily"]
    table = pd.DataFrame(
        {
            "precipitation_mm": pd.to_numeric(daily["precipitation_sum"]),
            "temp_min_c": pd.to_numeric(daily["temperature_2m_min"]),
        },
        index=pd.DatetimeIndex(pd.to_datetime(daily["time"]), name="date"),
    ).dropna()
    flags = [weather_flags(r.precipitation_mm, r.temp_min_c) for r in table.itertuples()]
    table["rain"] = [rain for rain, _ in flags]
    table["very_cold"] = [cold for _, cold in flags]
    return table


def forecast_weather() -> pd.DataFrame | None:
    """The forecast for the next days, or None when it cannot be read: the dashboard
    then asks the owner (never an error page because of the weather)."""
    if os.environ.get(OFFLINE_ENV):
        return None
    try:
        return weather_table(fetch_weather.fetch_forecast())
    except (OSError, ValueError, KeyError, TypeError):  # network, bad JSON, new format
        return None


# --- Forecast with the saved coefficients (ADR 0015) --------------------------------------

CATEGORY_TERM = re.compile(r"C\((\w+)\)\[T\.(.+)\]")  # "C(weekday)[T.4]"


def load_coefficients(path=COEFFICIENTS_CSV) -> pd.DataFrame:
    return pd.read_csv(path, index_col="term")


def design_matrix(features: pd.DataFrame, terms: pd.Index) -> pd.DataFrame:
    """One column per model term, as statsmodels builds it: 1 for the intercept,
    1/0 for a weekday or month, the feature's value otherwise."""
    columns = {}
    for term in terms:
        category = CATEGORY_TERM.fullmatch(term)
        if term == "Intercept":
            columns[term] = np.ones(len(features))
        elif category:
            name, level = category.groups()
            columns[term] = (features[name].astype(str) == level).astype(float).to_numpy()
        else:
            columns[term] = features[term].astype(float).to_numpy()
    return pd.DataFrame(columns, index=features.index)


def predict(features: pd.DataFrame, coefficients: pd.DataFrame) -> pd.DataFrame:
    """Expected pizzas per channel: exp(sum of the active coefficients)."""
    design = design_matrix(features, coefficients.index)
    return np.exp(design @ coefficients)


# --- The decision -------------------------------------------------------------------------


@dataclass(frozen=True)
class RealEvening:
    """Tonight and tomorrow on real dates, as the chef sees them."""

    day: pd.Timestamp
    tomorrow: pd.Timestamp
    timing: str
    tonight_forecast: float
    tonight_takeaway: float
    tomorrow_forecast: float
    tomorrow_takeaway: float
    tonight_counted: int | None  # dough made before the service: tonight counted as busy
    good_left: int  # counted after the service, estimated before it
    target: int
    to_make: int


def real_evening(
    today: pd.Timestamp,
    facts: dict[pd.Timestamp, DayFacts],
    coefficients: pd.DataFrame,
    ratios: pd.Series,
    coverage: float,
    timing: str = "after",
    good_left: int | None = None,
    fridge_now: int | None = None,
    fridge_now_last_day: int | None = None,
) -> RealEvening:
    """Dough to make tonight for tomorrow.

    After the service give `good_left` (counted). Before it give `fridge_now` and
    `fridge_now_last_day` (made 2 days ago): tomorrow's fridge is estimated counting
    tonight as busy (ADR 0013). The safety margin uses the last 12 months of known
    errors, the ones saved with the forecasts."""
    tomorrow = today + pd.Timedelta(days=1)
    forecasts = predict(real_features(facts), coefficients)
    total = forecasts.sum(axis=1)
    # the errors are known until the last saved day: the window ends there
    after_errors = ratios.index.max() + pd.Timedelta(days=1)
    target = decision.target_for(after_errors, float(total[tomorrow]), ratios, coverage)
    tonight_counted = None
    if timing == "before":
        if fridge_now is None or fridge_now_last_day is None:
            raise ValueError("before the service give fridge_now and fridge_now_last_day")
        if not 0 <= fridge_now_last_day <= fridge_now:
            raise ValueError("the dough made 2 days ago is part of the dough in the fridge")
        tonight_counted = decision.target_for(after_errors, float(total[today]), ratios, coverage)
        batches = [[0, fridge_now_last_day], [1, fridge_now - fridge_now_last_day]]
        good_left = gs.left_after_service(batches, day=2, used=tonight_counted)
    elif timing == "after":
        if good_left is None:
            raise ValueError("after the service give good_left")
    else:
        raise ValueError(f"unknown timing {timing!r}, expected one of {gs.TIMINGS}")
    return RealEvening(
        day=today,
        tomorrow=tomorrow,
        timing=timing,
        tonight_forecast=float(total[today]),
        tonight_takeaway=float(forecasts.at[today, "takeaway"]),
        tomorrow_forecast=float(total[tomorrow]),
        tomorrow_takeaway=float(forecasts.at[tomorrow, "takeaway"]),
        tonight_counted=tonight_counted,
        good_left=good_left,
        target=target,
        to_make=decision.dough_to_make(target, good_left),
    )
