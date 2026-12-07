# 0015 — Tomorrow for real forecast with saved Poisson coefficients

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

ADR 0012 keeps model fitting out of the dashboard: it reads saved forecasts, and a
test checks that statsmodels and scikit-learn are never loaded (fast start, little
memory on Streamlit Community Cloud). The saved forecasts end on the last day of the
data; "tomorrow for real" needs a forecast for any new day.

## Decision

- Fit the Poisson model of each channel (dine-in, takeaway) **once on all the data**
  (until 30/11/2026, sold-out days excluded, forecast weather: as in ADR 0009) and save
  its **coefficients** in `data/sample/poisson_coefficients.csv` (one row per term, one
  column per channel). `uv run python -m dough_forecast.models` rewrites it.
- The dashboard forecasts with plain arithmetic: expected pizzas =
  `exp(sum of the active coefficients)`, per channel; the forecast is their sum.
- Tests check that the saved file is up to date and that, on every day of the test
  year, the coefficients forecast like statsmodels (to 0.01 pizzas).
- The safety margin uses the last 12 months of known errors (the saved forecasts):
  the same rule as the rest of the dashboard (ADR 0010, 0013).

## Alternatives considered

- **Save the fitted model with pickle:** one line of code, but statsmodels is needed
  online, pickle files break between library versions, and loading one runs code.
- **Fit the model when the app starts:** always fresh, but statsmodels online and some
  seconds more at every cold start, against ADR 0012.

## Consequences

- The app stays light: still no statsmodels or scikit-learn online.
- The model is frozen at November 2026. Its yearly growth is a straight line
  (`trend`): months after the data it keeps growing even if the real restaurant does
  not. Fine for a demo; a real restaurant refits it with its own data (M8).
