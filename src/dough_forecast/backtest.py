"""Day-by-day backtest and error metrics (M3, ADR 0006-0007).

Run it with::

    uv run python -m dough_forecast.backtest
"""

import pandas as pd

from dough_forecast import data
from dough_forecast.baselines import BASELINES, Forecaster


def run(
    forecaster: Forecaster,
    sales: pd.Series,
    calendar: pd.DataFrame,
    start: pd.Timestamp = data.TEST_START,
    end: pd.Timestamp = data.TEST_END,
) -> pd.Series:
    """Forecast every day from `start` to `end`, as the evening before.

    The forecaster only receives the sales before each day, so it cannot use the
    future even by mistake (data leakage).
    """
    days = pd.date_range(start, end, freq="D")
    forecasts = [forecaster(sales[sales.index < day], calendar, day) for day in days]
    return pd.Series(forecasts, index=days, name="forecast")


def metrics(forecast: pd.Series, actual: pd.Series) -> dict[str, float]:
    """Mean absolute error, bias (+ over, − under) and share of short days."""
    error = (forecast - actual.reindex(forecast.index)).dropna()
    return {
        "mae": float(error.abs().mean()),
        "bias": float(error.mean()),
        "short_days": float((error < 0).mean()),
        "days": int(len(error)),
    }


def metrics_by_weekday(forecast: pd.Series, actual: pd.Series) -> pd.DataFrame:
    """The same metrics for each weekday (0 = Monday)."""
    rows = {
        weekday: metrics(forecast[forecast.index.day_of_week == weekday], actual)
        for weekday in range(7)
    }
    return pd.DataFrame(rows).T.rename_axis("weekday")


def compare(
    forecasters: dict[str, Forecaster] = BASELINES,
    sales: pd.Series | None = None,
    demand: pd.Series | None = None,
    calendar: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """One row per method: metrics against true demand and against sales."""
    sales = data.daily_sales() if sales is None else sales
    demand = data.daily_demand() if demand is None else demand
    calendar = data.load_calendar() if calendar is None else calendar
    rows = {}
    for name, forecaster in forecasters.items():
        forecast = run(forecaster, sales, calendar)
        vs_demand = metrics(forecast, demand)
        vs_sales = metrics(forecast, sales)
        rows[name] = {
            "mae_vs_demand": vs_demand["mae"],
            "bias_vs_demand": vs_demand["bias"],
            "short_days_vs_demand": vs_demand["short_days"],
            "mae_vs_sales": vs_sales["mae"],
            "bias_vs_sales": vs_sales["bias"],
        }
    return pd.DataFrame(rows).T


def main() -> None:
    from dough_forecast import models  # imported here: fitting models is slower

    methods = {
        **BASELINES,
        "poisson": models.poisson_forecaster(),
        "boosting": models.boosting_forecaster(),
    }
    table = compare(methods)
    print(f"Test year {data.TEST_START.date()} - {data.TEST_END.date()}")
    print(table.round(3).to_string())
    print()
    print("Effects learned by the Poisson model (1.00 = no effect, 0.70 = -30%):")
    print(models.effects().filter(regex=r"^(?!C\()", axis=0).round(2).to_string())


if __name__ == "__main__":
    main()
