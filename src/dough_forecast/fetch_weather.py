"""Download the daily historical weather of Rome from Open-Meteo, once (ADR 0003).

The result is saved in ``data/sample/weather_rome.csv`` and committed, so generating the
sample data, the tests and the CI never need the network.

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
PARAMS = {
    "latitude": 41.8933,
    "longitude": 12.4829,
    "start_date": "2023-12-01",
    "end_date": "2026-11-30",
    "daily": "precipitation_sum,temperature_2m_max,temperature_2m_min",
    "timezone": "Europe/Rome",
}
URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch() -> dict:
    query = urllib.parse.urlencode(PARAMS)
    request = urllib.request.Request(
        f"{URL}?{query}", headers={"User-Agent": "dough-demand-forecast"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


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
