"""From forecast to dough balls (M5, ADR 0010).

Each evening: target = Poisson forecast for tomorrow × a high quantile of the model's
real past errors (sales / forecast, last 12 months, sold-out days left out); dough to
make = target − good dough already in the fridge, never below zero.

The quantile (the coverage) is the cheapest one in the kitchen simulation on the
training period. The one-day newsvendor formula (lost margin vs half the cost of a
salvaged ball) gives 97.8%, but it treats every extra ball as lost, while dough left
tomorrow is used the day after (48 h): covering more is cheaper than it says.

Run it with::

    uv run python -m dough_forecast.decision
"""

import numpy as np
import pandas as pd

from dough_forecast import backtest, data
from dough_forecast import generate_sample as gs
from dough_forecast.baselines import Forecaster

# --- Costs (CLAUDE.md, owner's answers) ---------------------------------------------------

PIZZA_MARGIN = 7.70  # average contribution margin of a pizza (restaurant-food-cost)
LOST_SALE_SHARE = 0.40  # when the dough runs out, 40% of those customers are lost
SALVAGE_LOSS_SHARE = 0.50  # a dough ball turned into staff bread is worth half its cost

COST_SHORT = LOST_SALE_SHARE * PIZZA_MARGIN  # ≈ 3.08 € per missing dough ball
COST_OVER = SALVAGE_LOSS_SHARE * gs.DOUGH_BALL.unit_cost  # ≈ 0.07 € per salvaged ball

# --- The rule -----------------------------------------------------------------------------

ERROR_WINDOW_DAYS = 365  # the model's errors of the last 12 months
MIN_ERRORS = 28  # fewer known errors than this: no quantile yet
FORECASTS_START = pd.Timestamp("2024-12-01")  # first month with a year of training data


def critical_ratio(cost_short: float = COST_SHORT, cost_over: float = COST_OVER) -> float:
    """Newsvendor coverage: the share of days the dough should be enough."""
    return cost_short / (cost_short + cost_over)


NEWSVENDOR_COVERAGE = critical_ratio()  # ≈ 0.978, one-day formula: too low here
# Chosen by the kitchen simulation on the training period (Jan-Nov 2025), ADR 0010
COVERAGE = 0.995


def dough_to_make(target: int, good_left: int) -> int:
    """Make what is missing to reach the target; never a negative batch."""
    return max(target - good_left, 0)


def target_for(
    day: pd.Timestamp, forecast: float, ratios: pd.Series, coverage: float = COVERAGE
) -> int:
    """Good dough wanted for `day`: forecast × the `coverage` quantile of the ratios
    (sales / forecast) known the evening before, in the last ERROR_WINDOW_DAYS days."""
    window_start = day - pd.Timedelta(days=ERROR_WINDOW_DAYS)
    known = ratios[(ratios.index < day) & (ratios.index >= window_start)]
    if len(known) < MIN_ERRORS:
        raise ValueError(f"only {len(known)} known errors before {day.date()}")
    return gs._ceil(forecast * float(np.quantile(known, coverage)))


def honest_forecasts(
    forecaster: Forecaster | None = None,
    start: pd.Timestamp = FORECASTS_START,
    end: pd.Timestamp = data.TEST_END,
) -> pd.Series:
    """Walk-forward forecasts (ADR 0007): each made with only the days before it."""
    if forecaster is None:
        from dough_forecast import models  # imported here: fitting models is slower

        forecaster = models.poisson_forecaster()
    return backtest.run(forecaster, data.daily_sales(), data.load_calendar(), start, end)


def forecast_ratios(forecasts: pd.Series) -> pd.Series:
    """Sales / forecast on the days the dough did not run out (elsewhere sales are not
    the demand, ADR 0009): 1.10 means "10% more than forecast"."""
    sales = data.daily_sales().reindex(forecasts.index)
    sold_out = data.sold_out_days().reindex(forecasts.index).fillna(False).astype(bool)
    return (sales / forecasts)[~sold_out].dropna()


