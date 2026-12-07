"""Generate 3 years of synthetic, reproducible data for a pizzeria in Rome (M2).

Same pizzeria as restaurant-food-cost: in the last year (Dec 2025 - Nov 2026) the volumes
match that project. The weather is real (Open-Meteo, ADR 0003); everything else is
invented but follows the owner's rules (see CLAUDE.md):

- demand is split into dine-in and takeaway, and each driver moves them differently;
- the dough is made a day ahead, lasts about 70 hours and is used oldest first;
- the dough decision follows the owner's current "by eye" rule;
- when the dough runs out, sales are lower than demand (censored demand).

Run it with::

    uv run python -m dough_forecast.generate_sample
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import holidays
import numpy as np
import pandas as pd

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "data" / "sample"
WEATHER_CSV = SAMPLE_DIR / "weather_rome.csv"

START = "2023-12-01"
END = "2026-11-30"
SEED = 42

# --- Base demand (same pizzeria as restaurant-food-cost) ---------------------------------

# Average pizzas per day by weekday (Monday = 0), in the last year
WEEKDAY_MEAN = {0: 30, 1: 30, 2: 35, 3: 45, 4: 75, 5: 90, 6: 70}
# Busy summer, quiet August and December; other months = 1.0
MONTH_FACTOR = {6: 1.25, 7: 1.25, 8: 0.75, 12: 0.75}
# The business grows 3% a year: the first year is ~6% below the last one
YEARLY_GROWTH = 0.03
LAST_YEAR_START = pd.Timestamp("2025-12-01")
# Demand is calibrated so that the expected pizzas in the last year match
# restaurant-food-cost (19,385 pizzas sold from Dec 2025 to Nov 2026)
LAST_YEAR_PIZZAS = 19_385

# Share of pizzas sold as takeaway on a normal day (owner: 5-10%)
TAKEAWAY_SHARE = 0.075

# --- Demand drivers: (dine-in factor, takeaway factor) ---------------------------------

RAIN_MM = 2.0  # a day with at least 2 mm of rain counts as rainy
RAIN = (0.70, 1.25)
BIG_MATCH = (0.70, 1.25)  # only evening matches (kick-off from 20:00): an 18:00 one moves little
EVENING_KICKOFF = "20:00"
# Very cold evening (minimum temperature <= 2 °C, ~10 days a year in Rome): fewer
# customers on both channels, more so on working days (owner: -10/20%)
COLD_MIN_C = 2.0
COLD_WEEKDAY = 0.80  # Monday-Friday
COLD_WEEKEND = 0.90  # Saturday-Sunday
BRIDGE_DAY = (0.75, 0.75)  # "ponte"
CITY_EVENT = (0.75, 0.75)  # demonstrations, events that block the centre

# Special days of the year: (month, day) -> factor on both channels
SPECIAL_DAYS = {
    (12, 31): 0.50,  # New Year's Eve: little work
    (8, 15): 0.50,  # Ferragosto: little work
    (2, 14): 1.30,  # Valentine's Day: more work
}

BIG_MATCHES_PER_YEAR = 25  # derbies, top Serie A games, Champions League, national team
# Kick-off times: weekend Serie A slots (time, probability); midweek Champions League 21:00
WEEKEND_KICKOFFS = (("15:00", 0.2), ("18:00", 0.3), ("20:45", 0.5))
MIDWEEK_KICKOFF = "21:00"
CITY_EVENTS_PER_YEAR = (2, 3)  # really blocking ones

# --- Dough (the prepared item, ADR 0002) -------------------------------------------------


@dataclass(frozen=True)
class PreparedItem:
    id: str
    name: str
    lead_time_hours: int  # made at least this long before use
    shelf_life_hours: int  # usable until this age, then salvaged
    unit_cost: float  # € per unit (restaurant-food-cost: dough ball ≈ 0.137 €)
    salvage_use: str


DOUGH_BALL = PreparedItem(
    id="dough_ball",
    name="Dough ball (220 g)",
    lead_time_hours=24,
    shelf_life_hours=70,
    unit_cost=0.137,
    salvage_use="bread or focaccia for the staff",
)

# Current "by eye" rule (owner): for tomorrow, the best result of the same weekday in the
# last 3 weeks (e.g. the best of the last three Mondays)...
BY_EYE_WEEKS = 3
# ...plus about twenty dough balls "for emergencies"
EMERGENCY_BUFFER = 20
WARM_UP_DAYS = 21  # before there is enough history, the chef makes 10% over the base
WARM_UP_MARGIN = 1.10


# --- Calendar ----------------------------------------------------------------------------


def italian_holidays(years: range) -> dict:
    return dict(holidays.country_holidays("IT", years=list(years)))


def bridge_days(dates: pd.DatetimeIndex, holiday_dates: set) -> set:
    """A 'ponte': Monday before a Tuesday holiday, Friday after a Thursday holiday."""
    bridges = set()
    for day in dates:
        d = day.date()
        if day.weekday() == 0 and (d + pd.Timedelta(days=1)) in holiday_dates:
            bridges.add(d)
        if day.weekday() == 4 and (d - pd.Timedelta(days=1)) in holiday_dates:
            bridges.add(d)
    return bridges


def big_match_days(dates: pd.DatetimeIndex, rng: np.random.Generator) -> dict:
    """~25 big matches a year: football season (Sep-May), mostly weekends,
    some Tuesday/Wednesday evenings (Champions League). Returns date -> kick-off time."""
    in_season = dates[~dates.month.isin([6, 7, 8])]
    weekend = in_season[in_season.day_of_week.isin([5, 6])]
    midweek = in_season[in_season.day_of_week.isin([1, 2])]
    years = len(dates) / 365.25
    n_weekend = round(BIG_MATCHES_PER_YEAR * 0.7 * years)
    n_midweek = round(BIG_MATCHES_PER_YEAR * 0.3 * years)
    weekend_days = rng.choice(weekend, n_weekend, replace=False)
    midweek_days = rng.choice(midweek, n_midweek, replace=False)
    times, weights = zip(*WEEKEND_KICKOFFS, strict=True)
    weekend_times = rng.choice(times, n_weekend, p=weights)
    matches = {
        pd.Timestamp(d).date(): str(t) for d, t in zip(weekend_days, weekend_times, strict=True)
    }
    matches.update({pd.Timestamp(d).date(): MIDWEEK_KICKOFF for d in midweek_days})
    return matches


def city_event_days(dates: pd.DatetimeIndex, rng: np.random.Generator) -> set:
    chosen = []
    for year_start in pd.date_range(dates[0], dates[-1], freq="12MS"):
        year = dates[(dates >= year_start) & (dates < year_start + pd.DateOffset(years=1))]
        n = rng.integers(CITY_EVENTS_PER_YEAR[0], CITY_EVENTS_PER_YEAR[1] + 1)
        chosen += list(rng.choice(year, n, replace=False))
    return {pd.Timestamp(d).date() for d in chosen}


def build_calendar(seed: int = SEED, weather_csv: Path = WEATHER_CSV) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range(START, END, freq="D")
    hols = italian_holidays(range(dates[0].year, dates[-1].year + 1))
    bridges = bridge_days(dates, set(hols))
    matches = big_match_days(dates, rng)
    events = city_event_days(dates, rng)

    weather = pd.read_csv(weather_csv, parse_dates=["date"]).set_index("date")
    calendar = pd.DataFrame({"date": dates.date})
    calendar["weekday"] = dates.day_of_week
    calendar["holiday_name"] = [hols.get(d) for d in calendar["date"]]
    calendar["is_holiday"] = calendar["holiday_name"].notna()
    calendar["is_bridge_day"] = calendar["date"].isin(bridges)
    calendar["big_match"] = calendar["date"].isin(matches)
    calendar["match_kickoff"] = calendar["date"].map(matches)
    calendar["evening_match"] = calendar["match_kickoff"].fillna("") >= EVENING_KICKOFF
    calendar["city_event"] = calendar["date"].isin(events)
    calendar["special_day_factor"] = [
        SPECIAL_DAYS.get((d.month, d.day), 1.0) for d in calendar["date"]
    ]
    calendar["precipitation_mm"] = weather.loc[dates, "precipitation_mm"].to_numpy()
    calendar["temp_max_c"] = weather.loc[dates, "temp_max_c"].to_numpy()
    calendar["temp_min_c"] = weather.loc[dates, "temp_min_c"].to_numpy()
    calendar["is_rainy"] = calendar["precipitation_mm"] >= RAIN_MM
    calendar["is_very_cold"] = calendar["temp_min_c"] <= COLD_MIN_C
    return calendar


# --- Demand ------------------------------------------------------------------------------


def base_pizzas(day: pd.Timestamp) -> float:
    """Average pizzas on a normal day: weekday x month x yearly growth."""
    years_before_last = (LAST_YEAR_START - day).days / 365.25
    growth = (1 + YEARLY_GROWTH) ** -max(years_before_last, 0)
    return WEEKDAY_MEAN[day.weekday()] * MONTH_FACTOR.get(day.month, 1.0) * growth


def expected_demand(day: pd.Timestamp, row, calibration: float = 1.0) -> tuple[float, float]:
    """Expected (dine-in, takeaway) pizzas for a calendar row."""
    base = base_pizzas(day) * calibration
    dine_in = base * (1 - TAKEAWAY_SHARE)
    takeaway = base * TAKEAWAY_SHARE
    for active, (f_dine, f_take) in [
        (row.is_rainy, RAIN),
        (row.evening_match, BIG_MATCH),
        (row.is_bridge_day, BRIDGE_DAY),
        (row.city_event, CITY_EVENT),
    ]:
        if active:
            dine_in *= f_dine
            takeaway *= f_take
    if row.is_very_cold:
        cold = COLD_WEEKDAY if day.weekday() < 5 else COLD_WEEKEND
        dine_in *= cold
        takeaway *= cold
    return dine_in * row.special_day_factor, takeaway * row.special_day_factor


def calibration_factor(calendar: pd.DataFrame) -> float:
    """Scale so that the expected pizzas of the last year equal LAST_YEAR_PIZZAS."""
    last_year = calendar[pd.to_datetime(calendar["date"]) >= LAST_YEAR_START]
    expected = sum(
        sum(expected_demand(pd.Timestamp(row.date), row)) for row in last_year.itertuples()
    )
    return LAST_YEAR_PIZZAS / expected


def build_demand(calendar: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """True demand per day and channel (hidden from the forecasting models)."""
    rng = np.random.default_rng(seed + 1)
    calibration = calibration_factor(calendar)
    rows = []
    for row in calendar.itertuples():
        day = pd.Timestamp(row.date)
        dine_in, takeaway = expected_demand(day, row, calibration)
        rows.append({"date": row.date, "channel": "dine_in", "demand": rng.poisson(dine_in)})
        rows.append({"date": row.date, "channel": "takeaway", "demand": rng.poisson(takeaway)})
    return pd.DataFrame(rows)


# --- Dough: the owner's "by eye" decisions and censored sales ----------------------------


def same_weekday_best(sold_history: list[int], days_ahead: int = 1) -> int | None:
    """The most sold on the same weekday as a service `days_ahead` days after the last
    day of `sold_history`, in the last BY_EYE_WEEKS weeks (7, 14 and 21 days before
    it). None while the history is too short."""
    service = len(sold_history) - 1 + days_ahead
    if service < max(WARM_UP_DAYS, 7 * BY_EYE_WEEKS):
        return None
    return max(sold_history[service - 7 * k] for k in range(1, BY_EYE_WEEKS + 1))


def by_eye_target(sold_history: list[int], fallback: float, days_ahead: int = 1) -> int:
    """Good dough the chef wants for a service (the owner's current rule): the maximum
    sold on the same weekday in the last BY_EYE_WEEKS weeks, plus EMERGENCY_BUFFER
    dough balls.

    ``sold_history`` ends with the last day already served. Dough made after the
    service is for the day after (``days_ahead=1``); dough made before it, while today
    is not served yet, is for the day after today (``days_ahead=2``).
    """
    best = same_weekday_best(sold_history, days_ahead)
    if best is None:
        return _ceil(fallback * WARM_UP_MARGIN)
    return best + EMERGENCY_BUFFER


def _ceil(value: float) -> int:
    # round first: 50 * 1.10 is 55.000000000000007 in floating point, not 56 dough balls
    return int(np.ceil(round(value, 6)))


# A dough policy: given tomorrow's date and the pizzas sold so far (ending with the last
# day already served), how much good dough the chef wants for tomorrow's service (M5:
# any rule can be plugged in)
Policy = Callable[[pd.Timestamp, list[int]], int]
# A tonight estimate (dough made before the service, ADR 0013): given today's date and
# the pizzas sold until yesterday, how many pizzas the chef expects to make tonight
Estimate = Callable[[pd.Timestamp, list[int]], float]

# When the chef makes tomorrow's dough (ADR 0013): after tonight's service, counting the
# dough really left, or before it, estimating what tonight will use
TIMINGS = ("after", "before")


def by_eye_policy(tomorrow: pd.Timestamp, sold_history: list[int]) -> int:
    """The owner's rule, dough made after the service (the history ends with today)."""
    return by_eye_target(sold_history, base_pizzas(tomorrow))


def by_eye_policy_before(tomorrow: pd.Timestamp, sold_history: list[int]) -> int:
    """The owner's rule, dough made before the service (the history ends yesterday)."""
    return by_eye_target(sold_history, base_pizzas(tomorrow), days_ahead=2)


def by_eye_tonight(today: pd.Timestamp, sold_history: list[int]) -> float:
    """What the chef expects tonight with the same habit: the best of the same weekday
    in the last 3 weeks (no emergency buffer: it is an estimate, not a target)."""
    best = same_weekday_best(sold_history, days_ahead=1)
    return base_pizzas(today) if best is None else best


def left_after_service(
    batches: list[list[int]], day: int, used: int, item: PreparedItem = DOUGH_BALL
) -> int:
    """Good dough left for the next day if tonight's service uses `used` balls, oldest
    first. `batches` is not changed."""
    max_age_days = item.shelf_life_hours // 24
    lead_days = item.lead_time_hours // 24
    to_use = used
    left_for_next_day = 0
    for made, left in batches:  # oldest first
        if day - made >= lead_days:
            take = min(left, to_use)
            left -= take
            to_use -= take
        if (day + lead_days) - made <= max_age_days:
            left_for_next_day += left
    return left_for_next_day


def simulate_dough(
    calendar: pd.DataFrame,
    demand: pd.DataFrame,
    item: PreparedItem = DOUGH_BALL,
    policy: Policy = by_eye_policy,
    timing: str = "after",
    tonight: Estimate | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Simulate the kitchen day by day.

    Each day the chef makes the dough for the next day (lead time 24 h): the good dough
    the `policy` wants for tomorrow, net of the good dough left for tomorrow. With
    `timing="after"` it is made after the service, counting the dough really left; with
    `timing="before"` it is made before the service, and the dough left is estimated
    from `tonight` (ADR 0013). Dough is used oldest first; a batch can be used on the
    service days while its age is within the shelf life (24 h and 48 h, not 72 h), then
    it is salvaged. When the dough runs out, sales stop: both channels lose the same
    share.
    """
    if timing not in TIMINGS:
        raise ValueError(f"unknown timing {timing!r}, expected one of {TIMINGS}")
    if timing == "before" and tonight is None:
        raise ValueError("dough made before the service needs a tonight estimate")
    max_age_days = item.shelf_life_hours // 24  # service days a batch can be used
    lead_days = item.lead_time_hours // 24
    totals = demand.pivot(index="date", columns="channel", values="demand")
    dates = list(calendar["date"])

    batches: list[list[int]] = []  # [day made, balls left], oldest first
    sold_history: list[int] = []
    log, sales = [], []
    for i, day in enumerate(dates):
        has_tomorrow = i + lead_days < len(dates)
        tomorrow = pd.Timestamp(dates[i + lead_days]) if has_tomorrow else None
        # 1. salvage batches too old to be used today
        salvaged = sum(left for made, left in batches if i - made > max_age_days)
        batches = [[made, left] for made, left in batches if i - made <= max_age_days]
        # 2. service: usable batches are those made at least lead_days ago
        usable = [b for b in batches if i - b[0] >= lead_days]
        available = sum(left for _, left in usable)
        available_last_day = sum(left for made, left in usable if i - made == max_age_days)
        # dough made before the service: the dough left for tomorrow is an estimate
        if timing == "before" and has_tomorrow:
            expected = _ceil(tonight(pd.Timestamp(day), sold_history))
            assumed_left = left_after_service(batches, i, expected, item)
            target = policy(tomorrow, sold_history)
        dine_in, takeaway = int(totals.at[day, "dine_in"]), int(totals.at[day, "takeaway"])
        wanted = dine_in + takeaway
        served = min(wanted, available)
        to_use = served
        for batch in usable:  # oldest first
            take = min(batch[1], to_use)
            batch[1] -= take
            to_use -= take
        sold_out = wanted > available
        share = served / wanted if wanted else 1.0
        sold_take = round(takeaway * share)
        sales.append({"date": day, "channel": "dine_in", "pizzas_sold": served - sold_take})
        sales.append({"date": day, "channel": "takeaway", "pizzas_sold": sold_take})
        sold_history.append(served)
        # 3. after the service: the good dough really left for tomorrow
        left_for_tomorrow = sum(
            left for made, left in batches if (i + lead_days) - made <= max_age_days
        )
        # good tomorrow, but on its last usable day: what is left becomes staff bread after
        expiring_tomorrow = sum(
            left for made, left in batches if (i + lead_days) - made == max_age_days
        )
        if timing == "after" and has_tomorrow:
            assumed_left = left_for_tomorrow
            target = policy(tomorrow, sold_history)
        if has_tomorrow:
            made = max(target - assumed_left, 0)
            batches.append([i, made])
        else:  # last day of the data: no decision
            assumed_left, target, made = left_for_tomorrow, 0, 0
        log.append(
            {
                "date": day,
                "item_id": item.id,
                "available": available,
                "available_last_day": available_last_day,
                "used": served,
                "sold_out": sold_out,
                "salvaged": salvaged,
                "good_left_for_next_day": left_for_tomorrow,
                "expiring_next_day": expiring_tomorrow,
                "assumed_left_for_next_day": assumed_left,
                "target_for_next_day": target,
                "made_for_next_day": made,
            }
        )
    return pd.DataFrame(log), pd.DataFrame(sales)


# --- Output ------------------------------------------------------------------------------


def build_all(seed: int = SEED) -> dict[str, pd.DataFrame]:
    calendar = build_calendar(seed)
    demand = build_demand(calendar, seed)
    dough_log, sales = simulate_dough(calendar, demand)
    items = pd.DataFrame([DOUGH_BALL.__dict__])
    return {
        "prepared_items": items,
        "calendar": calendar,
        "daily_demand": demand,  # the truth: never use it to train a model
        "daily_sales": sales,
        "dough_log": dough_log,
    }


def write_sample(out_dir: Path = SAMPLE_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, df in build_all().items():
        path = out_dir / f"{name}.csv"
        df.to_csv(path, index=False, lineterminator="\n")
        paths.append(path)
    return paths


def main() -> None:
    for path in write_sample():
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
