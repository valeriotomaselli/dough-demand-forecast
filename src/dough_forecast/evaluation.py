"""One year in euros: the dough rule against the "by eye" rule (M6-M7, ADR 0011-0013).

Reads the saved honest forecasts (no model fitting) and simulates the kitchen on the
test year, for both modes ("bread" and "bin") and both timings (dough made after or
before the service):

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
# Every 0.5% from 90% to 100%, plus those checked on the training period (the slider
# starts at the one chosen there)
CURVE_COVERAGES = sorted(
    {float(round(c, 3)) for c in np.arange(0.90, 1.0001, 0.005)}
    | {round(c, 4) for c in decision.CHECK_COVERAGES}
)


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


def coverage_logs(
    forecasts: pd.Series,
    ratios: pd.Series,
    timing: str = "after",
    coverages: list[float] = CURVE_COVERAGES,
) -> dict[float, pd.DataFrame]:
    """The simulated kitchen for each coverage. The mode only changes the euros, so the
    dashboard simulates once per timing and prices the logs for each mode."""
    return {c: decision.simulate_rule(forecasts, ratios, c, timing) for c in coverages}


def curve_from_logs(logs: dict[float, pd.DataFrame], costs: Costs = decision.BREAD) -> pd.DataFrame:
    rows = {coverage: decision.kitchen_costs(log, costs=costs) for coverage, log in logs.items()}
    return pd.DataFrame(rows).T.rename_axis("coverage")[METRICS]


def coverage_curve(
    forecasts: pd.Series,
    ratios: pd.Series,
    costs: Costs = decision.BREAD,
    coverages: list[float] = CURVE_COVERAGES,
    timing: str = "after",
) -> pd.DataFrame:
    """What the test year would have looked like at each coverage. For display only
    (the slider): the coverage of the rule is chosen on the training period."""
    return curve_from_logs(coverage_logs(forecasts, ratios, timing, coverages), costs)


def coverage_for_days(curve: pd.DataFrame, max_sold_out_days: int) -> float:
    """The cheapest coverage that ran out at most `max_sold_out_days` days in the year;
    if none did, the one that ran out the least."""
    allowed = curve[curve["sold_out_days"] <= max_sold_out_days]
    if allowed.empty:
        fewest = curve[curve["sold_out_days"] == curve["sold_out_days"].min()]
        return float(fewest["total_cost_eur"].idxmin())
    return float(allowed["total_cost_eur"].idxmin())


def coverage_for_slider(curve: pd.DataFrame, max_sold_out_days: int, chosen: float) -> float:
    """The slider starts at the days the chosen coverage ran out in the test year: there
    it keeps the chosen coverage (picked on the training period, ADR 0011); elsewhere,
    `coverage_for_days`."""
    if max_sold_out_days == curve.loc[chosen, "sold_out_days"]:
        return chosen
    return coverage_for_days(curve, max_sold_out_days)


def main() -> None:
    forecasts = decision.load_forecasts()
    ratios = decision.forecast_ratios(forecasts)
    for timing in gs.TIMINGS:
        by_eye_log = decision.simulate_by_eye(timing)
        logs = coverage_logs(forecasts, ratios, timing)
        for mode in decision.MODES:
            costs = decision.mode_costs(mode)
            chosen = decision.chosen_coverage(mode, timing)
            period = f"{data.TEST_START.date()} - {data.TEST_END.date()}"
            print(f"Mode {mode!r}, dough made {timing} the service, test year {period}:")
            print(f"Rule at the chosen coverage {chosen}:")
            print(monthly_report(logs[chosen], by_eye_log, costs).round(1).to_string())
            print()
            print("Coverage curve (for the slider):")
            print(curve_from_logs(logs, costs).round(1).to_string())
            print()


if __name__ == "__main__":
    main()
