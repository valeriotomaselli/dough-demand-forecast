"""From forecast to dough balls (M5-M6, ADR 0010-0012).

Each evening: target = Poisson forecast for tomorrow × a high quantile of the model's
real past errors (sales / forecast, last 12 months, sold-out days left out); dough to
make = target − good dough already in the fridge, never below zero.

The quantile (the coverage) is the cheapest one in the kitchen simulation on the
training period. The one-day newsvendor formula (lost margin vs half the cost of a
salvaged ball) gives 97.8%, but it treats every extra ball as lost, while dough left
tomorrow is used the day after (48 h): covering more is cheaper than it says.

Two modes (ADR 0011), by what happens to leftover dough: "bread" (staff bread, half its
cost is lost) or "bin" (thrown away: full cost, plus optional work and disposal). Two
timings (ADR 0013): dough made after the service (the fridge is counted) or before it
(the fridge is estimated, counting tonight as busy as the quantile says). The coverage
is chosen for each.

Run it with::

    uv run python -m dough_forecast.decision                    # uses the saved forecasts
    uv run python -m dough_forecast.decision --write-forecasts  # recompute them (~20 s)
"""

import sys
from dataclasses import dataclass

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

MODES = ("bread", "bin")


@dataclass(frozen=True)
class Costs:
    """What a missing and a leftover dough ball cost, in euros."""

    mode: str
    short: float
    over: float


def mode_costs(mode: str = "bread", extra_cost_eur: float = 0.0) -> Costs:
    """ "bread": leftover dough becomes staff bread, half its cost is lost.
    "bin": it is thrown away: its full cost, plus `extra_cost_eur` (work, disposal)."""
    if mode == "bread":
        return Costs(mode, COST_SHORT, COST_OVER)
    if mode == "bin":
        return Costs(mode, COST_SHORT, gs.DOUGH_BALL.unit_cost + extra_cost_eur)
    raise ValueError(f"unknown mode {mode!r}, expected one of {MODES}")


BREAD = mode_costs("bread")

# --- The rule -----------------------------------------------------------------------------

ERROR_WINDOW_DAYS = 365  # the model's errors of the last 12 months
MIN_ERRORS = 28  # fewer known errors than this: no quantile yet
FORECASTS_START = pd.Timestamp("2024-12-01")  # first month with a year of training data


def critical_ratio(cost_short: float = COST_SHORT, cost_over: float = COST_OVER) -> float:
    """Newsvendor coverage: the share of days the dough should be enough."""
    return cost_short / (cost_short + cost_over)


NEWSVENDOR_COVERAGE = critical_ratio()  # ≈ 0.978, one-day formula: too low here
# Chosen by the kitchen simulation on the training period (Jan-Nov 2025), ADR 0010-0011:
# the cheapest coverage in both modes, dough made after the service
COVERAGE = 0.995
# The same choice for each mode and timing (ADR 0013): a test checks each one
CHOSEN_COVERAGE = {
    ("bread", "after"): COVERAGE,
    ("bin", "after"): COVERAGE,
    # before the service tonight is a forecast too: a lower coverage on both nights
    ("bread", "before"): round(NEWSVENDOR_COVERAGE, 4),
    ("bin", "before"): round(NEWSVENDOR_COVERAGE, 4),
}


def dough_to_make(target: int, good_left: int) -> int:
    """Make what is missing to reach the target; never a negative batch."""
    return max(target - good_left, 0)


def target_for(
    day: pd.Timestamp,
    forecast: float,
    ratios: pd.Series,
    coverage: float = COVERAGE,
    known_before: pd.Timestamp | None = None,
) -> int:
    """Good dough wanted for `day`: forecast × the `coverage` quantile of the ratios
    (sales / forecast) known when deciding, in the last ERROR_WINDOW_DAYS days.

    Deciding the evening before, every day before `day` is known; deciding before
    today's service, only the days before today: pass `known_before=today`."""
    known_before = day if known_before is None else known_before
    window_start = day - pd.Timedelta(days=ERROR_WINDOW_DAYS)
    known = ratios[(ratios.index < known_before) & (ratios.index >= window_start)]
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


FORECASTS_CSV = data.SAMPLE_DIR / "forecasts.csv"