def forecast_policy(
    forecasts: pd.Series,
    ratios: pd.Series,
    coverage: float = COVERAGE,
    start: pd.Timestamp = data.TEST_START,
) -> gs.Policy:
    """The M5 rule from `start`; before it, the chef keeps the "by eye" rule
    (the simulation needs a fridge already running)."""

    def policy(tomorrow: pd.Timestamp, sold_history: list[int]) -> int:
        if tomorrow < start:
            return gs.by_eye_policy(tomorrow, sold_history)
        return target_for(tomorrow, forecasts[tomorrow], ratios, coverage)

    return policy


# --- Evaluation in the kitchen ------------------------------------------------------------


def simulate(policy: gs.Policy) -> pd.DataFrame:
    """The M2 kitchen on the same true demand, with another dough rule. Returns the
    daily dough log (available, used, sold_out, salvaged, made_for_next_day, demand)."""
    calendar = data.load_calendar().reset_index()
    demand = pd.read_csv(data.SAMPLE_DIR / "daily_demand.csv", parse_dates=["date"])
    log, _ = gs.simulate_dough(calendar, demand, policy=policy)
    log = log.set_index("date")
    log["demand"] = data.daily_demand().reindex(log.index)
    return log


def kitchen_costs(
    log: pd.DataFrame,
    start: pd.Timestamp = data.TEST_START,
    end: pd.Timestamp = data.TEST_END,
) -> dict[str, float]:
    """Sold-out days, salvaged dough balls and the euros they cost in the period."""
    period = log.loc[start:end]
    missing = (period["demand"] - period["used"]).clip(lower=0).sum()
    salvaged = period["salvaged"].sum()
    return {
        "sold_out_days": int(period["sold_out"].sum()),
        "missing_pizzas": int(missing),
        "salvaged_balls": int(salvaged),
        "lost_margin_eur": float(missing * COST_SHORT),
        "salvage_cost_eur": float(salvaged * COST_OVER),
        "total_cost_eur": float(missing * COST_SHORT + salvaged * COST_OVER),
    }


def coverage_costs(
    forecasts: pd.Series,
    ratios: pd.Series,
    coverages: list[float],
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DataFrame:
    """Kitchen costs in [start, end] for each coverage (ADR 0010: how COVERAGE was chosen)."""
    rows = {}
    for coverage in coverages:
        log = simulate(forecast_policy(forecasts, ratios, coverage, start))
        rows[round(coverage, 4)] = kitchen_costs(log, start, end)
    return pd.DataFrame(rows).T.rename_axis("coverage")


# Training-period check: errors are known from Dec 2024, so the rule runs from Jan 2025
CHECK_START = pd.Timestamp("2025-01-01")
CHECK_END = data.TEST_START - pd.Timedelta(days=1)
CHECK_COVERAGES = [0.90, 0.95, round(NEWSVENDOR_COVERAGE, 4), 0.99, 0.995, 0.998, 1.0]


def main() -> None:
    forecasts = honest_forecasts()
    ratios = forecast_ratios(forecasts)
    print(
        f"One-day newsvendor coverage: {NEWSVENDOR_COVERAGE:.3f} "
        f"({COST_SHORT:.2f} EUR short vs {COST_OVER:.3f} EUR over); chosen: {COVERAGE}"
    )
    print()
    print(f"Check on the training period {CHECK_START.date()} - {CHECK_END.date()}:")
    check = coverage_costs(forecasts, ratios, CHECK_COVERAGES, CHECK_START, CHECK_END)
    print(check.round(1).to_string())
    print()
    print(f"Test year {data.TEST_START.date()} - {data.TEST_END.date()}:")
    by_eye = kitchen_costs(simulate(gs.by_eye_policy))
    model = kitchen_costs(simulate(forecast_policy(forecasts, ratios)))
    print(pd.DataFrame({"by_eye": by_eye, "forecast_rule": model}).round(1).to_string())


if __name__ == "__main__":
    main()
