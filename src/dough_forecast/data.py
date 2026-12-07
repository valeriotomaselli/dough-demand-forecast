"""Load the sample data and build the daily series used by forecasts and evaluations."""

from pathlib import Path

import pandas as pd

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "data" / "sample"

# The year used to evaluate methods (the first two years are history)
TEST_START = pd.Timestamp("2025-12-01")
TEST_END = pd.Timestamp("2026-11-30")


def load_calendar(data_dir: Path = SAMPLE_DIR) -> pd.DataFrame:
    """One row per day, indexed by date."""
    calendar = pd.read_csv(data_dir / "calendar.csv", parse_dates=["date"])
    return calendar.set_index("date")


def daily_sales(data_dir: Path = SAMPLE_DIR) -> pd.Series:
    """Pizzas sold per day, both channels: what a real pizzeria knows."""
    sales = pd.read_csv(data_dir / "daily_sales.csv", parse_dates=["date"])
    return sales.groupby("date")["pizzas_sold"].sum().rename("sales")


def daily_demand(data_dir: Path = SAMPLE_DIR) -> pd.Series:
    """True pizza demand per day, both channels. Synthetic data only: use it to
    evaluate methods, never as an input to a forecast."""
    demand = pd.read_csv(data_dir / "daily_demand.csv", parse_dates=["date"])
    return demand.groupby("date")["demand"].sum().rename("demand")


def daily_sales_by_channel(data_dir: Path = SAMPLE_DIR) -> pd.DataFrame:
    """Pizzas sold per day, one column per channel (dine_in, takeaway)."""
    sales = pd.read_csv(data_dir / "daily_sales.csv", parse_dates=["date"])
    return sales.pivot(index="date", columns="channel", values="pizzas_sold")


def sold_out_days(data_dir: Path = SAMPLE_DIR) -> pd.Series:
    """True on the days the dough ran out (a real pizzeria knows them)."""
    log = pd.read_csv(data_dir / "dough_log.csv", parse_dates=["date"])
    return log.set_index("date")["sold_out"]