def honest_forecast_table() -> pd.DataFrame:
    """The honest forecasts with their takeaway part (for "about N takeaway")."""
    from dough_forecast import models  # imported here: fitting models is slower

    forecaster = models.poisson_forecaster()
    forecasts = honest_forecasts(forecaster)
    takeaway = pd.Series(forecaster.channel_forecasts["takeaway"]).reindex(forecasts.index)
    return pd.DataFrame({"forecast": forecasts, "takeaway": takeaway}).rename_axis("date")


def write_forecasts(path=FORECASTS_CSV) -> pd.Series:
    """Save the honest forecasts (ADR 0012): the dashboard reads them instead of
    fitting models, and the kitchen is simulated on the fly."""
    table = honest_forecast_table()
    table.round(6).to_csv(path, lineterminator="\n")
    return table["forecast"]


def load_forecast_table(path=FORECASTS_CSV) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["date"], index_col="date")


def load_forecasts(path=FORECASTS_CSV) -> pd.Series:
    return load_forecast_table(path)["forecast"]


def forecast_ratios(forecasts: pd.Series) -> pd.Series:
    """Sales / forecast on the days the dough did not run out (elsewhere sales are not
    the demand, ADR 0009): 1.10 means "10% more than forecast"."""
    sales = data.daily_sales().reindex(forecasts.index)
    sold_out = data.sold_out_days().reindex(forecasts.index).fillna(False).astype(bool)
    return (sales / forecasts)[~sold_out].dropna()


def by_eye_policy(timing: str = "after") -> gs.Policy:
    """The owner's rule for the chosen timing (ADR 0013)."""
    return gs.by_eye_policy if timing == "after" else gs.by_eye_policy_before


def forecast_policy(
    forecasts: pd.Series,
    ratios: pd.Series,
    coverage: float = COVERAGE,
    start: pd.Timestamp = data.TEST_START,
    timing: str = "after",
) -> gs.Policy:
    """The M5 rule from `start`; before it, the chef keeps the "by eye" rule
    (the simulation needs a fridge already running). Before the service (ADR 0013),
    today's error is not known yet."""
    by_eye = by_eye_policy(timing)

    def policy(tomorrow: pd.Timestamp, sold_history: list[int]) -> int:
        if tomorrow < start:
            return by_eye(tomorrow, sold_history)
        known_before = tomorrow - pd.Timedelta(days=1) if timing == "before" else None
        return target_for(tomorrow, forecasts[tomorrow], ratios, coverage, known_before)

    return policy


def tonight_for(
    today: pd.Timestamp, forecasts: pd.Series, ratios: pd.Series, coverage: float = COVERAGE
) -> int:
    """Pizzas counted for tonight when the dough is made before the service (ADR 0013):
    a busy night, the same quantile as tomorrow's target, with the errors known before
    today. Counting the plain forecast leaves tomorrow short whenever tonight is busy."""
    return target_for(today, forecasts[today], ratios, coverage, known_before=today)


def forecast_tonight(
    forecasts: pd.Series,
    ratios: pd.Series,
    coverage: float = COVERAGE,
    start: pd.Timestamp = data.TEST_START,
) -> gs.Estimate:
    """Tonight's estimate for dough made before the service: `tonight_for` from
    `start`, the chef's habit before it."""

    def tonight(today: pd.Timestamp, sold_history: list[int]) -> float:
        if today < start:
            return gs.by_eye_tonight(today, sold_history)
        return tonight_for(today, forecasts, ratios, coverage)

    return tonight


# --- Evaluation in the kitchen ------------------------------------------------------------


def simulate(
    policy: gs.Policy, timing: str = "after", tonight: gs.Estimate | None = None
) -> pd.DataFrame:
    """The M2 kitchen on the same true demand, with another dough rule. Returns the
    daily dough log (available, used, sold_out, salvaged, good_left_for_next_day,
    expiring_next_day, assumed_left_for_next_day, target_for_next_day,
    made_for_next_day, demand)."""
    calendar = data.load_calendar().reset_index()
    demand = pd.read_csv(data.SAMPLE_DIR / "daily_demand.csv", parse_dates=["date"])
    log, _ = gs.simulate_dough(calendar, demand, policy=policy, timing=timing, tonight=tonight)
    log = log.set_index("date")
    log["demand"] = data.daily_demand().reindex(log.index)
    return log


def simulate_rule(
    forecasts: pd.Series,
    ratios: pd.Series,
    coverage: float = COVERAGE,
    timing: str = "after",
    start: pd.Timestamp = data.TEST_START,
) -> pd.DataFrame:
    """The kitchen with the M5 rule from `start`, dough made at `timing`."""
    policy = forecast_policy(forecasts, ratios, coverage, start, timing)
    tonight = forecast_tonight(forecasts, ratios, coverage, start) if timing == "before" else None
    return simulate(policy, timing, tonight)


