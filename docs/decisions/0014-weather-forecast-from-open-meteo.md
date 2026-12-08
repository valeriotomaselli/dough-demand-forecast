# 0014 — Tomorrow's weather from Open-Meteo, with the owner's answers as fallback

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

The dashboard's "tomorrow for real" forecasts today and tomorrow on the real calendar.
The model needs to know whether it will rain (at least 2 mm in the day) and whether the
evening will be very cold (minimum 2 °C or less): the same definitions it was trained
on (ADR 0003, 0009). A visitor does not know these numbers by heart.

## Decision

- Read the daily forecast for Rome (today and the next 2 days) from **Open-Meteo's
  forecast API**, the same source as the weather history (ADR 0003). Only Rome's public
  coordinates are sent: no personal data, no API key.
- The forecast **prefills** the rain and cold checkboxes; the owner can change them.
  The evening match and the city event are always the owner's answers.
- **Fallback:** if Open-Meteo cannot be reached (5-second timeout, bad answer), the
  dashboard says so and the checkboxes start empty. The weather never breaks the page.
- The answer is cached for one hour for all visitors.
- The tests replace the forecast with fixed values; an environment variable
  (`DOUGH_FORECAST_OFFLINE`) turns the call off. The CI never uses the network.

## Alternatives considered

- **MET Norway (api.met.no):** free also for commercial use, but it wants a contact in
  every request's User-Agent and gives hourly data to turn into daily values. It is the
  way out if the tool becomes commercial: only `fetch_weather.fetch_forecast` changes.
- **Only the owner's answers:** no network at all, but less useful, and the visitor has
  to look the weather up elsewhere.

## Consequences

- The free Open-Meteo API is for **non-commercial use** (data CC BY 4.0, credited on the
  page). A paid version of this tool needs Open-Meteo's commercial plan or MET Norway.
- The forecast is for the whole day, not only the evening: the same definition as the
  training data, so the model stays consistent.
