"""Daily weather of Rome from Open-Meteo.

- The history is downloaded once (ADR 0003) and saved in ``data/sample/weather_rome.csv``,
  committed, so generating the sample data, the tests and the CI never need the network.
- The forecast for today and tomorrow is read by the dashboard (ADR 0014), "tomorrow for
  real"; it falls back to manual answers when Open-Meteo cannot be reached.

Weather data by Open-Meteo.com (https://open-meteo.com/), licensed under CC BY 4.0.
The free API is meant for non-commercial use.

Run it with::

    uv run python -m dough_forecast.fetch_weather
"""

import csv
import json
import urllib.parse
import urllib.request
from pathlib import Path

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "data" / "sample"
OUTPUT = SAMPLE_DIR / "weather_rome.csv"

# Rome city centre. Only public coordinates and dates are sent: no personal data.
ROME = {"latitude": 41.8933, "longitude": 12.4829}
PARAMS = {
    **ROME,
    "start_date": "2023-12-01",
    "end_date": "2026-11-30",
    "daily": "precipitation_sum,temperature_2m_max,temperature_2m_min",
    "timezone": "Europe/Rome",
}
URL = "https://archive-api.open-meteo.com/v1/archive"

# Today, tomorrow and the day after, in Rome's time zone (the same daily values as the
# history: total rain of the day and minimum temperature)
FORECAST_PARAMS = {
    **ROME,
    "daily": "precipitation_sum,temperature_2m_min",
    "timezone": "Europe/Rome",
    "forecast_days": 3,
}
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def fetch(url: str = URL, params: dict = PARAMS, timeout: float = 60) -> dict:
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        f"{url}?{query}", headers={"User-Agent": "dough-demand-forecast"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def fetch_forecast() -> dict:
    """The forecast for the next days (a short timeout: a visitor is waiting)."""
    return fetch(FORECAST_URL, FORECAST_PARAMS, timeout=5)


def save(payload: dict, path: Path = OUTPUT) -> int:
    daily = payload["daily"]
    rows = zip(
        daily["time"],
        daily["precipitation_sum"],
        daily["temperature_2m_max"],
        daily["temperature_2m_min"],
        strict=True,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["date", "precipitation_mm", "temp_max_c", "temp_min_c"])
        count = 0
        for row in rows:
            writer.writerow(row)
            count += 1
    return count


def main() -> None:
    count = save(fetch())
    print(f"wrote {count} days to {OUTPUT}")


if __name__ == "__main__":
    main()