def simulate_by_eye(timing: str = "after") -> pd.DataFrame:
    """The kitchen with the owner's rule, dough made at `timing`."""
    tonight = gs.by_eye_tonight if timing == "before" else None
    return simulate(by_eye_policy(timing), timing, tonight)


def kitchen_costs(
    log: pd.DataFrame,
    start: pd.Timestamp = data.TEST_START,
    end: pd.Timestamp = data.TEST_END,
    costs: Costs = BREAD,
) -> dict[str, float]:
    """Sold-out days, leftover dough balls (to staff bread or to the bin, by mode) and
    the euros they cost in the period."""
    period = log.loc[start:end]
    missing = (period["demand"] - period["used"]).clip(lower=0).sum()
    leftover = period["salvaged"].sum()
    return {
        "sold_out_days": int(period["sold_out"].sum()),
        "missing_pizzas": int(missing),
        "leftover_balls": int(leftover),
        "lost_margin_eur": float(missing * costs.short),
        "leftover_cost_eur": float(leftover * costs.over),
        "total_cost_eur": float(missing * costs.short + leftover * costs.over),
    }


def coverage_costs(
    forecasts: pd.Series,
    ratios: pd.Series,
    coverages: list[float],
    start: pd.Timestamp,
    end: pd.Timestamp,
    costs: Costs = BREAD,
    timing: str = "after",
) -> pd.DataFrame:
    """Kitchen costs in [start, end] for each coverage (ADR 0010: how COVERAGE was chosen)."""
    rows = {}
    for coverage in coverages:
        log = simulate_rule(forecasts, ratios, coverage, timing, start)
        rows[round(coverage, 4)] = kitchen_costs(log, start, end, costs)
    return pd.DataFrame(rows).T.rename_axis("coverage")


# Training-period check: errors are known from Dec 2024, so the rule runs from Jan 2025
CHECK_START = pd.Timestamp("2025-01-01")
CHECK_END = data.TEST_START - pd.Timedelta(days=1)
CHECK_COVERAGES = [0.90, 0.95, round(NEWSVENDOR_COVERAGE, 4), 0.99, 0.995, 0.998, 1.0]


def training_logs(
    forecasts: pd.Series, ratios: pd.Series, timing: str = "after"
) -> dict[float, pd.DataFrame]:
    """The kitchen with the rule from CHECK_START, for each of CHECK_COVERAGES."""
    return {
        round(c, 4): simulate_rule(forecasts, ratios, c, timing, CHECK_START)
        for c in CHECK_COVERAGES
    }


def cheapest_on_training(logs: dict[float, pd.DataFrame], costs: Costs = BREAD) -> float:
    """The coverage whose kitchen cost least on the training period."""
    totals = {
        c: kitchen_costs(log, CHECK_START, CHECK_END, costs)["total_cost_eur"]
        for c, log in logs.items()
    }
    return float(min(totals, key=totals.get))


def choose_coverage(
    forecasts: pd.Series, ratios: pd.Series, costs: Costs = BREAD, timing: str = "after"
) -> float:
    """The cheapest coverage on the training period, never on the test year (ADR 0011)."""
    return cheapest_on_training(training_logs(forecasts, ratios, timing), costs)


def chosen_coverage(mode: str = "bread", timing: str = "after") -> float:
    """The coverage chosen on the training period for this mode and timing."""
    return CHOSEN_COVERAGE[(mode, timing)]


def main() -> None:
    forecasts = write_forecasts() if "--write-forecasts" in sys.argv else load_forecasts()
    ratios = forecast_ratios(forecasts)
    for timing in gs.TIMINGS:
        for mode in MODES:
            costs = mode_costs(mode)
            print(f"Mode {mode!r}, dough made {timing} the service: ", end="")
            print(f"{costs.short:.2f} EUR short vs {costs.over:.3f} EUR leftover")
            print(f"Check on the training period {CHECK_START.date()} - {CHECK_END.date()}:")
            check = coverage_costs(
                forecasts, ratios, CHECK_COVERAGES, CHECK_START, CHECK_END, costs, timing
            )
            print(check.round(1).to_string())
            print()


if __name__ == "__main__":
    main()
