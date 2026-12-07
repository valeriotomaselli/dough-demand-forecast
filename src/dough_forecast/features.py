"""Features known the evening before each day (M4, ADR 0009).

Calendar facts (weekday, month, holidays, bridge days, matches, events, special days)
are known in advance. The weather is only known as a forecast: rain and very cold
evenings are given with a reproducible error, right about 85% of the time.
"""

import numpy as np
import pandas as pd

from dough_forecast.generate_sample import COLD_MIN_C, LAST_YEAR_START

FORECAST_SEED = 7
RAIN_FORECAST_ACCURACY = 0.85  # day-ahead "will it rain?" right ~85% of the time
TEMP_FORECAST_ERROR_C = 1.5  # day-ahead minimum temperature error (standard deviation)

CALENDAR_FEATURES = [
    "weekday",
    "month",
    "trend",
    "is_holiday",
    "is_bridge_day",
    "evening_match",
    "city_event",
    "new_years_eve",
    "ferragosto",
    "valentines_day",
    "rain",
    "very_cold",
    "very_cold_weekend",
]


def calendar_features(calendar: pd.DataFrame, weather: str = "forecast") -> pd.DataFrame:
    """One row per day. ``weather="forecast"`` to forecast (what the chef would know),
    ``weather="actual"`` to explain the past (the effects table)."""
    dates = calendar.index
    features = pd.DataFrame(index=dates)
    features["weekday"] = dates.day_of_week
    features["month"] = dates.month
    # years from the start of the last year: the yearly growth becomes a straight line
    features["trend"] = (dates - LAST_YEAR_START).days / 365.25
    for column in ["is_holiday", "is_bridge_day", "evening_match", "city_event"]:
        features[column] = calendar[column].astype(int)
    features["new_years_eve"] = ((dates.month == 12) & (dates.day == 31)).astype(int)
    features["ferragosto"] = ((dates.month == 8) & (dates.day == 15)).astype(int)
    features["valentines_day"] = ((dates.month == 2) & (dates.day == 14)).astype(int)

    if weather == "actual":
        rain = calendar["is_rainy"].to_numpy()
        cold = calendar["is_very_cold"].to_numpy()
    elif weather == "forecast":
        rng = np.random.default_rng(FORECAST_SEED)
        wrong = rng.random(len(dates)) > RAIN_FORECAST_ACCURACY
        rain = np.where(wrong, ~calendar["is_rainy"].to_numpy(), calendar["is_rainy"])
        temp_min = calendar["temp_min_c"].to_numpy() + rng.normal(
            0, TEMP_FORECAST_ERROR_C, len(dates)
        )
        cold = temp_min <= COLD_MIN_C
    else:
        raise ValueError(f"weather must be 'forecast' or 'actual', not {weather!r}")
    features["rain"] = rain.astype(int)
    features["very_cold"] = np.asarray(cold).astype(int)
    features["very_cold_weekend"] = features["very_cold"] * (features["weekday"] >= 5)
    return features[CALENDAR_FEATURES]


def same_weekday_lags(sales: pd.Series, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Sales of the same weekday 1, 2 and 3 weeks before each date (NaN if unknown).
    Only past values: the lag of day D is at most D - 7 days."""
    lags = pd.DataFrame(index=dates)
    for weeks in (1, 2, 3):
        lags[f"lag_{weeks}w"] = sales.reindex(dates - pd.Timedelta(days=7 * weeks)).to_numpy()
    return lags
