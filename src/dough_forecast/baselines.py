"""Simple forecasts that any model must beat (M3).

Every forecaster has the same shape (ADR 0007)::

    forecast(sales_history, calendar, day) -> pizzas expected on `day`

``sales_history`` holds only the days before ``day``: what was known the evening before.
A forecaster returns NaN when there is not enough history yet.
"""

from collections.abc import Callable

import numpy as np
import pandas as pd

Forecaster = Callable[[pd.Series, pd.DataFrame, pd.Timestamp], float]


def _same_weekday(sales_history: pd.Series, day: pd.Timestamp, weeks: int) -> list[float]:
    """Sales of the same weekday 1, 2, ... `weeks` weeks before `day`."""
    values = []
    for k in range(1, weeks + 1):
        past_day = day - pd.Timedelta(days=7 * k)
        if past_day not in sales_history.index:
            return []
        values.append(float(sales_history[past_day]))
    return values


def last_week(sales_history: pd.Series, calendar: pd.DataFrame, day: pd.Timestamp) -> float:
    """Same weekday last week."""
    values = _same_weekday(sales_history, day, weeks=1)
    return values[0] if values else np.nan


def mean_of_3_weeks(sales_history: pd.Series, calendar: pd.DataFrame, day: pd.Timestamp) -> float:
    """Average of the same weekday in the last 3 weeks."""
    values = _same_weekday(sales_history, day, weeks=3)
    return float(np.mean(values)) if values else np.nan


def owner_max_of_3_weeks(
    sales_history: pd.Series, calendar: pd.DataFrame, day: pd.Timestamp
) -> float:
    """The owner's estimate: the best result of the same weekday in the last 3 weeks.
    (His +20 emergency dough balls are a decision, not a forecast: see M5.)"""
    values = _same_weekday(sales_history, day, weeks=3)
    return max(values) if values else np.nan


BASELINES: dict[str, Forecaster] = {
    "last_week": last_week,
    "mean_of_3_weeks": mean_of_3_weeks,
    "owner_max_of_3_weeks": owner_max_of_3_weeks,
}
