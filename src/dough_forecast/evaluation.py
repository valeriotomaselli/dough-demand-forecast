"""One year in euros: the dough rule against the "by eye" rule (M6, ADR 0011-0012).

Reads the saved honest forecasts (no model fitting) and simulates the kitchen on the
test year, for both modes ("bread" and "bin"):

- a report, in total and month by month;
- the coverage curve, for the "days without dough accepted in a year" slider (M7).

Run it with::

    uv run python -m dough_forecast.evaluation
"""

import numpy as np
import pandas as pd

from dough_forecast import data, decision
from dough_forecast import generate_sample as gs
from dough_forecast.decision import Costs

METRICS = ["sold_out_days", "missing_pizzas", "leftover_balls", "total_cost_eur"]
CURVE_COVERAGES = [round(c, 3) for c in np.arange(0.90, 1.0001, 0.005)]


def monthly_report(
    rule_log: pd.DataFrame,
    by_eye_log: pd.DataFrame,
    costs: Costs = decision.BREAD,
    start: pd.Timestamp = data.TEST_START,
    end: pd.Timestamp = data.TEST_END,
) -> pd.DataFrame:
    """One row per month plus a "year" row; columns (method, metric)."""
    months = pd.period_range(start, end, freq="M")
    tables = {}
    for method, log in {"rule": rule_log, "by_eye": by_eye_log}.items():
        rows = {}
        for month in months:
            first, last = month.start_time, month.end_time.normalize()
            rows[str(month)] = decision.kitchen_costs(log, first, last, costs)
        rows["year"] = decision.kitchen_costs(log, start, end, costs)
        tables[method] = pd.DataFrame(rows).T[METRICS]
    return pd.concat(tables, axis=1)


def coverage_curve(
    forecasts: pd.Series,
    ratios: pd.Series,
    costs: Costs = decision.BREAD,
    coverages: list[float] = CURVE_COVERAGES,
) -> pd.DataFrame:
    """What the test year would have looked like at each coverage. For display only
    (the slider): the coverage of the rule is chosen on the training period."""
    curve = decision.coverage_costs(
        forecasts, ratios, coverages, data.TEST_START, data.TEST_END, costs
    )
    return curve[METRICS]


def coverage_for_days(curve: pd.DataFrame, max_sold_out_days: int) -> float:
    """The cheapest coverage that ran out at most `max_sold_out_days` days in the year;
    if none did, the one that ran out the least."""
    allowed = curve[curve["sold_out_days"] <= max_sold_out_days]
    if allowed.empty:
        fewest = curve[curve["sold_out_days"] == curve["sold_out_days"].min()]
        return float(fewest["total_cost_eur"].idxmin())
    return float(allowed["total_cost_eur"].idxmin())


def main() -> None:
    forecasts = decision.load_forecasts()
    ratios = decision.forecast_ratios(forecasts)
    rule_log = decision.simulate(decision.forecast_policy(forecasts, ratios))
    by_eye_log = decision.simulate(gs.by_eye_policy)
    for mode in decision.MODES:
        costs = decision.mode_costs(mode)
        print(f"Mode {mode!r}, test year {data.TEST_START.date()} - {data.TEST_END.date()}:")
        print(monthly_report(rule_log, by_eye_log, costs).round(1).to_string())
        print()
        curve = coverage_curve(forecasts, ratios, costs)
        print("Coverage curve (for the slider):")
        print(curve.round(1).to_string())
        print()


if __name__ == "__main__":
    main()
